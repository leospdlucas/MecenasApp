"""Social routes: Gamification, Chat, Notifications, Matching, Lives"""
from fastapi import APIRouter, HTTPException, Header, Depends, status, Request, UploadFile, File, BackgroundTasks
from fastapi.responses import FileResponse
from fastapi.security import OAuth2PasswordRequestForm
from typing import List, Optional, Dict, Any
import uuid
from datetime import datetime, timezone, timedelta
import logging
import os
import stripe

from database import db
from models import (
    Role, WorkStatus, CategoryType, ClassificacaoCultural,
    CampaignStatus, OfferStatus, NotificationType,
    CATEGORIES, CULTURAL_TAGS, ACHIEVEMENTS,
    PLATFORM_FEE_FREE_PLAN, PLATFORM_FEE_PREMIUM_PLAN,
    AUTHOR_PLAN_PRICES, FREE_PLAN_LIMITS,
    User, Work, Campaign, Pledge, Demo, ContractOffer,
    ChatMessage, Notification, Live, Follow, PerkTier, PerksUpdate,
    WorkCreate, CampaignCreate, PledgeCheckoutRequest, OfferCreate,
    SubscriptionCheckoutRequest, KYCSubmission, ChatMessageSend,
    EmailNotificationPreferences
)
from helpers import (
    serialize_datetime, deserialize_datetime,
    get_current_user, validate_cpf, validate_cnpj,
    create_notification, notify_followers_new_campaign,
    notify_campaign_milestone, notify_achievement_unlocked,
    notify_level_up, notify_new_follower, notify_live_scheduled,
    notify_followers_new_work,
    calculate_reputation_level, update_user_reputation,
    check_and_award_achievements, update_user_streak
)
from auth import (
    Token, UserRegister, UserLogin, TokenData,
    get_password_hash, verify_password,
    create_access_token, create_refresh_token, decode_token,
    get_current_user_oauth2, get_current_user_optional,
    oauth2_scheme
)
import email_service

logger = logging.getLogger(__name__)
stripe.api_key = os.environ.get('STRIPE_SECRET_KEY')

router = APIRouter()

# ============== GAMIFICATION ENDPOINTS ==============
@router.get(
    "/achievements",
    tags=["Gamificação"],
    summary="Listar Conquistas",
    description="Retorna todas as conquistas disponíveis na plataforma"
)
async def list_achievements():
    """Lista todas as conquistas disponíveis"""
    return {
        "achievements": list(ACHIEVEMENTS.values()),
        "categories": ["donation", "engagement", "author", "account", "streak"]
    }

@router.get(
    "/users/{user_id}/achievements",
    tags=["Gamificação"],
    summary="Conquistas do Usuário",
    description="Retorna as conquistas desbloqueadas por um usuário"
)
async def get_user_achievements(user_id: str):
    """Retorna conquistas de um usuário"""
    user = await db.users.find_one({"id": user_id}, {"_id": 0})
    if not user:
        raise HTTPException(status_code=404, detail="Usuário não encontrado")
    
    user_achievement_ids = user.get("achievements", [])
    user_achievements = [ACHIEVEMENTS[a] for a in user_achievement_ids if a in ACHIEVEMENTS]
    
    # Calcular progresso
    total_achievements = len(ACHIEVEMENTS)
    unlocked_count = len(user_achievements)
    
    return {
        "user_id": user_id,
        "achievements": user_achievements,
        "total_points": user.get("points", 0),
        "progress": {
            "unlocked": unlocked_count,
            "total": total_achievements,
            "percentage": round((unlocked_count / total_achievements) * 100, 1)
        },
        "streak_days": user.get("streak_days", 0)
    }

@router.get(
    "/leaderboard",
    tags=["Gamificação"],
    summary="Ranking de Usuários",
    description="Retorna o ranking dos usuários com mais pontos"
)
async def get_leaderboard(
    category: Optional[str] = None,
    limit: int = 20
):
    """Retorna ranking de usuários"""
    # Base query
    query = {"points": {"$gt": 0}}
    
    # Buscar usuários ordenados por pontos
    users = await db.users.find(
        query,
        {"_id": 0, "id": 1, "email": 1, "name": 1, "points": 1, "reputation_level": 1, "achievements": 1}
    ).sort("points", -1).limit(limit).to_list(limit)
    
    leaderboard = []
    for idx, user in enumerate(users):
        leaderboard.append({
            "rank": idx + 1,
            "user_id": user.get("id"),
            "name": user.get("name") or user.get("email", "").split("@")[0],
            "points": user.get("points", 0),
            "reputation_level": user.get("reputation_level", "standard"),
            "achievements_count": len(user.get("achievements", []))
        })
    
    return {
        "leaderboard": leaderboard,
        "total_participants": await db.users.count_documents(query)
    }

