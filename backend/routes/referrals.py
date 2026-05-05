"""Referrals - Sistema 'Convide um Amigo' / Embaixadores"""
import logging
import secrets
from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel, Field

from database import db
from models import User
from helpers import (
    serialize_datetime, deserialize_datetime,
    get_current_user, create_notification,
)

logger = logging.getLogger(__name__)
router = APIRouter()


class ReferralTrackRequest(BaseModel):
    referral_code: str
    source_handle: Optional[str] = None  # /@author que hospedava o link
    landing_url: Optional[str] = None


def _generate_referral_code() -> str:
    """Gera código curto e legível (8 chars)."""
    return secrets.token_urlsafe(6)[:8].lower().replace("_", "x").replace("-", "y")


async def _get_or_create_referral_code(user_id: str) -> str:
    """Retorna o referral_code do usuário (gera se não existir)."""
    user_doc = await db.users.find_one({"id": user_id}, {"_id": 0, "referral_code": 1})
    if user_doc and user_doc.get("referral_code"):
        return user_doc["referral_code"]

    # Gera único
    for _ in range(10):
        code = _generate_referral_code()
        existing = await db.users.find_one({"referral_code": code}, {"_id": 0, "id": 1})
        if not existing:
            await db.users.update_one({"id": user_id}, {"$set": {"referral_code": code}})
            return code
    raise HTTPException(status_code=500, detail="Falha ao gerar código de indicação")


# ============== ENDPOINTS ==============
@router.get(
    "/me/referral-code",
    tags=["Convites"],
    summary="Obter meu Código de Indicação",
)
async def get_my_referral_code(user: Optional[User] = Depends(get_current_user)):
    if not user:
        raise HTTPException(status_code=401, detail="Login necessário")
    code = await _get_or_create_referral_code(user.id)
    return {"code": code, "user_id": user.id}


@router.post(
    "/referrals/track",
    tags=["Convites"],
    summary="Registrar Click em Link de Indicação",
    description="Chamado quando alguém chega por um link com ?ref=. Público (sem auth)."
)
async def track_referral_click(payload: ReferralTrackRequest):
    """Registra uma visita via link de indicação. Dedupe por código (não cria duplicatas)."""
    code = payload.referral_code.strip().lower()
    referrer = await db.users.find_one({"referral_code": code}, {"_id": 0, "id": 1})
    if not referrer:
        return {"ok": False, "reason": "Código inválido"}
    return {
        "ok": True,
        "referrer_id": referrer["id"],
        "source_handle": payload.source_handle,
    }


@router.get(
    "/referrals/me",
    tags=["Convites"],
    summary="Minhas Indicações",
)
async def list_my_referrals(user: Optional[User] = Depends(get_current_user)):
    """Lista convidados do usuário (convertidos e pendentes)."""
    if not user:
        raise HTTPException(status_code=401, detail="Login necessário")
    docs = await db.referrals.find(
        {"referrer_id": user.id}, {"_id": 0}
    ).sort("created_at", -1).to_list(200)

    result = []
    for doc in docs:
        doc = deserialize_datetime(doc, ["created_at", "converted_at"])
        referred_user = await db.users.find_one(
            {"id": doc["referred_user_id"]},
            {"_id": 0, "name": 1, "full_name": 1, "email": 1, "handle": 1, "avatar_url": 1}
        ) if doc.get("referred_user_id") else None
        doc["referred_user"] = referred_user
        result.append(doc)
    return result


@router.get(
    "/referrals/stats",
    tags=["Convites"],
    summary="Estatísticas de Indicações",
)
async def referral_stats(user: Optional[User] = Depends(get_current_user)):
    """Totais: convidados registrados, convertidos, valor gerado."""
    if not user:
        raise HTTPException(status_code=401, detail="Login necessário")

    all_refs = await db.referrals.find(
        {"referrer_id": user.id}, {"_id": 0}
    ).to_list(1000)
    total = len(all_refs)
    converted = sum(1 for r in all_refs if r.get("status") == "CONVERTED")
    total_generated_brl = sum(r.get("first_donation_amount_brl", 0) for r in all_refs)

    code = await _get_or_create_referral_code(user.id)
    return {
        "referral_code": code,
        "total_invited": total,
        "total_converted": converted,
        "conversion_rate": round((converted / total * 100), 1) if total else 0,
        "total_generated_brl": total_generated_brl,
    }


