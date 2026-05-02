"""Sub-goals routes: Campaign sub-goals/milestones for specific funding"""
from fastapi import APIRouter, HTTPException, Depends
from typing import Optional, List
import uuid
from datetime import datetime, timezone

from database import db
from models import User
from helpers import get_current_user, create_notification

router = APIRouter()

# ============== CAMPAIGN SUB-GOALS ==============

@router.get("/campaigns/{campaign_id}/goals", tags=["Sub-Metas"])
async def get_campaign_goals(campaign_id: str):
    """Lista sub-metas de uma campanha"""
    campaign = await db.campaigns.find_one({"id": campaign_id}, {"_id": 0})
    if not campaign:
        raise HTTPException(status_code=404, detail="Campanha não encontrada")
    
    goals = await db.campaign_goals.find(
        {"campaign_id": campaign_id}, {"_id": 0}
    ).sort("order", 1).to_list(20)
    
    # Calculate progress for each goal
    raised = campaign.get("raised_brl", 0)
    cumulative = 0
    for g in goals:
        cumulative += g.get("amount_brl", 0)
        g["cumulative_target"] = cumulative
        g["reached"] = raised >= cumulative
        g["progress"] = min(round(max(raised - (cumulative - g["amount_brl"]), 0) / g["amount_brl"] * 100, 1), 100) if g["amount_brl"] > 0 else 0
    
    return {
        "campaign_id": campaign_id,
        "total_goal": campaign.get("meta_brl", 0),
        "total_raised": raised,
        "goals": goals
    }

@router.post("/campaigns/{campaign_id}/goals", tags=["Sub-Metas"])
async def create_campaign_goal(
    campaign_id: str,
    title: str,
    description: str = "",
    amount_brl: int = 0,
    order: int = 0,
    user: Optional[User] = Depends(get_current_user)
):
    """Cria uma sub-meta para a campanha (apenas autor da obra)"""
    if not user:
        raise HTTPException(status_code=401, detail="Login necessário")
    
    campaign = await db.campaigns.find_one({"id": campaign_id}, {"_id": 0})
    if not campaign:
        raise HTTPException(status_code=404, detail="Campanha não encontrada")
    
    work = await db.works.find_one({"id": campaign.get("work_id")}, {"_id": 0})
    if not work or work.get("author_id") != user.id:
        raise HTTPException(status_code=403, detail="Apenas o autor pode adicionar metas")
    
    goal = {
        "id": str(uuid.uuid4()),
        "campaign_id": campaign_id,
        "title": title,
        "description": description,
        "amount_brl": amount_brl,
        "order": order,
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    await db.campaign_goals.insert_one(goal)
    return {"ok": True, "id": goal["id"]}

@router.put("/campaigns/{campaign_id}/goals/{goal_id}", tags=["Sub-Metas"])
async def update_campaign_goal(
    campaign_id: str,
    goal_id: str,
    title: Optional[str] = None,
    description: Optional[str] = None,
    amount_brl: Optional[int] = None,
    order: Optional[int] = None,
    user: Optional[User] = Depends(get_current_user)
):
    """Atualiza uma sub-meta"""
    if not user:
        raise HTTPException(status_code=401, detail="Login necessário")
    
    campaign = await db.campaigns.find_one({"id": campaign_id}, {"_id": 0})
    if not campaign:
        raise HTTPException(status_code=404, detail="Campanha não encontrada")
    
    work = await db.works.find_one({"id": campaign.get("work_id")}, {"_id": 0})
    if not work or work.get("author_id") != user.id:
        raise HTTPException(status_code=403, detail="Apenas o autor pode editar metas")
    
    update = {}
    if title is not None: update["title"] = title
    if description is not None: update["description"] = description
    if amount_brl is not None: update["amount_brl"] = amount_brl
    if order is not None: update["order"] = order
    
    if update:
        result = await db.campaign_goals.update_one({"id": goal_id, "campaign_id": campaign_id}, {"$set": update})
        if result.modified_count == 0:
            raise HTTPException(status_code=404, detail="Meta não encontrada")
    
    return {"ok": True}

@router.delete("/campaigns/{campaign_id}/goals/{goal_id}", tags=["Sub-Metas"])
async def delete_campaign_goal(
    campaign_id: str,
    goal_id: str,
    user: Optional[User] = Depends(get_current_user)
):
    """Remove uma sub-meta"""
    if not user:
        raise HTTPException(status_code=401, detail="Login necessário")
    
    campaign = await db.campaigns.find_one({"id": campaign_id}, {"_id": 0})
    if not campaign:
        raise HTTPException(status_code=404, detail="Campanha não encontrada")
    
    work = await db.works.find_one({"id": campaign.get("work_id")}, {"_id": 0})
    if not work or work.get("author_id") != user.id:
        raise HTTPException(status_code=403, detail="Apenas o autor pode remover metas")
    
    result = await db.campaign_goals.delete_one({"id": goal_id, "campaign_id": campaign_id})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Meta não encontrada")
    
    return {"ok": True}
