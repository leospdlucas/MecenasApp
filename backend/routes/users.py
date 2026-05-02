"""User routes: KYC, Roles, Sponsors, Plans, Admin, Follow, Metrics, Reports"""
from fastapi import APIRouter, HTTPException, Header, Depends, Request, UploadFile, File, BackgroundTasks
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

# ============== KYC ENDPOINTS ==============
@router.post(
    "/kyc/submit",
    tags=["KYC"],
    summary="Submeter Dados KYC",
    description="""
    Submete dados de KYC (Know Your Customer) para verificação.
    
    **Pessoa Física**: Fornecer CPF
    **Pessoa Jurídica**: Fornecer CNPJ + Razão Social
    
    Ambos devem aceitar termos de uso e política de privacidade.
    """,
    responses={
        200: {"description": "KYC submetido com sucesso"},
        400: {"description": "CPF/CNPJ inválido ou dados faltando"}
    }
)
async def submit_kyc(
    kyc_data: KYCSubmission,
    user: Optional[User] = Depends(get_current_user)
):
    """Submete dados de KYC"""
    if not user:
        raise HTTPException(status_code=401, detail="Não autorizado")
    
    # Validar termos
    if not kyc_data.terms_accepted or not kyc_data.privacy_accepted:
        raise HTTPException(
            status_code=400,
            detail="Você deve aceitar os termos e a política de privacidade"
        )
    
    # Validar CPF ou CNPJ
    if kyc_data.cpf:
        if not validate_cpf(kyc_data.cpf):
            raise HTTPException(status_code=400, detail="CPF inválido")
    
    if kyc_data.cnpj:
        if not validate_cnpj(kyc_data.cnpj):
            raise HTTPException(status_code=400, detail="CNPJ inválido")
        if not kyc_data.company_name:
            raise HTTPException(status_code=400, detail="Razão social obrigatória para CNPJ")
    
    # Deve ter CPF ou CNPJ
    if not kyc_data.cpf and not kyc_data.cnpj:
        raise HTTPException(status_code=400, detail="CPF or CNPJ required")
    
    # Atualizar usuário
    now = datetime.now(timezone.utc)
    update_data = {
        "full_name": kyc_data.full_name,
        "cpf": kyc_data.cpf,
        "cnpj": kyc_data.cnpj,
        "company_name": kyc_data.company_name,
        "birth_date": kyc_data.birth_date,
        "phone": kyc_data.phone,
        "address": kyc_data.address,
        "terms_accepted": True,
        "terms_accepted_at": now.isoformat(),
        "privacy_accepted": True,
        "privacy_accepted_at": now.isoformat(),
        "kyc_status": "pending"
    }
    
    await db.users.update_one(
        {"id": user.id},
        {"$set": update_data}
    )
    
    return {
        "ok": True,
        "message": "KYC submitted successfully",
        "status": "pending"
    }

@router.get(
    "/kyc/status",
    tags=["KYC"],
    summary="Status do KYC",
    description="Retorna o status da verificação KYC do usuário"
)
async def get_kyc_status(user: Optional[User] = Depends(get_current_user)):
    """Retorna status do KYC"""
    if not user:
        raise HTTPException(status_code=401, detail="Não autorizado")
    
    user_doc = await db.users.find_one({"id": user.id}, {"_id": 0})
    
    return {
        "kyc_status": user_doc.get("kyc_status", "pending"),
        "kyc_verified_at": user_doc.get("kyc_verified_at"),
        "kyc_rejection_reason": user_doc.get("kyc_rejection_reason"),
        "cpf_provided": bool(user_doc.get("cpf")),
        "cnpj_provided": bool(user_doc.get("cnpj")),
        "terms_accepted": user_doc.get("terms_accepted", False),
        "privacy_accepted": user_doc.get("privacy_accepted", False)
    }


# ============== ROLE UPGRADE (Self-Service) ==============
@router.post(
    "/users/upgrade-role",
    tags=["Usuários"],
    summary="Upgrade de Role (Autoatendimento)",
    description="""
    Permite que um usuário faça upgrade de seu próprio role.
    
    **Regras de Upgrade:**
    - READER → SPONSOR: Requer KYC aprovado
    - READER → AUTHOR: Requer KYC aprovado + termos aceitos
    - READER → PARTNER: Requer KYC aprovado + CNPJ + assinatura ativa
    
    **Nota:** ADMIN só pode ser concedido por outro ADMIN.
    """
)
async def upgrade_role(
    target_role: Role,
    user: Optional[User] = Depends(get_current_user)
):
    """Upgrade de role pelo próprio usuário"""
    if not user:
        raise HTTPException(status_code=401, detail="Não autorizado")
    
    # Buscar dados completos do usuário
    user_doc = await db.users.find_one({"id": user.id}, {"_id": 0})
    if not user_doc:
        raise HTTPException(status_code=404, detail="Usuário não encontrado")
    
    current_roles = user_doc.get("roles", [])
    
    # Verificar se já tem o role
    if target_role.value in current_roles:
        return {"ok": True, "message": "Role already assigned", "roles": current_roles}
    
    # ADMIN não pode ser auto-promovido
    if target_role == Role.ADMIN:
        raise HTTPException(status_code=403, detail="A função ADMIN requer aprovação de um administrador")
    
    # Verificações para upgrade
    kyc_status = user_doc.get("kyc_status", "pending")
    terms_accepted = user_doc.get("terms_accepted", False)
    has_cnpj = bool(user_doc.get("cnpj"))
    
    # SPONSOR: Requer KYC aprovado
    if target_role == Role.SPONSOR:
        if kyc_status != "approved":
            raise HTTPException(
                status_code=400,
                detail="KYC verification required to become a SPONSOR. Please submit your KYC data first."
            )
    
    # AUTHOR: Requer KYC aprovado + termos
    elif target_role == Role.AUTHOR:
        if kyc_status != "approved":
            raise HTTPException(
                status_code=400,
                detail="KYC verification required to become an AUTHOR."
            )
        if not terms_accepted:
            raise HTTPException(
                status_code=400,
                detail="Você deve aceitar os termos de serviço para se tornar um autor."
            )
    
    # PARTNER: Requer KYC + CNPJ + plano premium (ou assinatura ativa)
    elif target_role == Role.PARTNER:
        if kyc_status != "approved":
            raise HTTPException(
                status_code=400,
                detail="KYC verification required to become a PARTNER."
            )
        if not has_cnpj:
            raise HTTPException(
                status_code=400,
                detail="CNPJ is required to become a PARTNER. Please update your KYC with company information."
            )
        # Nota: A verificação de assinatura ativa seria feita aqui em produção
    
    # Adicionar role
    current_roles.append(target_role.value)
    
    await db.users.update_one(
        {"id": user.id},
        {"$set": {"roles": current_roles}}
    )
    
    return {
        "ok": True,
        "message": f"Successfully upgraded to {target_role.value}",
        "roles": current_roles
    }

