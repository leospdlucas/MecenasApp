"""Campaign routes: Campaigns, Pledges, Email, Offers, Perks, Subscriptions, Webhooks"""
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

# ============== CAMPAIGNS ENDPOINTS ==============
@router.get(
    "/campaigns",
    tags=["Campanhas"],
    summary="Listar Campanhas",
    description="""
    Lista todas as campanhas ativas com suas obras associadas.
    
    Cada campanha inclui:
    - Informações da obra (título, categoria, descrição)
    - Meta financeira e valor arrecadado
    - Progresso (%)
    - Prazo final
    """,
    responses={
        200: {
            "description": "Lista de campanhas",
            "content": {
                "application/json": {
                    "example": [{
                        "id": "campaign-123",
                        "work_id": "work-456",
                        "meta_brl": 20000000,
                        "raised_brl": 5000000,
                        "min_pledge_brl": 50000,
                        "status": "ACTIVE",
                        "work": {
                            "titulo": "Romance das Estações",
                            "categoria": "Literatura"
                        }
                    }]
                }
            }
        }
    }
)
async def list_campaigns(status: Optional[str] = None):
    """List all active campaigns with their works"""
    query = {}
    if status:
        query["status"] = status
    else:
        query["status"] = CampaignStatus.ACTIVE
    
    campaigns = await db.campaigns.find(query, {"_id": 0}).to_list(100)
    
    # Enrich with work data
    for campaign in campaigns:
        campaign = deserialize_datetime(campaign, ['created_at', 'deadline_at'])
        work = await db.works.find_one({"id": campaign["work_id"]}, {"_id": 0})
        if work:
            work = deserialize_datetime(work, ['created_at'])
            campaign["work"] = work
    
    return campaigns

@router.get("/campaigns/{campaign_id}")
async def get_campaign(campaign_id: str):
    campaign_doc = await db.campaigns.find_one({"id": campaign_id}, {"_id": 0})
    if not campaign_doc:
        raise HTTPException(status_code=404, detail="Campanha não encontrada")
    
    campaign_doc = deserialize_datetime(campaign_doc, ['created_at', 'deadline_at'])
    
    # Get associated work
    work = await db.works.find_one({"id": campaign_doc["work_id"]}, {"_id": 0})
    if work:
        work = deserialize_datetime(work, ['created_at'])
        campaign_doc["work"] = work
    
    return campaign_doc

@router.post("/campaigns")
async def create_campaign(
    campaign_data: CampaignCreate,
    user: Optional[User] = Depends(get_current_user)
):
    # user already injected via Depends
    if not user:
        raise HTTPException(status_code=401, detail="Não autorizado")
    
    # Verify work exists and belongs to user
    work = await db.works.find_one({"id": campaign_data.work_id}, {"_id": 0})
    if not work:
        raise HTTPException(status_code=404, detail="Obra não encontrada")
    
    if work["author_id"] != user.id:
        raise HTTPException(status_code=403, detail="Esta não é a sua obra")
    
    # Check if campaign already exists
    existing = await db.campaigns.find_one({"work_id": campaign_data.work_id})
    if existing:
        raise HTTPException(status_code=400, detail="Já existe uma campanha para esta obra")
    
    campaign = Campaign(
        work_id=campaign_data.work_id,
        meta_brl=campaign_data.meta_brl,
        min_pledge_brl=campaign_data.min_pledge_brl,
        deadline_at=datetime.now(timezone.utc) + timedelta(days=campaign_data.deadline_days)
    )
    
    doc = serialize_datetime(campaign.model_dump())
    await db.campaigns.insert_one(doc)
    
    # Notificar seguidores do autor sobre a nova campanha
    await notify_followers_new_campaign(
        author_id=user.id,
        work_title=work.get("titulo", "Nova obra"),
        campaign_id=work.get("id")
    )
    
    return {"id": campaign.id, "message": "Campaign created successfully"}

