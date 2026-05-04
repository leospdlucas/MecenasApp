"""Public Profiles - perfil público do autor (/@handle)"""
import re
import logging
from typing import Optional

from fastapi import APIRouter, HTTPException, Depends

from database import db
from models import User, Role, HandleUpdateRequest
from helpers import (
    serialize_datetime, deserialize_datetime,
    get_current_user,
)

logger = logging.getLogger(__name__)
router = APIRouter()

HANDLE_REGEX = re.compile(r"^[a-z0-9][a-z0-9_.-]{2,29}$")
RESERVED_HANDLES = {
    "admin", "api", "auth", "login", "logout", "register", "settings",
    "dashboard", "explore", "search", "matching", "lives", "galleries",
    "achievements", "reputation", "kyc", "chat", "works", "campaigns",
    "notifications", "me", "support", "help", "about", "contact", "terms",
    "privacy", "mecenas", "system", "root",
}


def _slugify(text: str) -> str:
    text = re.sub(r"[^a-z0-9]+", "-", text.lower())
    return text.strip("-")[:30] or "user"


async def _ensure_unique_handle(base: str) -> str:
    """Gera um handle único acrescentando sufixo numérico se necessário."""
    candidate = base
    suffix = 0
    while True:
        existing = await db.users.find_one({"handle": candidate}, {"_id": 0, "id": 1})
        if not existing:
            return candidate
        suffix += 1
        candidate = f"{base}{suffix}"


# ============== HANDLE MANAGEMENT ==============
@router.get(
    "/handle/check",
    tags=["Perfil"],
    summary="Verificar Disponibilidade de Handle",
)
async def check_handle(handle: str):
    handle = handle.lower().strip()
    if not HANDLE_REGEX.match(handle):
        return {"available": False, "reason": "Formato inválido"}
    if handle in RESERVED_HANDLES:
        return {"available": False, "reason": "Handle reservado"}
    existing = await db.users.find_one({"handle": handle}, {"_id": 0, "id": 1})
    if existing:
        return {"available": False, "reason": "Já em uso"}
    return {"available": True}


@router.patch(
    "/me/handle",
    tags=["Perfil"],
    summary="Definir/Alterar Handle Público",
)
async def set_handle(
    payload: HandleUpdateRequest,
    user: Optional[User] = Depends(get_current_user)
):
    if not user:
        raise HTTPException(status_code=401, detail="Login necessário")
    handle = payload.handle.lower().strip()
    if not HANDLE_REGEX.match(handle):
        raise HTTPException(
            status_code=400,
            detail="Handle inválido (3-30 caracteres, apenas letras, números, '_', '.', '-')"
        )
    if handle in RESERVED_HANDLES:
        raise HTTPException(status_code=400, detail="Handle reservado pelo sistema")

    existing = await db.users.find_one({"handle": handle, "id": {"$ne": user.id}}, {"_id": 0, "id": 1})
    if existing:
        raise HTTPException(status_code=409, detail="Handle já em uso")

    await db.users.update_one({"id": user.id}, {"$set": {"handle": handle}})
    return {"ok": True, "handle": handle}


@router.post(
    "/me/handle/auto",
    tags=["Perfil"],
    summary="Gerar Handle Automaticamente",
    description="Gera um handle a partir do email/nome do usuário se ainda não definido"
)
async def auto_generate_handle(user: Optional[User] = Depends(get_current_user)):
    if not user:
        raise HTTPException(status_code=401, detail="Login necessário")
    user_doc = await db.users.find_one({"id": user.id}, {"_id": 0})
    if user_doc.get("handle"):
        return {"ok": True, "handle": user_doc["handle"]}

    base = _slugify(user_doc.get("full_name") or user.email.split("@")[0])
    if base in RESERVED_HANDLES or len(base) < 3:
        base = f"user-{user.id[:8]}"
    handle = await _ensure_unique_handle(base)

    await db.users.update_one({"id": user.id}, {"$set": {"handle": handle}})
    return {"ok": True, "handle": handle}