# ============== SPONSOR ENDPOINTS ==============
@router.post(
    "/sponsors/preferences",
    tags=["Patrocinadores"],
    summary="Definir Preferências do Patrocinador",
    description="""
    Patrocinador define suas preferências para receber sugestões de campanhas.
    
    Exemplo:
    {
      "favorite_categories": ["VISUAL", "NARRATIVA"],
      "min_donation": 10000,
      "notification_prefs": {"email": true, "push": true}
    }
    """
)
async def set_sponsor_preferences(
    preferences: Dict[str, Any],
    user: Optional[User] = Depends(get_current_user)
):
    """Define preferências de um patrocinador"""
    if not user:
        raise HTTPException(status_code=401, detail="Não autorizado")
    
    user_doc = await db.users.find_one({"id": user.id}, {"_id": 0})
    if not user_doc or Role.SPONSOR.value not in user_doc.get("roles", []):
        raise HTTPException(status_code=403, detail="Apenas patrocinadores podem definir preferências")
    
    await db.users.update_one(
        {"id": user.id},
        {"$set": {"sponsor_preferences": preferences}}
    )
    
    return {"ok": True, "message": "Preferences updated"}

@router.get(
    "/sponsors/dashboard",
    tags=["Patrocinadores"],
    summary="Dashboard do Patrocinador",
    description="Retorna estatísticas e histórico de doações do patrocinador"
)
async def get_sponsor_dashboard(user: Optional[User] = Depends(get_current_user)):
    """Retorna dashboard do patrocinador"""
    if not user:
        raise HTTPException(status_code=401, detail="Não autorizado")
    
    user_doc = await db.users.find_one({"id": user.id}, {"_id": 0})
    
    # Buscar doações do usuário
    pledges = await db.pledges.find(
        {"user_id": user.id},
        {"_id": 0}
    ).sort("created_at", -1).to_list(100)
    
    # Calcular estatísticas
    total_donated = sum(p.get("valor_brl", 0) for p in pledges if p.get("status") == "PAID")
    total_pledges = len([p for p in pledges if p.get("status") == "PAID"])
    pending_pledges = len([p for p in pledges if p.get("status") == "PENDING"])
    
    # Enriquecer pledges com dados de campanha/obra
    enriched_pledges = []
    for pledge in pledges[:20]:  # Últimas 20
        campaign = await db.campaigns.find_one({"id": pledge.get("campaign_id")}, {"_id": 0})
        if campaign:
            work = await db.works.find_one({"id": campaign.get("work_id")}, {"_id": 0})
            enriched_pledges.append({
                **pledge,
                "campaign": campaign,
                "work": work
            })
    
    return {
        "stats": {
            "total_donated_brl": total_donated,
            "total_pledges": total_pledges,
            "pending_pledges": pending_pledges,
            "reputation_level": user_doc.get("reputation_level", "standard"),
            "campaigns_funded": user_doc.get("campaigns_funded", 0)
        },
        "recent_donations": enriched_pledges,
        "preferences": user_doc.get("sponsor_preferences", {})
    }

# ============== AUTHOR PLANS ENDPOINTS ==============

# ============== AUTHOR PLANS ENDPOINTS ==============
@router.get(
    "/plans/info",
    tags=["Planos"],
    summary="Informações dos Planos",
    description="""
    Retorna informações sobre os planos disponíveis para autores.
    
    **Plano Grátis:**
    - Taxa de 10% sobre doações
    - Limite de 3 campanhas ativas
    - Limite de 5 demos por obra
    - Recursos CNPJ bloqueados
    
    **Plano Premium:**
    - Sem taxa sobre doações
    - Campanhas ilimitadas
    - Demos ilimitados
    - Todos os recursos desbloqueados
    """
)
async def get_plans_info():
    """Retorna informações sobre os planos"""
    return {
        "plans": {
            "free": {
                "name": "Grátis",
                "price_brl": 0,
                "platform_fee_percent": PLATFORM_FEE_FREE_PLAN,
                "limits": FREE_PLAN_LIMITS,
                "features": [
                    "Criar até 3 campanhas",
                    "Até 5 demos por obra",
                    "Receber doações",
                    "Chat com apoiadores"
                ]
            },
            "premium": {
                "name": "Premium",
                "prices": AUTHOR_PLAN_PRICES,
                "platform_fee_percent": PLATFORM_FEE_PREMIUM_PLAN,
                "features": [
                    "Sem taxa sobre doações",
                    "Campanhas ilimitadas",
                    "Demos ilimitados",
                    "Recursos CNPJ desbloqueados",
                    "Relatórios avançados",
                    "Suporte prioritário"
                ]
            }
        }
    }

