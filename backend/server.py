from fastapi import FastAPI, APIRouter, HTTPException, Header, Depends, status, Request, UploadFile, File
from fastapi.responses import FileResponse
from fastapi.security import OAuth2PasswordRequestForm
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field, ConfigDict
from typing import List, Optional, Dict, Any
import uuid
from datetime import datetime, timezone, timedelta
from enum import Enum
import stripe
from auth import (
    Token, UserRegister, UserLogin, TokenData,
    get_password_hash, verify_password,
    create_access_token, create_refresh_token, decode_token,
    get_current_user_oauth2, get_current_user_optional,
    oauth2_scheme
)

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ.get('MONGO_URL', 'mongodb://localhost:27017')
client = AsyncIOMotorClient(mongo_url)
db = client.get_database(os.environ.get('DB_NAME', 'mecenas'))

# Stripe configuration
stripe.api_key = os.environ.get('STRIPE_SECRET_KEY', 'sk_test_xxx')

# Create the main app with enhanced OpenAPI config
app = FastAPI(
    title="Mecenas API",
    version="1.0.0",
    description="""
## 🎭 Mecenas - Plataforma de Financiamento Coletivo Cultural

API REST para conectar artistas e criadores com apoiadores e parceiros.

### Funcionalidades Principais:

* **Obras**: Criação e gestão de projetos culturais
* **Campanhas**: Financiamento coletivo com metas e prazos
* **Doações**: Sistema de apoio via Stripe
* **Ofertas**: Parceiros podem fazer propostas comerciais para autores
* **Assinaturas**: Planos para parceiros acessarem recursos premium

### Autenticação (Dev Mode)

Use o header `X-Dev-Email` com qualquer email para autenticar.
Para promover usuário a AUTHOR ou PARTNER, use `/api/users/promote`.

### Roles Disponíveis:

* **READER**: Pode doar e navegar campanhas
* **AUTHOR**: Pode criar obras e campanhas
* **PARTNER**: Pode fazer ofertas e assinar planos
* **ADMIN**: Acesso total
    """,
    contact={
        "name": "Mecenas Support",
        "email": "support@mecenas.app",
    },
    license_info={
        "name": "MIT",
    },
)
api_router = APIRouter(prefix="/api", tags=["API"])

# ============== ENUMS ==============
class Role(str, Enum):
    READER = "READER"
    AUTHOR = "AUTHOR"
    PARTNER = "PARTNER"
    ADMIN = "ADMIN"

class WorkStatus(str, Enum):
    DRAFT = "DRAFT"
    ACTIVE = "ACTIVE"
    COMPLETED = "COMPLETED"

class CampaignStatus(str, Enum):
    DRAFT = "DRAFT"
    ACTIVE = "ACTIVE"
    FUNDED = "FUNDED"
    FAILED = "FAILED"

class OfferStatus(str, Enum):
    DRAFT = "DRAFT"
    SENT = "SENT"
    ACCEPTED = "ACCEPTED"
    REJECTED = "REJECTED"

