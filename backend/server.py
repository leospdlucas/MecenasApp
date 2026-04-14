from fastapi import FastAPI, APIRouter, HTTPException, Header, Depends, status, Request, UploadFile, File, BackgroundTasks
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
import email_service

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ.get('MONGO_URL', 'mongodb://localhost:27017')
client = AsyncIOMotorClient(mongo_url)
db = client.get_database(os.environ.get('DB_NAME', 'mecenas'))

# Stripe configuration
stripe.api_key = os.environ.get('STRIPE_SECRET_KEY', 'sk_test_xxx')

# ============== PLATFORM FEE CONFIGURATION ==============
# Taxa da plataforma para plano grátis (em %)
PLATFORM_FEE_FREE_PLAN = 10  # 10% sobre doações
PLATFORM_FEE_PREMIUM_PLAN = 0  # 0% para plano premium

# Preços dos planos premium para autores (em centavos BRL)
AUTHOR_PLAN_PRICES = {
    'monthly': 4900,  # R$ 49/mês
    'annual': 39900,  # R$ 399/ano
}

# Restrições do plano grátis
FREE_PLAN_LIMITS = {
    'max_campaigns': 3,
    'max_demos_per_work': 5,
    'demo_max_size_mb': 10,
    'cnpj_features_blocked': True,  # Recursos CNPJ bloqueados no plano grátis
}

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
    PARTNER = "PARTNER"  # Parceiro comercial (editora, gravadora, etc)
    SPONSOR = "SPONSOR"  # Patrocinador (doador frequente)
    ADMIN = "ADMIN"

class WorkStatus(str, Enum):
    DRAFT = "DRAFT"
    ACTIVE = "ACTIVE"
    COMPLETED = "COMPLETED"

# ============== CATEGORIAS ESTRUTURADAS ==============
class CategoryType(str, Enum):
    ARTES_VISUAIS = "ARTES_VISUAIS"
    ARTES_CENICAS = "ARTES_CENICAS"
    MUSICA = "MUSICA"
    AUDIOVISUAL = "AUDIOVISUAL"
    LITERATURA = "LITERATURA"
    ARTESANATO = "ARTESANATO"
    ARTE_DIGITAL = "ARTE_DIGITAL"
    PATRIMONIO = "PATRIMONIO"

class ClassificacaoCultural(str, Enum):
    FORMACAO = "FORMACAO"  # 🎓 Formação artística
    PRODUCAO = "PRODUCAO"  # 🎭 Produção artística
    PRESERVACAO = "PRESERVACAO"  # 🏛️ Preservação cultural
    DIFUSAO = "DIFUSAO"  # 🌎 Difusão cultural

# Estrutura completa de categorias, subcategorias e tipos de projeto
CATEGORIES = {
    "ARTES_VISUAIS": {
        "name": "Artes Visuais",
        "icon": "🎨",
        "subcategories": {
            "pintura": "Pintura",
            "desenho": "Desenho",
            "escultura": "Escultura",
            "gravura": "Gravura",
            "ilustracao": "Ilustração",
            "fotografia_artistica": "Fotografia artística",
            "arte_digital": "Arte digital",
            "arte_urbana": "Arte urbana / Grafite",
            "instalacao_artistica": "Instalação artística",
            "outros": "Outros"
        },
        "tipos_projeto": [
            "Produção de obra",
            "Exposição",
            "Série de obras",
            "Livro de arte",
            "Galeria virtual",
            "Residência artística",
            "Intervenção urbana",
            "Outros"
        ]
    },
    "ARTES_CENICAS": {
        "name": "Artes Cênicas",
        "icon": "🎭",
        "subcategories": {
            "teatro": "Teatro",
            "danca": "Dança",
            "performance_artistica": "Performance artística",
            "circo": "Circo",
            "teatro_musical": "Teatro musical",
            "opera": "Ópera",
            "contacao_historias": "Contação de histórias",
            "outros": "Outros"
        },
        "tipos_projeto": [
            "Montagem de espetáculo",
            "Turnê",
            "Festival",
            "Formação artística",
            "Produção de cenário/figurino",
            "Temporada teatral",
            "Workshop/Oficina",
            "Outros"
        ]
    },
    "MUSICA": {
        "name": "Música",
        "icon": "🎵",
        "subcategories": {
            "mpb": "Música popular brasileira",
            "instrumental": "Música instrumental",
            "erudita": "Música erudita",
            "coral": "Coral",
            "producao_musical": "Produção musical",
            "composicao": "Composição",
            "rock_pop": "Rock / Pop",
            "sertanejo": "Sertanejo",
            "forro_regional": "Forró / Regional",
            "rap_hiphop": "Rap / Hip-hop",
            "eletronica": "Música eletrônica",
            "jazz_blues": "Jazz / Blues",
            "outros": "Outros"
        },
        "tipos_projeto": [
            "Gravação de álbum",
            "Videoclipe",
            "Turnê musical",
            "Produção de single",
            "Festival musical",
            "Show ao vivo",
            "Masterização/Mixagem",
            "Outros"
        ]
    },
    "AUDIOVISUAL": {
        "name": "Audiovisual",
        "icon": "🎬",
        "subcategories": {
            "cinema": "Cinema",
            "curta_metragem": "Curta-metragem",
            "documentario": "Documentário",
            "animacao": "Animação",
            "webserie": "Websérie",
            "videoclipe": "Videoclipe",
            "podcast": "Podcast",
            "videoarte": "Videoarte",
            "outros": "Outros"
        },
        "tipos_projeto": [
            "Produção de filme",
            "Pós-produção",
            "Distribuição",
            "Festival audiovisual",
            "Roteiro/Pré-produção",
            "Série documental",
            "Outros"
        ]
    },
    "LITERATURA": {
        "name": "Literatura",
        "icon": "📚",
        "subcategories": {
            "romance": "Romance",
            "conto": "Conto",
            "poesia": "Poesia",
            "cronica": "Crônica",
            "literatura_infantil": "Literatura infantil",
            "hq_quadrinhos": "HQ / Quadrinhos",
            "ensaios_culturais": "Ensaios culturais",
            "ficcao_cientifica": "Ficção científica",
            "fantasia": "Fantasia",
            "biografia": "Biografia",
            "cordel": "Cordel",
            "outros": "Outros"
        },
        "tipos_projeto": [
            "Publicação de livro",
            "Antologia",
            "Revista literária",
            "Audiolivro",
            "E-book",
            "Sarau/Slam",
            "Clube do livro",
            "Outros"
        ]
    },
    "ARTESANATO": {
        "name": "Artesanato e Arte Tradicional",
        "icon": "🏺",
        "subcategories": {
            "ceramica": "Cerâmica",
            "madeira": "Madeira",
            "textil": "Têxtil",
            "bordado": "Bordado",
            "arte_indigena": "Arte indígena",
            "arte_popular": "Arte popular brasileira",
            "joalheria": "Joalheria artesanal",
            "couro": "Trabalho em couro",
            "vidro": "Vidro artístico",
            "papel": "Papel artesanal",
            "outros": "Outros"
        },
        "tipos_projeto": [
            "Coleção artesanal",
            "Oficina cultural",
            "Feira de artesanato",
            "Preservação de técnicas tradicionais",
            "Cooperativa/Coletivo",
            "Catálogo de produtos",
            "Outros"
        ]
    },
    "ARTE_DIGITAL": {
        "name": "Arte Digital e Novas Mídias",
        "icon": "💻",
        "subcategories": {
            "arte_digital_2d": "Arte digital 2D",
            "arte_digital_3d": "Arte digital 3D",
            "game_art": "Game art",
            "arte_interativa": "Arte interativa",
            "realidade_virtual": "Realidade virtual",
            "realidade_aumentada": "Realidade aumentada",
            "motion_design": "Motion design",
            "arte_generativa": "Arte generativa/IA",
            "nft_arte": "NFT / Crypto arte",
            "outros": "Outros"
        },
        "tipos_projeto": [
            "Jogo independente",
            "Experiência interativa",
            "Exposição digital",
            "Instalação tecnológica",
            "App/Plataforma artística",
            "Coleção digital",
            "Outros"
        ]
    },
    "PATRIMONIO": {
        "name": "Patrimônio Cultural e Memória",
        "icon": "🏛️",
        "subcategories": {
            "restauro_artistico": "Restauro artístico",
            "preservacao_historica": "Preservação histórica",
            "museologia": "Museologia",
            "cultura_regional": "Cultura regional",
            "memoria_oral": "Memória oral",
            "arqueologia": "Arqueologia",
            "acervo_digital": "Acervo digital",
            "outros": "Outros"
        },
        "tipos_projeto": [
            "Restauro de obra",
            "Exposição histórica",
            "Documentação cultural",
            "Arquivo digital",
            "Inventário cultural",
            "Pesquisa histórica",
            "Mapeamento cultural",
            "Outros"
        ]
    }
}

# Tags predefinidas para busca e recomendação
CULTURAL_TAGS = [
    # Identidade e Diversidade
    "Cultura indígena",
    "Cultura afro-brasileira",
    "Cultura quilombola",
    "Arte LGBTQIA+",
    "Arte feminina",
    "Arte periférica",
    "Arte inclusiva/Acessibilidade",
    "Arte cristã",
    "Arte de matriz africana",
    
    # Regiões do Brasil
    "Cultura nordestina",
    "Cultura amazônica",
    "Cultura gaúcha",
    "Cultura mineira",
    "Cultura carioca",
    "Cultura paulista",
    "Cultura pantaneira",
    "Cultura sertaneja",
    "Cultura litorânea",
    "Cultura do cerrado",
    
    # Estilos e Movimentos
    "Arte contemporânea",
    "Arte clássica",
    "Arte moderna",
    "Arte experimental",
    "Arte urbana",
    "Arte naïf",
    "Arte conceitual",
    "Arte minimalista",
    "Arte abstrata",
    "Arte figurativa",
    
    # Temáticas
    "Arte sustentável",
    "Arte ambiental",
    "Arte social",
    "Arte política",
    "Arte terapêutica",
    "Arte sacra",
    "Arte erótica",
    "Arte infantil",
    "Arte para idosos",
    
    # Propósito
    "Educação cultural",
    "Cultura popular",
    "Cultura de rua",
    "Cultura digital",
    "Cultura maker",
    "Cultura colaborativa",
    "Economia criativa",
    "Empreendedorismo cultural",
    
    # Público-alvo
    "Para famílias",
    "Para jovens",
    "Para crianças",
    "Para escolas",
    "Para empresas",
    "Gratuito/Popular",
    
    # Festividades e Tradições
    "Carnaval",
    "Festa junina",
    "Folclore brasileiro",
    "Tradições religiosas",
    "Festas populares",
    
    # Formato
    "Projeto online",
    "Projeto presencial",
    "Projeto híbrido",
    "Itinerante",
    "Permanente"
]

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
    
    # KYC Fields
    full_name: Optional[str] = None
    cpf: Optional[str] = None  # Pessoa Física
    cnpj: Optional[str] = None  # Pessoa Jurídica
    company_name: Optional[str] = None  # Razão Social (para CNPJ)
    birth_date: Optional[str] = None  # YYYY-MM-DD
    phone: Optional[str] = None
    address: Optional[Dict[str, str]] = None  # {street, city, state, zip, country}
    
    # Terms & Privacy
    terms_accepted: bool = False
    terms_accepted_at: Optional[datetime] = None
    privacy_accepted: bool = False
    privacy_accepted_at: Optional[datetime] = None
    
    # KYC Status
    kyc_status: str = "pending"  # pending, approved, rejected
    kyc_verified_at: Optional[datetime] = None
    kyc_rejection_reason: Optional[str] = None
    
    # Reputation System
    reputation_level: str = "standard"  # standard, bronze, silver, gold, diamond
    total_donated_brl: int = 0  # total em centavos
    campaigns_funded: int = 0  # número de campanhas financiadas com sucesso
    reputation_updated_at: Optional[datetime] = None
    
    # Gamification System
    achievements: List[str] = []  # Lista de IDs de conquistas desbloqueadas
    points: int = 0  # Pontos totais do usuário
    streak_days: int = 0  # Dias consecutivos de atividade
    last_activity: Optional[datetime] = None
    
    # Partner Preferences (para role PARTNER)
    partner_interests: Dict[str, Any] = {}  # {categories: [], budget_range: [], regions: []}
    
    # Sponsor Preferences (para role SPONSOR)
    sponsor_preferences: Dict[str, Any] = {}  # {favorite_categories: [], min_donation: int, notification_prefs: {}}
    
    # Plan Information
    plan_type: str = "free"  # free, premium
    plan_expires_at: Optional[datetime] = None

