"""Models, enums, constants and category data"""
from pydantic import BaseModel, Field, ConfigDict
from typing import List, Optional, Dict, Any
from enum import Enum
from datetime import datetime, timezone
import uuid

# ============== PLATFORM FEE CONFIGURATION ==============
PLATFORM_FEE_FREE_PLAN = 10
PLATFORM_FEE_PREMIUM_PLAN = 0

AUTHOR_PLAN_PRICES = {
    'monthly': 4900,
    'annual': 39900,
}

FREE_PLAN_LIMITS = {
    'max_campaigns': 3,
    'max_demos_per_work': 5,
    'demo_max_size_mb': 10,
    'cnpj_features_blocked': True,
}

# ============== ENUMS ==============
class Role(str, Enum):
    READER = "READER"
    AUTHOR = "AUTHOR"
    PARTNER = "PARTNER"
    SPONSOR = "SPONSOR"
    ADMIN = "ADMIN"

class WorkStatus(str, Enum):
    DRAFT = "DRAFT"
    ACTIVE = "ACTIVE"
    COMPLETED = "COMPLETED"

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
    FORMACAO = "FORMACAO"
    PRODUCAO = "PRODUCAO"
    PRESERVACAO = "PRESERVACAO"
    DIFUSAO = "DIFUSAO"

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

class NotificationType(str, Enum):
    NEW_MESSAGE = "new_message"
    CAMPAIGN_MILESTONE = "campaign_milestone"
    NEW_OFFER = "new_offer"
    ACCESS_GRANTED = "access_granted"
    CAMPAIGN_SUCCESS = "campaign_success"
    NEW_FOLLOWER = "new_follower"
    NEW_CAMPAIGN = "new_campaign"
    ACHIEVEMENT_UNLOCKED = "achievement_unlocked"
    LEVEL_UP = "level_up"
    LIVE_SCHEDULED = "live_scheduled"
    KYC_APPROVED = "kyc_approved"
    KYC_REJECTED = "kyc_rejected"
    NEW_SPONSOR = "new_sponsor"
    SPONSORSHIP_PAYMENT = "sponsorship_payment"
    SPONSORSHIP_CANCELED = "sponsorship_canceled"