@router.post(
    "/campaigns/{campaign_id}/pledges/checkout",
    tags=["Campanhas", "Pagamentos"],
    summary="Criar Checkout de Doação",
    description="""
    Cria uma sessão de checkout do Stripe para doar a uma campanha.
    
    **Fluxo**:
    1. Valida valor mínimo da doação
    2. Cria pledge no banco
    3. Gera sessão Stripe
    4. Retorna URL de pagamento
    
    **Valores em centavos**: R$ 100,00 = 10000
    """,
    responses={
        200: {
            "description": "URL de checkout criada",
            "content": {
                "application/json": {
                    "example": {"url": "https://checkout.stripe.com/..."}
                }
            }
        },
        400: {"description": "Valor abaixo do mínimo"},
        401: {"description": "Não autenticado"},
        404: {"description": "Campanha não encontrada"}
    }
)
async def create_pledge_checkout(
    campaign_id: str,
    pledge_data: PledgeCheckoutRequest,
    user: Optional[User] = Depends(get_current_user)
):
    # user already injected via Depends
    if not user:
        raise HTTPException(status_code=401, detail="Não autorizado")
    
    # Get campaign
    campaign_doc = await db.campaigns.find_one({"id": campaign_id}, {"_id": 0})
    if not campaign_doc:
        raise HTTPException(status_code=404, detail="Campanha não encontrada")
    
    campaign = Campaign(**deserialize_datetime(campaign_doc, ['created_at', 'deadline_at']))
    
    # Validate amount
    if pledge_data.amountBrl < campaign.min_pledge_brl:
        raise HTTPException(
            status_code=400,
            detail=f"Minimum pledge is R$ {campaign.min_pledge_brl / 100:.2f}"
        )
    
    # Get work and author to check plan type
    work = await db.works.find_one({"id": campaign.work_id}, {"_id": 0})
    work_title = work.get("titulo", "Projeto Cultural") if work else "Projeto Cultural"
    
    # Get author's plan type
    author_doc = await db.users.find_one({"id": work.get("author_id")}, {"_id": 0}) if work else None
    author_plan = author_doc.get("plan_type", "free") if author_doc else "free"
    
    # Calculate platform fee based on author's plan
    if author_plan == "premium":
        platform_fee_percent = PLATFORM_FEE_PREMIUM_PLAN
    else:
        platform_fee_percent = PLATFORM_FEE_FREE_PLAN
    
    platform_fee_brl = int(pledge_data.amountBrl * platform_fee_percent / 100)
    author_receives_brl = pledge_data.amountBrl - platform_fee_brl
    
    # Create pledge with fee information
    pledge = Pledge(
        campaign_id=campaign_id,
        user_id=user.id,
        valor_brl=pledge_data.amountBrl,
        platform_fee_brl=platform_fee_brl,
        author_receives_brl=author_receives_brl
    )
    
    doc = serialize_datetime(pledge.model_dump())
    await db.pledges.insert_one(doc)
    
    # Create Stripe Checkout Session
    try:
        base_url = os.environ.get('APP_BASE_URL', 'http://localhost:3000')
        session = stripe.checkout.Session.create(
            payment_method_types=['card'],
            line_items=[{
                'price_data': {
                    'currency': 'brl',
                    'product_data': {
                        'name': f'Doação: {work_title}',
                        'description': f'Taxa da plataforma: {platform_fee_percent}%' if platform_fee_percent > 0 else 'Sem taxa da plataforma',
                    },
                    'unit_amount': pledge_data.amountBrl,
                },
                'quantity': 1,
            }],
            mode='payment',
            success_url=f'{base_url}/works/{campaign.work_id}?paid=1',
            cancel_url=f'{base_url}/works/{campaign.work_id}?canceled=1',
            metadata={
                'pledge_id': pledge.id,
                'platform_fee_brl': str(platform_fee_brl),
                'author_receives_brl': str(author_receives_brl)
            }
        )
        
        # Update pledge with session ID
        await db.pledges.update_one(
            {"id": pledge.id},
            {"$set": {"stripe_session_id": session.id}}
        )
        
        return {
            "url": session.url,
            "platform_fee_percent": platform_fee_percent,
            "platform_fee_brl": platform_fee_brl,
            "author_receives_brl": author_receives_brl
        }
    except Exception as e:
        logger.error(f"Stripe error: {str(e)}")
        raise HTTPException(status_code=500, detail="Erro ao processar pagamento")


# ============== EMAIL NOTIFICATIONS ENDPOINTS ==============

@router.post(
    "/notifications/email/preferences",
    tags=["Notificações", "Email"],
    summary="Configurar Preferências de Email",
    description="Define quais tipos de notificação o usuário deseja receber por email"
)
async def set_email_preferences(
    preferences: EmailNotificationPreferences,
    user: Optional[User] = Depends(get_current_user)
):
    """Define preferências de notificação por email"""
    if not user:
        raise HTTPException(status_code=401, detail="Não autorizado")
    
    await db.users.update_one(
        {"id": user.id},
        {"$set": {"email_preferences": preferences.model_dump()}}
    )
    
    return {"ok": True, "message": "Email preferences updated"}