@router.get(
    "/plans/my-plan",
    tags=["Planos"],
    summary="Meu Plano Atual",
    description="Retorna informações sobre o plano atual do usuário"
)
async def get_my_plan(user: Optional[User] = Depends(get_current_user)):
    """Retorna o plano atual do usuário"""
    if not user:
        raise HTTPException(status_code=401, detail="Não autorizado")
    
    user_doc = await db.users.find_one({"id": user.id}, {"_id": 0})
    
    plan_type = user_doc.get("plan_type", "free")
    plan_expires_at = user_doc.get("plan_expires_at")
    
    # Calcular estatísticas de uso
    campaigns_count = await db.campaigns.count_documents({
        "work_id": {"$in": [w["id"] for w in await db.works.find({"author_id": user.id}, {"id": 1}).to_list(100)]}
    })
    
    return {
        "plan_type": plan_type,
        "plan_expires_at": plan_expires_at,
        "platform_fee_percent": PLATFORM_FEE_PREMIUM_PLAN if plan_type == "premium" else PLATFORM_FEE_FREE_PLAN,
        "usage": {
            "campaigns_count": campaigns_count,
            "campaigns_limit": None if plan_type == "premium" else FREE_PLAN_LIMITS["max_campaigns"]
        },
        "can_upgrade": plan_type == "free",
        "cnpj_features_available": plan_type == "premium" or not FREE_PLAN_LIMITS["cnpj_features_blocked"]
    }

@router.post(
    "/plans/upgrade/checkout",
    tags=["Planos", "Pagamentos"],
    summary="Checkout para Upgrade de Plano",
    description="""
    Cria uma sessão de checkout do Stripe para fazer upgrade para o plano Premium.
    
    **Opções:**
    - monthly: R$ 49/mês
    - annual: R$ 399/ano (economia de 32%)
    """
)
async def create_plan_upgrade_checkout(
    plan_period: str,  # 'monthly' ou 'annual'
    user: Optional[User] = Depends(get_current_user)
):
    """Cria checkout para upgrade de plano"""
    if not user:
        raise HTTPException(status_code=401, detail="Não autorizado")
    
    if plan_period not in AUTHOR_PLAN_PRICES:
        raise HTTPException(status_code=400, detail="Período de plano inválido. Use 'monthly' ou 'annual'")
    
    price_brl = AUTHOR_PLAN_PRICES[plan_period]
    
    try:
        base_url = os.environ.get('APP_BASE_URL', 'http://localhost:3000')
        session = stripe.checkout.Session.create(
            payment_method_types=['card'],
            line_items=[{
                'price_data': {
                    'currency': 'brl',
                    'product_data': {
                        'name': f'Mecenas Premium - {plan_period.capitalize()}',
                        'description': 'Sem taxas sobre doações + recursos ilimitados'
                    },
                    'unit_amount': price_brl,
                    'recurring': {
                        'interval': 'month' if plan_period == 'monthly' else 'year'
                    }
                },
                'quantity': 1,
            }],
            mode='subscription',
            success_url=f'{base_url}/author/dashboard?plan_upgraded=1',
            cancel_url=f'{base_url}/author/dashboard?plan_upgrade_canceled=1',
            metadata={
                'user_id': user.id,
                'plan_period': plan_period,
                'upgrade_type': 'author_premium'
            }
        )
        
        return {
            "url": session.url,
            "price_brl": price_brl,
            "plan_period": plan_period
        }
    except Exception as e:
        logger.error(f"Stripe error: {str(e)}")
        raise HTTPException(status_code=500, detail="Erro ao processar pagamento")

@router.post(
    "/users/promote",
    tags=["Usuários"],
    summary="Promover Usuário a Role",
    description="""
    Promove um usuário existente para um novo role.
    
    **⚠️ APENAS PARA DESENVOLVIMENTO**
    
    Roles disponíveis:
    - READER: Pode doar e navegar
    - AUTHOR: Pode criar obras
    - PARTNER: Pode fazer ofertas
    - ADMIN: Acesso completo
    """,
    responses={
        200: {
            "description": "Usuário promovido com sucesso",
            "content": {
                "application/json": {
                    "example": {"ok": True, "roles": ["READER", "AUTHOR"]}
                }
            }
        },
        404: {"description": "Usuário não encontrado"}
    }
)
async def promote_user(email: str, role: Role):
    """Adiciona um novo role a um usuário existente"""
    user_doc = await db.users.find_one({"email": email})
    if not user_doc:
        raise HTTPException(status_code=404, detail="Usuário não encontrado")
    
    current_roles = user_doc.get("roles", [])
    if role not in current_roles:
        current_roles.append(role)
    
    await db.users.update_one(
        {"email": email},
        {"$set": {"roles": current_roles}}
    )
    return {"ok": True, "roles": current_roles}


# ============== ADMIN DASHBOARD ENDPOINTS ==============
@router.get(
    "/admin/dashboard",
    tags=["Admin"],
    summary="Dashboard Administrativo",
    description="""
    Retorna estatísticas gerais da plataforma.
    
    **Requer**: Role ADMIN
    """
)
async def get_admin_dashboard(user: Optional[User] = Depends(get_current_user)):
    """Retorna estatísticas administrativas"""
    if not user or Role.ADMIN not in user.roles:
        raise HTTPException(status_code=403, detail="Acesso de administrador necessário")
    
    # Estatísticas gerais
    total_users = await db.users.count_documents({})
    total_authors = await db.users.count_documents({"roles": "AUTHOR"})
    total_partners = await db.users.count_documents({"roles": "PARTNER"})
    total_sponsors = await db.users.count_documents({"roles": "SPONSOR"})
    
    total_works = await db.works.count_documents({})
    total_campaigns = await db.campaigns.count_documents({})
    active_campaigns = await db.campaigns.count_documents({"status": "ACTIVE"})
    
    total_donations = await db.pledges.count_documents({"status": "PAID"})
    
    # Calcular valor total arrecadado
    pipeline = [
        {"$match": {"status": "PAID"}},
        {"$group": {"_id": None, "total": {"$sum": "$valor_brl"}}}
    ]
    donation_total = await db.pledges.aggregate(pipeline).to_list(1)
    total_raised_brl = donation_total[0]["total"] if donation_total else 0
    
    # Usuários pendentes de verificação KYC
    pending_kyc = await db.users.count_documents({"kyc_status": "pending_review"})
    
    # Obras recentes
    recent_works = await db.works.find({}, {"_id": 0}).sort("created_at", -1).limit(10).to_list(10)
    
    # Campanhas recentes
    recent_campaigns = await db.campaigns.find({}, {"_id": 0}).sort("created_at", -1).limit(10).to_list(10)
    
    return {
        "stats": {
            "users": {
                "total": total_users,
                "authors": total_authors,
                "partners": total_partners,
                "sponsors": total_sponsors
            },
            "content": {
                "works": total_works,
                "campaigns": total_campaigns,
                "active_campaigns": active_campaigns
            },
            "financial": {
                "total_donations": total_donations,
                "total_raised_brl": total_raised_brl
            },
            "moderation": {
                "pending_kyc": pending_kyc
            }
        },
        "recent_works": recent_works,
        "recent_campaigns": recent_campaigns
    }