@router.post(
    "/users/activity",
    tags=["Gamificação"],
    summary="Registrar Atividade",
    description="Registra atividade do usuário para manter streak"
)
async def register_activity(user: Optional[User] = Depends(get_current_user)):
    """Registra atividade do usuário"""
    if not user:
        raise HTTPException(status_code=401, detail="Não autorizado")
    
    await update_user_streak(user.id)
    new_achievements = await check_and_award_achievements(user.id)
    
    user_doc = await db.users.find_one({"id": user.id}, {"_id": 0})
    
    return {
        "streak_days": user_doc.get("streak_days", 0),
        "new_achievements": [ACHIEVEMENTS[a] for a in new_achievements if a in ACHIEVEMENTS],
        "total_points": user_doc.get("points", 0)
    }

@router.get(
    "/users/{user_id}/reputation",
    tags=["Reputação"],
    summary="Consultar Reputação",
    description="""
    Retorna o nível de reputação e estatísticas de um usuário.
    
    **Níveis de Reputação:**
    - **Standard**: Início (padrão)
    - **Bronze**: R$ 1.000+ OU 3+ campanhas financiadas
    - **Silver**: R$ 5.000+ OU 10+ campanhas financiadas  
    - **Gold**: R$ 20.000+ OU 25+ campanhas financiadas
    - **Diamond**: R$ 50.000+ E 50+ campanhas financiadas
    """
)
async def get_user_reputation(user_id: str):
    """Retorna reputação de um usuário"""
    user_doc = await db.users.find_one({"id": user_id}, {"_id": 0})
    if not user_doc:
        raise HTTPException(status_code=404, detail="Usuário não encontrado")
    
    # Atualizar reputação (recalcular)
    reputation_data = await update_user_reputation(user_id)
    
    return {
        "user_id": user_id,
        "user_email": user_doc.get("email"),
        "reputation_level": reputation_data["level"],
        "total_donated_brl": reputation_data["total_donated_brl"],
        "campaigns_funded": reputation_data["campaigns_funded"],
        "updated_at": datetime.now(timezone.utc).isoformat()
    }


# ============== CHAT ENDPOINTS ==============
@router.post(
    "/chat/send",
    tags=["Chat"],
    summary="Enviar Mensagem 1:1",
    description="Envia uma mensagem privada para outro usuário"
)
async def send_message(
    msg_data: ChatMessageSend,
    background_tasks: BackgroundTasks,
    user: Optional[User] = Depends(get_current_user)
):
    """Envia mensagem 1:1"""
    if not user:
        raise HTTPException(status_code=401, detail="Não autorizado")
    
    # Buscar destinatário
    to_user = await db.users.find_one({"email": msg_data.to_user_email}, {"_id": 0})
    if not to_user:
        raise HTTPException(status_code=404, detail="Usuário não encontrado")
    
    # Criar mensagem
    chat_message = ChatMessage(
        from_user_id=user.id,
        to_user_id=to_user["id"],
        work_id=msg_data.work_id,
        message=msg_data.message
    )
    
    doc = serialize_datetime(chat_message.model_dump())
    await db.chat_messages.insert_one(doc)
    
    # Criar notificação in-app
    await create_notification(
        to_user["id"],
        "new_message",
        "Nova mensagem",
        f"{user.email} enviou uma mensagem",
        f"/chat/{user.id}"
    )
    
    # Enviar notificação por email (em background)
    email_prefs = to_user.get("email_preferences", {})
    if email_prefs.get("email_new_message", True):
        work_title = None
        if msg_data.work_id:
            work = await db.works.find_one({"id": msg_data.work_id}, {"_id": 0})
            work_title = work.get("titulo") if work else None
        
        background_tasks.add_task(
            email_service.send_new_message_notification,
            to_user["email"],
            user.email.split('@')[0],
            msg_data.message,
            work_title
        )
    
    return {
        "id": chat_message.id,
        "message": "Message sent",
        "created_at": chat_message.created_at.isoformat()
    }