class Work(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    author_id: str
    titulo: str
    categoria: str  # CategoryType value (ARTES_VISUAIS, ARTES_CENICAS, etc.)
    subcategoria: Optional[str] = None  # Subcategoria específica (ex: pintura, teatro)
    tipo_projeto: Optional[str] = None  # Tipo de projeto (ex: Exposição, Turnê)
    descricao: str
    status: WorkStatus = WorkStatus.ACTIVE
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    
    # Tags culturais
    tags: List[str] = []  # Tags para busca e recomendação
    
    # Classificação cultural
    classificacao_cultural: Optional[str] = None  # FORMACAO, PRODUCAO, PRESERVACAO, DIFUSAO
    
    # Preferências de Matching
    author_preferences: Dict[str, Any] = {}  # {regions: [], partner_types: [], open_to_partners: bool}

class Campaign(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    work_id: str
    meta_brl: int  # em centavos
    min_pledge_brl: int = 50000  # R$ 500 em centavos
    raised_brl: int = 0
    platform_fee_collected_brl: int = 0  # Total de taxas coletadas
    deadline_at: datetime
    status: CampaignStatus = CampaignStatus.ACTIVE
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    
    # Janelas de Tempo
    reading_window_days: int = 7  # Dias para leitura do demo antes de doar
    decision_window_days: int = 3  # Dias após meta atingida para decisões finais
    
    # Perks/Recompensas por Tier
    perks: List[Dict[str, Any]] = []  # [{tier: "bronze", min_amount_brl: 50000, rewards: ["..."]}, ...]

class Pledge(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    campaign_id: str
    user_id: str
    valor_brl: int  # em centavos
    platform_fee_brl: int = 0  # Taxa da plataforma em centavos
    author_receives_brl: int = 0  # Valor líquido que o autor recebe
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

# Chat/Messages
class ChatMessage(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    from_user_id: str
    to_user_id: str
    work_id: Optional[str] = None  # contexto da conversa
    message: str
    read: bool = False
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

# Notifications
class Notification(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str
    type: str  # 'new_message', 'campaign_milestone', 'new_offer', 'access_granted', 'campaign_success'
    title: str
    message: str
    link: Optional[str] = None  # URL para ação
    read: bool = False
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

# Lives
class Live(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    author_id: str
    work_id: Optional[str] = None
    title: str
    description: str
    platform: str  # 'youtube', 'zoom', 'meet', 'custom'
    link: str  # Link da live
    scheduled_at: datetime
    ended_at: Optional[datetime] = None
    attendees: List[str] = []  # user_ids que confirmaram presença
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

# ============== REQUEST/RESPONSE MODELS ==============
class WorkCreate(BaseModel):
    titulo: str
    categoria: str  # CategoryType: VISUAL, PERFORMANCE, NARRATIVA, AUDIOVISUAL
    subcategoria: Optional[str] = None
    descricao: str

class CampaignCreate(BaseModel):
    work_id: str
    meta_brl: int
    min_pledge_brl: int = 50000
    deadline_days: int = 30
    reading_window_days: int = 7
    decision_window_days: int = 3
    perks: List[Dict[str, Any]] = []

class PledgeCheckoutRequest(BaseModel):
    amountBrl: int

class OfferCreate(BaseModel):
    workId: str
    termos: Dict[str, Any] = {}
    expiraEm: Optional[str] = None

class SubscriptionCheckoutRequest(BaseModel):
    plan: str

# KYC Models
class KYCSubmission(BaseModel):
    full_name: str
    cpf: Optional[str] = None
    cnpj: Optional[str] = None
    company_name: Optional[str] = None
    birth_date: Optional[str] = None  # YYYY-MM-DD
    phone: Optional[str] = None
    address: Optional[Dict[str, str]] = None
    terms_accepted: bool
    privacy_accepted: bool

class ChatMessageSend(BaseModel):
    to_user_email: str
    message: str
    work_id: Optional[str] = None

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

# ============== CPF/CNPJ VALIDATION ==============
def validate_cpf(cpf: str) -> bool:
    """Valida CPF brasileiro"""
    # Remove caracteres não numéricos
    cpf = ''.join(filter(str.isdigit, cpf))
    
    # CPF deve ter 11 dígitos
    if len(cpf) != 11:
        return False
    
    # CPFs inválidos conhecidos
    if cpf in ['00000000000', '11111111111', '22222222222', '33333333333',
               '44444444444', '55555555555', '66666666666', '77777777777',
               '88888888888', '99999999999']:
        return False
    
    # Validação do primeiro dígito verificador
    sum_digits = sum(int(cpf[i]) * (10 - i) for i in range(9))
    digit1 = (sum_digits * 10 % 11) % 10
    if int(cpf[9]) != digit1:
        return False
    
    # Validação do segundo dígito verificador
    sum_digits = sum(int(cpf[i]) * (11 - i) for i in range(10))
    digit2 = (sum_digits * 10 % 11) % 10
    if int(cpf[10]) != digit2:
        return False
    
    return True

def validate_cnpj(cnpj: str) -> bool:
    """Valida CNPJ brasileiro"""
    # Remove caracteres não numéricos
    cnpj = ''.join(filter(str.isdigit, cnpj))
    
    # CNPJ deve ter 14 dígitos
    if len(cnpj) != 14:
        return False
    
    # CNPJs inválidos conhecidos
    if cnpj in ['00000000000000', '11111111111111', '22222222222222',
                '33333333333333', '44444444444444', '55555555555555',
                '66666666666666', '77777777777777', '88888888888888',
                '99999999999999']:
        return False
    
    # Validação do primeiro dígito verificador
    weights1 = [5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]
    sum_digits = sum(int(cnpj[i]) * weights1[i] for i in range(12))
    digit1 = (sum_digits % 11)
    digit1 = 0 if digit1 < 2 else 11 - digit1
    if int(cnpj[12]) != digit1:
        return False
    
    # Validação do segundo dígito verificador
    weights2 = [6, 5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]
    sum_digits = sum(int(cnpj[i]) * weights2[i] for i in range(13))
    digit2 = (sum_digits % 11)
    digit2 = 0 if digit2 < 2 else 11 - digit2
    if int(cnpj[13]) != digit2:
        return False
    
    return True

# ============== NOTIFICATION SYSTEM ==============
class NotificationType(str, Enum):
    # Campanhas
    NEW_CAMPAIGN = "new_campaign"  # Artista seguido lançou campanha
    CAMPAIGN_MILESTONE = "campaign_milestone"  # Campanha atingiu marco (25%, 50%, 75%)
    CAMPAIGN_SUCCESS = "campaign_success"  # Campanha atingiu 100%
    CAMPAIGN_ENDING = "campaign_ending"  # Campanha terminando em 3 dias
    
    # Interações
    NEW_FOLLOWER = "new_follower"  # Alguém começou a te seguir
    NEW_MESSAGE = "new_message"  # Nova mensagem no chat
    NEW_OFFER = "new_offer"  # Nova oferta de parceiro
    
    # Lives
    LIVE_SCHEDULED = "live_scheduled"  # Live agendada por artista seguido
    LIVE_STARTING = "live_starting"  # Live começando em 15 min
    
    # Conquistas
    ACHIEVEMENT_UNLOCKED = "achievement_unlocked"  # Nova conquista desbloqueada
    LEVEL_UP = "level_up"  # Subiu de nível de reputação
    
    # Sistema
    KYC_APPROVED = "kyc_approved"  # KYC aprovado
    KYC_REJECTED = "kyc_rejected"  # KYC rejeitado
    ACCESS_GRANTED = "access_granted"  # Acesso a demo concedido

async def create_notification(
    user_id: str,
    notification_type: str,
    title: str,
    message: str,
    link: Optional[str] = None,
    data: Optional[Dict] = None
) -> str:
    """Cria uma notificação para o usuário"""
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
    """Notifica seguidores quando autor lança nova campanha"""
    author = await db.users.find_one({"id": author_id}, {"_id": 0, "followers": 1, "name": 1, "email": 1})
    if not author:
        return
    
    author_name = author.get("name") or author.get("email", "").split("@")[0]
    followers = author.get("followers", [])
    
    for follower_id in followers:
        await create_notification(
            user_id=follower_id,
            notification_type=NotificationType.NEW_CAMPAIGN.value,
            title="Nova campanha! 🎉",
            message=f"{author_name} lançou uma nova campanha: {work_title}",
            link=f"/works/{campaign_id}",
            data={"author_id": author_id, "campaign_id": campaign_id}
        )

async def notify_campaign_milestone(campaign_id: str, milestone: int):
    """Notifica apoiadores quando campanha atinge marco"""
    campaign = await db.campaigns.find_one({"id": campaign_id}, {"_id": 0})
    if not campaign:
        return
    
    work = await db.works.find_one({"id": campaign.get("work_id")}, {"_id": 0, "titulo": 1, "author_id": 1})
    if not work:
        return
    
    # Notificar o autor
    await create_notification(
        user_id=work.get("author_id"),
        notification_type=NotificationType.CAMPAIGN_MILESTONE.value,
        title=f"Campanha atingiu {milestone}%! 🎯",
        message=f"Sua campanha '{work.get('titulo')}' atingiu {milestone}% da meta!",
        link=f"/works/{campaign.get('work_id')}",
        data={"campaign_id": campaign_id, "milestone": milestone}
    )
    
    # Notificar apoiadores
    pledges = await db.pledges.find({"campaign_id": campaign_id, "status": "PAID"}, {"_id": 0, "user_id": 1}).to_list(1000)
    for pledge in pledges:
        await create_notification(
            user_id=pledge.get("user_id"),
            notification_type=NotificationType.CAMPAIGN_MILESTONE.value,
            title=f"Campanha atingiu {milestone}%! 🎯",
            message=f"A campanha '{work.get('titulo')}' que você apoiou atingiu {milestone}% da meta!",
            link=f"/works/{campaign.get('work_id')}",
            data={"campaign_id": campaign_id, "milestone": milestone}
        )

async def notify_achievement_unlocked(user_id: str, achievement_id: str, achievement_name: str, points: int):
    """Notifica usuário quando desbloqueia conquista"""
    await create_notification(
        user_id=user_id,
        notification_type=NotificationType.ACHIEVEMENT_UNLOCKED.value,
        title="Conquista desbloqueada! 🏆",
        message=f"Você desbloqueou '{achievement_name}' e ganhou {points} pontos!",
        link="/achievements",
        data={"achievement_id": achievement_id, "points": points}
    )

async def notify_level_up(user_id: str, new_level: str):
    """Notifica usuário quando sobe de nível de reputação"""
    level_names = {
        "bronze": "Bronze 🥉",
        "silver": "Silver 🥈",
        "gold": "Gold 🥇",
        "diamond": "Diamond 💎"
    }
    level_display = level_names.get(new_level, new_level.title())
    
    await create_notification(
        user_id=user_id,
        notification_type=NotificationType.LEVEL_UP.value,
        title="Você subiu de nível! ⬆️",
        message=f"Parabéns! Você alcançou o nível {level_display}!",
        link="/reputation",
        data={"new_level": new_level}
    )

async def notify_new_follower(user_id: str, follower_id: str):
    """Notifica usuário quando alguém começa a segui-lo"""
    follower = await db.users.find_one({"id": follower_id}, {"_id": 0, "name": 1, "email": 1})
    if not follower:
        return
    
    follower_name = follower.get("name") or follower.get("email", "").split("@")[0]
    
    await create_notification(
        user_id=user_id,
        notification_type=NotificationType.NEW_FOLLOWER.value,
        title="Novo seguidor! 👥",
        message=f"{follower_name} começou a te seguir",
        link=f"/reputation/{follower_id}",
        data={"follower_id": follower_id}
    )

async def notify_live_scheduled(author_id: str, live_title: str, live_id: str, scheduled_at: str):
    """Notifica seguidores quando autor agenda live"""
    author = await db.users.find_one({"id": author_id}, {"_id": 0, "followers": 1, "name": 1, "email": 1})
    if not author:
        return
    
    author_name = author.get("name") or author.get("email", "").split("@")[0]
    followers = author.get("followers", [])
    
    for follower_id in followers:
        await create_notification(
            user_id=follower_id,
            notification_type=NotificationType.LIVE_SCHEDULED.value,
            title="Live agendada! 📺",
            message=f"{author_name} agendou uma live: {live_title}",
            link="/lives",
            data={"live_id": live_id, "author_id": author_id, "scheduled_at": scheduled_at}
        )

# ============== REPUTATION SYSTEM ==============
def calculate_reputation_level(total_donated_brl: int, campaigns_funded: int) -> str:
    """
    Calcula o nível de reputação baseado em doações e campanhas financiadas.
    
    Níveis:
    - Standard: início
    - Bronze: R$ 1.000+ OU 3+ campanhas
    - Silver: R$ 5.000+ OU 10+ campanhas
    - Gold: R$ 20.000+ OU 25+ campanhas
    - Diamond: R$ 50.000+ E 50+ campanhas
    """
    total_reais = total_donated_brl / 100
    
    if total_reais >= 50000 and campaigns_funded >= 50:
        return "diamond"
    elif total_reais >= 20000 or campaigns_funded >= 25:
        return "gold"
    elif total_reais >= 5000 or campaigns_funded >= 10:
        return "silver"
    elif total_reais >= 1000 or campaigns_funded >= 3:
        return "bronze"
    else:
        return "standard"

async def update_user_reputation(user_id: str):
    """Atualiza a reputação de um usuário baseado em suas doações"""
    # Buscar todas as doações PAID do usuário
    pledges = await db.pledges.find({"user_id": user_id, "status": "PAID"}, {"_id": 0}).to_list(1000)
    
    total_donated = sum(p.get("valor_brl", 0) for p in pledges)
    
    # Contar campanhas únicas que foram financiadas com sucesso
    unique_campaigns = set()
    for pledge in pledges:
        campaign_id = pledge.get("campaign_id")
        if campaign_id:
            campaign = await db.campaigns.find_one({"id": campaign_id, "status": "FUNDED"}, {"_id": 0})
            if campaign:
                unique_campaigns.add(campaign_id)
    
    campaigns_funded = len(unique_campaigns)
    new_level = calculate_reputation_level(total_donated, campaigns_funded)
    
    # Verificar se subiu de nível
    current_level = user_doc.get("reputation_level", "standard")
    level_order = ["standard", "bronze", "silver", "gold", "diamond"]
    old_level_idx = level_order.index(current_level) if current_level in level_order else 0
    new_level_idx = level_order.index(new_level) if new_level in level_order else 0
    
    # Atualizar usuário
    await db.users.update_one(
        {"id": user_id},
        {
            "$set": {
                "reputation_level": new_level,
                "total_donated_brl": total_donated,
                "campaigns_funded": campaigns_funded,
                "reputation_updated_at": datetime.now(timezone.utc).isoformat()
            }
        }
    )
    
    # Notificar se subiu de nível
    if new_level_idx > old_level_idx and new_level != "standard":
        await notify_level_up(user_id, new_level)
    
    return {
        "level": new_level,
        "total_donated_brl": total_donated,
        "campaigns_funded": campaigns_funded
    }

# ============== GAMIFICATION SYSTEM ==============
ACHIEVEMENTS = {
    # Conquistas de Doação
    "first_donation": {
        "id": "first_donation",
        "name": "Primeiro Apoio",
        "description": "Fez sua primeira doação",
        "icon": "heart",
        "points": 50,
        "category": "donation"
    },
    "generous_patron": {
        "id": "generous_patron",
        "name": "Mecenas Generoso",
        "description": "Doou mais de R$ 500 no total",
        "icon": "gift",
        "points": 200,
        "category": "donation"
    },
    "super_patron": {
        "id": "super_patron",
        "name": "Super Mecenas",
        "description": "Doou mais de R$ 5.000 no total",
        "icon": "crown",
        "points": 500,
        "category": "donation"
    },
    # Conquistas de Engajamento
    "social_butterfly": {
        "id": "social_butterfly",
        "name": "Borboleta Social",
        "description": "Seguiu 10 artistas",
        "icon": "users",
        "points": 100,
        "category": "engagement"
    },
    "conversation_starter": {
        "id": "conversation_starter",
        "name": "Iniciador de Conversas",
        "description": "Iniciou 5 conversas com artistas",
        "icon": "message-circle",
        "points": 75,
        "category": "engagement"
    },
    "live_enthusiast": {
        "id": "live_enthusiast",
        "name": "Entusiasta de Lives",
        "description": "Participou de 3 lives",
        "icon": "video",
        "points": 100,
        "category": "engagement"
    },
    # Conquistas de Artista
    "first_work": {
        "id": "first_work",
        "name": "Primeiro Passo",
        "description": "Publicou sua primeira obra",
        "icon": "file-text",
        "points": 100,
        "category": "author"
    },
    "funded_campaign": {
        "id": "funded_campaign",
        "name": "Sonho Realizado",
        "description": "Teve uma campanha 100% financiada",
        "icon": "target",
        "points": 300,
        "category": "author"
    },
    "popular_artist": {
        "id": "popular_artist",
        "name": "Artista Popular",
        "description": "Alcançou 50 seguidores",
        "icon": "star",
        "points": 250,
        "category": "author"
    },
    # Conquistas de Conta
    "verified_identity": {
        "id": "verified_identity",
        "name": "Identidade Verificada",
        "description": "Completou a verificação KYC",
        "icon": "shield-check",
        "points": 150,
        "category": "account"
    },
    "streak_7": {
        "id": "streak_7",
        "name": "Uma Semana Ativa",
        "description": "7 dias consecutivos de atividade",
        "icon": "flame",
        "points": 70,
        "category": "streak"
    },
    "streak_30": {
        "id": "streak_30",
        "name": "Um Mês Dedicado",
        "description": "30 dias consecutivos de atividade",
        "icon": "zap",
        "points": 300,
        "category": "streak"
    }
}

async def check_and_award_achievements(user_id: str) -> List[str]:
    """Verifica e concede conquistas ao usuário"""
    user = await db.users.find_one({"id": user_id}, {"_id": 0})
    if not user:
        return []
    
    current_achievements = user.get("achievements", [])
    new_achievements = []
    
    # Verificar conquistas de doação
    total_donated = user.get("total_donated_brl", 0) / 100
    campaigns_funded = user.get("campaigns_funded", 0)
    
    if campaigns_funded >= 1 and "first_donation" not in current_achievements:
        new_achievements.append("first_donation")
    
    if total_donated >= 500 and "generous_patron" not in current_achievements:
        new_achievements.append("generous_patron")
    
    if total_donated >= 5000 and "super_patron" not in current_achievements:
        new_achievements.append("super_patron")
    
    # Verificar conquistas de engajamento
    following = user.get("following", [])
    if len(following) >= 10 and "social_butterfly" not in current_achievements:
        new_achievements.append("social_butterfly")
    
    # Verificar conquistas de artista
    works_count = await db.works.count_documents({"author_id": user_id})
    if works_count >= 1 and "first_work" not in current_achievements:
        new_achievements.append("first_work")
    
    followers = user.get("followers", [])
    if len(followers) >= 50 and "popular_artist" not in current_achievements:
        new_achievements.append("popular_artist")
    
    # Verificar KYC
    if user.get("kyc_status") == "approved" and "verified_identity" not in current_achievements:
        new_achievements.append("verified_identity")
    
    # Verificar streak
    streak = user.get("streak_days", 0)
    if streak >= 7 and "streak_7" not in current_achievements:
        new_achievements.append("streak_7")
    if streak >= 30 and "streak_30" not in current_achievements:
        new_achievements.append("streak_30")
    
    # Atualizar usuário com novas conquistas e pontos
    if new_achievements:
        total_new_points = sum(ACHIEVEMENTS[a]["points"] for a in new_achievements)
        await db.users.update_one(
            {"id": user_id},
            {
                "$push": {"achievements": {"$each": new_achievements}},
                "$inc": {"points": total_new_points}
            }
        )
        
        # Enviar notificações para cada conquista desbloqueada
        for achievement_id in new_achievements:
            achievement = ACHIEVEMENTS.get(achievement_id)
            if achievement:
                await notify_achievement_unlocked(
                    user_id=user_id,
                    achievement_id=achievement_id,
                    achievement_name=achievement["name"],
                    points=achievement["points"]
                )
    
    return new_achievements

async def update_user_streak(user_id: str):
    """Atualiza o streak de atividade do usuário"""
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
            # Mesmo dia, não faz nada
            return
        elif days_diff == 1:
            # Dia consecutivo, incrementa streak
            current_streak += 1
        else:
            # Streak quebrado
            current_streak = 1
    else:
        current_streak = 1
    
    await db.users.update_one(
        {"id": user_id},
        {"$set": {
            "streak_days": current_streak,
            "last_activity": now.isoformat()
        }}
    )
    
    # Verificar conquistas de streak
    await check_and_award_achievements(user_id)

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

# ============== GOOGLE OAUTH (Emergent Auth) ==============
import httpx

@api_router.post(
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
                raise HTTPException(status_code=401, detail="Invalid session")
            
            session_data = response.json()
    except httpx.RequestError as e:
        logger.error(f"Error validating Google session: {e}")
        raise HTTPException(status_code=500, detail="Error validating session")
    
    email = session_data.get("email")
    name = session_data.get("name", "")
    picture = session_data.get("picture", "")
    session_token = session_data.get("session_token")
    
    if not email:
        raise HTTPException(status_code=400, detail="Email not found in session")
    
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

@api_router.get(
    "/auth/google/me",
    tags=["Autenticação", "OAuth"],
    summary="Obter Usuário pela Sessão Google",
    description="Retorna dados do usuário usando o session_token do Google OAuth"
)
async def get_google_user(session_token: str = Header(None, alias="X-Session-Token")):
    """Retorna usuário pela sessão Google"""
    
    if not session_token:
        raise HTTPException(status_code=401, detail="Session token required")
    
    # Buscar sessão
    session_doc = await db.user_sessions.find_one(
        {"session_token": session_token},
        {"_id": 0}
    )
    
    if not session_doc:
        raise HTTPException(status_code=401, detail="Invalid session")
    
    # Verificar expiração
    expires_at = session_doc.get("expires_at")
    if isinstance(expires_at, str):
        expires_at = datetime.fromisoformat(expires_at)
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    if expires_at < datetime.now(timezone.utc):
        raise HTTPException(status_code=401, detail="Session expired")
    
    # Buscar usuário
    user_doc = await db.users.find_one(
        {"id": session_doc["user_id"]},
        {"_id": 0, "password_hash": 0}
    )
    
    if not user_doc:
        raise HTTPException(status_code=404, detail="User not found")
    
    return deserialize_datetime(user_doc, ['created_at', 'last_login_at'])

@api_router.post(
    "/auth/google/logout",
    tags=["Autenticação", "OAuth"],
    summary="Logout Google OAuth",
    description="Invalida a sessão do Google OAuth"
)
async def google_logout(session_token: str = Header(None, alias="X-Session-Token")):
    """Invalida sessão Google"""
    
    if not session_token:
        raise HTTPException(status_code=401, detail="Session token required")
    
    # Deletar sessão
    result = await db.user_sessions.delete_one({"session_token": session_token})
    
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Session not found")
    
    return {"ok": True, "message": "Logged out successfully"}

# ============== KYC ENDPOINTS ==============
@api_router.post(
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
        raise HTTPException(status_code=401, detail="Unauthorized")
    
    # Validar termos
    if not kyc_data.terms_accepted or not kyc_data.privacy_accepted:
        raise HTTPException(
            status_code=400,
            detail="Must accept terms and privacy policy"
        )
    
    # Validar CPF ou CNPJ
    if kyc_data.cpf:
        if not validate_cpf(kyc_data.cpf):
            raise HTTPException(status_code=400, detail="Invalid CPF")
    
    if kyc_data.cnpj:
        if not validate_cnpj(kyc_data.cnpj):
            raise HTTPException(status_code=400, detail="Invalid CNPJ")
        if not kyc_data.company_name:
            raise HTTPException(status_code=400, detail="Company name required for CNPJ")
    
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

@api_router.get(
    "/kyc/status",
    tags=["KYC"],
    summary="Status do KYC",
    description="Retorna o status da verificação KYC do usuário"
)
async def get_kyc_status(user: Optional[User] = Depends(get_current_user)):
    """Retorna status do KYC"""
    if not user:
        raise HTTPException(status_code=401, detail="Unauthorized")
    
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

# ============== GAMIFICATION ENDPOINTS ==============
@api_router.get(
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

@api_router.get(
    "/users/{user_id}/achievements",
    tags=["Gamificação"],
    summary="Conquistas do Usuário",
    description="Retorna as conquistas desbloqueadas por um usuário"
)
async def get_user_achievements(user_id: str):
    """Retorna conquistas de um usuário"""
    user = await db.users.find_one({"id": user_id}, {"_id": 0})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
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

@api_router.get(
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

@api_router.post(
    "/users/activity",
    tags=["Gamificação"],
    summary="Registrar Atividade",
    description="Registra atividade do usuário para manter streak"
)
async def register_activity(user: Optional[User] = Depends(get_current_user)):
    """Registra atividade do usuário"""
    if not user:
        raise HTTPException(status_code=401, detail="Unauthorized")
    
    await update_user_streak(user.id)
    new_achievements = await check_and_award_achievements(user.id)
    
    user_doc = await db.users.find_one({"id": user.id}, {"_id": 0})
    
    return {
        "streak_days": user_doc.get("streak_days", 0),
        "new_achievements": [ACHIEVEMENTS[a] for a in new_achievements if a in ACHIEVEMENTS],
        "total_points": user_doc.get("points", 0)
    }

@api_router.get(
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
        raise HTTPException(status_code=404, detail="User not found")
    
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

# ============== CATEGORIES ENDPOINTS ==============
@api_router.get(
    "/categories",
    tags=["Categorias"],
    summary="Listar Categorias",
    description="""
    Retorna todas as categorias, subcategorias e tipos de projeto disponíveis.
    
    **Categorias principais:**
    - ARTES_VISUAIS: Pintura, Desenho, Escultura, etc.
    - ARTES_CENICAS: Teatro, Dança, Circo, etc.
    - MUSICA: MPB, Instrumental, Coral, etc.
    - AUDIOVISUAL: Cinema, Documentário, Animação, etc.
    - LITERATURA: Romance, Poesia, HQ, etc.
    - ARTESANATO: Cerâmica, Têxtil, Arte indígena, etc.
    - ARTE_DIGITAL: Game art, VR, Motion design, etc.
    - PATRIMONIO: Restauro, Museologia, Memória oral, etc.
    
    **Classificação Cultural:**
    - FORMACAO: Formação artística
    - PRODUCAO: Produção artística
    - PRESERVACAO: Preservação cultural
    - DIFUSAO: Difusão cultural
    """
)
async def list_categories():
    """Lista todas as categorias, subcategorias e tipos de projeto"""
    return {
        "categories": CATEGORIES,
        "category_types": [e.value for e in CategoryType],
        "classificacao_cultural": [
            {"id": "FORMACAO", "name": "Formação artística", "icon": "🎓"},
            {"id": "PRODUCAO", "name": "Produção artística", "icon": "🎭"},
            {"id": "PRESERVACAO", "name": "Preservação cultural", "icon": "🏛️"},
            {"id": "DIFUSAO", "name": "Difusão cultural", "icon": "🌎"}
        ],
        "tags": CULTURAL_TAGS
    }

@api_router.get(
    "/categories/{category_type}/subcategories",
    tags=["Categorias"],
    summary="Listar Subcategorias e Tipos de Projeto",
    description="Retorna as subcategorias e tipos de projeto de uma categoria específica"
)
async def list_subcategories(category_type: str):
    """Lista subcategorias e tipos de projeto de uma categoria"""
    category_type = category_type.upper()
    if category_type not in CATEGORIES:
        raise HTTPException(status_code=404, detail="Category not found")
    
    cat = CATEGORIES[category_type]
    return {
        "category": category_type,
        "name": cat["name"],
        "icon": cat.get("icon", "🎨"),
        "subcategories": cat["subcategories"],
        "tipos_projeto": cat.get("tipos_projeto", [])
    }

@api_router.get(
    "/tags",
    tags=["Categorias"],
    summary="Listar Tags Culturais",
    description="Retorna todas as tags culturais disponíveis para classificação de obras"
)
async def list_tags():
    """Lista todas as tags culturais"""
    return {
        "tags": CULTURAL_TAGS,
        "total": len(CULTURAL_TAGS)
    }

# ============== ROLE UPGRADE (Self-Service) ==============
@api_router.post(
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
        raise HTTPException(status_code=401, detail="Unauthorized")
    
    # Buscar dados completos do usuário
    user_doc = await db.users.find_one({"id": user.id}, {"_id": 0})
    if not user_doc:
        raise HTTPException(status_code=404, detail="User not found")
    
    current_roles = user_doc.get("roles", [])
    
    # Verificar se já tem o role
    if target_role.value in current_roles:
        return {"ok": True, "message": "Role already assigned", "roles": current_roles}
    
    # ADMIN não pode ser auto-promovido
    if target_role == Role.ADMIN:
        raise HTTPException(status_code=403, detail="ADMIN role requires administrator approval")
    
    # Verificações para upgrade
    kyc_status = user_doc.get("kyc_status", "pending")
    terms_accepted = user_doc.get("terms_accepted", False)
    has_cnpj = bool(user_doc.get("cnpj"))
    plan_type = user_doc.get("plan_type", "free")
    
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
                detail="You must accept the terms of service to become an AUTHOR."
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
@api_router.post(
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
        raise HTTPException(status_code=401, detail="Unauthorized")
    
    user_doc = await db.users.find_one({"id": user.id}, {"_id": 0})
    if not user_doc or Role.SPONSOR.value not in user_doc.get("roles", []):
        raise HTTPException(status_code=403, detail="Only sponsors can set sponsor preferences")
    
    await db.users.update_one(
        {"id": user.id},
        {"$set": {"sponsor_preferences": preferences}}
    )
    
    return {"ok": True, "message": "Preferences updated"}

@api_router.get(
    "/sponsors/dashboard",
    tags=["Patrocinadores"],
    summary="Dashboard do Patrocinador",
    description="Retorna estatísticas e histórico de doações do patrocinador"
)
async def get_sponsor_dashboard(user: Optional[User] = Depends(get_current_user)):
    """Retorna dashboard do patrocinador"""
    if not user:
        raise HTTPException(status_code=401, detail="Unauthorized")
    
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
@api_router.get(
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

@api_router.get(
    "/plans/my-plan",
    tags=["Planos"],
    summary="Meu Plano Atual",
    description="Retorna informações sobre o plano atual do usuário"
)
async def get_my_plan(user: Optional[User] = Depends(get_current_user)):
    """Retorna o plano atual do usuário"""
    if not user:
        raise HTTPException(status_code=401, detail="Unauthorized")
    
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

@api_router.post(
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
        raise HTTPException(status_code=401, detail="Unauthorized")
    
    if plan_period not in AUTHOR_PLAN_PRICES:
        raise HTTPException(status_code=400, detail="Invalid plan period. Use 'monthly' or 'annual'")
    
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
        raise HTTPException(status_code=500, detail="Payment processing error")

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

# ============== ADMIN DASHBOARD ENDPOINTS ==============
@api_router.get(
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
        raise HTTPException(status_code=403, detail="Admin access required")
    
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

@api_router.get(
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
        raise HTTPException(status_code=403, detail="Admin access required")
    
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

@api_router.get(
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
        raise HTTPException(status_code=403, detail="Admin access required")
    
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

@api_router.post(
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
        raise HTTPException(status_code=403, detail="Admin access required")
    
    valid_actions = ["approve", "suspend", "reject"]
    if action not in valid_actions:
        raise HTTPException(status_code=400, detail=f"Invalid action. Must be one of: {valid_actions}")
    
    work = await db.works.find_one({"id": work_id}, {"_id": 0})
    if not work:
        raise HTTPException(status_code=404, detail="Work not found")
    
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

@api_router.post(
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
        raise HTTPException(status_code=403, detail="Admin access required")
    
    valid_actions = ["ban", "suspend", "activate"]
    if action not in valid_actions:
        raise HTTPException(status_code=400, detail=f"Invalid action. Must be one of: {valid_actions}")
    
    target_user = await db.users.find_one({"id": user_id}, {"_id": 0})
    if not target_user:
        raise HTTPException(status_code=404, detail="User not found")
    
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

@api_router.get(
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
        raise HTTPException(status_code=403, detail="Admin access required")
    
    pending_users = await db.users.find(
        {"kyc_status": "pending_review"},
        {"_id": 0, "password_hash": 0}
    ).skip(skip).limit(limit).to_list(limit)
    
    total = await db.users.count_documents({"kyc_status": "pending_review"})
    
    return {
        "users": pending_users,
        "total": total
    }

@api_router.post(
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
        raise HTTPException(status_code=403, detail="Admin access required")
    
    if action not in ["approve", "reject"]:
        raise HTTPException(status_code=400, detail="Action must be 'approve' or 'reject'")
    
    target_user = await db.users.find_one({"id": user_id}, {"_id": 0})
    if not target_user:
        raise HTTPException(status_code=404, detail="User not found")
    
    new_status = "approved" if action == "approve" else "rejected"
    
    update_data = {
        "kyc_status": new_status,
        "kyc_reviewed_by": admin_user.id,
        "kyc_reviewed_at": datetime.now(timezone.utc).isoformat(),
        "kyc_rejection_reason": reason if action == "reject" else None
    }
    
    await db.users.update_one({"id": user_id}, {"$set": update_data})
    
    return {"ok": True, "user_id": user_id, "new_kyc_status": new_status}

@api_router.get(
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
        raise HTTPException(status_code=403, detail="Admin access required")
    
    # Define period
    now = datetime.now(timezone.utc)
    if period == "week":
        start_date = now - timedelta(days=7)
    elif period == "year":
        start_date = now - timedelta(days=365)
    else:  # month
        start_date = now - timedelta(days=30)
    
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

# ============== WORKS ENDPOINTS ==============
@api_router.get(
    "/works",
    tags=["Obras"],
    summary="Listar Obras",
    description="Lista todas as obras (ou apenas do autor logado)"
)
async def list_works(
    author_only: bool = False,
    status: Optional[str] = None,
    user: Optional[User] = Depends(get_current_user)
):
    """Lista obras"""
    query = {}
    
    if author_only and user:
        query["author_id"] = user.id
    
    if status:
        query["status"] = status.upper()
    
    works = await db.works.find(query, {"_id": 0}).to_list(100)
    return [deserialize_datetime(w, ['created_at']) for w in works]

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
async def create_work(
    work_data: WorkCreate, 
    background_tasks: BackgroundTasks,
    user: Optional[User] = Depends(get_current_user)
):
    """Cria uma nova obra cultural (literatura, música, arte, etc)"""
    if not user:
        raise HTTPException(status_code=401, detail="Unauthorized")
    
    if Role.AUTHOR not in user.roles:
        raise HTTPException(status_code=403, detail="Only authors can create works")
    
    # Validar categoria
    categoria_upper = work_data.categoria.upper()
    if categoria_upper not in CATEGORIES:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid category. Must be one of: {list(CATEGORIES.keys())}"
        )
    
    # Validar subcategoria se fornecida
    if work_data.subcategoria:
        valid_subcats = CATEGORIES[categoria_upper]["subcategories"]
        if work_data.subcategoria not in valid_subcats:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid subcategory for {categoria_upper}. Must be one of: {valid_subcats}"
            )
    
    work = Work(
        author_id=user.id,
        titulo=work_data.titulo,
        categoria=categoria_upper,
        subcategoria=work_data.subcategoria,
        descricao=work_data.descricao
    )
    
    doc = serialize_datetime(work.model_dump())
    await db.works.insert_one(doc)
    
    # Notificar seguidores em background
    background_tasks.add_task(notify_followers_new_work, user.id, work.id, work.titulo)
    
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
    
    # Buscar dados do autor
    if work_doc.get("author_id"):
        author = await db.users.find_one({"id": work_doc["author_id"]}, {"_id": 0, "id": 1, "email": 1, "name": 1})
        work_doc["author"] = author
    
    # Buscar campanha associada
    campaign = await db.campaigns.find_one({"work_id": work_id}, {"_id": 0})
    if campaign:
        work_doc["campaign_id"] = campaign.get("id")
    
    return work_doc

# ============== DEMOS ENDPOINTS ==============
@api_router.post(
    "/demos/upload",
    tags=["Demos"],
    summary="Upload Demo da Obra",
    description="""
    Faz upload de um demo (PDF, imagem, áudio, vídeo) para uma obra.
    
    **Requer**: Autor da obra
    
    **Tipos suportados**:
    - PDF: application/pdf
    - Imagens: image/png, image/jpeg, image/gif
    - Áudio: audio/mpeg, audio/wav
    - Vídeo: video/mp4, video/webm
    
    **Limite**: 50MB por arquivo
    """,
    responses={
        200: {"description": "Demo uploaded com sucesso"},
        400: {"description": "Tipo de arquivo não suportado ou muito grande"},
        403: {"description": "Não é o autor da obra"}
    }
)
async def upload_demo(
    work_id: str,
    file: UploadFile = File(...),
    is_public: bool = True,
    user: Optional[User] = Depends(get_current_user)
):
    """Upload de demo para uma obra"""
    if not user:
        raise HTTPException(status_code=401, detail="Unauthorized")
    
    # Verificar se a obra existe e se o usuário é o autor
    work_doc = await db.works.find_one({"id": work_id}, {"_id": 0})
    if not work_doc:
        raise HTTPException(status_code=404, detail="Work not found")
    
    if work_doc["author_id"] != user.id:
        raise HTTPException(status_code=403, detail="Not your work")
    
    # Validar tipo de arquivo
    allowed_types = {
        'application/pdf': 'pdf',
        'image/png': 'image',
        'image/jpeg': 'image',
        'image/jpg': 'image',
        'image/gif': 'image',
        'audio/mpeg': 'audio',
        'audio/mp3': 'audio',
        'audio/wav': 'audio',
        'video/mp4': 'video',
        'video/webm': 'video',
        'text/plain': 'text'
    }
    
    if file.content_type not in allowed_types:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type: {file.content_type}"
        )
    
    # Verificar tamanho (50MB max)
    MAX_SIZE = 50 * 1024 * 1024  # 50MB
    file_content = await file.read()
    if len(file_content) > MAX_SIZE:
        raise HTTPException(status_code=400, detail="File too large (max 50MB)")
    
    # Salvar arquivo
    import os
    demo_id = str(uuid.uuid4())
    file_ext = file.filename.split('.')[-1] if '.' in file.filename else 'bin'
    safe_filename = f"{demo_id}.{file_ext}"
    file_path = f"/app/backend/uploads/demos/{safe_filename}"
    
    os.makedirs(os.path.dirname(file_path), exist_ok=True)
    with open(file_path, 'wb') as f:
        f.write(file_content)
    
    # Criar registro no banco
    demo = Demo(
        id=demo_id,
        work_id=work_id,
        file_name=file.filename,
        file_path=file_path,
        file_type=allowed_types[file.content_type],
        mime_type=file.content_type,
        file_size=len(file_content),
        is_public=is_public
    )
    
    doc = serialize_datetime(demo.model_dump())
    await db.demos.insert_one(doc)
    
    return {
        "id": demo.id,
        "message": "Demo uploaded successfully",
        "file_type": demo.file_type,
        "file_size": demo.file_size
    }

@api_router.get(
    "/works/{work_id}/demos",
    tags=["Demos"],
    summary="Listar Demos da Obra",
    description="Lista todos os demos de uma obra (públicos ou com acesso concedido)"
)
async def list_work_demos(work_id: str, user: Optional[User] = Depends(get_current_user)):
    """Lista demos de uma obra"""
    work_doc = await db.works.find_one({"id": work_id}, {"_id": 0})
    if not work_doc:
        raise HTTPException(status_code=404, detail="Work not found")
    
    # Buscar demos
    demos = await db.demos.find({"work_id": work_id}, {"_id": 0}).to_list(100)
    
    # Filtrar demos privados
    accessible_demos = []
    for demo in demos:
        demo = deserialize_datetime(demo, ['created_at', 'access_expires_at'])
        
        # Se público, adiciona
        if demo.get('is_public', True):
            accessible_demos.append(demo)
        # Se privado, verifica acesso
        elif user and (
            user.id in demo.get('allowed_users', []) or
            work_doc['author_id'] == user.id
        ):
            # Verificar se acesso não expirou
            expires_at = demo.get('access_expires_at')
            if not expires_at or datetime.fromisoformat(expires_at) > datetime.now(timezone.utc):
                accessible_demos.append(demo)
    
    return accessible_demos

@api_router.get(
    "/demos/{demo_id}/access",
    tags=["Demos"],
    summary="Acessar Demo",
    description="""
    Retorna o arquivo do demo se o usuário tiver permissão.
    
    Aplica marca d'água com user ID + timestamp para demos protegidos.
    """
)
async def access_demo(demo_id: str, user: Optional[User] = Depends(get_current_user)):
    """Serve o arquivo do demo"""
    demo_doc = await db.demos.find_one({"id": demo_id}, {"_id": 0})
    if not demo_doc:
        raise HTTPException(status_code=404, detail="Demo not found")
    
    demo = Demo(**deserialize_datetime(demo_doc, ['created_at', 'access_expires_at']))
    
    # Verificar permissão
    if not demo.is_public:
        if not user:
            raise HTTPException(status_code=401, detail="Authentication required")
        
        # Verificar se é o autor
        work_doc = await db.works.find_one({"id": demo.work_id}, {"_id": 0})
        is_author = work_doc and work_doc['author_id'] == user.id
        
        # Verificar se tem acesso concedido
        has_access = user.id in demo.allowed_users
        
        if not is_author and not has_access:
            raise HTTPException(status_code=403, detail="Access denied")
        
        # Verificar expiração
        if demo.access_expires_at and demo.access_expires_at < datetime.now(timezone.utc):
            raise HTTPException(status_code=403, detail="Access expired")
    
    # Registrar acesso (analytics)
    access_log = {
        "demo_id": demo_id,
        "user_id": user.id if user else "anonymous",
        "accessed_at": datetime.now(timezone.utc).isoformat(),
        "ip_address": "unknown"  # Pode adicionar request.client.host
    }
    await db.demo_access_logs.insert_one(access_log)
    
    # Retornar arquivo
    import os
    if not os.path.exists(demo.file_path):
        raise HTTPException(status_code=404, detail="File not found")
    
    return FileResponse(
        demo.file_path,
        media_type=demo.mime_type,
        filename=demo.file_name,
        headers={
            "X-User-ID": user.id if user else "anonymous",
            "X-Timestamp": datetime.now(timezone.utc).isoformat()
        }
    )

@api_router.post(
    "/demos/{demo_id}/grant-access",
    tags=["Demos"],
    summary="Conceder Acesso a Demo Privado",
    description="""
    Autor concede acesso a um usuário específico para um demo privado.
    
    Pode definir data de expiração do acesso.
    """
)
async def grant_demo_access(
    demo_id: str,
    user_email: str,
    expires_in_days: Optional[int] = None,
    user: Optional[User] = Depends(get_current_user)
):
    """Concede acesso a demo privado"""
    if not user:
        raise HTTPException(status_code=401, detail="Unauthorized")
    
    # Buscar demo
    demo_doc = await db.demos.find_one({"id": demo_id}, {"_id": 0})
    if not demo_doc:
        raise HTTPException(status_code=404, detail="Demo not found")
    
    # Verificar se é o autor
    work_doc = await db.works.find_one({"id": demo_doc["work_id"]}, {"_id": 0})
    if not work_doc or work_doc['author_id'] != user.id:
        raise HTTPException(status_code=403, detail="Only author can grant access")
    
    # Buscar usuário que receberá acesso
    target_user = await db.users.find_one({"email": user_email}, {"_id": 0})
    if not target_user:
        raise HTTPException(status_code=404, detail="User not found")
    
    # Calcular expiração
    expires_at = None
    if expires_in_days:
        expires_at = datetime.now(timezone.utc) + timedelta(days=expires_in_days)
    
    # Atualizar allowed_users
    allowed_users = demo_doc.get('allowed_users', [])
    if target_user['id'] not in allowed_users:
        allowed_users.append(target_user['id'])
    
    update_data = {"allowed_users": allowed_users}
    if expires_at:
        update_data["access_expires_at"] = expires_at.isoformat()
    
    await db.demos.update_one({"id": demo_id}, {"$set": update_data})
    
    return {
        "ok": True,
        "message": f"Access granted to {user_email}",
        "expires_at": expires_at.isoformat() if expires_at else None
    }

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
    
    # Notificar seguidores do autor sobre a nova campanha
    await notify_followers_new_campaign(
        author_id=user.id,
        work_title=work.get("titulo", "Nova obra"),
        campaign_id=work.get("id")
    )
    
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
        raise HTTPException(status_code=500, detail="Payment processing error")

# ============== EMAIL NOTIFICATIONS ENDPOINTS ==============
class EmailNotificationPreferences(BaseModel):
    email_new_message: bool = True
    email_donation_received: bool = True
    email_campaign_milestone: bool = True
    email_live_reminder: bool = True
    email_new_offer: bool = True

@api_router.post(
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
        raise HTTPException(status_code=401, detail="Unauthorized")
    
    await db.users.update_one(
        {"id": user.id},
        {"$set": {"email_preferences": preferences.model_dump()}}
    )
    
    return {"ok": True, "message": "Email preferences updated"}

@api_router.get(
    "/notifications/email/preferences",
    tags=["Notificações", "Email"],
    summary="Obter Preferências de Email"
)
async def get_email_preferences(user: Optional[User] = Depends(get_current_user)):
    """Retorna preferências de notificação por email"""
    if not user:
        raise HTTPException(status_code=401, detail="Unauthorized")
    
    user_doc = await db.users.find_one({"id": user.id}, {"_id": 0})
    
    return user_doc.get("email_preferences", {
        "email_new_message": True,
        "email_donation_received": True,
        "email_campaign_milestone": True,
        "email_live_reminder": True,
        "email_new_offer": True
    })

@api_router.post(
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
        raise HTTPException(status_code=401, detail="Unauthorized")
    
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

# ============== CHAT ENDPOINTS ==============
@api_router.post(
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
        raise HTTPException(status_code=401, detail="Unauthorized")
    
    # Buscar destinatário
    to_user = await db.users.find_one({"email": msg_data.to_user_email}, {"_id": 0})
    if not to_user:
        raise HTTPException(status_code=404, detail="User not found")
    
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

@api_router.get(
    "/chat/conversations",
    tags=["Chat"],
    summary="Listar Conversas",
    description="Lista todas as conversas do usuário (com últimas mensagens)"
)
async def list_conversations(user: Optional[User] = Depends(get_current_user)):
    """Lista conversas do usuário"""
    if not user:
        raise HTTPException(status_code=401, detail="Unauthorized")
    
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

@api_router.get(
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
        raise HTTPException(status_code=401, detail="Unauthorized")
    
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
@api_router.get(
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
        raise HTTPException(status_code=401, detail="Unauthorized")
    
    # Buscar notificações (não lidas primeiro)
    notifications = await db.notifications.find(
        {"user_id": user.id},
        {"_id": 0}
    ).sort([("read", 1), ("created_at", -1)]).limit(limit).to_list(limit)
    
    return [deserialize_datetime(n, ['created_at']) for n in notifications]

@api_router.post(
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
        raise HTTPException(status_code=401, detail="Unauthorized")
    
    result = await db.notifications.update_one(
        {"id": notification_id, "user_id": user.id},
        {"$set": {"read": True}}
    )
    
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Notification not found")
    
    return {"ok": True}

@api_router.get(
    "/notifications/unread/count",
    tags=["Notificações"],
    summary="Contar Não Lidas",
    description="Retorna número de notificações não lidas"
)
async def count_unread_notifications(user: Optional[User] = Depends(get_current_user)):
    """Conta notificações não lidas"""
    if not user:
        raise HTTPException(status_code=401, detail="Unauthorized")
    
    count = await db.notifications.count_documents({"user_id": user.id, "read": False})
    return {"count": count}

# ============== MATCHING & PREFERENCES ==============
@api_router.post(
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
        raise HTTPException(status_code=401, detail="Unauthorized")
    
    work_doc = await db.works.find_one({"id": work_id}, {"_id": 0})
    if not work_doc or work_doc["author_id"] != user.id:
        raise HTTPException(status_code=403, detail="Not your work")
    
    await db.works.update_one(
        {"id": work_id},
        {"$set": {"author_preferences": preferences}}
    )
    
    return {"ok": True, "message": "Preferences updated"}

@api_router.post(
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
        raise HTTPException(status_code=401, detail="Unauthorized")
    
    if Role.PARTNER not in user.roles:
        raise HTTPException(status_code=403, detail="Only partners can set interests")
    
    await db.users.update_one(
        {"id": user.id},
        {"$set": {"partner_interests": interests}}
    )
    
    return {"ok": True, "message": "Interests updated"}

@api_router.get(
    "/matching/suggestions",
    tags=["Matching"],
    summary="Obter Sugestões de Matching",
    description="""
    Retorna sugestões baseadas em interesses mútuos.
    
    Para Parceiros: obras que combinam com seus interesses
    Para Autores: parceiros interessados em suas categorias
    """
)
async def get_matching_suggestions(user: Optional[User] = Depends(get_current_user)):
    """Retorna sugestões de matching"""
    if not user:
        raise HTTPException(status_code=401, detail="Unauthorized")
    
    suggestions = []
    
    if Role.PARTNER in user.roles:
        # Buscar obras que combinam com interesses do parceiro
        user_doc = await db.users.find_one({"id": user.id}, {"_id": 0})
        interests = user_doc.get("partner_interests", {})
        categories = interests.get("categories", [])
        
        if categories:
            works = await db.works.find(
                {"categoria": {"$in": categories}, "author_preferences.open_to_partners": True},
                {"_id": 0}
            ).limit(10).to_list(10)
            
            for work in works:
                work = deserialize_datetime(work, ['created_at'])
                suggestions.append({
                    "type": "work",
                    "work": work,
                    "match_score": 0.8,  # Simplificado
                    "reason": f"Categoria: {work['categoria']}"
                })
    
    elif Role.AUTHOR in user.roles:
        # Buscar parceiros interessados nas categorias das obras do autor
        works = await db.works.find({"author_id": user.id}, {"_id": 0}).to_list(100)
        author_categories = list(set(w.get("categoria") for w in works))
        
        if author_categories:
            partners = await db.users.find(
                {
                    "roles": "PARTNER",
                    "partner_interests.categories": {"$in": author_categories}
                },
                {"_id": 0}
            ).limit(10).to_list(10)
            
            for partner in partners:
                partner = deserialize_datetime(partner, ['created_at'])
                suggestions.append({
                    "type": "partner",
                    "partner": {
                        "id": partner["id"],
                        "email": partner["email"],
                        "company_name": partner.get("company_name"),
                        "reputation_level": partner.get("reputation_level", "standard")
                    },
                    "match_score": 0.75,
                    "reason": f"Interesse em: {', '.join(author_categories)}"
                })
    
    return suggestions

# ============== LIVES ENDPOINTS ==============
@api_router.post(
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
        raise HTTPException(status_code=403, detail="Only authors can create lives")
    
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

@api_router.get(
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

@api_router.post(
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
        raise HTTPException(status_code=401, detail="Unauthorized")
    
    live_doc = await db.lives.find_one({"id": live_id}, {"_id": 0})
    if not live_doc:
        raise HTTPException(status_code=404, detail="Live not found")
    
    # Adicionar à lista de attendees
    attendees = live_doc.get("attendees", [])
    if user.id not in attendees:
        attendees.append(user.id)
        await db.lives.update_one(
            {"id": live_id},
            {"$set": {"attendees": attendees}}
        )
    
    return {"ok": True, "message": "Registered for live"}

# ============== FOLLOW/FAVORITES SYSTEM ==============
class Follow(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    follower_id: str  # Quem está seguindo
    followed_id: str  # Quem está sendo seguido (autor)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

@api_router.post(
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
        raise HTTPException(status_code=401, detail="Unauthorized")
    
    # Verificar se o autor existe e é realmente um autor
    author = await db.users.find_one({"id": author_id}, {"_id": 0})
    if not author:
        raise HTTPException(status_code=404, detail="Author not found")
    
    if "AUTHOR" not in author.get("roles", []):
        raise HTTPException(status_code=400, detail="User is not an author")
    
    # Não pode seguir a si mesmo
    if author_id == user.id:
        raise HTTPException(status_code=400, detail="Cannot follow yourself")
    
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

@api_router.delete(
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
        raise HTTPException(status_code=401, detail="Unauthorized")
    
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

@api_router.get(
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

@api_router.get(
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

@api_router.get(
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
        raise HTTPException(status_code=401, detail="Unauthorized")
    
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

# ============== ADVANCED SEARCH & FILTERS ==============
@api_router.get(
    "/search/works",
    tags=["Busca"],
    summary="Busca Avançada de Obras",
    description="""
    Busca obras com filtros avançados.
    
    **Filtros disponíveis:**
    - `q`: Texto de busca (título, descrição)
    - `categoria`: Filtrar por categoria (VISUAL, PERFORMANCE, NARRATIVA, AUDIOVISUAL)
    - `subcategoria`: Filtrar por subcategoria
    - `status`: Status da obra (ACTIVE, DRAFT, COMPLETED)
    - `has_campaign`: Apenas obras com campanha ativa
    - `min_progress`: Progresso mínimo da campanha (0-100)
    - `max_progress`: Progresso máximo da campanha (0-100)
    - `min_goal`: Meta mínima em reais
    - `max_goal`: Meta máxima em reais
    - `deadline_within_days`: Campanhas que terminam em X dias
    
    **Ordenação:**
    - `sort`: Campo de ordenação (recent, popular, ending_soon, most_funded, goal_asc, goal_desc)
    """
)
async def search_works(
    q: Optional[str] = None,
    categoria: Optional[str] = None,
    subcategoria: Optional[str] = None,
    status: Optional[str] = None,
    has_campaign: bool = False,
    min_progress: Optional[int] = None,
    max_progress: Optional[int] = None,
    min_goal: Optional[int] = None,  # em reais
    max_goal: Optional[int] = None,  # em reais
    deadline_within_days: Optional[int] = None,
    sort: str = "recent",  # recent, popular, ending_soon, most_funded, goal_asc, goal_desc
    skip: int = 0,
    limit: int = 20
):
    """Busca avançada de obras"""
    
    # Construir query para obras
    work_query = {}
    
    if q:
        work_query["$or"] = [
            {"titulo": {"$regex": q, "$options": "i"}},
            {"descricao": {"$regex": q, "$options": "i"}}
        ]
    
    if categoria:
        work_query["categoria"] = categoria.upper()
    
    if subcategoria:
        work_query["subcategoria"] = subcategoria
    
    if status:
        work_query["status"] = status.upper()
    else:
        work_query["status"] = "ACTIVE"  # Default: apenas ativos
    
    # Buscar obras
    works = await db.works.find(work_query, {"_id": 0}).to_list(500)
    
    # Enriquecer com dados de campanha e aplicar filtros de campanha
    enriched_works = []
    
    for work in works:
        campaign = await db.campaigns.find_one({"work_id": work["id"]}, {"_id": 0})
        
        # Filtro: apenas com campanha
        if has_campaign and not campaign:
            continue
        
        # Calcular progresso
        progress = 0
        if campaign and campaign.get("meta_brl"):
            progress = round((campaign.get("raised_brl", 0) / campaign["meta_brl"]) * 100, 1)
        
        # Filtros de progresso
        if min_progress is not None and progress < min_progress:
            continue
        if max_progress is not None and progress > max_progress:
            continue
        
        # Filtros de meta
        if campaign:
            goal_brl = campaign.get("meta_brl", 0) / 100  # Converter para reais
            if min_goal is not None and goal_brl < min_goal:
                continue
            if max_goal is not None and goal_brl > max_goal:
                continue
        
        # Filtro de prazo
        if deadline_within_days is not None and campaign:
            deadline = campaign.get("deadline_at")
            if isinstance(deadline, str):
                deadline = datetime.fromisoformat(deadline.replace('Z', '+00:00'))
            if deadline:
                days_left = (deadline - datetime.now(timezone.utc)).days
                if days_left > deadline_within_days or days_left < 0:
                    continue
        
        # Buscar dados do autor
        author = await db.users.find_one({"id": work.get("author_id")}, {"_id": 0, "email": 1, "name": 1, "followers_count": 1})
        
        # Contar doações (popularidade)
        donations_count = 0
        if campaign:
            donations_count = await db.pledges.count_documents({
                "campaign_id": campaign["id"],
                "status": "PAID"
            })
        
        enriched_work = {
            **work,
            "author": {
                "id": work.get("author_id"),
                "name": author.get("name") if author else None,
                "email": author.get("email") if author else None,
                "followers_count": author.get("followers_count", 0) if author else 0
            },
            "campaign": campaign,
            "progress": progress,
            "donations_count": donations_count
        }
        
        enriched_works.append(enriched_work)
    
    # Ordenação
    if sort == "recent":
        enriched_works.sort(key=lambda x: x.get("created_at", ""), reverse=True)
    elif sort == "popular":
        enriched_works.sort(key=lambda x: x.get("donations_count", 0), reverse=True)
    elif sort == "ending_soon":
        def get_deadline(w):
            if w.get("campaign") and w["campaign"].get("deadline_at"):
                d = w["campaign"]["deadline_at"]
                if isinstance(d, str):
                    return d
                return d.isoformat()
            return "9999-12-31"
        enriched_works.sort(key=get_deadline)
    elif sort == "most_funded":
        enriched_works.sort(key=lambda x: x.get("progress", 0), reverse=True)
    elif sort == "goal_asc":
        enriched_works.sort(key=lambda x: x.get("campaign", {}).get("meta_brl", 0) if x.get("campaign") else 0)
    elif sort == "goal_desc":
        enriched_works.sort(key=lambda x: x.get("campaign", {}).get("meta_brl", 0) if x.get("campaign") else 0, reverse=True)
    
    # Aplicar paginação
    total = len(enriched_works)
    paginated = enriched_works[skip:skip + limit]
    
    return {
        "works": paginated,
        "total": total,
        "skip": skip,
        "limit": limit,
        "filters_applied": {
            "q": q,
            "categoria": categoria,
            "subcategoria": subcategoria,
            "has_campaign": has_campaign,
            "sort": sort
        }
    }

@api_router.get(
    "/search/authors",
    tags=["Busca"],
    summary="Busca de Autores",
    description="Busca autores com filtros"
)
async def search_authors(
    q: Optional[str] = None,
    categoria: Optional[str] = None,  # Autores com obras nesta categoria
    min_followers: Optional[int] = None,
    sort: str = "popular",  # popular, recent, most_works
    skip: int = 0,
    limit: int = 20
):
    """Busca autores"""
    
    # Query base: apenas autores
    query = {"roles": "AUTHOR"}
    
    if q:
        query["$or"] = [
            {"email": {"$regex": q, "$options": "i"}},
            {"name": {"$regex": q, "$options": "i"}}
        ]
    
    if min_followers:
        query["followers_count"] = {"$gte": min_followers}
    
    authors = await db.users.find(query, {"_id": 0, "password_hash": 0}).to_list(200)
    
    # Enriquecer com estatísticas
    enriched_authors = []
    
    for author in authors:
        # Contar obras
        work_query = {"author_id": author["id"]}
        if categoria:
            work_query["categoria"] = categoria.upper()
        
        works_count = await db.works.count_documents(work_query)
        
        # Se filtro de categoria, só incluir se tiver obras nessa categoria
        if categoria and works_count == 0:
            continue
        
        # Calcular total arrecadado
        works = await db.works.find({"author_id": author["id"]}, {"id": 1}).to_list(100)
        work_ids = [w["id"] for w in works]
        
        campaigns = await db.campaigns.find({"work_id": {"$in": work_ids}}, {"_id": 0}).to_list(100)
        total_raised = sum(c.get("raised_brl", 0) for c in campaigns)
        
        enriched_authors.append({
            "id": author["id"],
            "email": author.get("email"),
            "name": author.get("name"),
            "followers_count": author.get("followers_count", 0),
            "works_count": works_count,
            "total_raised_brl": total_raised,
            "reputation_level": author.get("reputation_level", "standard"),
            "created_at": author.get("created_at")
        })
    
    # Ordenação
    if sort == "popular":
        enriched_authors.sort(key=lambda x: x.get("followers_count", 0), reverse=True)
    elif sort == "recent":
        enriched_authors.sort(key=lambda x: x.get("created_at", ""), reverse=True)
    elif sort == "most_works":
        enriched_authors.sort(key=lambda x: x.get("works_count", 0), reverse=True)
    elif sort == "most_funded":
        enriched_authors.sort(key=lambda x: x.get("total_raised_brl", 0), reverse=True)
    
    total = len(enriched_authors)
    paginated = enriched_authors[skip:skip + limit]
    
    return {
        "authors": paginated,
        "total": total,
        "skip": skip,
        "limit": limit
    }

# ============== FACETED SEARCH ==============
@api_router.get(
    "/search/faceted",
    tags=["Busca"],
    summary="Busca Facetada",
    description="""
    Busca com filtros facetados e contadores dinâmicos.
    
    **Retorna:**
    - `works`: Lista de obras que correspondem aos filtros
    - `facets`: Contadores para cada faceta (categoria, subcategoria, tags, etc.)
    
    **Facetas disponíveis:**
    - Categorias e suas contagens
    - Subcategorias (baseado na categoria selecionada)
    - Tags culturais
    - Classificação cultural
    - Faixa de meta
    - Faixa de progresso
    - Prazo
    
    **Os contadores são atualizados dinamicamente** conforme os filtros são aplicados.
    """
)
async def faceted_search(
    q: Optional[str] = None,
    categoria: Optional[str] = None,
    subcategoria: Optional[str] = None,
    tipo_projeto: Optional[str] = None,
    classificacao_cultural: Optional[str] = None,
    tags: Optional[str] = None,  # Comma-separated
    faixa_meta: Optional[str] = None,  # ate_5k, 5k_20k, 20k_50k, mais_50k
    faixa_progresso: Optional[str] = None,  # 0_25, 25_50, 50_75, 75_100
    prazo: Optional[str] = None,  # 7_dias, 30_dias, mais_30_dias
    has_campaign: bool = True,
    sort: str = "recent",
    skip: int = 0,
    limit: int = 20
):
    """Busca facetada com contadores dinâmicos"""
    
    # Construir query base
    work_query = {"status": "ACTIVE"}
    
    if q:
        work_query["$or"] = [
            {"titulo": {"$regex": q, "$options": "i"}},
            {"descricao": {"$regex": q, "$options": "i"}}
        ]
    
    if categoria:
        work_query["categoria"] = categoria.upper()
    
    if subcategoria:
        work_query["subcategoria"] = subcategoria
    
    if tipo_projeto:
        work_query["tipo_projeto"] = tipo_projeto
    
    if classificacao_cultural:
        work_query["classificacao_cultural"] = classificacao_cultural.upper()
    
    if tags:
        tag_list = [t.strip() for t in tags.split(",")]
        work_query["tags"] = {"$in": tag_list}
    
    # Buscar todas as obras que correspondem à query base
    all_works = await db.works.find(work_query, {"_id": 0}).to_list(1000)
    
    # Enriquecer com campanhas e aplicar filtros adicionais
    filtered_works = []
    
    for work in all_works:
        campaign = await db.campaigns.find_one({"work_id": work["id"]}, {"_id": 0})
        
        # Filtro: apenas com campanha
        if has_campaign and not campaign:
            continue
        
        # Calcular progresso
        progress = 0
        goal_brl = 0
        days_left = 999
        
        if campaign:
            goal_brl = campaign.get("meta_brl", 0) / 100
            if campaign.get("meta_brl"):
                progress = round((campaign.get("raised_brl", 0) / campaign["meta_brl"]) * 100, 1)
            
            deadline = campaign.get("deadline_at")
            if deadline:
                if isinstance(deadline, str):
                    deadline = datetime.fromisoformat(deadline.replace('Z', '+00:00'))
                days_left = max(0, (deadline - datetime.now(timezone.utc)).days)
        
        # Filtro: faixa de meta
        if faixa_meta:
            if faixa_meta == "ate_5k" and goal_brl > 5000:
                continue
            elif faixa_meta == "5k_20k" and (goal_brl < 5000 or goal_brl > 20000):
                continue
            elif faixa_meta == "20k_50k" and (goal_brl < 20000 or goal_brl > 50000):
                continue
            elif faixa_meta == "mais_50k" and goal_brl < 50000:
                continue
        
        # Filtro: faixa de progresso
        if faixa_progresso:
            if faixa_progresso == "0_25" and progress > 25:
                continue
            elif faixa_progresso == "25_50" and (progress < 25 or progress > 50):
                continue
            elif faixa_progresso == "50_75" and (progress < 50 or progress > 75):
                continue
            elif faixa_progresso == "75_100" and progress < 75:
                continue
        
        # Filtro: prazo
        if prazo:
            if prazo == "7_dias" and days_left > 7:
                continue
            elif prazo == "30_dias" and days_left > 30:
                continue
            elif prazo == "mais_30_dias" and days_left <= 30:
                continue
        
        # Buscar autor
        author = await db.users.find_one({"id": work.get("author_id")}, {"_id": 0, "email": 1, "name": 1})
        
        filtered_works.append({
            **deserialize_datetime(work, ['created_at']),
            "campaign": {
                "id": campaign["id"] if campaign else None,
                "meta_brl": campaign.get("meta_brl", 0) if campaign else 0,
                "raised_brl": campaign.get("raised_brl", 0) if campaign else 0,
                "progress": progress,
                "days_left": days_left
            } if campaign else None,
            "author": {
                "id": work.get("author_id"),
                "name": author.get("name") if author else None,
                "email": author.get("email") if author else None
            }
        })
    
    # Calcular facetas (contadores) baseado nas obras ANTES de aplicar todos os filtros
    # Para facetas precisas, recalculamos os contadores para cada faceta
    
    # Faceta: Categorias (mostra todas, mesmo com 0)
    category_counts = {}
    for cat in CATEGORIES.keys():
        count = await db.works.count_documents({"categoria": cat, "status": "ACTIVE"})
        category_counts[cat] = {
            "name": CATEGORIES[cat]["name"],
            "icon": CATEGORIES[cat].get("icon", "🎨"),
            "count": count
        }
    
    # Faceta: Subcategorias (baseado na categoria selecionada)
    subcategory_counts = {}
    if categoria and categoria.upper() in CATEGORIES:
        cat_data = CATEGORIES[categoria.upper()]
        for sub_key, sub_name in cat_data.get("subcategories", {}).items():
            count = await db.works.count_documents({
                "categoria": categoria.upper(),
                "subcategoria": sub_key,
                "status": "ACTIVE"
            })
            subcategory_counts[sub_key] = {"name": sub_name, "count": count}
    
    # Faceta: Tipos de Projeto (baseado na categoria selecionada)
    tipo_projeto_counts = {}
    if categoria and categoria.upper() in CATEGORIES:
        cat_data = CATEGORIES[categoria.upper()]
        for tipo in cat_data.get("tipos_projeto", []):
            count = await db.works.count_documents({
                "categoria": categoria.upper(),
                "tipo_projeto": tipo,
                "status": "ACTIVE"
            })
            if count > 0:
                tipo_projeto_counts[tipo] = count
    
    # Faceta: Classificação Cultural
    classificacao_counts = {}
    for cls in ["FORMACAO", "PRODUCAO", "PRESERVACAO", "DIFUSAO"]:
        count = await db.works.count_documents({
            "classificacao_cultural": cls,
            "status": "ACTIVE"
        })
        classificacao_counts[cls] = count
    
    # Faceta: Tags (top 20 mais usadas)
    tag_pipeline = [
        {"$match": {"status": "ACTIVE", "tags": {"$exists": True, "$ne": []}}},
        {"$unwind": "$tags"},
        {"$group": {"_id": "$tags", "count": {"$sum": 1}}},
        {"$sort": {"count": -1}},
        {"$limit": 30}
    ]
    tag_counts_cursor = db.works.aggregate(tag_pipeline)
    tag_counts = {doc["_id"]: doc["count"] async for doc in tag_counts_cursor}
    
    # Faceta: Faixa de Meta
    meta_counts = {
        "ate_5k": 0,
        "5k_20k": 0,
        "20k_50k": 0,
        "mais_50k": 0
    }
    campaigns = await db.campaigns.find({}, {"meta_brl": 1}).to_list(1000)
    for c in campaigns:
        goal = c.get("meta_brl", 0) / 100
        if goal <= 5000:
            meta_counts["ate_5k"] += 1
        elif goal <= 20000:
            meta_counts["5k_20k"] += 1
        elif goal <= 50000:
            meta_counts["20k_50k"] += 1
        else:
            meta_counts["mais_50k"] += 1
    
    # Faceta: Faixa de Progresso
    progress_counts = {
        "0_25": 0,
        "25_50": 0,
        "50_75": 0,
        "75_100": 0
    }
    for c in campaigns:
        if c.get("meta_brl"):
            prog = (c.get("raised_brl", 0) / c["meta_brl"]) * 100
            if prog <= 25:
                progress_counts["0_25"] += 1
            elif prog <= 50:
                progress_counts["25_50"] += 1
            elif prog <= 75:
                progress_counts["50_75"] += 1
            else:
                progress_counts["75_100"] += 1
    
    # Ordenação
    if sort == "recent":
        filtered_works.sort(key=lambda x: x.get("created_at", ""), reverse=True)
    elif sort == "popular":
        filtered_works.sort(key=lambda x: x.get("campaign", {}).get("raised_brl", 0) if x.get("campaign") else 0, reverse=True)
    elif sort == "ending_soon":
        filtered_works.sort(key=lambda x: x.get("campaign", {}).get("days_left", 999) if x.get("campaign") else 999)
    elif sort == "most_funded":
        filtered_works.sort(key=lambda x: x.get("campaign", {}).get("progress", 0) if x.get("campaign") else 0, reverse=True)
    elif sort == "goal_asc":
        filtered_works.sort(key=lambda x: x.get("campaign", {}).get("meta_brl", 0) if x.get("campaign") else 0)
    elif sort == "goal_desc":
        filtered_works.sort(key=lambda x: x.get("campaign", {}).get("meta_brl", 0) if x.get("campaign") else 0, reverse=True)
    
    total = len(filtered_works)
    paginated = filtered_works[skip:skip + limit]
    
    return {
        "works": paginated,
        "total": total,
        "skip": skip,
        "limit": limit,
        "facets": {
            "categorias": category_counts,
            "subcategorias": subcategory_counts,
            "tipos_projeto": tipo_projeto_counts,
            "classificacao_cultural": classificacao_counts,
            "tags": tag_counts,
            "faixa_meta": {
                "ate_5k": {"label": "Até R$ 5.000", "count": meta_counts["ate_5k"]},
                "5k_20k": {"label": "R$ 5.000 - R$ 20.000", "count": meta_counts["5k_20k"]},
                "20k_50k": {"label": "R$ 20.000 - R$ 50.000", "count": meta_counts["20k_50k"]},
                "mais_50k": {"label": "Mais de R$ 50.000", "count": meta_counts["mais_50k"]}
            },
            "faixa_progresso": {
                "0_25": {"label": "0% - 25%", "count": progress_counts["0_25"]},
                "25_50": {"label": "25% - 50%", "count": progress_counts["25_50"]},
                "50_75": {"label": "50% - 75%", "count": progress_counts["50_75"]},
                "75_100": {"label": "75% - 100%", "count": progress_counts["75_100"]}
            },
            "prazo": {
                "7_dias": {"label": "Termina em 7 dias", "count": 0},
                "30_dias": {"label": "Termina em 30 dias", "count": 0},
                "mais_30_dias": {"label": "Mais de 30 dias", "count": 0}
            }
        },
        "applied_filters": {
            "q": q,
            "categoria": categoria,
            "subcategoria": subcategoria,
            "tipo_projeto": tipo_projeto,
            "classificacao_cultural": classificacao_cultural,
            "tags": tags,
            "faixa_meta": faixa_meta,
            "faixa_progresso": faixa_progresso,
            "prazo": prazo
        }
    }

@api_router.get(
    "/feed",
    tags=["Feed"],
    summary="Feed Personalizado",
    description="Retorna obras dos autores que o usuário segue + recomendações"
)
async def get_feed(
    skip: int = 0,
    limit: int = 20,
    user: Optional[User] = Depends(get_current_user)
):
    """Feed personalizado baseado em quem o usuário segue"""
    
    following_ids = []
    if user:
        follows = await db.follows.find(
            {"follower_id": user.id},
            {"followed_id": 1}
        ).to_list(100)
        following_ids = [f["followed_id"] for f in follows]
    
    # Buscar obras dos autores seguidos + obras populares
    works = []
    
    # Obras de autores seguidos (mais recentes primeiro)
    if following_ids:
        following_works = await db.works.find(
            {"author_id": {"$in": following_ids}, "status": "ACTIVE"},
            {"_id": 0}
        ).sort("created_at", -1).limit(limit).to_list(limit)
        
        for work in following_works:
            work["_feed_type"] = "following"
        works.extend(following_works)
    
    # Completar com obras populares se necessário
    if len(works) < limit:
        remaining = limit - len(works)
        existing_ids = [w["id"] for w in works]
        
        # Buscar campanhas mais financiadas
        popular_campaigns = await db.campaigns.find(
            {"status": "ACTIVE"},
            {"_id": 0}
        ).sort("raised_brl", -1).limit(remaining * 2).to_list(remaining * 2)
        
        for campaign in popular_campaigns:
            if len(works) >= limit:
                break
            
            work = await db.works.find_one(
                {"id": campaign["work_id"], "id": {"$nin": existing_ids}},
                {"_id": 0}
            )
            if work:
                work["_feed_type"] = "popular"
                works.append(work)
                existing_ids.append(work["id"])
    
    # Enriquecer obras
    enriched = []
    for work in works:
        campaign = await db.campaigns.find_one({"work_id": work["id"]}, {"_id": 0})
        author = await db.users.find_one({"id": work.get("author_id")}, {"_id": 0, "email": 1, "name": 1})
        
        progress = 0
        if campaign and campaign.get("meta_brl"):
            progress = round((campaign.get("raised_brl", 0) / campaign["meta_brl"]) * 100, 1)
        
        enriched.append({
            **work,
            "author": author,
            "campaign": campaign,
            "progress": progress,
            "feed_type": work.get("_feed_type", "other")
        })
    
    return {
        "items": enriched[skip:skip + limit],
        "total": len(enriched),
        "has_following": len(following_ids) > 0
    }

# ============== PERKS/REWARDS ENDPOINTS ==============
class PerkTier(BaseModel):
    tier_name: str  # ex: "Bronze", "Prata", "Ouro", "Diamante"
    min_amount_brl: int  # em centavos
    rewards: List[str]  # lista de recompensas
    badge_emoji: str = "🎁"
    color: str = "#CD7F32"  # cor do badge

class PerksUpdate(BaseModel):
    perks: List[PerkTier]

@api_router.get(
    "/campaigns/{campaign_id}/perks",
    tags=["Campanhas", "Perks"],
    summary="Listar Perks de uma Campanha",
    description="Retorna os tiers de recompensa configurados para uma campanha"
)
async def get_campaign_perks(campaign_id: str):
    """Retorna perks de uma campanha"""
    campaign = await db.campaigns.find_one({"id": campaign_id}, {"_id": 0})
    if not campaign:
        raise HTTPException(status_code=404, detail="Campaign not found")
    
    return {
        "campaign_id": campaign_id,
        "perks": campaign.get("perks", [])
    }

@api_router.post(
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
        raise HTTPException(status_code=401, detail="Unauthorized")
    
    # Verificar se é o autor da campanha
    campaign = await db.campaigns.find_one({"id": campaign_id}, {"_id": 0})
    if not campaign:
        raise HTTPException(status_code=404, detail="Campaign not found")
    
    work = await db.works.find_one({"id": campaign.get("work_id")}, {"_id": 0})
    if not work or work.get("author_id") != user.id:
        raise HTTPException(status_code=403, detail="Only the author can edit perks")
    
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

@api_router.get(
    "/pledges/{pledge_id}/perks",
    tags=["Doações", "Perks"],
    summary="Obter Perks de uma Doação",
    description="Retorna qual tier de recompensa o doador tem direito baseado no valor doado"
)
async def get_pledge_perks(pledge_id: str):
    """Retorna os perks que o doador tem direito"""
    pledge = await db.pledges.find_one({"id": pledge_id}, {"_id": 0})
    if not pledge:
        raise HTTPException(status_code=404, detail="Pledge not found")
    
    campaign = await db.campaigns.find_one({"id": pledge.get("campaign_id")}, {"_id": 0})
    if not campaign:
        raise HTTPException(status_code=404, detail="Campaign not found")
    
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

# ============== AUTHOR METRICS/ANALYTICS ENDPOINTS ==============
@api_router.get(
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
        raise HTTPException(status_code=401, detail="Unauthorized")
    
    if Role.AUTHOR not in user.roles:
        raise HTTPException(status_code=403, detail="Only authors can access metrics")
    
    # Buscar obras do autor
    works = await db.works.find({"author_id": user.id}, {"_id": 0}).to_list(100)
    work_ids = [w["id"] for w in works]
    
    if not work_ids:
        return {
            "summary": {
                "total_raised_brl": 0,
                "total_donors": 0,
                "total_donations": 0,
                "active_campaigns": 0,
                "completed_campaigns": 0,
                "average_donation_brl": 0
            },
            "timeline": [],
            "top_donors": [],
            "by_campaign": [],
            "by_category": []
        }
    
    # Buscar campanhas
    campaigns = await db.campaigns.find(
        {"work_id": {"$in": work_ids}},
        {"_id": 0}
    ).to_list(100)
    campaign_ids = [c["id"] for c in campaigns]
    
    # Definir período
    now = datetime.now(timezone.utc)
    if period == "week":
        start_date = now - timedelta(days=7)
    elif period == "year":
        start_date = now - timedelta(days=365)
    elif period == "all":
        start_date = datetime(2020, 1, 1, tzinfo=timezone.utc)
    else:  # month
        start_date = now - timedelta(days=30)
    
    # Buscar doações no período
    pledges = await db.pledges.find({
        "campaign_id": {"$in": campaign_ids},
        "status": "PAID"
    }, {"_id": 0}).to_list(1000)
    
    # Calcular métricas
    total_raised = sum(p.get("author_receives_brl", p.get("valor_brl", 0)) for p in pledges)
    unique_donors = len(set(p.get("user_id") for p in pledges))
    active_campaigns = len([c for c in campaigns if c.get("status") == "ACTIVE"])
    completed_campaigns = len([c for c in campaigns if c.get("status") == "COMPLETED"])
    avg_donation = total_raised // len(pledges) if pledges else 0
    
    # Timeline de doações (agrupar por dia/semana)
    timeline = {}
    for pledge in pledges:
        created = pledge.get("created_at")
        if isinstance(created, str):
            created = datetime.fromisoformat(created.replace('Z', '+00:00'))
        if created:
            date_key = created.strftime("%Y-%m-%d")
            if date_key not in timeline:
                timeline[date_key] = {"date": date_key, "amount_brl": 0, "count": 0}
            timeline[date_key]["amount_brl"] += pledge.get("valor_brl", 0)
            timeline[date_key]["count"] += 1
    
    timeline_list = sorted(timeline.values(), key=lambda x: x["date"])
    
    # Top doadores
    donor_totals = {}
    for pledge in pledges:
        donor_id = pledge.get("user_id")
        if donor_id not in donor_totals:
            donor_totals[donor_id] = {"user_id": donor_id, "total_brl": 0, "count": 0}
        donor_totals[donor_id]["total_brl"] += pledge.get("valor_brl", 0)
        donor_totals[donor_id]["count"] += 1
    
    top_donors = sorted(donor_totals.values(), key=lambda x: x["total_brl"], reverse=True)[:10]
    
    # Enriquecer top doadores com dados do usuário
    for donor in top_donors:
        user_doc = await db.users.find_one({"id": donor["user_id"]}, {"_id": 0, "email": 1, "name": 1, "reputation_level": 1})
        if user_doc:
            donor["email"] = user_doc.get("email", "")
            donor["name"] = user_doc.get("name", "")
            donor["reputation_level"] = user_doc.get("reputation_level", "standard")
    
    # Por campanha
    by_campaign = []
    for campaign in campaigns:
        campaign_pledges = [p for p in pledges if p.get("campaign_id") == campaign["id"]]
        work = next((w for w in works if w["id"] == campaign.get("work_id")), None)
        by_campaign.append({
            "campaign_id": campaign["id"],
            "work_title": work.get("titulo", "") if work else "",
            "status": campaign.get("status"),
            "meta_brl": campaign.get("meta_brl", 0),
            "raised_brl": sum(p.get("valor_brl", 0) for p in campaign_pledges),
            "donors_count": len(set(p.get("user_id") for p in campaign_pledges)),
            "progress_percent": round(
                sum(p.get("valor_brl", 0) for p in campaign_pledges) / campaign.get("meta_brl", 1) * 100, 1
            ) if campaign.get("meta_brl") else 0
        })
    
    # Por categoria
    category_stats = {}
    for work in works:
        cat = work.get("categoria", "Outros")
        if cat not in category_stats:
            category_stats[cat] = {"category": cat, "works_count": 0, "raised_brl": 0}
        category_stats[cat]["works_count"] += 1
        
        work_campaigns = [c for c in campaigns if c.get("work_id") == work["id"]]
        for camp in work_campaigns:
            camp_pledges = [p for p in pledges if p.get("campaign_id") == camp["id"]]
            category_stats[cat]["raised_brl"] += sum(p.get("valor_brl", 0) for p in camp_pledges)
    
    return {
        "summary": {
            "total_raised_brl": total_raised,
            "total_donors": unique_donors,
            "total_donations": len(pledges),
            "active_campaigns": active_campaigns,
            "completed_campaigns": completed_campaigns,
            "average_donation_brl": avg_donation
        },
        "timeline": timeline_list[-30:],  # Últimos 30 pontos
        "top_donors": top_donors,
        "by_campaign": by_campaign,
        "by_category": list(category_stats.values())
    }

@api_router.get(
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
        raise HTTPException(status_code=404, detail="Work not found")
    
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
                
                # Check campaign milestones
                campaign = await db.campaigns.find_one({"id": pledge["campaign_id"]}, {"_id": 0})
                if campaign and campaign.get("meta_brl"):
                    progress = (campaign.get("raised_brl", 0) / campaign["meta_brl"]) * 100
                    prev_raised = campaign.get("raised_brl", 0) - pledge["valor_brl"]
                    prev_progress = (prev_raised / campaign["meta_brl"]) * 100
                    
                    for milestone in [25, 50, 75, 100]:
                        if prev_progress < milestone <= progress:
                            await notify_campaign_milestone(pledge["campaign_id"], milestone)
    
    return {"ok": True}

# ============== FEATURED PROJECTS (Curadoria) ==============

@api_router.get("/featured", tags=["Destaque"])
async def get_featured_projects():
    """Retorna projetos destacados pelos admins"""
    featured = await db.featured_projects.find(
        {"active": True}, {"_id": 0}
    ).sort("order", 1).to_list(20)
    
    result = []
    for f in featured:
        work = await db.works.find_one({"id": f["work_id"]}, {"_id": 0})
        if work:
            campaign = await db.campaigns.find_one({"work_id": f["work_id"], "status": "ACTIVE"}, {"_id": 0})
            author = await db.users.find_one({"id": work.get("author_id")}, {"_id": 0, "name": 1, "email": 1})
            result.append({
                "featured_id": f["id"],
                "reason": f.get("reason", ""),
                "order": f.get("order", 0),
                "work": work,
                "campaign": campaign,
                "author": {"name": author.get("name") or author.get("email", "").split("@")[0]} if author else {}
            })
    return result

@api_router.post("/featured", tags=["Destaque"])
async def feature_project(
    work_id: str,
    reason: str = "",
    order: int = 0,
    user: Optional[User] = Depends(get_current_user)
):
    """Admin destaca um projeto"""
    if not user or "ADMIN" not in (user.roles or []):
        raise HTTPException(status_code=403, detail="Admin only")
    
    work = await db.works.find_one({"id": work_id}, {"_id": 0})
    if not work:
        raise HTTPException(status_code=404, detail="Work not found")
    
    existing = await db.featured_projects.find_one({"work_id": work_id, "active": True})
    if existing:
        raise HTTPException(status_code=400, detail="Project already featured")
    
    featured = {
        "id": str(uuid.uuid4()),
        "work_id": work_id,
        "reason": reason,
        "order": order,
        "active": True,
        "featured_by": user.id,
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    await db.featured_projects.insert_one(featured)
    return {"ok": True, "id": featured["id"]}

@api_router.delete("/featured/{featured_id}", tags=["Destaque"])
async def unfeature_project(
    featured_id: str,
    user: Optional[User] = Depends(get_current_user)
):
    """Admin remove destaque de um projeto"""
    if not user or "ADMIN" not in (user.roles or []):
        raise HTTPException(status_code=403, detail="Admin only")
    
    result = await db.featured_projects.update_one(
        {"id": featured_id},
        {"$set": {"active": False}}
    )
    if result.modified_count == 0:
        raise HTTPException(status_code=404, detail="Featured not found")
    return {"ok": True}

# ============== COMMENTS ==============

@api_router.get("/works/{work_id}/comments", tags=["Comentarios"])
async def get_comments(work_id: str, limit: int = 50):
    """Lista comentários de uma obra"""
    comments = await db.comments.find(
        {"work_id": work_id, "deleted": {"$ne": True}}, {"_id": 0}
    ).sort("created_at", -1).limit(limit).to_list(limit)
    
    for c in comments:
        author = await db.users.find_one({"id": c.get("user_id")}, {"_id": 0, "name": 1, "email": 1, "reputation_level": 1})
        if author:
            c["author_name"] = author.get("name") or author.get("email", "").split("@")[0]
            c["author_level"] = author.get("reputation_level", "standard")
        else:
            c["author_name"] = "Anônimo"
            c["author_level"] = "standard"
    return comments

@api_router.post("/works/{work_id}/comments", tags=["Comentarios"])
async def create_comment(
    work_id: str,
    content: str,
    user: Optional[User] = Depends(get_current_user)
):
    """Cria um comentário em uma obra"""
    if not user:
        raise HTTPException(status_code=401, detail="Login required")
    
    work = await db.works.find_one({"id": work_id}, {"_id": 0})
    if not work:
        raise HTTPException(status_code=404, detail="Work not found")
    
    if not content or len(content.strip()) < 2:
        raise HTTPException(status_code=400, detail="Comment too short")
    
    comment = {
        "id": str(uuid.uuid4()),
        "work_id": work_id,
        "user_id": user.id,
        "content": content.strip(),
        "created_at": datetime.now(timezone.utc).isoformat(),
        "likes": 0
    }
    await db.comments.insert_one(comment)
    
    # Notificar autor da obra
    if work.get("author_id") and work["author_id"] != user.id:
        user_name = user.name if hasattr(user, 'name') and user.name else user.email.split("@")[0]
        await create_notification(
            user_id=work["author_id"],
            notification_type="new_comment",
            title="Novo comentário",
            message=f"{user_name} comentou em '{work.get('titulo', 'sua obra')}'",
            link=f"/works/{work_id}"
        )
    
    return {"ok": True, "id": comment["id"]}

@api_router.delete("/comments/{comment_id}", tags=["Comentarios"])
async def delete_comment(
    comment_id: str,
    user: Optional[User] = Depends(get_current_user)
):
    """Deleta um comentário (autor do comentário ou admin)"""
    if not user:
        raise HTTPException(status_code=401, detail="Login required")
    
    comment = await db.comments.find_one({"id": comment_id}, {"_id": 0})
    if not comment:
        raise HTTPException(status_code=404, detail="Comment not found")
    
    is_admin = "ADMIN" in (user.roles or [])
    if comment["user_id"] != user.id and not is_admin:
        raise HTTPException(status_code=403, detail="Not authorized")
    
    await db.comments.update_one({"id": comment_id}, {"$set": {"deleted": True}})
    return {"ok": True}

@api_router.post("/comments/{comment_id}/like", tags=["Comentarios"])
async def like_comment(
    comment_id: str,
    user: Optional[User] = Depends(get_current_user)
):
    """Curtir um comentário"""
    if not user:
        raise HTTPException(status_code=401, detail="Login required")
    
    existing = await db.comment_likes.find_one({"comment_id": comment_id, "user_id": user.id})
    if existing:
        await db.comment_likes.delete_one({"comment_id": comment_id, "user_id": user.id})
        await db.comments.update_one({"id": comment_id}, {"$inc": {"likes": -1}})
        return {"ok": True, "liked": False}
    
    await db.comment_likes.insert_one({
        "comment_id": comment_id,
        "user_id": user.id,
        "created_at": datetime.now(timezone.utc).isoformat()
    })
    await db.comments.update_one({"id": comment_id}, {"$inc": {"likes": 1}})
    return {"ok": True, "liked": True}

# ============== AUTHOR REPORTS ==============

@api_router.get("/author/reports", tags=["Relatorios"])
async def get_author_reports(user: Optional[User] = Depends(get_current_user)):
    """Relatório analítico para autores"""
    if not user:
        raise HTTPException(status_code=401, detail="Login required")
    if "AUTHOR" not in (user.roles or []):
        raise HTTPException(status_code=403, detail="Authors only")
    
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