@router.get(
    "/admin/users",
    tags=["Admin"],
    summary="Listar Usuários (Admin)",
    description="Lista todos os usuários com filtros e paginação"
)
async def admin_list_users(
    role: Optional[str] = None,
    kyc_status: Optional[str] = None,
    search: Optional[str] = None,
    skip: int = 0,
    limit: int = 20,
    user: Optional[User] = Depends(get_current_user)
):
    """Lista usuários com filtros"""
    if not user or Role.ADMIN not in user.roles:
        raise HTTPException(status_code=403, detail="Acesso de administrador necessário")
    
    # Build query
    query = {}
    if role:
        query["roles"] = role.upper()
    if kyc_status:
        query["kyc_status"] = kyc_status
    if search:
        query["$or"] = [
            {"email": {"$regex": search, "$options": "i"}},
            {"full_name": {"$regex": search, "$options": "i"}}
        ]
    
    # Get users
    users = await db.users.find(query, {"_id": 0, "password_hash": 0}).skip(skip).limit(limit).sort("created_at", -1).to_list(limit)
    total = await db.users.count_documents(query)
    
    return {
        "users": users,
        "total": total,
        "skip": skip,
        "limit": limit
    }

@router.get(
    "/admin/works",
    tags=["Admin"],
    summary="Listar Obras (Admin)",
    description="Lista todas as obras com informações do autor"
)
async def admin_list_works(
    status: Optional[str] = None,
    categoria: Optional[str] = None,
    skip: int = 0,
    limit: int = 20,
    user: Optional[User] = Depends(get_current_user)
):
    """Lista obras com filtros"""
    if not user or Role.ADMIN not in user.roles:
        raise HTTPException(status_code=403, detail="Acesso de administrador necessário")
    
    query = {}
    if status:
        query["status"] = status.upper()
    if categoria:
        query["categoria"] = categoria.upper()
    
    works = await db.works.find(query, {"_id": 0}).skip(skip).limit(limit).sort("created_at", -1).to_list(limit)
    total = await db.works.count_documents(query)
    
    # Enrich with author info
    enriched_works = []
    for work in works:
        author = await db.users.find_one({"id": work.get("author_id")}, {"_id": 0, "email": 1, "full_name": 1})
        enriched_works.append({
            **work,
            "author": author
        })
    
    return {
        "works": enriched_works,
        "total": total,
        "skip": skip,
        "limit": limit
    }

@router.post(
    "/admin/works/{work_id}/moderate",
    tags=["Admin"],
    summary="Moderar Obra",
    description="Aprova, suspende ou rejeita uma obra"
)
async def moderate_work(
    work_id: str,
    action: str,  # approve, suspend, reject
    reason: Optional[str] = None,
    user: Optional[User] = Depends(get_current_user)
):
    """Modera uma obra"""
    if not user or Role.ADMIN not in user.roles:
        raise HTTPException(status_code=403, detail="Acesso de administrador necessário")
    
    valid_actions = ["approve", "suspend", "reject"]
    if action not in valid_actions:
        raise HTTPException(status_code=400, detail=f"Invalid action. Must be one of: {valid_actions}")
    
    work = await db.works.find_one({"id": work_id}, {"_id": 0})
    if not work:
        raise HTTPException(status_code=404, detail="Obra não encontrada")
    
    status_map = {
        "approve": "ACTIVE",
        "suspend": "DRAFT",  # Volta para rascunho
        "reject": "COMPLETED"  # Marca como encerrada
    }
    
    update_data = {
        "status": status_map[action],
        "moderation_action": action,
        "moderation_reason": reason,
        "moderated_by": user.id,
        "moderated_at": datetime.now(timezone.utc).isoformat()
    }
    
    await db.works.update_one({"id": work_id}, {"$set": update_data})
    
    return {"ok": True, "action": action, "new_status": status_map[action]}

@router.post(
    "/admin/users/{user_id}/moderate",
    tags=["Admin"],
    summary="Moderar Usuário",
    description="Bane, suspende ou ativa um usuário"
)
async def moderate_user(
    user_id: str,
    action: str,  # ban, suspend, activate
    reason: Optional[str] = None,
    admin_user: Optional[User] = Depends(get_current_user)
):
    """Modera um usuário"""
    if not admin_user or Role.ADMIN not in admin_user.roles:
        raise HTTPException(status_code=403, detail="Acesso de administrador necessário")
    
    valid_actions = ["ban", "suspend", "activate"]
    if action not in valid_actions:
        raise HTTPException(status_code=400, detail=f"Invalid action. Must be one of: {valid_actions}")
    
    target_user = await db.users.find_one({"id": user_id}, {"_id": 0})
    if not target_user:
        raise HTTPException(status_code=404, detail="Usuário não encontrado")
    
    status_map = {
        "ban": "banned",
        "suspend": "suspended",
        "activate": "active"
    }
    
    update_data = {
        "account_status": status_map[action],
        "moderation_action": action,
        "moderation_reason": reason,
        "moderated_by": admin_user.id,
        "moderated_at": datetime.now(timezone.utc).isoformat()
    }
    
    await db.users.update_one({"id": user_id}, {"$set": update_data})
    
    return {"ok": True, "action": action, "new_status": status_map[action]}

