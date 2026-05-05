"""Authentication routes: Health, OAuth2, Google OAuth"""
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
import httpx

logger = logging.getLogger(__name__)
stripe.api_key = os.environ.get('STRIPE_SECRET_KEY')

router = APIRouter()

# ============== HEALTH CHECK ==============
@router.get(
    "/health",
    tags=["Sistema"],
    summary="Health Check",
    description="Verifica se a API está operacional",
    responses={
        200: {
            "description": "API funcionando corretamente",
            "content": {
                "application/json": {
                    "example": {"status": "ok", "service": "mecenas-api"}
                }
            }
        }
    }
)
async def health_check():
    """Verifica o status da API"""
    return {"status": "ok", "service": "mecenas-api"}

# ============== OAUTH2 AUTHENTICATION ==============
@router.post(
    "/auth/register",
    tags=["Autenticação"],
    summary="Registrar Novo Usuário",
    description="""
    Cria uma nova conta de usuário com email e senha.
    
    **Roles disponíveis no registro**:
    - READER (padrão)
    - AUTHOR
    - PARTNER
    
    Após o registro, use `/auth/login` para obter tokens de acesso.
    """,
    response_model=Token,
    responses={
        200: {"description": "Usuário criado e tokens gerados"},
        400: {"description": "Email já cadastrado"}
    }
)
async def register(user_data: UserRegister):
    """Registra um novo usuário e retorna tokens JWT"""
    # Check if user exists
    existing = await db.users.find_one({"email": user_data.email})
    if existing:
        raise HTTPException(status_code=400, detail="E-mail já cadastrado")
    
    # Create user with hashed password
    hashed_password = get_password_hash(user_data.password)
    user = User(
        email=user_data.email,
        roles=[Role(user_data.role)]
    )
    
    user_doc = user.model_dump()
    user_doc["password_hash"] = hashed_password
    user_doc = serialize_datetime(user_doc)
    await db.users.insert_one(user_doc)
    
    # Registra referral se veio via link
    if user_data.referral_code:
        try:
            from routes.referrals import register_referral_on_signup
            await register_referral_on_signup(
                referred_user_id=user.id,
                referral_code=user_data.referral_code,
                source_handle=user_data.source_handle,
            )
        except Exception as e:
            logger.warning(f"Failed to register referral: {e}")
    
    # Generate tokens
    access_token = create_access_token(
        data={"sub": user.email, "roles": [r.value for r in user.roles]}
    )
    refresh_token = create_refresh_token(
        data={"sub": user.email}
    )
    
    return Token(access_token=access_token, refresh_token=refresh_token)

@router.post(
    "/auth/login",
    tags=["Autenticação"],
    summary="Login (OAuth2)",
    description="""
    Faz login com email e senha, retorna tokens JWT.
    
    **Tokens retornados**:
    - `access_token`: Token de acesso (válido por 30 minutos)
    - `refresh_token`: Token de atualização (válido por 7 dias)
    
    Use o access_token no header: `Authorization: Bearer <token>`
    """,
    response_model=Token,
    responses={
        200: {"description": "Login bem-sucedido"},
        401: {"description": "Credenciais inválidas"}
    }
)
async def login(form_data: OAuth2PasswordRequestForm = Depends()):
    """Autentica usuário e retorna tokens JWT"""
    # Find user
    user_doc = await db.users.find_one({"email": form_data.username}, {"_id": 0})
    if not user_doc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="E-mail ou senha incorretos",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    # Verify password
    if not verify_password(form_data.password, user_doc.get("password_hash", "")):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="E-mail ou senha incorretos",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    # Generate tokens
    access_token = create_access_token(
        data={"sub": user_doc["email"], "roles": user_doc.get("roles", [])}
    )
    refresh_token = create_refresh_token(
        data={"sub": user_doc["email"]}
    )
    
    return Token(access_token=access_token, refresh_token=refresh_token)