@router.get(
    "/chat/conversations",
    tags=["Chat"],
    summary="Listar Conversas",
    description="Lista todas as conversas do usuário (com últimas mensagens)"
)
async def list_conversations(user: Optional[User] = Depends(get_current_user)):
    """Lista conversas do usuário"""
    if not user:
        raise HTTPException(status_code=401, detail="Não autorizado")
    
    # Buscar mensagens enviadas ou recebidas
    messages = await db.chat_messages.find({
        "$or": [
            {"from_user_id": user.id},
            {"to_user_id": user.id}
        ]
    }, {"_id": 0}).sort("created_at", -1).to_list(100)
    
    # Agrupar por conversa (outro usuário)
    conversations = {}
    for msg in messages:
        msg = deserialize_datetime(msg, ['created_at'])
        other_user_id = msg['to_user_id'] if msg['from_user_id'] == user.id else msg['from_user_id']
        
        if other_user_id not in conversations:
            other_user = await db.users.find_one({"id": other_user_id}, {"_id": 0})
            conversations[other_user_id] = {
                "user_id": other_user_id,
                "user_email": other_user.get("email"),
                "user_name": other_user.get("full_name"),
                "last_message": msg['message'],
                "last_message_at": msg['created_at'],
                "unread_count": 0
            }
        
        # Contar não lidas
        if msg['to_user_id'] == user.id and not msg.get('read', False):
            conversations[other_user_id]['unread_count'] += 1
    
    return list(conversations.values())

@router.get(
    "/chat/messages/{other_user_id}",
    tags=["Chat"],
    summary="Obter Mensagens da Conversa",
    description="Retorna todas as mensagens entre você e outro usuário"
)
async def get_conversation_messages(
    other_user_id: str,
    user: Optional[User] = Depends(get_current_user)
):
    """Retorna mensagens de uma conversa"""
    if not user:
        raise HTTPException(status_code=401, detail="Não autorizado")
    
    messages = await db.chat_messages.find({
        "$or": [
            {"from_user_id": user.id, "to_user_id": other_user_id},
            {"from_user_id": other_user_id, "to_user_id": user.id}
        ]
    }, {"_id": 0}).sort("created_at", 1).to_list(1000)
    
    # Marcar como lidas
    await db.chat_messages.update_many(
        {"from_user_id": other_user_id, "to_user_id": user.id, "read": False},
        {"$set": {"read": True}}
    )
    
    return [deserialize_datetime(msg, ['created_at']) for msg in messages]


# ============== NOTIFICATIONS ==============
@router.get(
    "/notifications",
    tags=["Notificações"],
    summary="Listar Notificações",
    description="Lista todas as notificações do usuário (não lidas primeiro)"
)
async def list_notifications(
    limit: int = 50,
    user: Optional[User] = Depends(get_current_user)
):
    """Lista notificações do usuário"""
    if not user:
        raise HTTPException(status_code=401, detail="Não autorizado")
    
    # Buscar notificações (não lidas primeiro)
    notifications = await db.notifications.find(
        {"user_id": user.id},
        {"_id": 0}
    ).sort([("read", 1), ("created_at", -1)]).limit(limit).to_list(limit)
    
    return [deserialize_datetime(n, ['created_at']) for n in notifications]

@router.post(
    "/notifications/{notification_id}/read",
    tags=["Notificações"],
    summary="Marcar Como Lida",
    description="Marca uma notificação como lida"
)
async def mark_notification_read(
    notification_id: str,
    user: Optional[User] = Depends(get_current_user)
):
    """Marca notificação como lida"""
    if not user:
        raise HTTPException(status_code=401, detail="Não autorizado")
    
    result = await db.notifications.update_one(
        {"id": notification_id, "user_id": user.id},
        {"$set": {"read": True}}
    )
    
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Notificação não encontrada")
    
    return {"ok": True}

@router.get(
    "/notifications/unread/count",
    tags=["Notificações"],
    summary="Contar Não Lidas",
    description="Retorna número de notificações não lidas"
)
async def count_unread_notifications(user: Optional[User] = Depends(get_current_user)):
    """Conta notificações não lidas"""
    if not user:
        raise HTTPException(status_code=401, detail="Não autorizado")
    
    count = await db.notifications.count_documents({"user_id": user.id, "read": False})
    return {"count": count}