# ============== CATEGORIES ==============
CATEGORIES = {
    "ARTES_VISUAIS": {
        "name": "Artes Visuais",
        "icon": "🎨",
        "subcategories": {
            "pintura": "Pintura", "desenho": "Desenho", "escultura": "Escultura",
            "gravura": "Gravura", "ilustracao": "Ilustração",
            "fotografia_artistica": "Fotografia artística", "arte_digital": "Arte digital",
            "arte_urbana": "Arte urbana / Grafite", "instalacao_artistica": "Instalação artística",
            "outros": "Outros"
        },
        "tipos_projeto": ["Produção de obra", "Exposição", "Série de obras", "Livro de arte",
                          "Galeria virtual", "Residência artística", "Intervenção urbana", "Outros"]
    },
    "ARTES_CENICAS": {
        "name": "Artes Cênicas",
        "icon": "🎭",
        "subcategories": {
            "teatro": "Teatro", "danca": "Dança", "performance_artistica": "Performance artística",
            "circo": "Circo", "teatro_musical": "Teatro musical", "opera": "Ópera",
            "contacao_historias": "Contação de histórias", "outros": "Outros"
        },
        "tipos_projeto": ["Montagem de espetáculo", "Turnê", "Festival", "Formação artística",
                          "Produção de cenário/figurino", "Temporada teatral", "Workshop/Oficina", "Outros"]
    },
    "MUSICA": {
        "name": "Música",
        "icon": "🎵",
        "subcategories": {
            "mpb": "Música popular brasileira", "instrumental": "Música instrumental",
            "erudita": "Música erudita", "coral": "Coral", "producao_musical": "Produção musical",
            "composicao": "Composição", "rock_pop": "Rock / Pop", "sertanejo": "Sertanejo",
            "forro_regional": "Forró / Regional", "rap_hiphop": "Rap / Hip-hop",
            "eletronica": "Música eletrônica", "jazz_blues": "Jazz / Blues", "outros": "Outros"
        },
        "tipos_projeto": ["Gravação de álbum", "Videoclipe", "Turnê musical", "Produção de single",
                          "Festival musical", "Show ao vivo", "Masterização/Mixagem", "Outros"]
    },
    "AUDIOVISUAL": {
        "name": "Audiovisual",
        "icon": "🎬",
        "subcategories": {
            "cinema": "Cinema", "curta_metragem": "Curta-metragem", "documentario": "Documentário",
            "animacao": "Animação", "webserie": "Websérie", "videoclipe": "Videoclipe",
            "podcast": "Podcast", "videoarte": "Videoarte", "outros": "Outros"
        },
        "tipos_projeto": ["Produção de filme", "Pós-produção", "Distribuição",
                          "Festival audiovisual", "Roteiro/Pré-produção", "Série documental", "Outros"]
    },
    "LITERATURA": {
        "name": "Literatura",
        "icon": "📚",
        "subcategories": {
            "romance": "Romance", "conto": "Conto", "poesia": "Poesia", "cronica": "Crônica",
            "literatura_infantil": "Literatura infantil", "hq_quadrinhos": "HQ / Quadrinhos",
            "ensaios_culturais": "Ensaios culturais", "ficcao_cientifica": "Ficção científica",
            "fantasia": "Fantasia", "biografia": "Biografia", "cordel": "Cordel", "outros": "Outros"
        },
        "tipos_projeto": ["Publicação de livro", "Antologia", "Revista literária",
                          "Audiolivro", "E-book", "Sarau/Slam", "Clube do livro", "Outros"]
    },
    "ARTESANATO": {
        "name": "Artesanato e Arte Tradicional",
        "icon": "🏺",
        "subcategories": {
            "ceramica": "Cerâmica", "madeira": "Madeira", "textil": "Têxtil", "bordado": "Bordado",
            "arte_indigena": "Arte indígena", "arte_popular": "Arte popular brasileira",
            "joalheria": "Joalheria artesanal", "couro": "Trabalho em couro",
            "vidro": "Vidro artístico", "papel": "Papel artesanal", "outros": "Outros"
        },
        "tipos_projeto": ["Coleção artesanal", "Oficina cultural", "Feira de artesanato",
                          "Preservação de técnicas tradicionais", "Cooperativa/Coletivo",
                          "Catálogo de produtos", "Outros"]
    },
    "ARTE_DIGITAL": {
        "name": "Arte Digital e Novas Mídias",
        "icon": "💻",
        "subcategories": {
            "arte_digital_2d": "Arte digital 2D", "arte_digital_3d": "Arte digital 3D",
            "game_art": "Game art", "arte_interativa": "Arte interativa",
            "realidade_virtual": "Realidade virtual", "realidade_aumentada": "Realidade aumentada",
            "motion_design": "Motion design", "arte_generativa": "Arte generativa/IA",
            "nft_arte": "NFT / Crypto arte", "outros": "Outros"
        },
        "tipos_projeto": ["Jogo independente", "Experiência interativa", "Exposição digital",
                          "Instalação tecnológica", "App/Plataforma artística", "Coleção digital", "Outros"]
    },
    "PATRIMONIO": {
        "name": "Patrimônio Cultural e Memória",
        "icon": "🏛️",
        "subcategories": {
            "restauro_artistico": "Restauro artístico", "preservacao_historica": "Preservação histórica",
            "museologia": "Museologia", "cultura_regional": "Cultura regional",
            "memoria_oral": "Memória oral", "arqueologia": "Arqueologia",
            "acervo_digital": "Acervo digital", "outros": "Outros"
        },
        "tipos_projeto": ["Restauro de obra", "Exposição histórica", "Documentação cultural",
                          "Arquivo digital", "Inventário cultural", "Pesquisa histórica",
                          "Mapeamento cultural", "Outros"]
    }
}

CULTURAL_TAGS = [
    "Cultura indígena", "Cultura afro-brasileira", "Cultura quilombola", "Arte LGBTQIA+",
    "Arte feminina", "Arte periférica", "Arte inclusiva/Acessibilidade", "Arte cristã",
    "Arte de matriz africana", "Cultura nordestina", "Cultura amazônica", "Cultura gaúcha",
    "Cultura mineira", "Cultura carioca", "Cultura paulista", "Cultura pantaneira",
    "Cultura sertaneja", "Cultura litorânea", "Cultura do cerrado", "Arte contemporânea",
    "Arte clássica", "Arte moderna", "Arte experimental", "Arte urbana", "Arte naïf",
    "Arte conceitual", "Arte minimalista", "Arte abstrata", "Arte figurativa",
    "Arte sustentável", "Arte ambiental", "Arte social", "Arte política", "Arte terapêutica",
    "Arte sacra", "Arte erótica", "Arte infantil", "Arte para idosos", "Educação cultural",
    "Cultura popular", "Cultura de rua", "Cultura digital", "Cultura maker",
    "Cultura colaborativa", "Economia criativa", "Empreendedorismo cultural",
    "Para famílias", "Para jovens", "Para crianças", "Para escolas", "Para empresas",
    "Gratuito/Popular", "Carnaval", "Festa junina", "Folclore brasileiro",
    "Tradições religiosas", "Festas populares", "Projeto online", "Projeto presencial",
    "Projeto híbrido", "Itinerante", "Permanente"
]