@router.get(
    "/notifications/email/preferences",
    tags=["Notificações", "Email"],
    summary="Obter Preferências de Email"
)
async def get_email_preferences(user: Optional[User] = Depends(get_current_user)):
    """Retorna preferências de notificação por email"""
    if not user:
        raise HTTPException(status_code=401, detail="Não autorizado")
    
    user_doc = await db.users.find_one({"id": user.id}, {"_id": 0})
    
    return user_doc.get("email_preferences", {
        "email_new_message": True,
        "email_donation_received": True,
        "email_campaign_milestone": True,
        "email_live_reminder": True,
        "email_new_offer": True
    })

@router.post(
    "/notifications/email/test",
    tags=["Notificações", "Email"],
    summary="Enviar Email de Teste",
    description="Envia um email de teste para verificar a configuração"
)
async def send_test_email(
    background_tasks: BackgroundTasks,
    user: Optional[User] = Depends(get_current_user)
):
    """Envia email de teste para o usuário logado"""
    if not user:
        raise HTTPException(status_code=401, detail="Não autorizado")
    
    # Send welcome email as test
    background_tasks.add_task(email_service.send_welcome_email, user.email, user.email.split('@')[0])
    
    return {
        "ok": True,
        "message": f"Test email queued for {user.email}"
    }

# Helper function to send email notifications with user preference check
async def send_notification_email(
    user_id: str,
    notification_type: str,
    email_func,
    *args,
    **kwargs
):
    """
    Send notification email if user has enabled this type
    
    Args:
        user_id: User ID to send notification to
        notification_type: Type of notification (e.g., 'email_new_message')
        email_func: Email function to call
        *args, **kwargs: Arguments to pass to email function
    """
    user_doc = await db.users.find_one({"id": user_id}, {"_id": 0})
    if not user_doc:
        return
    
    email_prefs = user_doc.get("email_preferences", {})
    
    # Default to True if preference not set
    if email_prefs.get(notification_type, True):
        await email_func(user_doc.get("email"), *args, **kwargs)

# ============== OFFERS ENDPOINTS ==============
@router.post("/offers")
async def create_offer(
    offer_data: OfferCreate,
    user: Optional[User] = Depends(get_current_user)
):
    # user already injected via Depends
    if not user:
        raise HTTPException(status_code=401, detail="Não autorizado")
    
    if Role.PARTNER not in user.roles:
        raise HTTPException(status_code=403, detail="Apenas parceiros podem criar ofertas")
    
    # Get work and author
    work = await db.works.find_one({"id": offer_data.workId}, {"_id": 0})
    if not work:
        raise HTTPException(status_code=404, detail="Obra não encontrada")
    
    expira_em = datetime.now(timezone.utc) + timedelta(days=14)
    if offer_data.expiraEm:
        try:
            expira_em = datetime.fromisoformat(offer_data.expiraEm)
        except:
            pass
    
    offer = ContractOffer(
        work_id=offer_data.workId,
        partner_id=user.id,
        author_id=work["author_id"],
        termos=offer_data.termos,
        status=OfferStatus.SENT,
        expira_em=expira_em
    )
    
    doc = serialize_datetime(offer.model_dump())
    await db.offers.insert_one(doc)
    return {"id": offer.id, "status": offer.status}

@router.post("/offers/{offer_id}/accept")
async def accept_offer(offer_id: str, user: Optional[User] = Depends(get_current_user)):
    # user already injected via Depends
    if not user:
        raise HTTPException(status_code=401, detail="Não autorizado")
    
    offer_doc = await db.offers.find_one({"id": offer_id}, {"_id": 0})
    if not offer_doc:
        raise HTTPException(status_code=404, detail="Oferta não encontrada")
    
    if offer_doc["author_id"] != user.id:
        raise HTTPException(status_code=403, detail="Esta não é a sua oferta")
    
    await db.offers.update_one(
        {"id": offer_id},
        {"$set": {"status": OfferStatus.ACCEPTED}}
    )
    return {"ok": True, "message": "Offer accepted"}

