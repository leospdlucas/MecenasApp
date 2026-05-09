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
async def _build_public_user_dict(user: dict) -> dict:
    """Extrai dados públicos do user (nunca expõe email/senha/cpf/cnpj)."""
    return {
        "id": user["id"],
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


async def _load_author_works(user_id: str) -> list:
    """Obras ACTIVE do autor com campanhas embutidas."""
    works_docs = await db.works.find(
        {"author_id": user_id, "status": "ACTIVE"}, {"_id": 0}
    ).sort("created_at", -1).limit(50).to_list(50)

    if not works_docs:
        return []
    work_ids = [w["id"] for w in works_docs]
    campaigns = await db.campaigns.find(
        {"work_id": {"$in": work_ids}, "status": "ACTIVE"}, {"_id": 0}
    ).to_list(len(work_ids))
    campaigns_by_work = {c["work_id"]: c for c in campaigns}

    result = []
    for w in works_docs:
        w = deserialize_datetime(w, ["created_at"])
        c = campaigns_by_work.get(w["id"])
        if c:
            c = deserialize_datetime(c, ["created_at"])
        result.append({**w, "campaign": c})
    return result


async def _load_author_tiers(user_id: str) -> list:
    """Tiers de patronagem ativos do autor."""
    tier_docs = await db.sponsorship_tiers.find(
        {"author_id": user_id, "is_active": True}, {"_id": 0}
    ).sort([("sort_order", 1), ("price_brl_monthly", 1)]).to_list(100)
    return [deserialize_datetime(t, ["created_at"]) for t in tier_docs]


async def _calculate_profile_stats(user_id: str, works: list, is_author: bool) -> dict:
    """Estatísticas agregadas do perfil."""
    followers_count = await db.follows.count_documents({"author_id": user_id})
    if not is_author:
        return {
            "works_count": 0,
            "followers_count": followers_count,
            "total_raised_brl": 0,
            "active_patrons": 0,
        }

    work_ids = [w["id"] for w in works]
    total_raised = 0
    if work_ids:
        campaigns = await db.campaigns.find(
            {"work_id": {"$in": work_ids}}, {"_id": 0, "raised_brl": 1}
        ).to_list(1000)
        total_raised = sum(c.get("raised_brl", 0) for c in campaigns)

    active_patrons = await db.sponsorships.count_documents(
        {"author_id": user_id, "status": "ACTIVE"}
    )
    return {
        "works_count": len(works),
        "followers_count": followers_count,
        "total_raised_brl": total_raised,
        "active_patrons": active_patrons,
    }


async def _load_recent_updates(works: list, limit: int = 10) -> list:
    """Updates de campanha das obras do autor (timeline pública)."""
    if not works:
        return []
    work_ids = [w["id"] for w in works]
    docs = await db.campaign_updates.find(
        {"work_id": {"$in": work_ids}}, {"_id": 0}
    ).sort("created_at", -1).limit(limit).to_list(limit)
    return [deserialize_datetime(u, ["created_at"]) for u in docs]


@router.get(
    "/profiles/by-handle/{handle}",
    tags=["Perfil"],
    summary="Perfil Público do Autor",
)
async def get_public_profile(handle: str):
    """Landing page pública: dados do autor + obras + tiers + estatísticas + timeline."""
    handle = handle.lower().strip()
    user = await db.users.find_one({"handle": handle}, {"_id": 0})
    if not user:
        raise HTTPException(status_code=404, detail="Perfil não encontrado")

    is_author = "AUTHOR" in (user.get("roles") or [])

    public_user = await _build_public_user_dict(user)
    works = await _load_author_works(user["id"]) if is_author else []
    tiers = await _load_author_tiers(user["id"]) if is_author else []
    stats = await _calculate_profile_stats(user["id"], works, is_author)
    recent_updates = await _load_recent_updates(works) if is_author else []

    return {
        "user": public_user,
        "works": works,
        "tiers": tiers,
        "stats": stats,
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
