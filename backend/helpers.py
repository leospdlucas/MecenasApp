"""Helper functions: auth, serialization, validation, notifications, reputation, gamification"""
import uuid
import logging
from datetime import datetime, timezone
from typing import List, Optional, Dict, Any
from fastapi import Request, Header, HTTPException

from database import db
from models import (
    User, NotificationType, ACHIEVEMENTS,
    Role
)
from auth import decode_token

logger = logging.getLogger(__name__)

# ============== SERIALIZATION ==============
def serialize_datetime(doc: dict) -> dict:
    for key, value in doc.items():
        if isinstance(value, datetime):
            doc[key] = value.isoformat()
    return doc

def deserialize_datetime(doc: dict, fields: List[str]) -> dict:
    for field in fields:
        if field in doc and isinstance(doc[field], str):
            doc[field] = datetime.fromisoformat(doc[field])
    return doc

# ============== AUTH HELPER ==============
async def get_current_user(
    request: Request,
    x_dev_email: Optional[str] = Header(None, alias="X-Dev-Email")
) -> Optional[User]:
    if request:
        authorization = request.headers.get("authorization")
        if authorization and isinstance(authorization, str) and authorization.startswith("Bearer "):
            token = authorization.replace("Bearer ", "")
            try:
                token_data = decode_token(token)
                user_doc = await db.users.find_one({"email": token_data.email}, {"_id": 0})
                if user_doc:
                    user_doc = deserialize_datetime(user_doc, ['created_at'])
                    user_dict = {k: v for k, v in user_doc.items() if k != 'password_hash'}
                    return User(**user_dict)
            except HTTPException:
                pass
            except Exception as e:
                logger.error(f"Error decoding token: {str(e)}")
                pass
    
    if not x_dev_email:
        return None
    
    user_doc = await db.users.find_one({"email": x_dev_email}, {"_id": 0})
    if user_doc:
        user_doc = deserialize_datetime(user_doc, ['created_at'])
        user_dict = {k: v for k, v in user_doc.items() if k != 'password_hash'}
        return User(**user_dict)
    
    new_user = User(email=x_dev_email)
    doc = new_user.model_dump()
    doc['created_at'] = doc['created_at'].isoformat()
    await db.users.insert_one(doc)
    return new_user

# ============== CPF/CNPJ VALIDATION ==============
def validate_cpf(cpf: str) -> bool:
    cpf = ''.join(filter(str.isdigit, cpf))
    if len(cpf) != 11 or cpf == cpf[0] * 11:
        return False
    for i in range(9, 11):
        value = sum((cpf_digit := int(cpf[num])) * ((i + 1) - num) for num in range(0, i))
        digit = ((value * 10) % 11) % 10
        if digit != int(cpf[i]):
            return False
    return True

def validate_cnpj(cnpj: str) -> bool:
    cnpj = ''.join(filter(str.isdigit, cnpj))
    if len(cnpj) != 14 or cnpj == cnpj[0] * 14:
        return False
    weights_1 = [5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]
    weights_2 = [6, 5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]
    sum_1 = sum(int(cnpj[i]) * weights_1[i] for i in range(12))
    digit_1 = 11 - (sum_1 % 11)
    digit_1 = 0 if digit_1 >= 10 else digit_1
    if int(cnpj[12]) != digit_1:
        return False
    sum_2 = sum(int(cnpj[i]) * weights_2[i] for i in range(13))
    digit_2 = 11 - (sum_2 % 11)
    digit_2 = 0 if digit_2 >= 10 else digit_2
    return int(cnpj[13]) == digit_2