@router.get(
    "/admin/kyc/pending",
    tags=["Admin", "KYC"],
    summary="Listar KYC Pendentes",
    description="Lista usuários com KYC pendente de aprovação"
)
async def list_pending_kyc(
    skip: int = 0,
    limit: int = 20,
    user: Optional[User] = Depends(get_current_user)
):
    """Lista KYC pendentes de aprovação"""
    if not user or Role.ADMIN not in user.roles:
        raise HTTPException(status_code=403, detail="Acesso de administrador necessário")
    
    pending_users = await db.users.find(
        {"kyc_status": "pending_review"},
        {"_id": 0, "password_hash": 0}
    ).skip(skip).limit(limit).to_list(limit)
    
    total = await db.users.count_documents({"kyc_status": "pending_review"})
    
    return {
        "users": pending_users,
        "total": total
    }

@router.post(
    "/admin/kyc/{user_id}/review",
    tags=["Admin", "KYC"],
    summary="Revisar KYC",
    description="Aprova ou rejeita KYC de um usuário"
)
async def review_kyc(
    user_id: str,
    action: str,  # approve, reject
    reason: Optional[str] = None,
    admin_user: Optional[User] = Depends(get_current_user)
):
    """Revisa e aprova/rejeita KYC"""
    if not admin_user or Role.ADMIN not in admin_user.roles:
        raise HTTPException(status_code=403, detail="Acesso de administrador necessário")
    
    if action not in ["approve", "reject"]:
        raise HTTPException(status_code=400, detail="A ação deve ser 'approve' ou 'reject'")
    
    target_user = await db.users.find_one({"id": user_id}, {"_id": 0})
    if not target_user:
        raise HTTPException(status_code=404, detail="Usuário não encontrado")
    
    new_status = "approved" if action == "approve" else "rejected"
    
    update_data = {
        "kyc_status": new_status,
        "kyc_reviewed_by": admin_user.id,
        "kyc_reviewed_at": datetime.now(timezone.utc).isoformat(),
        "kyc_rejection_reason": reason if action == "reject" else None
    }
    
    await db.users.update_one({"id": user_id}, {"$set": update_data})
    
    return {"ok": True, "user_id": user_id, "new_kyc_status": new_status}

@router.get(
    "/admin/reports/financial",
    tags=["Admin", "Relatórios"],
    summary="Relatório Financeiro",
    description="Retorna relatório financeiro da plataforma"
)
async def get_financial_report(
    period: str = "month",  # week, month, year
    user: Optional[User] = Depends(get_current_user)
):
    """Gera relatório financeiro"""
    if not user or Role.ADMIN not in user.roles:
        raise HTTPException(status_code=403, detail="Acesso de administrador necessário")
    
    # Define period
    now = datetime.now(timezone.utc)
    start_date = now - timedelta(days=30)  # default: month
    if period == "week":
        start_date = now - timedelta(days=7)
    elif period == "year":
        start_date = now - timedelta(days=365)
    
    # Get donations in period
    pipeline = [
        {"$match": {"status": "PAID", "created_at": {"$gte": start_date.isoformat()}}},
        {"$group": {
            "_id": None,
            "total_donations": {"$sum": 1},
            "total_amount": {"$sum": "$valor_brl"},
            "total_fees": {"$sum": "$platform_fee_brl"}
        }}
    ]
    
    donations_stats = await db.pledges.aggregate(pipeline).to_list(1)
    donations = donations_stats[0] if donations_stats else {"total_donations": 0, "total_amount": 0, "total_fees": 0}
    
    # Get subscription revenue (from partners)
    subscriptions = await db.subscriptions.count_documents({"status": "active"})
    
    return {
        "period": period,
        "start_date": start_date.isoformat(),
        "end_date": now.isoformat(),
        "donations": {
            "count": donations.get("total_donations", 0),
            "total_brl": donations.get("total_amount", 0),
            "platform_fees_brl": donations.get("total_fees", 0)
        },
        "subscriptions": {
            "active_count": subscriptions
        }
    }


# ============== FOLLOW/FAVORITES SYSTEM ==============
@router.post(
    "/users/{author_id}/follow",
    tags=["Seguir", "Favoritos"],
    summary="Seguir um Autor",
    description="Permite que um usuário siga um autor para receber notificações de novas obras"
)
async def follow_author(
    author_id: str,
    background_tasks: BackgroundTasks,
    user: Optional[User] = Depends(get_current_user)
):
    """Seguir um autor"""
    if not user:
        raise HTTPException(status_code=401, detail="Não autorizado")
    
    # Verificar se o autor existe e é realmente um autor
    author = await db.users.find_one({"id": author_id}, {"_id": 0})
    if not author:
        raise HTTPException(status_code=404, detail="Autor não encontrado")
    
    if "AUTHOR" not in author.get("roles", []):
        raise HTTPException(status_code=400, detail="O usuário não é um autor")
    
    # Não pode seguir a si mesmo
    if author_id == user.id:
        raise HTTPException(status_code=400, detail="Você não pode seguir a si mesmo")
    
    # Verificar se já segue
    existing = await db.follows.find_one({
        "follower_id": user.id,
        "followed_id": author_id
    })
    
    if existing:
        return {"ok": True, "message": "Already following", "following": True}
    
    # Criar follow
    follow = Follow(follower_id=user.id, followed_id=author_id)
    doc = serialize_datetime(follow.model_dump())
    await db.follows.insert_one(doc)
    
    # Atualizar contador de seguidores do autor
    await db.users.update_one(
        {"id": author_id},
        {"$inc": {"followers_count": 1}}
    )
    
    # Atualizar contador de seguindo do usuário
    await db.users.update_one(
        {"id": user.id},
        {"$inc": {"following_count": 1}}
    )
    
    # Notificar o autor que ganhou um novo seguidor
    await notify_new_follower(author_id, user.id)
    
    return {"ok": True, "message": "Now following", "following": True}