@router.post(
    "/auth/refresh",
    tags=["Autenticação"],
    summary="Renovar Access Token",
    description="""
    Usa o refresh_token para obter um novo access_token.
    
    Útil quando o access_token expira (após 30 minutos).
    """,
    response_model=Token,
    responses={
        200: {"description": "Tokens renovados"},
        401: {"description": "Refresh token inválido ou expirado"}
    }
)
async def refresh_token(refresh_token: str):
    """Renova o access token usando o refresh token"""
    try:
        token_data = decode_token(refresh_token)
        
        # Get updated user roles
        user_doc = await db.users.find_one({"email": token_data.email}, {"_id": 0})
        if not user_doc:
            raise HTTPException(status_code=401, detail="Usuário não encontrado")
        
        # Generate new tokens
        access_token = create_access_token(
            data={"sub": token_data.email, "roles": user_doc.get("roles", [])}
        )
        new_refresh_token = create_refresh_token(
            data={"sub": token_data.email}
        )
        
        return Token(access_token=access_token, refresh_token=new_refresh_token)
    except HTTPException:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token de atualização inválido",
            headers={"WWW-Authenticate": "Bearer"},
        )

@router.get(
    "/auth/me",
    tags=["Autenticação"],
    summary="Obter Usuário Atual",
    description="Retorna informações do usuário autenticado pelo token JWT",
    responses={
        200: {
            "description": "Dados do usuário",
            "content": {
                "application/json": {
                    "example": {
                        "email": "usuario@mecenas.app",
                        "roles": ["READER", "AUTHOR"]
                    }
                }
            }
        },
        401: {"description": "Não autenticado"}
    }
)
async def get_me(current_user: TokenData = Depends(get_current_user_oauth2)):
    """Retorna os dados do usuário autenticado"""
    user_doc = await db.users.find_one({"email": current_user.email}, {"_id": 0, "password_hash": 0})
    if not user_doc:
        raise HTTPException(status_code=404, detail="Usuário não encontrado")
    
    return deserialize_datetime(user_doc, ['created_at'])

# ============== GOOGLE OAUTH (Emergent Auth) ==============
import httpx

