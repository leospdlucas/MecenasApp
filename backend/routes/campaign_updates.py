"""Campaign Updates routes: autores publicam atualizações para apoiadores"""
from fastapi import APIRouter, HTTPException, Depends, BackgroundTasks
from pydantic import BaseModel, Field
from typing import List, Optional
from datetime import datetime, timezone
import uuid
import logging

from database import db
from models import User
from helpers import (
    serialize_datetime, deserialize_datetime,
    get_current_user, create_notification
)
import email_service

logger = logging.getLogger(__name__)
router = APIRouter()


# ============== MODELS ==============
class CampaignUpdate(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    campaign_id: str
    work_id: str
    author_id: str
    title: str
    content: str
    image_url: Optional[str] = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class CampaignUpdateCreate(BaseModel):
    title: str
    content: str
    image_url: Optional[str] = None


class CampaignUpdateEdit(BaseModel):
    title: Optional[str] = None
    content: Optional[str] = None
    image_url: Optional[str] = None


# ============== HELPERS ==============
async def _notify_backers_new_update(
    campaign_id: str,
    work_id: str,
    update_title: str,
    author_name: str,
    update_id: str,
    background_tasks: BackgroundTasks,
):
    """Notifica apoiadores (PAID pledges) sobre nova atualização da campanha."""
    pledges = await db.pledges.find(
        {"campaign_id": campaign_id, "status": "PAID"},
        {"_id": 0, "user_id": 1}
    ).to_list(1000)
    backer_ids = list({p["user_id"] for p in pledges if p.get("user_id")})
    if not backer_ids:
        return

    work = await db.works.find_one({"id": work_id}, {"_id": 0, "titulo": 1})
    work_title = work.get("titulo", "o projeto") if work else "o projeto"

    for backer_id in backer_ids:
        await create_notification(
            user_id=backer_id,
            notification_type="campaign_update",
            title=f"Nova atualização de {author_name}",
            message=f'"{update_title}" em {work_title}',
            link=f"/works/{work_id}?tab=updates",
            data={"update_id": update_id, "campaign_id": campaign_id}
        )

    # Enviar emails em background (respeitando preferências)
    backers = await db.users.find(
        {"id": {"$in": backer_ids}},
        {"_id": 0, "email": 1, "email_preferences": 1}
    ).to_list(len(backer_ids))

    for backer in backers:
        prefs = backer.get("email_preferences", {}) or {}
        if prefs.get("email_campaign_update", True):
            background_tasks.add_task(
                email_service.send_campaign_update_notification,
                backer["email"],
                author_name,
                update_title,
                work_title,
                work_id,
            )


# ============== ENDPOINTS ==============
@router.get(
    "/campaigns/{campaign_id}/updates",
    tags=["Atualizações"],
    summary="Listar Atualizações da Campanha",
    description="Lista todas as atualizações publicadas pelo autor da campanha (mais recentes primeiro)"
)
async def list_campaign_updates(campaign_id: str):
    """Lista atualizações públicas de uma campanha."""
    updates = await db.campaign_updates.find(
        {"campaign_id": campaign_id}, {"_id": 0}
    ).sort("created_at", -1).to_list(100)
    return [deserialize_datetime(u, ["created_at"]) for u in updates]


@router.post(
    "/campaigns/{campaign_id}/updates",
    status_code=201,
    tags=["Atualizações"],
    summary="Publicar Atualização da Campanha",
    description="Autor publica uma nova atualização; apoiadores recebem notificação + e-mail"
)
async def create_campaign_update(
    campaign_id: str,
    payload: CampaignUpdateCreate,
    background_tasks: BackgroundTasks,
    user: Optional[User] = Depends(get_current_user)
):
    """Autor publica atualização. Notifica apoiadores pagantes."""
    if not user:
        raise HTTPException(status_code=401, detail="Login necessário")

    if not payload.title.strip() or not payload.content.strip():
        raise HTTPException(status_code=400, detail="Título e conteúdo são obrigatórios")

    campaign = await db.campaigns.find_one({"id": campaign_id}, {"_id": 0})
    if not campaign:
        raise HTTPException(status_code=404, detail="Campanha não encontrada")

    work = await db.works.find_one({"id": campaign["work_id"]}, {"_id": 0})
    if not work:
        raise HTTPException(status_code=404, detail="Obra não encontrada")
    if work["author_id"] != user.id:
        raise HTTPException(status_code=403, detail="Apenas o autor pode publicar atualizações")

    update = CampaignUpdate(
        campaign_id=campaign_id,
        work_id=work["id"],
        author_id=user.id,
        title=payload.title.strip(),
        content=payload.content.strip(),
        image_url=payload.image_url,
    )
    doc = serialize_datetime(update.model_dump())
    await db.campaign_updates.insert_one(doc)

    author_name = user.full_name or user.email.split("@")[0]
    await _notify_backers_new_update(
        campaign_id, work["id"], update.title, author_name, update.id, background_tasks
    )

    return {
        "id": update.id,
        "campaign_id": update.campaign_id,
        "work_id": update.work_id,
        "title": update.title,
        "content": update.content,
        "image_url": update.image_url,
        "created_at": update.created_at.isoformat(),
    }


@router.patch(
    "/updates/{update_id}",
    tags=["Atualizações"],
    summary="Editar Atualização",
    description="Autor edita uma atualização própria"
)
async def edit_campaign_update(
    update_id: str,
    payload: CampaignUpdateEdit,
    user: Optional[User] = Depends(get_current_user)
):
    """Autor edita sua própria atualização."""
    if not user:
        raise HTTPException(status_code=401, detail="Login necessário")

    doc = await db.campaign_updates.find_one({"id": update_id}, {"_id": 0})
    if not doc:
        raise HTTPException(status_code=404, detail="Atualização não encontrada")
    if doc["author_id"] != user.id:
        raise HTTPException(status_code=403, detail="Apenas o autor pode editar")

    changes = {k: v for k, v in payload.model_dump(exclude_none=True).items()}
    if not changes:
        return {"ok": True, "message": "Nada a atualizar"}

    await db.campaign_updates.update_one({"id": update_id}, {"$set": changes})
    return {"ok": True, "updated_fields": list(changes.keys())}


@router.delete(
    "/updates/{update_id}",
    tags=["Atualizações"],
    summary="Deletar Atualização",
    description="Autor remove uma atualização própria"
)
async def delete_campaign_update(
    update_id: str,
    user: Optional[User] = Depends(get_current_user)
):
    """Autor remove sua atualização."""
    if not user:
        raise HTTPException(status_code=401, detail="Login necessário")

    doc = await db.campaign_updates.find_one({"id": update_id}, {"_id": 0})
    if not doc:
        raise HTTPException(status_code=404, detail="Atualização não encontrada")
    if doc["author_id"] != user.id:
        raise HTTPException(status_code=403, detail="Apenas o autor pode deletar")

    await db.campaign_updates.delete_one({"id": update_id})
    return {"ok": True}