@router.delete(
    "/users/{author_id}/follow",
    tags=["Seguir", "Favoritos"],
    summary="Deixar de Seguir um Autor"
)
async def unfollow_author(
    author_id: str,
    user: Optional[User] = Depends(get_current_user)
):
    """Deixar de seguir um autor"""
    if not user:
        raise HTTPException(status_code=401, detail="Não autorizado")
    
    result = await db.follows.delete_one({
        "follower_id": user.id,
        "followed_id": author_id
    })
    
    if result.deleted_count > 0:
        # Atualizar contadores
        await db.users.update_one(
            {"id": author_id},
            {"$inc": {"followers_count": -1}}
        )
        await db.users.update_one(
            {"id": user.id},
            {"$inc": {"following_count": -1}}
        )
        return {"ok": True, "message": "Unfollowed", "following": False}
    
    return {"ok": True, "message": "Was not following", "following": False}

@router.get(
    "/users/{author_id}/follow/status",
    tags=["Seguir", "Favoritos"],
    summary="Verificar se está Seguindo"
)
async def check_follow_status(
    author_id: str,
    user: Optional[User] = Depends(get_current_user)
):
    """Verifica se o usuário atual está seguindo o autor"""
    if not user:
        return {"following": False}
    
    existing = await db.follows.find_one({
        "follower_id": user.id,
        "followed_id": author_id
    })
    
    return {"following": existing is not None}

@router.get(
    "/users/{author_id}/followers",
    tags=["Seguir", "Favoritos"],
    summary="Listar Seguidores de um Autor"
)
async def get_followers(
    author_id: str,
    skip: int = 0,
    limit: int = 20
):
    """Lista os seguidores de um autor"""
    follows = await db.follows.find(
        {"followed_id": author_id},
        {"_id": 0}
    ).skip(skip).limit(limit).to_list(limit)
    
    # Enriquecer com dados dos seguidores
    followers = []
    for f in follows:
        user_doc = await db.users.find_one(
            {"id": f["follower_id"]},
            {"_id": 0, "email": 1, "name": 1, "reputation_level": 1}
        )
        if user_doc:
            followers.append({
                "user_id": f["follower_id"],
                "email": user_doc.get("email"),
                "name": user_doc.get("name"),
                "reputation_level": user_doc.get("reputation_level", "standard"),
                "followed_at": f.get("created_at")
            })
    
    total = await db.follows.count_documents({"followed_id": author_id})
    
    return {"followers": followers, "total": total}

@router.get(
    "/users/me/following",
    tags=["Seguir", "Favoritos"],
    summary="Listar Autores que Sigo"
)
async def get_following(
    skip: int = 0,
    limit: int = 20,
    user: Optional[User] = Depends(get_current_user)
):
    """Lista os autores que o usuário atual segue"""
    if not user:
        raise HTTPException(status_code=401, detail="Não autorizado")
    
    follows = await db.follows.find(
        {"follower_id": user.id},
        {"_id": 0}
    ).skip(skip).limit(limit).to_list(limit)
    
    # Enriquecer com dados dos autores
    following = []
    for f in follows:
        author_doc = await db.users.find_one(
            {"id": f["followed_id"]},
            {"_id": 0, "email": 1, "name": 1, "followers_count": 1}
        )
        if author_doc:
            # Contar obras do autor
            works_count = await db.works.count_documents({"author_id": f["followed_id"]})
            following.append({
                "author_id": f["followed_id"],
                "email": author_doc.get("email"),
                "name": author_doc.get("name"),
                "followers_count": author_doc.get("followers_count", 0),
                "works_count": works_count,
                "followed_at": f.get("created_at")
            })
    
    total = await db.follows.count_documents({"follower_id": user.id})
    
    return {"following": following, "total": total}

# Função auxiliar para notificar seguidores sobre nova obra
async def notify_followers_new_work(author_id: str, work_id: str, work_title: str):
    """Notifica todos os seguidores quando um autor publica uma nova obra"""
    followers = await db.follows.find(
        {"followed_id": author_id},
        {"_id": 0, "follower_id": 1}
    ).to_list(1000)
    
    author = await db.users.find_one({"id": author_id}, {"_id": 0, "email": 1, "name": 1})
    author_name = author.get("name") or author.get("email", "").split("@")[0] if author else "Um autor"
    
    for follow in followers:
        # Criar notificação in-app
        await create_notification(
            follow["follower_id"],
            "new_work",
            f"Nova obra de {author_name}!",
            f'"{work_title}" foi publicada',
            f"/works/{work_id}"
        )
        
        # Enviar email (se preferências permitirem)
        follower = await db.users.find_one({"id": follow["follower_id"]}, {"_id": 0})
        if follower:
            email_prefs = follower.get("email_preferences", {})
            if email_prefs.get("email_new_work", True):
                await email_service.send_email(
                    follower.get("email"),
                    f"🆕 Nova obra: {work_title}",
                    email_service.get_base_template(f"""
                        <h2 style="color: #1f2937;">Nova obra disponível!</h2>
                        <p><strong>{author_name}</strong> publicou uma nova obra:</p>
                        <div style="background: #f3f4f6; padding: 20px; border-radius: 8px; margin: 20px 0;">
                            <h3 style="color: #7c3aed; margin: 0;">{work_title}</h3>
                        </div>
                        <a href="https://mecenas.app/works/{work_id}" 
                           style="display: inline-block; background: linear-gradient(135deg, #7c3aed, #2563eb); 
                                  color: white; padding: 12px 30px; text-decoration: none; border-radius: 6px;">
                            Ver Obra
                        </a>
                    """, "Nova Obra")
                )