# ============== MATCHING & PREFERENCES ==============
@router.post(
    "/works/{work_id}/preferences",
    tags=["Matching"],
    summary="Definir Preferências da Obra",
    description="""
    Autor define preferências para matching com parceiros.
    
    Exemplo:
    {
      "tags": ["literatura", "romance", "brasileiro"],
      "regions": ["sudeste", "sul"],
      "partner_types": ["editora", "livraria"],
      "open_to_partners": true
    }
    """
)
async def set_work_preferences(
    work_id: str,
    preferences: Dict[str, Any],
    user: Optional[User] = Depends(get_current_user)
):
    """Define preferências de matching para uma obra"""
    if not user:
        raise HTTPException(status_code=401, detail="Não autorizado")
    
    work_doc = await db.works.find_one({"id": work_id}, {"_id": 0})
    if not work_doc or work_doc["author_id"] != user.id:
        raise HTTPException(status_code=403, detail="Esta não é a sua obra")
    
    await db.works.update_one(
        {"id": work_id},
        {"$set": {"author_preferences": preferences}}
    )
    
    return {"ok": True, "message": "Preferences updated"}

@router.post(
    "/partners/interests",
    tags=["Matching"],
    summary="Definir Interesses do Parceiro",
    description="""
    Parceiro define seus interesses para matching com obras.
    
    Exemplo:
    {
      "categories": ["Literatura", "Música"],
      "budget_range": [10000000, 50000000],
      "regions": ["sudeste"]
    }
    """
)
async def set_partner_interests(
    interests: Dict[str, Any],
    user: Optional[User] = Depends(get_current_user)
):
    """Define interesses de um parceiro"""
    if not user:
        raise HTTPException(status_code=401, detail="Não autorizado")
    
    if Role.PARTNER not in user.roles:
        raise HTTPException(status_code=403, detail="Apenas parceiros podem definir interesses")
    
    await db.users.update_one(
        {"id": user.id},
        {"$set": {"partner_interests": interests}}
    )
    
    return {"ok": True, "message": "Interests updated"}

# ============== MATCHING HELPERS ==============
# Constantes de pontuação para matching
MATCH_PARTNER_BASE = 0.7
MATCH_SPONSOR_BASE_NO_PREF = 0.6
MATCH_SPONSOR_BASE_WITH_PREF = 0.8
MATCH_TAG_BONUS = 0.15
MATCH_RAISED_BONUS = 0.1
MATCH_PROGRESS_BONUS = 0.1
MATCH_AUTHOR_PARTNER_SCORE = 0.75
MATCH_AUTHOR_SPONSOR_SCORE = 0.7


def _format_author_summary(author: Optional[dict]) -> dict:
    """Formata dados do autor para resposta de matching."""
    if not author:
        return {}
    return {
        "name": author.get("name") or author.get("email", "").split("@")[0],
        "reputation_level": author.get("reputation_level", "standard")
    }


async def _batch_fetch_campaigns_and_authors(works: list) -> tuple:
    """Busca campanhas e autores em batch (evita N+1 queries)."""
    work_ids = [w["id"] for w in works]
    author_ids = list({w.get("author_id") for w in works if w.get("author_id")})
    
    campaigns_cursor = db.campaigns.find(
        {"work_id": {"$in": work_ids}, "status": "ACTIVE"}, {"_id": 0}
    )
    authors_cursor = db.users.find(
        {"id": {"$in": author_ids}},
        {"_id": 0, "id": 1, "name": 1, "email": 1, "reputation_level": 1}
    )
    
    campaigns_list = await campaigns_cursor.to_list(len(work_ids))
    authors_list = await authors_cursor.to_list(len(author_ids))
    
    campaigns_by_work = {c["work_id"]: c for c in campaigns_list}
    authors_by_id = {a["id"]: a for a in authors_list}
    return campaigns_by_work, authors_by_id


def _build_work_suggestion_sync(work: dict, campaign: Optional[dict], author: Optional[dict],
                                  score: float, reason: str) -> dict:
    """Monta payload de sugestão de obra a partir de dados pré-carregados."""
    work = deserialize_datetime(work, ['created_at'])
    return {
        "type": "work",
        "work": work,
        "campaign": campaign,
        "author": _format_author_summary(author),
        "match_score": min(round(score, 2), 1.0),
        "reason": reason
    }