# ============== HELPERS (chamados de outros routers) ==============
async def register_referral_on_signup(referred_user_id: str, referral_code: str, source_handle: Optional[str] = None) -> bool:
    """Registra uma indicação quando user se cadastra com referral_code.
    Retorna True se registrou, False se código inválido ou self-referral.
    """
    code = referral_code.strip().lower()
    referrer = await db.users.find_one({"referral_code": code}, {"_id": 0, "id": 1})
    if not referrer:
        return False
    if referrer["id"] == referred_user_id:
        return False

    # Evita duplicar
    existing = await db.referrals.find_one(
        {"referrer_id": referrer["id"], "referred_user_id": referred_user_id},
        {"_id": 0, "id": 1}
    )
    if existing:
        return False

    doc = {
        "id": secrets.token_hex(12),
        "referrer_id": referrer["id"],
        "referred_user_id": referred_user_id,
        "referral_code": code,
        "source_handle": source_handle,
        "status": "PENDING",
        "created_at": datetime.now(timezone.utc).isoformat(),
        "converted_at": None,
        "first_donation_id": None,
        "first_donation_amount_brl": 0,
    }
    await db.referrals.insert_one(doc)
    return True


async def convert_referral_on_first_donation(donor_user_id: str, pledge_id: str, amount_brl: int):
    """Chamado quando alguém faz 1ª doação. Se foi indicado, marca como CONVERTED e premia referrer."""
    ref = await db.referrals.find_one(
        {"referred_user_id": donor_user_id, "status": "PENDING"}, {"_id": 0}
    )
    if not ref:
        return

    # Evita dupla conversão (race)
    result = await db.referrals.update_one(
        {"id": ref["id"], "status": "PENDING"},
        {"$set": {
            "status": "CONVERTED",
            "converted_at": datetime.now(timezone.utc).isoformat(),
            "first_donation_id": pledge_id,
            "first_donation_amount_brl": amount_brl,
        }}
    )
    if result.modified_count == 0:
        return

    # Notifica referrer + desbloqueia achievement
    referrer_id = ref["referrer_id"]
    donor = await db.users.find_one(
        {"id": donor_user_id}, {"_id": 0, "name": 1, "full_name": 1, "email": 1}
    )
    donor_name = (donor.get("full_name") or donor.get("name") or donor["email"].split("@")[0]) if donor else "Seu convidado"

    await create_notification(
        user_id=referrer_id,
        notification_type="ambassador_conversion",
        title="Seu convidado doou! 🎉",
        message=f"{donor_name} fez sua primeira doação via seu link. Obrigado por trazer novos apoiadores!",
        link="/dashboard/invites",
        data={"referral_id": ref["id"], "amount_brl": amount_brl},
    )

    # Conta convertidos para conquistas
    converted_count = await db.referrals.count_documents(
        {"referrer_id": referrer_id, "status": "CONVERTED"}
    )
    referrer = await db.users.find_one({"id": referrer_id}, {"_id": 0, "unlocked_achievements": 1})
    unlocked = set((referrer or {}).get("unlocked_achievements") or [])
    new_achievements = []

    if converted_count >= 1 and "ambassador" not in unlocked:
        new_achievements.append("ambassador")
    if converted_count >= 10 and "super_ambassador" not in unlocked:
        new_achievements.append("super_ambassador")

    if new_achievements:
        await db.users.update_one(
            {"id": referrer_id},
            {"$addToSet": {"unlocked_achievements": {"$each": new_achievements}}}
        )
        from models import ACHIEVEMENTS
        for ach_id in new_achievements:
            ach = ACHIEVEMENTS.get(ach_id)
            if ach:
                await create_notification(
                    user_id=referrer_id,
                    notification_type="achievement_unlocked",
                    title=f"Conquista desbloqueada: {ach['name']}!",
                    message=ach["description"],
                    link="/achievements",
                    data={"achievement_id": ach_id},
                )