# ============== NOTIFICATION SYSTEM ==============
async def create_notification(
    user_id: str,
    notification_type: str,
    title: str,
    message: str,
    link: Optional[str] = None,
    data: Optional[Dict] = None
) -> str:
    notification_id = str(uuid.uuid4())
    notification = {
        "id": notification_id,
        "user_id": user_id,
        "type": notification_type,
        "title": title,
        "message": message,
        "link": link,
        "data": data or {},
        "read": False,
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    await db.notifications.insert_one(notification)
    return notification_id

async def notify_followers_new_campaign(author_id: str, work_title: str, campaign_id: str):
    author = await db.users.find_one({"id": author_id}, {"_id": 0, "followers": 1, "name": 1, "email": 1})
    if not author:
        return
    author_name = author.get("name") or author.get("email", "").split("@")[0]
    followers = author.get("followers", [])
    for follower_id in followers:
        await create_notification(
            user_id=follower_id,
            notification_type=NotificationType.NEW_CAMPAIGN.value,
            title="Nova campanha!",
            message=f"{author_name} lançou uma nova campanha: {work_title}",
            link=f"/works/{campaign_id}",
            data={"campaign_id": campaign_id}
        )

async def notify_campaign_milestone(campaign_id: str, milestone: int):
    campaign = await db.campaigns.find_one({"id": campaign_id}, {"_id": 0})
    if not campaign:
        return
    work = await db.works.find_one({"id": campaign.get("work_id")}, {"_id": 0, "titulo": 1, "author_id": 1})
    if not work:
        return
    await create_notification(
        user_id=work.get("author_id"),
        notification_type=NotificationType.CAMPAIGN_MILESTONE.value,
        title=f"Campanha atingiu {milestone}%!",
        message=f"Sua campanha '{work.get('titulo')}' atingiu {milestone}% da meta!",
        link=f"/works/{campaign.get('work_id')}",
        data={"campaign_id": campaign_id, "milestone": milestone}
    )
    pledges = await db.pledges.find({"campaign_id": campaign_id, "status": "PAID"}, {"_id": 0, "user_id": 1}).to_list(1000)
    for pledge in pledges:
        await create_notification(
            user_id=pledge.get("user_id"),
            notification_type=NotificationType.CAMPAIGN_MILESTONE.value,
            title=f"Campanha atingiu {milestone}%!",
            message=f"A campanha '{work.get('titulo')}' que você apoiou atingiu {milestone}% da meta!",
            link=f"/works/{campaign.get('work_id')}",
            data={"campaign_id": campaign_id, "milestone": milestone}
        )

async def notify_achievement_unlocked(user_id: str, achievement_id: str, achievement_name: str, points: int):
    await create_notification(
        user_id=user_id,
        notification_type=NotificationType.ACHIEVEMENT_UNLOCKED.value,
        title="Conquista desbloqueada!",
        message=f"Você desbloqueou '{achievement_name}' e ganhou {points} pontos!",
        link="/achievements",
        data={"achievement_id": achievement_id, "points": points}
    )

async def notify_level_up(user_id: str, new_level: str):
    level_names = {"bronze": "Bronze", "silver": "Silver", "gold": "Gold", "diamond": "Diamond"}
    level_display = level_names.get(new_level, new_level.title())
    await create_notification(
        user_id=user_id,
        notification_type=NotificationType.LEVEL_UP.value,
        title="Você subiu de nível!",
        message=f"Parabéns! Você alcançou o nível {level_display}!",
        link="/reputation",
        data={"new_level": new_level}
    )

async def notify_new_follower(user_id: str, follower_id: str):
    follower = await db.users.find_one({"id": follower_id}, {"_id": 0, "name": 1, "email": 1})
    if not follower:
        return
    follower_name = follower.get("name") or follower.get("email", "").split("@")[0]
    await create_notification(
        user_id=user_id,
        notification_type=NotificationType.NEW_FOLLOWER.value,
        title="Novo seguidor!",
        message=f"{follower_name} começou a te seguir",
        link=f"/reputation/{follower_id}",
        data={"follower_id": follower_id}
    )

async def notify_live_scheduled(author_id: str, live_title: str, live_id: str, scheduled_at: str):
    author = await db.users.find_one({"id": author_id}, {"_id": 0, "followers": 1, "name": 1, "email": 1})
    if not author:
        return
    author_name = author.get("name") or author.get("email", "").split("@")[0]
    followers = author.get("followers", [])
    for follower_id in followers:
        await create_notification(
            user_id=follower_id,
            notification_type=NotificationType.LIVE_SCHEDULED.value,
            title="Nova live agendada!",
            message=f"{author_name} agendou uma live: {live_title}",
            link=f"/lives",
            data={"live_id": live_id, "scheduled_at": scheduled_at}
        )

async def notify_followers_new_work(author_id: str, work_id: str, work_title: str):
    author = await db.users.find_one({"id": author_id}, {"_id": 0, "name": 1, "email": 1})
    if not author:
        return
    author_name = author.get("name") or author.get("email", "").split("@")[0]
    follows = await db.follows.find({"followed_id": author_id}, {"_id": 0, "follower_id": 1}).to_list(1000)
    for follow in follows:
        await create_notification(
            user_id=follow["follower_id"],
            notification_type=NotificationType.NEW_CAMPAIGN.value,
            title="Nova obra publicada!",
            message=f"{author_name} publicou: {work_title}",
            link=f"/works/{work_id}",
            data={"work_id": work_id}
        )

# ============== REPUTATION ==============
def calculate_reputation_level(total_donated_brl: int, campaigns_funded: int) -> str:
    total_reais = total_donated_brl / 100
    if total_reais >= 50000 and campaigns_funded >= 50:
        return "diamond"
    elif total_reais >= 20000 or campaigns_funded >= 25:
        return "gold"
    elif total_reais >= 5000 or campaigns_funded >= 10:
        return "silver"
    elif total_reais >= 1000 or campaigns_funded >= 3:
        return "bronze"
    return "standard"

async def update_user_reputation(user_id: str):
    pledges = await db.pledges.find({"user_id": user_id, "status": "PAID"}, {"_id": 0}).to_list(1000)
    total_donated = sum(p.get("valor_brl", 0) for p in pledges)
    unique_campaigns = set()
    for pledge in pledges:
        campaign_id = pledge.get("campaign_id")
        if campaign_id:
            campaign = await db.campaigns.find_one({"id": campaign_id, "status": "FUNDED"}, {"_id": 0})
            if campaign:
                unique_campaigns.add(campaign_id)
    campaigns_funded = len(unique_campaigns)
    new_level = calculate_reputation_level(total_donated, campaigns_funded)
    
    user_doc = await db.users.find_one({"id": user_id}, {"_id": 0})
    current_level = user_doc.get("reputation_level", "standard") if user_doc else "standard"
    level_order = ["standard", "bronze", "silver", "gold", "diamond"]
    old_level_idx = level_order.index(current_level) if current_level in level_order else 0
    new_level_idx = level_order.index(new_level) if new_level in level_order else 0
    
    await db.users.update_one(
        {"id": user_id},
        {"$set": {
            "reputation_level": new_level,
            "total_donated_brl": total_donated,
            "campaigns_funded": campaigns_funded,
            "reputation_updated_at": datetime.now(timezone.utc).isoformat()
        }}
    )
    if new_level_idx > old_level_idx and new_level != "standard":
        await notify_level_up(user_id, new_level)
    return {"level": new_level, "total_donated_brl": total_donated, "campaigns_funded": campaigns_funded}

# ============== GAMIFICATION ==============
async def check_and_award_achievements(user_id: str) -> List[str]:
    user = await db.users.find_one({"id": user_id}, {"_id": 0})
    if not user:
        return []
    current = set(user.get("achievements", []))
    new_achievements = []

    # Donation achievements
    total_donated = user.get("total_donated_brl", 0) / 100
    campaigns_funded = user.get("campaigns_funded", 0)
    donation_checks = [
        ("first_donation", campaigns_funded >= 1),
        ("generous_patron", total_donated >= 500),
        ("super_patron", total_donated >= 5000),
    ]
    for aid, condition in donation_checks:
        if condition and aid not in current:
            new_achievements.append(aid)

    # Social achievements
    following_count = await db.follows.count_documents({"follower_id": user_id})
    if following_count >= 10 and "social_butterfly" not in current:
        new_achievements.append("social_butterfly")

    # Author achievements
    works_count = await db.works.count_documents({"author_id": user_id})
    if works_count >= 1 and "first_work" not in current:
        new_achievements.append("first_work")
    followers_count = await db.follows.count_documents({"followed_id": user_id})
    if followers_count >= 50 and "popular_artist" not in current:
        new_achievements.append("popular_artist")

    # Account achievements
    if user.get("kyc_status") == "approved" and "verified_identity" not in current:
        new_achievements.append("verified_identity")

    # Streak achievements
    streak = user.get("streak_days", 0)
    streak_checks = [("streak_7", 7), ("streak_30", 30)]
    for aid, min_days in streak_checks:
        if streak >= min_days and aid not in current:
            new_achievements.append(aid)

    # Award new achievements
    if new_achievements:
        total_new_points = sum(ACHIEVEMENTS[a]["points"] for a in new_achievements)
        await db.users.update_one(
            {"id": user_id},
            {"$push": {"achievements": {"$each": new_achievements}}, "$inc": {"points": total_new_points}}
        )
        for achievement_id in new_achievements:
            achievement = ACHIEVEMENTS.get(achievement_id)
            if achievement:
                await notify_achievement_unlocked(user_id, achievement_id, achievement["name"], achievement["points"])
    return new_achievements

async def update_user_streak(user_id: str):
    user = await db.users.find_one({"id": user_id}, {"_id": 0})
    if not user:
        return
    now = datetime.now(timezone.utc)
    last_activity = user.get("last_activity")
    current_streak = user.get("streak_days", 0)
    if last_activity:
        if isinstance(last_activity, str):
            last_activity = datetime.fromisoformat(last_activity.replace('Z', '+00:00'))
        days_diff = (now.date() - last_activity.date()).days
        if days_diff == 0:
            return
        elif days_diff == 1:
            current_streak += 1
        else:
            current_streak = 1
    else:
        current_streak = 1
    await db.users.update_one(
        {"id": user_id},
        {"$set": {"streak_days": current_streak, "last_activity": now.isoformat()}}
    )
    await check_and_award_achievements(user_id)

# ============== EMAIL NOTIFICATION HELPER ==============
async def send_notification_email(user_id: str, notification_type: str, **kwargs):
    """Send notification email if user has enabled this type"""
    user = await db.users.find_one({"id": user_id}, {"_id": 0, "email": 1, "email_preferences": 1})
    if not user:
        return
    email_prefs = user.get("email_preferences", {})
    if email_prefs.get(notification_type, True):
        try:
            import email_service
            send_func = getattr(email_service, f"send_{notification_type}", None)
            if send_func:
                await send_func(user["email"], **kwargs)
        except Exception as e:
            logger.error(f"Error sending email notification: {e}")