# ============== MODELS ==============
class User(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    email: str
    roles: List[Role] = [Role.READER]
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class Work(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    author_id: str
    titulo: str
    categoria: str
    descricao: str
    status: WorkStatus = WorkStatus.ACTIVE
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class Campaign(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    work_id: str
    meta_brl: int  # em centavos
    min_pledge_brl: int = 50000  # R$ 500 em centavos
    raised_brl: int = 0
    deadline_at: datetime
    status: CampaignStatus = CampaignStatus.ACTIVE
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class Pledge(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    campaign_id: str
    user_id: str
    valor_brl: int  # em centavos
    status: str = "PENDING"  # PENDING, PAID, REFUNDED
    stripe_session_id: Optional[str] = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class Demo(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    work_id: str
    file_name: str
    file_path: str  # caminho local ou S3 URL
    file_type: str  # 'pdf', 'image', 'audio', 'video', 'text'
    mime_type: str
    file_size: int  # bytes
    is_public: bool = True
    allowed_users: List[str] = []  # lista de user_ids com acesso (se privado)
    access_expires_at: Optional[datetime] = None  # validade do acesso
    watermark_enabled: bool = True
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class ContractOffer(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    work_id: str
    partner_id: str
    author_id: str
    termos: Dict[str, Any] = {}
    status: OfferStatus = OfferStatus.DRAFT
    expira_em: datetime
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

# ============== REQUEST/RESPONSE MODELS ==============
class WorkCreate(BaseModel):
    titulo: str
    categoria: str
    descricao: str

class CampaignCreate(BaseModel):
    work_id: str
    meta_brl: int
    min_pledge_brl: int = 50000
    deadline_days: int = 30

class PledgeCheckoutRequest(BaseModel):
    amountBrl: int

class OfferCreate(BaseModel):
    workId: str
    termos: Dict[str, Any] = {}
    expiraEm: Optional[str] = None

class SubscriptionCheckoutRequest(BaseModel):
    plan: str

# ============== HELPER FUNCTIONS ==============
async def get_current_user(
    request: Request,
    x_dev_email: Optional[str] = Header(None, alias="X-Dev-Email")
) -> Optional[User]:
    """
    Get current user from either:
    1. OAuth2 JWT token (production) - Authorization: Bearer <token>
    2. X-Dev-Email header (development)
    
    OAuth2 takes precedence if both are provided.
    """
    # Try OAuth2 first (production mode)
    if request:
        authorization = request.headers.get("authorization")
        if authorization and isinstance(authorization, str) and authorization.startswith("Bearer "):
            token = authorization.replace("Bearer ", "")
            try:
                token_data = decode_token(token)
                user_doc = await db.users.find_one({"email": token_data.email}, {"_id": 0})
                if user_doc:
                    user_doc = deserialize_datetime(user_doc, ['created_at'])
                    # Create User object without password_hash
                    user_dict = {k: v for k, v in user_doc.items() if k != 'password_hash'}
                    return User(**user_dict)
            except HTTPException:
                # Token invalid, continue to dev mode fallback
                pass
            except Exception as e:
                logger.error(f"Error decoding token: {str(e)}")
                pass
    
    # Fallback to dev mode (X-Dev-Email header)
    if not x_dev_email:
        return None
    
    user_doc = await db.users.find_one({"email": x_dev_email}, {"_id": 0})
    if user_doc:
        user_doc = deserialize_datetime(user_doc, ['created_at'])
        # Remove password_hash if exists
        user_dict = {k: v for k, v in user_doc.items() if k != 'password_hash'}
        return User(**user_dict)
    
    # Create new user in dev mode
    new_user = User(email=x_dev_email)
    doc = new_user.model_dump()
    doc['created_at'] = doc['created_at'].isoformat()
    await db.users.insert_one(doc)
    return new_user

def serialize_datetime(doc: dict) -> dict:
    """Convert datetime objects to ISO strings for MongoDB"""
    for key, value in doc.items():
        if isinstance(value, datetime):
            doc[key] = value.isoformat()
    return doc

def deserialize_datetime(doc: dict, fields: List[str]) -> dict:
    """Convert ISO strings back to datetime objects"""
    for field in fields:
        if field in doc and isinstance(doc[field], str):
            doc[field] = datetime.fromisoformat(doc[field])
    return doc

# ============== HEALTH CHECK ==============
@api_router.get(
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
@api_router.post(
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
        raise HTTPException(status_code=400, detail="Email already registered")
    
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
    
    # Generate tokens
    access_token = create_access_token(
        data={"sub": user.email, "roles": [r.value for r in user.roles]}
    )
    refresh_token = create_refresh_token(
        data={"sub": user.email}
    )
    
    return Token(access_token=access_token, refresh_token=refresh_token)

@api_router.post(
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
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    # Verify password
    if not verify_password(form_data.password, user_doc.get("password_hash", "")):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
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

@api_router.post(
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
            raise HTTPException(status_code=401, detail="User not found")
        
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
            detail="Invalid refresh token",
            headers={"WWW-Authenticate": "Bearer"},
        )

@api_router.get(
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
        raise HTTPException(status_code=404, detail="User not found")
    
    return deserialize_datetime(user_doc, ['created_at'])

# ============== USER MANAGEMENT (DEV) ==============
@api_router.post(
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
        raise HTTPException(status_code=404, detail="User not found")
    
    current_roles = user_doc.get("roles", [])
    if role not in current_roles:
        current_roles.append(role)
    
    await db.users.update_one(
        {"email": email},
        {"$set": {"roles": current_roles}}
    )
    return {"ok": True, "roles": current_roles}

# ============== WORKS ENDPOINTS ==============
@api_router.post(
    "/works",
    tags=["Obras"],
    summary="Criar Nova Obra",
    description="""
    Cria uma nova obra cultural.
    
    **Requer**: Role AUTHOR
    
    Após criar a obra, você pode criar uma campanha de financiamento usando `/api/campaigns`.
    """,
    responses={
        200: {
            "description": "Obra criada com sucesso",
            "content": {
                "application/json": {
                    "example": {"id": "uuid-123", "message": "Work created successfully"}
                }
            }
        },
        401: {"description": "Não autenticado"},
        403: {"description": "Apenas autores podem criar obras"}
    }
)
async def create_work(work_data: WorkCreate, user: Optional[User] = Depends(get_current_user)):
    """Cria uma nova obra cultural (literatura, música, arte, etc)"""
    if not user:
        raise HTTPException(status_code=401, detail="Unauthorized")
    
    if Role.AUTHOR not in user.roles:
        raise HTTPException(status_code=403, detail="Only authors can create works")
    
    work = Work(
        author_id=user.id,
        titulo=work_data.titulo,
        categoria=work_data.categoria,
        descricao=work_data.descricao
    )
    
    doc = serialize_datetime(work.model_dump())
    await db.works.insert_one(doc)
    return {"id": work.id, "message": "Work created successfully"}

@api_router.get(
    "/works/{work_id}",
    tags=["Obras"],
    summary="Obter Detalhes da Obra",
    description="Retorna informações completas sobre uma obra específica",
    responses={
        200: {
            "description": "Obra encontrada",
            "content": {
                "application/json": {
                    "example": {
                        "id": "uuid-123",
                        "author_id": "uuid-456",
                        "titulo": "Romance das Estações",
                        "categoria": "Literatura",
                        "descricao": "Uma história sobre mudanças...",
                        "status": "ACTIVE",
                        "created_at": "2025-12-14T10:00:00Z"
                    }
                }
            }
        },
        404: {"description": "Obra não encontrada"}
    }
)
async def get_work(work_id: str):
    """Busca uma obra pelo ID"""
    work_doc = await db.works.find_one({"id": work_id}, {"_id": 0})
    if not work_doc:
        raise HTTPException(status_code=404, detail="Work not found")
    
    work_doc = deserialize_datetime(work_doc, ['created_at'])
    return work_doc

# ============== CAMPAIGNS ENDPOINTS ==============
@api_router.get(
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

@api_router.get("/campaigns/{campaign_id}")
async def get_campaign(campaign_id: str):
    campaign_doc = await db.campaigns.find_one({"id": campaign_id}, {"_id": 0})
    if not campaign_doc:
        raise HTTPException(status_code=404, detail="Campaign not found")
    
    campaign_doc = deserialize_datetime(campaign_doc, ['created_at', 'deadline_at'])
    
    # Get associated work
    work = await db.works.find_one({"id": campaign_doc["work_id"]}, {"_id": 0})
    if work:
        work = deserialize_datetime(work, ['created_at'])
        campaign_doc["work"] = work
    
    return campaign_doc

@api_router.post("/campaigns")
async def create_campaign(
    campaign_data: CampaignCreate,
    user: Optional[User] = Depends(get_current_user)
):
    # user already injected via Depends
    if not user:
        raise HTTPException(status_code=401, detail="Unauthorized")
    
    # Verify work exists and belongs to user
    work = await db.works.find_one({"id": campaign_data.work_id}, {"_id": 0})
    if not work:
        raise HTTPException(status_code=404, detail="Work not found")
    
    if work["author_id"] != user.id:
        raise HTTPException(status_code=403, detail="Not your work")
    
    # Check if campaign already exists
    existing = await db.campaigns.find_one({"work_id": campaign_data.work_id})
    if existing:
        raise HTTPException(status_code=400, detail="Campaign already exists for this work")
    
    campaign = Campaign(
        work_id=campaign_data.work_id,
        meta_brl=campaign_data.meta_brl,
        min_pledge_brl=campaign_data.min_pledge_brl,
        deadline_at=datetime.now(timezone.utc) + timedelta(days=campaign_data.deadline_days)
    )
    
    doc = serialize_datetime(campaign.model_dump())
    await db.campaigns.insert_one(doc)
    return {"id": campaign.id, "message": "Campaign created successfully"}

@api_router.post(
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
        raise HTTPException(status_code=401, detail="Unauthorized")
    
    # Get campaign
    campaign_doc = await db.campaigns.find_one({"id": campaign_id}, {"_id": 0})
    if not campaign_doc:
        raise HTTPException(status_code=404, detail="Campaign not found")
    
    campaign = Campaign(**deserialize_datetime(campaign_doc, ['created_at', 'deadline_at']))
    
    # Validate amount
    if pledge_data.amountBrl < campaign.min_pledge_brl:
        raise HTTPException(
            status_code=400,
            detail=f"Minimum pledge is R$ {campaign.min_pledge_brl / 100:.2f}"
        )
    
    # Create pledge
    pledge = Pledge(
        campaign_id=campaign_id,
        user_id=user.id,
        valor_brl=pledge_data.amountBrl
    )
    
    doc = serialize_datetime(pledge.model_dump())
    await db.pledges.insert_one(doc)
    
    # Get work for checkout description
    work = await db.works.find_one({"id": campaign.work_id}, {"_id": 0})
    work_title = work.get("titulo", "Projeto Cultural") if work else "Projeto Cultural"
    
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
                    },
                    'unit_amount': pledge_data.amountBrl,
                },
                'quantity': 1,
            }],
            mode='payment',
            success_url=f'{base_url}/works/{campaign.work_id}?paid=1',
            cancel_url=f'{base_url}/works/{campaign.work_id}?canceled=1',
            metadata={'pledge_id': pledge.id}
        )
        
        # Update pledge with session ID
        await db.pledges.update_one(
            {"id": pledge.id},
            {"$set": {"stripe_session_id": session.id}}
        )
        
        return {"url": session.url}
    except Exception as e:
        logger.error(f"Stripe error: {str(e)}")
        raise HTTPException(status_code=500, detail="Payment processing error")

# ============== OFFERS ENDPOINTS ==============
@api_router.post("/offers")
async def create_offer(
    offer_data: OfferCreate,
    user: Optional[User] = Depends(get_current_user)
):
    # user already injected via Depends
    if not user:
        raise HTTPException(status_code=401, detail="Unauthorized")
    
    if Role.PARTNER not in user.roles:
        raise HTTPException(status_code=403, detail="Only partners can create offers")
    
    # Get work and author
    work = await db.works.find_one({"id": offer_data.workId}, {"_id": 0})
    if not work:
        raise HTTPException(status_code=404, detail="Work not found")
    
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

@api_router.post("/offers/{offer_id}/accept")
async def accept_offer(offer_id: str, user: Optional[User] = Depends(get_current_user)):
    # user already injected via Depends
    if not user:
        raise HTTPException(status_code=401, detail="Unauthorized")
    
    offer_doc = await db.offers.find_one({"id": offer_id}, {"_id": 0})
    if not offer_doc:
        raise HTTPException(status_code=404, detail="Offer not found")
    
    if offer_doc["author_id"] != user.id:
        raise HTTPException(status_code=403, detail="Not your offer")
    
    await db.offers.update_one(
        {"id": offer_id},
        {"$set": {"status": OfferStatus.ACCEPTED}}
    )
    return {"ok": True, "message": "Offer accepted"}

@api_router.post("/offers/{offer_id}/reject")
async def reject_offer(offer_id: str, user: Optional[User] = Depends(get_current_user)):
    # user already injected via Depends
    if not user:
        raise HTTPException(status_code=401, detail="Unauthorized")
    
    offer_doc = await db.offers.find_one({"id": offer_id}, {"_id": 0})
    if not offer_doc:
        raise HTTPException(status_code=404, detail="Offer not found")
    
    if offer_doc["author_id"] != user.id:
        raise HTTPException(status_code=403, detail="Not your offer")
    
    await db.offers.update_one(
        {"id": offer_id},
        {"$set": {"status": OfferStatus.REJECTED}}
    )
    return {"ok": True, "message": "Offer rejected"}

# ============== SUBSCRIPTIONS ENDPOINT ==============
@api_router.post("/subscriptions/checkout")
async def create_subscription_checkout(
    sub_data: SubscriptionCheckoutRequest,
    user: Optional[User] = Depends(get_current_user)
):
    # user already injected via Depends
    if not user:
        raise HTTPException(status_code=401, detail="Unauthorized")
    
    if Role.PARTNER not in user.roles:
        raise HTTPException(status_code=403, detail="Only partners can subscribe")
    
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
        raise HTTPException(status_code=500, detail="Subscription processing error")

# ============== WEBHOOKS ==============
@api_router.post("/webhooks/stripe")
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
    
    return {"ok": True}

# Include router
app.include_router(api_router)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()