async def _suggestions_for_partner(user_doc: dict) -> list:
    """Sugestões de obras para PARTNER baseado em interesses."""
    interests = user_doc.get("partner_interests", {})
    categories = interests.get("categories", [])
    if not categories:
        return []
    
    works = await db.works.find(
        {"categoria": {"$in": categories}, "status": "ACTIVE"},
        {"_id": 0}
    ).limit(15).to_list(15)
    
    if not works:
        return []
    
    campaigns_by_work, authors_by_id = await _batch_fetch_campaigns_and_authors(works)
    interest_tags = interests.get("tags", [])
    
    suggestions = []
    for work in works:
        score = MATCH_PARTNER_BASE
        if work.get("tags") and any(t in interest_tags for t in work["tags"]):
            score += MATCH_TAG_BONUS
        campaign = campaigns_by_work.get(work["id"])
        if campaign and campaign.get("raised_brl", 0) > 0:
            score += MATCH_RAISED_BONUS
        cat_name = CATEGORIES.get(work['categoria'], {}).get('name', work['categoria'])
        author = authors_by_id.get(work.get("author_id"))
        suggestions.append(_build_work_suggestion_sync(
            work, campaign, author, score, f"Categoria: {cat_name}"
        ))
    return suggestions


async def _suggestions_for_sponsor(user_doc: dict) -> list:
    """Sugestões de obras para SPONSOR baseado em preferências."""
    prefs = user_doc.get("sponsor_preferences", {})
    fav_cats = prefs.get("favorite_categories", [])
    
    query = {"status": "ACTIVE"}
    if fav_cats:
        query["categoria"] = {"$in": fav_cats}
    
    works = await db.works.find(query, {"_id": 0}).sort("created_at", -1).limit(15).to_list(15)
    if not works:
        return []
    
    campaigns_by_work, authors_by_id = await _batch_fetch_campaigns_and_authors(works)
    
    suggestions = []
    for work in works:
        score = MATCH_SPONSOR_BASE_WITH_PREF if fav_cats else MATCH_SPONSOR_BASE_NO_PREF
        campaign = campaigns_by_work.get(work["id"])
        if campaign and campaign.get("meta_brl"):
            progress = (campaign.get("raised_brl", 0) / campaign["meta_brl"]) * 100
            if 20 < progress < 80:
                score += MATCH_PROGRESS_BONUS
        cat_name = CATEGORIES.get(work.get('categoria', ''), {}).get('name', work.get('categoria', 'Projeto'))
        author = authors_by_id.get(work.get("author_id"))
        suggestions.append(_build_work_suggestion_sync(
            work, campaign, author, score, cat_name
        ))
    return suggestions


async def _suggestions_for_author(user_id: str) -> list:
    """Sugestões de partners e sponsors para AUTHOR."""
    works = await db.works.find({"author_id": user_id}, {"_id": 0}).to_list(100)
    author_categories = list({w.get("categoria") for w in works if w.get("categoria")})
    if not author_categories:
        return []
    
    suggestions = []
    
    # Partners interessados
    partners = await db.users.find(
        {"roles": "PARTNER", "partner_interests.categories": {"$in": author_categories}},
        {"_id": 0}
    ).limit(10).to_list(10)
    cats_label = ', '.join(
        CATEGORIES.get(c, {}).get('name', c) for c in author_categories[:3]
    )
    for partner in partners:
        suggestions.append({
            "type": "partner",
            "partner": {
                "id": partner["id"],
                "email": partner.get("email"),
                "company_name": partner.get("company_name"),
                "reputation_level": partner.get("reputation_level", "standard")
            },
            "match_score": MATCH_AUTHOR_PARTNER_SCORE,
            "reason": f"Interesse em: {cats_label}"
        })
    
    # Sponsors interessados
    sponsors = await db.users.find(
        {"roles": "SPONSOR", "sponsor_preferences.favorite_categories": {"$in": author_categories}},
        {"_id": 0}
    ).limit(10).to_list(10)
    for sponsor in sponsors:
        suggestions.append({
            "type": "sponsor",
            "sponsor": {
                "id": sponsor["id"],
                "name": sponsor.get("name") or sponsor.get("email", "").split("@")[0],
                "reputation_level": sponsor.get("reputation_level", "standard"),
                "total_donated_brl": sponsor.get("total_donated_brl", 0)
            },
            "match_score": MATCH_AUTHOR_SPONSOR_SCORE,
            "reason": "Apoiador interessado em suas categorias"
        })
    return suggestions