@router.post("/offers/{offer_id}/reject")
async def reject_offer(offer_id: str, user: Optional[User] = Depends(get_current_user)):
    # user already injected via Depends
    if not user:
        raise HTTPException(status_code=401, detail="Não autorizado")
    
    offer_doc = await db.offers.find_one({"id": offer_id}, {"_id": 0})
    if not offer_doc:
        raise HTTPException(status_code=404, detail="Oferta não encontrada")
    
    if offer_doc["author_id"] != user.id:
        raise HTTPException(status_code=403, detail="Esta não é a sua oferta")
    
    await db.offers.update_one(
        {"id": offer_id},
        {"$set": {"status": OfferStatus.REJECTED}}
    )
    return {"ok": True, "message": "Offer rejected"}


# ============== PERKS/REWARDS ENDPOINTS ==============
@router.get(
    "/campaigns/{campaign_id}/perks",
    tags=["Campanhas", "Perks"],
    summary="Listar Perks de uma Campanha",
    description="Retorna os tiers de recompensa configurados para uma campanha"
)
async def get_campaign_perks(campaign_id: str):
    """Retorna perks de uma campanha"""
    campaign = await db.campaigns.find_one({"id": campaign_id}, {"_id": 0})
    if not campaign:
        raise HTTPException(status_code=404, detail="Campanha não encontrada")
    
    return {
        "campaign_id": campaign_id,
        "perks": campaign.get("perks", [])
    }

@router.post(
    "/campaigns/{campaign_id}/perks",
    tags=["Campanhas", "Perks"],
    summary="Configurar Perks de uma Campanha",
    description="""
    Define os tiers de recompensa para uma campanha.
    
    **Exemplo de configuração:**
    ```json
    {
      "perks": [
        {"tier_name": "Bronze", "min_amount_brl": 5000, "rewards": ["Agradecimento no site"], "badge_emoji": "🥉", "color": "#CD7F32"},
        {"tier_name": "Prata", "min_amount_brl": 10000, "rewards": ["Nome nos créditos", "Acesso antecipado"], "badge_emoji": "🥈", "color": "#C0C0C0"},
        {"tier_name": "Ouro", "min_amount_brl": 25000, "rewards": ["Todos anteriores", "Cópia autografada"], "badge_emoji": "🥇", "color": "#FFD700"},
        {"tier_name": "Diamante", "min_amount_brl": 50000, "rewards": ["Todos anteriores", "Encontro virtual com autor"], "badge_emoji": "💎", "color": "#B9F2FF"}
      ]
    }
    ```
    """
)
async def set_campaign_perks(
    campaign_id: str,
    perks_data: PerksUpdate,
    user: Optional[User] = Depends(get_current_user)
):
    """Define perks de uma campanha"""
    if not user:
        raise HTTPException(status_code=401, detail="Não autorizado")
    
    # Verificar se é o autor da campanha
    campaign = await db.campaigns.find_one({"id": campaign_id}, {"_id": 0})
    if not campaign:
        raise HTTPException(status_code=404, detail="Campanha não encontrada")
    
    work = await db.works.find_one({"id": campaign.get("work_id")}, {"_id": 0})
    if not work or work.get("author_id") != user.id:
        raise HTTPException(status_code=403, detail="Apenas o autor pode editar recompensas")
    
    # Ordenar perks por valor mínimo
    sorted_perks = sorted(
        [p.model_dump() for p in perks_data.perks],
        key=lambda x: x["min_amount_brl"]
    )
    
    await db.campaigns.update_one(
        {"id": campaign_id},
        {"$set": {"perks": sorted_perks}}
    )
    
    return {"ok": True, "perks": sorted_perks}

@router.get(
    "/pledges/{pledge_id}/perks",
    tags=["Doações", "Perks"],
    summary="Obter Perks de uma Doação",
    description="Retorna qual tier de recompensa o doador tem direito baseado no valor doado"
)
async def get_pledge_perks(pledge_id: str):
    """Retorna os perks que o doador tem direito"""
    pledge = await db.pledges.find_one({"id": pledge_id}, {"_id": 0})
    if not pledge:
        raise HTTPException(status_code=404, detail="Doação não encontrada")
    
    campaign = await db.campaigns.find_one({"id": pledge.get("campaign_id")}, {"_id": 0})
    if not campaign:
        raise HTTPException(status_code=404, detail="Campanha não encontrada")
    
    perks = campaign.get("perks", [])
    pledge_amount = pledge.get("valor_brl", 0)
    
    # Encontrar o tier mais alto que o doador qualifica
    earned_tier = None
    earned_rewards = []
    
    for perk in sorted(perks, key=lambda x: x.get("min_amount_brl", 0), reverse=True):
        if pledge_amount >= perk.get("min_amount_brl", 0):
            earned_tier = perk
            # Acumular todas as recompensas dos tiers abaixo também
            for p in perks:
                if p.get("min_amount_brl", 0) <= pledge_amount:
                    earned_rewards.extend(p.get("rewards", []))
            break
    
    return {
        "pledge_id": pledge_id,
        "amount_brl": pledge_amount,
        "earned_tier": earned_tier,
        "all_rewards": list(set(earned_rewards))  # Remove duplicatas
    }


