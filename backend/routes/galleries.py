"""Gallery routes: Physical gallery directory and partnerships"""
from fastapi import APIRouter, HTTPException, Depends
from typing import Optional, Dict, Any
import uuid
from datetime import datetime, timezone

from database import db
from models import User, Role
from helpers import get_current_user, serialize_datetime, deserialize_datetime

router = APIRouter()

# ============== GALLERIES DIRECTORY ==============

@router.get("/galleries", tags=["Galerias"])
async def list_galleries(
    city: Optional[str] = None,
    state: Optional[str] = None,
    category: Optional[str] = None,
    limit: int = 20
):
    """Lista galerias físicas parceiras"""
    query = {"active": True}
    if city:
        query["city"] = {"$regex": city, "$options": "i"}
    if state:
        query["state"] = state.upper()
    if category:
        query["categories"] = category
    
    galleries = await db.galleries.find(query, {"_id": 0}).sort("name", 1).limit(limit).to_list(limit)
    for g in galleries:
        g = deserialize_datetime(g, ['created_at'])
    return galleries

@router.get("/galleries/{gallery_id}", tags=["Galerias"])
async def get_gallery(gallery_id: str):
    """Detalhes de uma galeria"""
    gallery = await db.galleries.find_one({"id": gallery_id, "active": True}, {"_id": 0})
    if not gallery:
        raise HTTPException(status_code=404, detail="Galeria não encontrada")
    
    # Get works exhibited at this gallery
    exhibitions = await db.gallery_exhibitions.find(
        {"gallery_id": gallery_id}, {"_id": 0}
    ).sort("start_date", -1).limit(10).to_list(10)
    
    gallery["exhibitions"] = exhibitions
    return gallery

@router.post("/galleries", tags=["Galerias"])
async def create_gallery(
    name: str,
    description: str = "",
    address: str = "",
    city: str = "",
    state: str = "",
    phone: str = "",
    website: str = "",
    categories: str = "",
    user: Optional[User] = Depends(get_current_user)
):
    """Cadastra uma galeria (admin ou parceiro)"""
    if not user:
        raise HTTPException(status_code=401, detail="Login necessário")
    if "ADMIN" not in (user.roles or []) and "PARTNER" not in (user.roles or []):
        raise HTTPException(status_code=403, detail="Apenas administradores ou parceiros")
    
    gallery = {
        "id": str(uuid.uuid4()),
        "name": name,
        "description": description,
        "address": address,
        "city": city,
        "state": state.upper() if state else "",
        "phone": phone,
        "website": website,
        "categories": [c.strip() for c in categories.split(",") if c.strip()] if categories else [],
        "owner_id": user.id,
        "active": True,
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    await db.galleries.insert_one(gallery)
    return {"ok": True, "id": gallery["id"]}

@router.post("/galleries/{gallery_id}/exhibition", tags=["Galerias"])
async def create_exhibition(
    gallery_id: str,
    work_id: str,
    title: str,
    start_date: str,
    end_date: str = "",
    description: str = "",
    user: Optional[User] = Depends(get_current_user)
):
    """Registra uma exposição em uma galeria"""
    if not user:
        raise HTTPException(status_code=401, detail="Login necessário")
    
    gallery = await db.galleries.find_one({"id": gallery_id, "active": True})
    if not gallery:
        raise HTTPException(status_code=404, detail="Galeria não encontrada")
    
    work = await db.works.find_one({"id": work_id}, {"_id": 0})
    if not work:
        raise HTTPException(status_code=404, detail="Obra não encontrada")
    
    exhibition = {
        "id": str(uuid.uuid4()),
        "gallery_id": gallery_id,
        "work_id": work_id,
        "title": title,
        "description": description,
        "start_date": start_date,
        "end_date": end_date,
        "author_id": work.get("author_id"),
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    await db.gallery_exhibitions.insert_one(exhibition)
    return {"ok": True, "id": exhibition["id"]}

@router.get("/galleries/states/list", tags=["Galerias"])
async def list_gallery_states():
    """Lista estados com galerias cadastradas"""
    states = await db.galleries.distinct("state", {"active": True})
    return sorted([s for s in states if s])