# ============== PUBLIC PROFILE ==============
@router.get(
    "/profiles/by-handle/{handle}",
    tags=["Perfil"],
    summary="Perfil Público do Autor",
)
async def get_public_profile(handle: str):
    """Landing page pública: dados do autor + obras + tiers + estatísticas."""
    handle = handle.lower().strip()
    user = await db.users.find_one({"handle": handle}, {"_id": 0})
    if not user:
        raise HTTPException(status_code=404, detail="Perfil não encontrado")

    user_id = user["id"]
    is_author = "AUTHOR" in (user.get("roles") or [])

    # Dados públicos básicos
    public_user = {
        "id": user_id,
        "handle": user["handle"],
        "name": user.get("full_name") or user.get("name") or user["email"].split("@")[0],
        "bio": user.get("bio"),
        "avatar_url": user.get("avatar_url"),
        "cover_url": user.get("cover_url"),
        "social_links": user.get("social_links") or {},
        "reputation_level": user.get("reputation_level", "standard"),
        "achievements": user.get("achievements") or [],
        "is_kyc_verified": user.get("kyc_status") == "approved",
        "roles": user.get("roles") or [],
        "created_at": user.get("created_at"),
    }
    if isinstance(public_user["created_at"], str):
        pass

    # Obras públicas (status ACTIVE)
    works = []
    if is_author:
        works_docs = await db.works.find(
            {"author_id": user_id, "status": "ACTIVE"}, {"_id": 0}
        ).sort("created_at", -1).limit(50).to_list(50)
        for w in works_docs:
            campaign = await db.campaigns.find_one(
                {"work_id": w["id"], "status": "ACTIVE"}, {"_id": 0}
            )
            w = deserialize_datetime(w, ["created_at"])
            if campaign:
                campaign = deserialize_datetime(campaign, ["created_at"])
            works.append({**w, "campaign": campaign})

    # Tiers de patronagem ativos
    tiers = []
    if is_author:
        tier_docs = await db.sponsorship_tiers.find(
            {"author_id": user_id, "is_active": True}, {"_id": 0}
        ).sort([("sort_order", 1), ("price_brl_monthly", 1)]).to_list(100)
        tiers = [deserialize_datetime(t, ["created_at"]) for t in tier_docs]

    # Estatísticas
    followers_count = await db.follows.count_documents({"author_id": user_id})
    works_count = len(works) if is_author else 0
    total_raised = 0
    if is_author:
        campaigns = await db.campaigns.find(
            {"work_id": {"$in": [w["id"] for w in works]}}, {"_id": 0, "raised_brl": 1}
        ).to_list(1000) if works else []
        total_raised = sum(c.get("raised_brl", 0) for c in campaigns)

    active_patrons = await db.sponsorships.count_documents(
        {"author_id": user_id, "status": "ACTIVE"}
    ) if is_author else 0

    # Updates recentes (timeline)
    recent_updates = []
    if is_author and works:
        work_ids = [w["id"] for w in works]
        updates_docs = await db.campaign_updates.find(
            {"work_id": {"$in": work_ids}}, {"_id": 0}
        ).sort("created_at", -1).limit(10).to_list(10)
        recent_updates = [deserialize_datetime(u, ["created_at"]) for u in updates_docs]

    return {
        "user": public_user,
        "works": works,
        "tiers": tiers,
        "stats": {
            "works_count": works_count,
            "followers_count": followers_count,
            "total_raised_brl": total_raised,
            "active_patrons": active_patrons,
        },
        "recent_updates": recent_updates,
    }


@router.patch(
    "/me/profile",
    tags=["Perfil"],
    summary="Editar Perfil Público",
)
async def update_my_profile(
    payload: dict,
    user: Optional[User] = Depends(get_current_user)
):
    if not user:
        raise HTTPException(status_code=401, detail="Login necessário")
    allowed_fields = {"bio", "avatar_url", "cover_url", "social_links"}
    updates = {k: v for k, v in payload.items() if k in allowed_fields}
    if not updates:
        return {"ok": True, "message": "Nada a atualizar"}
    if "bio" in updates and updates["bio"] and len(updates["bio"]) > 500:
        raise HTTPException(status_code=400, detail="Bio muito longa (máx 500 caracteres)")
    await db.users.update_one({"id": user.id}, {"$set": updates})
    return {"ok": True, "updated_fields": list(updates.keys())}