# ============== AUTHOR METRICS/ANALYTICS ENDPOINTS ==============
def _calculate_summary(pledges: list, campaigns: list) -> dict:
    """Sumário agregado de doações e campanhas."""
    total_raised_brl = sum(p.get("valor_brl", 0) for p in pledges)
    total_donors = len({p.get("user_id") for p in pledges if p.get("user_id")})
    total_donations = len(pledges)
    active_campaigns = sum(1 for c in campaigns if c.get("status") == "ACTIVE")
    completed_campaigns = sum(1 for c in campaigns if c.get("status") in ("COMPLETED", "FINISHED", "ENDED"))
    avg = round(total_raised_brl / total_donations) if total_donations else 0
    return {
        "total_raised_brl": total_raised_brl,
        "total_donors": total_donors,
        "total_donations": total_donations,
        "active_campaigns": active_campaigns,
        "completed_campaigns": completed_campaigns,
        "average_donation_brl": avg,
    }


def _build_timeline(pledges: list) -> list:
    """Constrói timeline diária ordenada de doações."""
    by_date: Dict[str, Dict[str, int]] = {}
    for p in pledges:
        created = p.get("created_at")
        if not created:
            continue
        date_str = created[:10] if isinstance(created, str) else created.date().isoformat()
        entry = by_date.setdefault(date_str, {"amount_brl": 0, "count": 0})
        entry["amount_brl"] += p.get("valor_brl", 0)
        entry["count"] += 1
    return [{"date": d, **v} for d, v in sorted(by_date.items())]


async def _get_top_donors(pledges: list, limit: int = 10) -> list:
    """Top apoiadores por valor doado."""
    by_user: Dict[str, Dict[str, Any]] = {}
    for p in pledges:
        uid = p.get("user_id")
        if not uid:
            continue
        entry = by_user.setdefault(uid, {"user_id": uid, "total_brl": 0, "count": 0})
        entry["total_brl"] += p.get("valor_brl", 0)
        entry["count"] += 1
    
    top = sorted(by_user.values(), key=lambda x: x["total_brl"], reverse=True)[:limit]
    for donor in top:
        user_doc = await db.users.find_one(
            {"id": donor["user_id"]},
            {"_id": 0, "name": 1, "email": 1, "reputation_level": 1}
        )
        if user_doc:
            donor["name"] = user_doc.get("name")
            donor["email"] = user_doc.get("email")
            donor["reputation_level"] = user_doc.get("reputation_level", "standard")
    return top


def _aggregate_by_campaign(campaigns: list, pledges: list, works: list) -> list:
    """Métricas por campanha."""
    works_by_id = {w["id"]: w for w in works}
    result = []
    for c in campaigns:
        cid = c.get("id")
        c_pledges = [p for p in pledges if p.get("campaign_id") == cid]
        raised = sum(p.get("valor_brl", 0) for p in c_pledges)
        donors = len({p.get("user_id") for p in c_pledges if p.get("user_id")})
        meta = c.get("meta_brl", 0)
        progress = round(raised / meta * 100, 1) if meta else 0
        work = works_by_id.get(c.get("work_id"), {})
        result.append({
            "campaign_id": cid,
            "work_title": work.get("titulo", "Campanha"),
            "status": c.get("status", "UNKNOWN"),
            "meta_brl": meta,
            "raised_brl": raised,
            "donors_count": donors,
            "progress_percent": progress,
        })
    result.sort(key=lambda x: x["raised_brl"], reverse=True)
    return result


def _aggregate_by_category(works: list, campaigns: list, pledges: list) -> list:
    """Agrega métricas por categoria cultural."""
    pledges_by_campaign: Dict[str, int] = {}
    for p in pledges:
        cid = p.get("campaign_id")
        if cid:
            pledges_by_campaign[cid] = pledges_by_campaign.get(cid, 0) + p.get("valor_brl", 0)
    
    raised_by_work: Dict[str, int] = {}
    for c in campaigns:
        wid = c.get("work_id")
        if wid:
            raised_by_work[wid] = raised_by_work.get(wid, 0) + pledges_by_campaign.get(c.get("id"), 0)
    
    by_cat: Dict[str, Dict[str, Any]] = {}
    for w in works:
        cat_key = w.get("categoria")
        if not cat_key:
            continue
        cat_name = CATEGORIES.get(cat_key, {}).get("name", cat_key)
        entry = by_cat.setdefault(cat_name, {"category": cat_name, "works_count": 0, "raised_brl": 0})
        entry["works_count"] += 1
        entry["raised_brl"] += raised_by_work.get(w.get("id"), 0)
    return sorted(by_cat.values(), key=lambda x: x["raised_brl"], reverse=True)


@router.get(
    "/author/metrics",
    tags=["Autor", "Métricas"],
    summary="Métricas do Autor",
    description="""
    Retorna métricas e analytics para o dashboard do autor.
    
    **Inclui:**
    - Total arrecadado
    - Número de doadores
    - Campanhas ativas/concluídas
    - Evolução temporal de doações
    - Top apoiadores
    """
)
async def get_author_metrics(
    period: str = "month",  # week, month, year, all
    user: Optional[User] = Depends(get_current_user)
):
    """Retorna métricas do autor"""
    if not user:
        raise HTTPException(status_code=401, detail="Não autorizado")
    if Role.AUTHOR not in user.roles:
        raise HTTPException(status_code=403, detail="Apenas autores podem acessar métricas")
    
    works = await db.works.find({"author_id": user.id}, {"_id": 0}).to_list(100)
    work_ids = [w["id"] for w in works]
    
    if not work_ids:
        return {"summary": {"total_raised_brl": 0, "total_donors": 0, "total_donations": 0, "active_campaigns": 0, "completed_campaigns": 0, "average_donation_brl": 0}, "timeline": [], "top_donors": [], "by_campaign": [], "by_category": []}
    
    campaigns = await db.campaigns.find({"work_id": {"$in": work_ids}}, {"_id": 0}).to_list(100)
    campaign_ids = [c["id"] for c in campaigns]
    
    pledges = await db.pledges.find({"campaign_id": {"$in": campaign_ids}, "status": "PAID"}, {"_id": 0}).to_list(1000)
    
    summary = _calculate_summary(pledges, campaigns)
    timeline = _build_timeline(pledges)
    top_donors = await _get_top_donors(pledges)
    by_campaign = _aggregate_by_campaign(campaigns, pledges, works)
    by_category = _aggregate_by_category(works, campaigns, pledges)
    
    return {
        "summary": summary,
        "timeline": timeline[-30:],
        "top_donors": top_donors,
        "by_campaign": by_campaign,
        "by_category": by_category
    }