@router.get(
    "/matching/suggestions",
    tags=["Matching"],
    summary="Obter Sugestões de Matching",
    description="Retorna sugestões para qualquer role: sponsors veem obras recomendadas, autores veem patrocinadores e sponsors interessados."
)
async def get_matching_suggestions(user: Optional[User] = Depends(get_current_user)):
    """Retorna sugestões de matching baseadas no role do usuário."""
    if not user:
        raise HTTPException(status_code=401, detail="Não autorizado")
    
    user_doc = await db.users.find_one({"id": user.id}, {"_id": 0})
    
    if Role.PARTNER in user.roles:
        suggestions = await _suggestions_for_partner(user_doc)
    elif Role.SPONSOR in user.roles:
        suggestions = await _suggestions_for_sponsor(user_doc)
    elif Role.AUTHOR in user.roles:
        suggestions = await _suggestions_for_author(user.id)
    else:
        suggestions = []
    
    suggestions.sort(key=lambda x: x.get("match_score", 0), reverse=True)
    return suggestions


# ============== LIVES ENDPOINTS ==============
@router.post(
    "/lives/create",
    tags=["Lives"],
    summary="Criar Live",
    description="""
    Autor cria uma live para seus apoiadores.
    
    Plataformas suportadas: YouTube, Zoom, Google Meet, ou link customizado
    """
)
async def create_live(
    title: str,
    description: str,
    platform: str,
    link: str,
    scheduled_at: str,  # ISO format
    work_id: Optional[str] = None,
    user: Optional[User] = Depends(get_current_user)
):
    """Cria uma live"""
    if not user or Role.AUTHOR not in user.roles:
        raise HTTPException(status_code=403, detail="Apenas autores podem criar lives")
    
    live = Live(
        author_id=user.id,
        work_id=work_id,
        title=title,
        description=description,
        platform=platform,
        link=link,
        scheduled_at=datetime.fromisoformat(scheduled_at)
    )
    
    doc = serialize_datetime(live.model_dump())
    await db.lives.insert_one(doc)
    
    # Notificar apoiadores (simplificado)
    if work_id:
        # Buscar apoiadores da campanha
        campaign = await db.campaigns.find_one({"work_id": work_id}, {"_id": 0})
        if campaign:
            pledges = await db.pledges.find(
                {"campaign_id": campaign["id"], "status": "PAID"},
                {"_id": 0}
            ).to_list(1000)
            
            supporter_ids = list(set(p["user_id"] for p in pledges))
            for supporter_id in supporter_ids:
                await create_notification(
                    supporter_id,
                    "live_scheduled",
                    f"Nova Live: {title}",
                    f"{user.email} agendou uma live para {scheduled_at}",
                    f"/lives/{live.id}"
                )
    
    return {"id": live.id, "message": "Live created", "link": link}

@router.get(
    "/lives",
    tags=["Lives"],
    summary="Listar Lives",
    description="Lista lives agendadas e passadas"
)
async def list_lives(upcoming_only: bool = True):
    """Lista lives"""
    query = {}
    if upcoming_only:
        query["scheduled_at"] = {"$gte": datetime.now(timezone.utc).isoformat()}
    
    lives = await db.lives.find(query, {"_id": 0}).sort("scheduled_at", 1).to_list(50)
    return [deserialize_datetime(live, ['created_at', 'scheduled_at', 'ended_at']) for live in lives]

@router.post(
    "/lives/{live_id}/register",
    tags=["Lives"],
    summary="Registrar Presença na Live",
    description="Usuário registra que participará da live"
)
async def register_for_live(
    live_id: str,
    user: Optional[User] = Depends(get_current_user)
):
    """Registra presença em live"""
    if not user:
        raise HTTPException(status_code=401, detail="Não autorizado")
    
    live_doc = await db.lives.find_one({"id": live_id}, {"_id": 0})
    if not live_doc:
        raise HTTPException(status_code=404, detail="Live não encontrada")
    
    # Adicionar à lista de attendees
    attendees = live_doc.get("attendees", [])
    if user.id not in attendees:
        attendees.append(user.id)
        await db.lives.update_one(
            {"id": live_id},
            {"$set": {"attendees": attendees}}
        )
    
    return {"ok": True, "message": "Registered for live"}