@router.post(
    "/auth/google/session",
    tags=["Autenticação", "OAuth"],
    summary="Processar Sessão Google OAuth",
    description="""
    Processa o session_id recebido do Emergent Auth após login com Google.
    
    **Fluxo:**
    1. Frontend redireciona para `https://auth.emergentagent.com/?redirect={redirect_url}`
    2. Usuário faz login com Google
    3. Emergent Auth redireciona para `{redirect_url}#session_id={session_id}`
    4. Frontend captura session_id e chama este endpoint
    5. Backend valida com Emergent Auth e cria/atualiza usuário
    """
)
async def process_google_session(
    session_id: str,
    background_tasks: BackgroundTasks
):
    """Processa sessão do Google OAuth via Emergent Auth"""
    
    # REMINDER: DO NOT HARDCODE THE URL, OR ADD ANY FALLBACKS OR REDIRECT URLS, THIS BREAKS THE AUTH
    
    try:
        # Validar session_id com Emergent Auth
        async with httpx.AsyncClient() as client:
            response = await client.get(
                "https://demobackend.emergentagent.com/auth/v1/env/oauth/session-data",
                headers={"X-Session-ID": session_id}
            )
            
            if response.status_code != 200:
                raise HTTPException(status_code=401, detail="Sessão inválida")
            
            session_data = response.json()
    except httpx.RequestError as e:
        logger.error(f"Error validating Google session: {e}")
        raise HTTPException(status_code=500, detail="Erro ao validar sessão")
    
    email = session_data.get("email")
    name = session_data.get("name", "")
    picture = session_data.get("picture", "")
    session_token = session_data.get("session_token")
    
    if not email:
        raise HTTPException(status_code=400, detail="E-mail não encontrado na sessão")
    
    # Verificar se usuário já existe
    existing_user = await db.users.find_one({"email": email}, {"_id": 0})
    
    if existing_user:
        # Atualizar dados do usuário
        await db.users.update_one(
            {"email": email},
            {"$set": {
                "name": name,
                "picture": picture,
                "google_id": session_data.get("id"),
                "last_login_at": datetime.now(timezone.utc).isoformat()
            }}
        )
        user_id = existing_user["id"]
        roles = existing_user.get("roles", ["READER"])
        
        # Enviar email de boas vindas se primeiro login social
        if not existing_user.get("google_id"):
            background_tasks.add_task(email_service.send_welcome_email, email, name or email.split('@')[0])
    else:
        # Criar novo usuário
        user_id = str(uuid.uuid4())
        new_user = {
            "id": user_id,
            "email": email,
            "name": name,
            "picture": picture,
            "google_id": session_data.get("id"),
            "roles": ["READER"],
            "kyc_status": "pending",
            "reputation_level": "standard",
            "plan_type": "free",
            "created_at": datetime.now(timezone.utc).isoformat(),
            "last_login_at": datetime.now(timezone.utc).isoformat()
        }
        await db.users.insert_one(new_user)
        roles = ["READER"]
        
        # Enviar email de boas vindas
        background_tasks.add_task(email_service.send_welcome_email, email, name or email.split('@')[0])
    
    # Salvar sessão do Google
    session_expires_at = datetime.now(timezone.utc) + timedelta(days=7)
    await db.user_sessions.update_one(
        {"user_id": user_id},
        {"$set": {
            "user_id": user_id,
            "session_token": session_token,
            "expires_at": session_expires_at.isoformat(),
            "created_at": datetime.now(timezone.utc).isoformat()
        }},
        upsert=True
    )
    
    # Gerar JWT tokens para compatibilidade com sistema existente
    access_token = create_access_token(data={"sub": email, "roles": roles})
    refresh_token_value = create_refresh_token(data={"sub": email})
    
    return {
        "access_token": access_token,
        "refresh_token": refresh_token_value,
        "token_type": "bearer",
        "session_token": session_token,
        "user": {
            "id": user_id,
            "email": email,
            "name": name,
            "picture": picture,
            "roles": roles
        }
    }

@router.get(
    "/auth/google/me",
    tags=["Autenticação", "OAuth"],
    summary="Obter Usuário pela Sessão Google",
    description="Retorna dados do usuário usando o session_token do Google OAuth"
)
async def get_google_user(session_token: str = Header(None, alias="X-Session-Token")):
    """Retorna usuário pela sessão Google"""
    
    if not session_token:
        raise HTTPException(status_code=401, detail="Token de sessão obrigatório")
    
    # Buscar sessão
    session_doc = await db.user_sessions.find_one(
        {"session_token": session_token},
        {"_id": 0}
    )
    
    if not session_doc:
        raise HTTPException(status_code=401, detail="Sessão inválida")
    
    # Verificar expiração
    expires_at = session_doc.get("expires_at")
    if isinstance(expires_at, str):
        expires_at = datetime.fromisoformat(expires_at)
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    if expires_at < datetime.now(timezone.utc):
        raise HTTPException(status_code=401, detail="Sessão expirada")
    
    # Buscar usuário
    user_doc = await db.users.find_one(
        {"id": session_doc["user_id"]},
        {"_id": 0, "password_hash": 0}
    )
    
    if not user_doc:
        raise HTTPException(status_code=404, detail="Usuário não encontrado")
    
    return deserialize_datetime(user_doc, ['created_at', 'last_login_at'])

@router.post(
    "/auth/google/logout",
    tags=["Autenticação", "OAuth"],
    summary="Logout Google OAuth",
    description="Invalida a sessão do Google OAuth"
)
async def google_logout(session_token: str = Header(None, alias="X-Session-Token")):
    """Invalida sessão Google"""
    
    if not session_token:
        raise HTTPException(status_code=401, detail="Token de sessão obrigatório")
    
    # Deletar sessão
    result = await db.user_sessions.delete_one({"session_token": session_token})
    
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Sessão não encontrada")
    
    return {"ok": True, "message": "Logged out successfully"}