# ============== SUBSCRIPTIONS ENDPOINT ==============
@router.post("/subscriptions/checkout")
async def create_subscription_checkout(
    sub_data: SubscriptionCheckoutRequest,
    user: Optional[User] = Depends(get_current_user)
):
    # user already injected via Depends
    if not user:
        raise HTTPException(status_code=401, detail="Não autorizado")
    
    if Role.PARTNER not in user.roles:
        raise HTTPException(status_code=403, detail="Apenas parceiros podem assinar")
    
    # Price mapping
    price_ids = {
        'weekly': os.environ.get('STRIPE_PRICE_WEEKLY', 'price_weekly_test'),
        'monthly': os.environ.get('STRIPE_PRICE_MONTHLY', 'price_monthly_test'),
        'annual': os.environ.get('STRIPE_PRICE_ANNUAL', 'price_annual_test')
    }
    
    price_id = price_ids.get(sub_data.plan, price_ids['monthly'])
    
    try:
        base_url = os.environ.get('APP_BASE_URL', 'http://localhost:3000')
        session = stripe.checkout.Session.create(
            payment_method_types=['card'],
            line_items=[{'price': price_id, 'quantity': 1}],
            mode='subscription',
            success_url=f'{base_url}/partner/dashboard?sub=ok',
            cancel_url=f'{base_url}/partner/dashboard?sub=cancel',
            metadata={'user_id': user.id, 'plan': sub_data.plan}
        )
        
        return {"url": session.url}
    except Exception as e:
        logger.error(f"Stripe error: {str(e)}")
        raise HTTPException(status_code=500, detail="Erro ao processar assinatura")

# ============== WEBHOOKS ==============
@router.post("/webhooks/stripe")
async def stripe_webhook(payload: dict):
    """Handle Stripe webhooks"""
    event_type = payload.get("type")
    
    if event_type == "checkout.session.completed":
        session = payload.get("data", {}).get("object", {})
        metadata = session.get("metadata", {})
        
        if "pledge_id" in metadata:
            # Update pledge status
            await db.pledges.update_one(
                {"id": metadata["pledge_id"]},
                {"$set": {"status": "PAID"}}
            )
            
            # Update campaign raised amount
            pledge = await db.pledges.find_one({"id": metadata["pledge_id"]}, {"_id": 0})
            if pledge:
                await db.campaigns.update_one(
                    {"id": pledge["campaign_id"]},
                    {"$inc": {"raised_brl": pledge["valor_brl"]}}
                )
                
                # Check campaign milestones
                campaign = await db.campaigns.find_one({"id": pledge["campaign_id"]}, {"_id": 0})
                if campaign and campaign.get("meta_brl"):
                    progress = (campaign.get("raised_brl", 0) / campaign["meta_brl"]) * 100
                    prev_raised = campaign.get("raised_brl", 0) - pledge["valor_brl"]
                    prev_progress = (prev_raised / campaign["meta_brl"]) * 100
                    
                    for milestone in [25, 50, 75, 100]:
                        if prev_progress < milestone <= progress:
                            await notify_campaign_milestone(pledge["campaign_id"], milestone)
                
                # Converte referral se for 1ª doação do usuário
                try:
                    from routes.referrals import convert_referral_on_first_donation
                    paid_count = await db.pledges.count_documents(
                        {"user_id": pledge["user_id"], "status": "PAID"}
                    )
                    if paid_count == 1:
                        await convert_referral_on_first_donation(
                            donor_user_id=pledge["user_id"],
                            pledge_id=pledge["id"],
                            amount_brl=pledge["valor_brl"],
                        )
                except Exception as e:
                    logger.warning(f"Failed to convert referral: {e}")
    
    return {"ok": True}