# ============== PYDANTIC MODELS ==============
class User(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    email: str
    roles: List[Role] = [Role.READER]
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    full_name: Optional[str] = None
    cpf: Optional[str] = None
    cnpj: Optional[str] = None
    company_name: Optional[str] = None
    birth_date: Optional[str] = None
    phone: Optional[str] = None
    address: Optional[Dict[str, str]] = None
    terms_accepted: bool = False
    terms_accepted_at: Optional[datetime] = None
    privacy_accepted: bool = False
    privacy_accepted_at: Optional[datetime] = None
    kyc_status: str = "pending"
    kyc_verified_at: Optional[datetime] = None
    kyc_rejection_reason: Optional[str] = None
    reputation_level: str = "standard"
    total_donated_brl: int = 0
    campaigns_funded: int = 0
    reputation_updated_at: Optional[datetime] = None
    achievements: List[str] = []
    points: int = 0
    streak_days: int = 0
    last_activity: Optional[datetime] = None
    partner_interests: Dict[str, Any] = {}
    sponsor_preferences: Dict[str, Any] = {}
    plan_type: str = "free"
    plan_expires_at: Optional[datetime] = None
    handle: Optional[str] = None  # slug único para perfil público (/@handle)
    bio: Optional[str] = None
    avatar_url: Optional[str] = None
    cover_url: Optional[str] = None
    social_links: Dict[str, str] = {}  # ex: {"instagram": "...", "youtube": "..."}
    stripe_customer_id: Optional[str] = None  # criado lazy ao 1º checkout

class Work(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    author_id: str
    titulo: str
    categoria: str
    subcategoria: Optional[str] = None
    tipo_projeto: Optional[str] = None
    descricao: str
    status: WorkStatus = WorkStatus.ACTIVE
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    tags: List[str] = []
    classificacao_cultural: Optional[str] = None
    author_preferences: Dict[str, Any] = {}

class Campaign(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    work_id: str
    meta_brl: int
    min_pledge_brl: int = 50000
    raised_brl: int = 0
    platform_fee_collected_brl: int = 0
    deadline_at: datetime
    status: CampaignStatus = CampaignStatus.ACTIVE
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    reading_window_days: int = 7
    decision_window_days: int = 3
    perks: List[Dict[str, Any]] = []

class Pledge(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    campaign_id: str
    user_id: str
    valor_brl: int
    platform_fee_brl: int = 0
    author_receives_brl: int = 0
    status: str = "PENDING"
    stripe_session_id: Optional[str] = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class Demo(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    work_id: str
    file_name: str
    file_path: str
    file_type: str
    mime_type: str
    file_size: int
    is_public: bool = True
    allowed_users: List[str] = []
    access_expires_at: Optional[datetime] = None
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

class ChatMessage(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    from_user_id: str
    to_user_id: str
    work_id: Optional[str] = None
    message: str
    read: bool = False
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class Notification(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str
    type: str
    title: str
    message: str
    link: Optional[str] = None
    read: bool = False
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class Live(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    author_id: str
    work_id: Optional[str] = None
    title: str
    description: str
    platform: str
    link: str
    scheduled_at: datetime
    ended_at: Optional[datetime] = None
    attendees: List[str] = []
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class Follow(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    follower_id: str
    followed_id: str
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class PerkTier(BaseModel):
    tier_name: str
    min_amount_brl: int
    rewards: List[str] = []
    limit: Optional[int] = None

class PerksUpdate(BaseModel):
    perks: List[PerkTier] = []

# ============== REQUEST/RESPONSE MODELS ==============
class WorkCreate(BaseModel):
    titulo: str
    categoria: str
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

class KYCSubmission(BaseModel):
    full_name: str
    cpf: Optional[str] = None
    cnpj: Optional[str] = None
    company_name: Optional[str] = None
    birth_date: Optional[str] = None
    phone: Optional[str] = None
    address: Optional[Dict[str, str]] = None
    terms_accepted: bool
    privacy_accepted: bool

class ChatMessageSend(BaseModel):
    to_user_email: str
    message: str
    work_id: Optional[str] = None

class EmailNotificationPreferences(BaseModel):
    email_new_message: bool = True
    email_donation_received: bool = True
    email_campaign_milestone: bool = True
    email_campaign_update: bool = True
    email_live_reminder: bool = True
    email_new_offer: bool = True
    email_new_sponsor: bool = True


# ============== SPONSORSHIP (Padrinho do Artista) ==============
class SponsorshipStatus(str, Enum):
    ACTIVE = "ACTIVE"
    CANCELED = "CANCELED"
    PAST_DUE = "PAST_DUE"
    PAUSED = "PAUSED"
    INCOMPLETE = "INCOMPLETE"


class SponsorshipTier(BaseModel):
    """Tier de patronagem definido pelo autor."""
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    author_id: str
    name: str  # ex: "Apoiador Bronze"
    price_brl_monthly: int  # em centavos (R$ 25 = 2500)
    description: str
    perks: List[str] = []  # lista de recompensas
    is_active: bool = True
    stripe_price_id: Optional[str] = None
    sort_order: int = 0
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class SponsorshipTierCreate(BaseModel):
    name: str
    price_brl_monthly: int
    description: str
    perks: List[str] = []
    sort_order: int = 0


class SponsorshipTierEdit(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    perks: Optional[List[str]] = None
    is_active: Optional[bool] = None
    sort_order: Optional[int] = None


class Sponsorship(BaseModel):
    """Patronagem ativa: sponsor doa mensalmente para autor (ou campanha)."""
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    sponsor_id: str
    author_id: str
    tier_id: str
    campaign_id: Optional[str] = None  # se vinculado a campanha específica
    amount_brl_monthly: int  # snapshot do tier no momento da assinatura
    stripe_subscription_id: Optional[str] = None
    stripe_customer_id: Optional[str] = None
    status: SponsorshipStatus = SponsorshipStatus.INCOMPLETE
    started_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    canceled_at: Optional[datetime] = None
    current_period_end: Optional[datetime] = None
    total_paid_brl: int = 0


class SponsorshipPayment(BaseModel):
    """Histórico de pagamentos mensais de uma patronagem."""
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    sponsorship_id: str
    sponsor_id: str
    author_id: str
    amount_brl: int
    status: str = "PAID"  # PAID, FAILED
    stripe_invoice_id: Optional[str] = None
    paid_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class SponsorshipCheckoutRequest(BaseModel):
    tier_id: str
    campaign_id: Optional[str] = None
    origin_url: str  # frontend window.location.origin


class HandleUpdateRequest(BaseModel):
    handle: str

# ============== ACHIEVEMENTS ==============
ACHIEVEMENTS = {
    "first_donation": {"id": "first_donation", "name": "Primeiro Apoio", "description": "Fez sua primeira doação", "icon": "heart", "points": 50, "category": "donation"},
    "generous_patron": {"id": "generous_patron", "name": "Mecenas Generoso", "description": "Doou mais de R$ 500 no total", "icon": "gift", "points": 200, "category": "donation"},
    "super_patron": {"id": "super_patron", "name": "Super Mecenas", "description": "Doou mais de R$ 5.000 no total", "icon": "crown", "points": 500, "category": "donation"},
    "social_butterfly": {"id": "social_butterfly", "name": "Borboleta Social", "description": "Seguiu 10 artistas", "icon": "users", "points": 100, "category": "engagement"},
    "conversation_starter": {"id": "conversation_starter", "name": "Iniciador de Conversas", "description": "Iniciou 5 conversas com artistas", "icon": "message-circle", "points": 75, "category": "engagement"},
    "live_enthusiast": {"id": "live_enthusiast", "name": "Entusiasta de Lives", "description": "Participou de 3 lives", "icon": "video", "points": 100, "category": "engagement"},
    "first_work": {"id": "first_work", "name": "Primeiro Passo", "description": "Publicou sua primeira obra", "icon": "file-text", "points": 100, "category": "author"},
    "funded_campaign": {"id": "funded_campaign", "name": "Sonho Realizado", "description": "Teve uma campanha 100% financiada", "icon": "target", "points": 300, "category": "author"},
    "popular_artist": {"id": "popular_artist", "name": "Artista Popular", "description": "Alcançou 50 seguidores", "icon": "star", "points": 250, "category": "author"},
    "verified_identity": {"id": "verified_identity", "name": "Identidade Verificada", "description": "Completou a verificação KYC", "icon": "shield-check", "points": 150, "category": "account"},
    "streak_7": {"id": "streak_7", "name": "Uma Semana Ativa", "description": "7 dias consecutivos de atividade", "icon": "flame", "points": 70, "category": "streak"},
    "streak_30": {"id": "streak_30", "name": "Um Mês Dedicado", "description": "30 dias consecutivos de atividade", "icon": "zap", "points": 300, "category": "streak"},
    "ambassador": {"id": "ambassador", "name": "Embaixador", "description": "Trouxe seu primeiro amigo que apoiou um projeto", "icon": "share-2", "points": 150, "category": "engagement"},
    "super_ambassador": {"id": "super_ambassador", "name": "Super Embaixador", "description": "Trouxe 10 amigos que apoiaram projetos", "icon": "megaphone", "points": 500, "category": "engagement"},
}