@router.get(
    "/works/{work_id}/metrics",
    tags=["Obras", "Métricas"],
    summary="Métricas de uma Obra",
    description="Retorna métricas específicas de uma obra"
)
async def get_work_metrics(
    work_id: str,
    user: Optional[User] = Depends(get_current_user)
):
    """Retorna métricas de uma obra específica"""
    work = await db.works.find_one({"id": work_id}, {"_id": 0})
    if not work:
        raise HTTPException(status_code=404, detail="Obra não encontrada")
    
    # Verificar se é o autor
    if user and work.get("author_id") != user.id:
        # Retornar apenas métricas públicas
        pass
    
    # Buscar campanha da obra
    campaign = await db.campaigns.find_one({"work_id": work_id}, {"_id": 0})
    
    if not campaign:
        return {
            "work_id": work_id,
            "has_campaign": False,
            "metrics": None
        }
    
    # Buscar doações
    pledges = await db.pledges.find({
        "campaign_id": campaign["id"],
        "status": "PAID"
    }, {"_id": 0}).to_list(500)
    
    total_raised = sum(p.get("valor_brl", 0) for p in pledges)
    unique_donors = len(set(p.get("user_id") for p in pledges))
    
    # Calcular progresso
    meta = campaign.get("meta_brl", 1)
    progress = round(total_raised / meta * 100, 1) if meta else 0
    
    # Dias restantes
    deadline = campaign.get("deadline_at")
    if isinstance(deadline, str):
        deadline = datetime.fromisoformat(deadline.replace('Z', '+00:00'))
    days_remaining = (deadline - datetime.now(timezone.utc)).days if deadline else 0
    
    return {
        "work_id": work_id,
        "has_campaign": True,
        "metrics": {
            "total_raised_brl": total_raised,
            "meta_brl": meta,
            "progress_percent": progress,
            "donors_count": unique_donors,
            "donations_count": len(pledges),
            "days_remaining": max(0, days_remaining),
            "average_donation_brl": total_raised // len(pledges) if pledges else 0,
            "perks": campaign.get("perks", [])
        }
    }


# ============== AUTHOR REPORTS ==============

@router.get("/author/reports", tags=["Relatorios"])
async def get_author_reports(user: Optional[User] = Depends(get_current_user)):
    """Relatório analítico para autores"""
    if not user:
        raise HTTPException(status_code=401, detail="Login necessário")
    if "AUTHOR" not in (user.roles or []):
        raise HTTPException(status_code=403, detail="Apenas autores")
    
    works = await db.works.find({"author_id": user.id}, {"_id": 0}).to_list(100)
    work_ids = [w["id"] for w in works]
    
    campaigns = await db.campaigns.find({"work_id": {"$in": work_ids}}, {"_id": 0}).to_list(100)
    
    total_raised = sum(c.get("raised_brl", 0) for c in campaigns)
    total_goal = sum(c.get("meta_brl", 0) for c in campaigns)
    active_campaigns = [c for c in campaigns if c.get("status") == "ACTIVE"]
    completed_campaigns = [c for c in campaigns if c.get("status") == "COMPLETED"]
    
    # Pledges por campanha
    campaign_ids = [c["id"] for c in campaigns]
    pledges = await db.pledges.find({"campaign_id": {"$in": campaign_ids}}, {"_id": 0}).to_list(1000)
    unique_backers = len(set(p.get("user_id") for p in pledges if p.get("user_id")))
    
    # Followers
    followers_count = await db.follows.count_documents({"followed_id": user.id})
    
    # Comments on works
    total_comments = await db.comments.count_documents({"work_id": {"$in": work_ids}, "deleted": {"$ne": True}})
    
    # Campaign details
    campaign_details = []
    for c in campaigns:
        c_pledges = [p for p in pledges if p.get("campaign_id") == c["id"]]
        work = next((w for w in works if w["id"] == c.get("work_id")), {})
        campaign_details.append({
            "id": c["id"],
            "work_title": work.get("titulo", "—"),
            "status": c.get("status", "UNKNOWN"),
            "goal": c.get("meta_brl", 0),
            "raised": c.get("raised_brl", 0),
            "backers": len(set(p.get("user_id") for p in c_pledges if p.get("user_id"))),
            "progress": round((c.get("raised_brl", 0) / c.get("meta_brl", 1)) * 100, 1) if c.get("meta_brl") else 0,
            "deadline": c.get("deadline_at"),
            "created_at": c.get("created_at")
        })
    
    # Monthly pledges (last 6 months)
    monthly = {}
    for p in pledges:
        created = p.get("created_at", "")
        if isinstance(created, str) and len(created) >= 7:
            month_key = created[:7]
            monthly[month_key] = monthly.get(month_key, 0) + p.get("valor_brl", 0)
    
    return {
        "summary": {
            "total_works": len(works),
            "total_campaigns": len(campaigns),
            "active_campaigns": len(active_campaigns),
            "completed_campaigns": len(completed_campaigns),
            "total_raised": total_raised,
            "total_goal": total_goal,
            "overall_progress": round((total_raised / total_goal * 100), 1) if total_goal else 0,
            "unique_backers": unique_backers,
            "followers": followers_count,
            "total_comments": total_comments,
            "total_pledges": len(pledges)
        },
        "campaigns": campaign_details,
        "monthly_revenue": [{"month": k, "amount": v} for k, v in sorted(monthly.items())]
    }


