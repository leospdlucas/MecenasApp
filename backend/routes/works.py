"""Works routes: Categories, CRUD, Demos, Search, Faceted, Featured, Comments"""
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

# ============== CATEGORIES ENDPOINTS ==============
@router.get(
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

@router.get(
    "/categories/{category_type}/subcategories",
    tags=["Categorias"],
    summary="Listar Subcategorias e Tipos de Projeto",
    description="Retorna as subcategorias e tipos de projeto de uma categoria específica"
)
async def list_subcategories(category_type: str):
    """Lista subcategorias e tipos de projeto de uma categoria"""
    category_type = category_type.upper()
    if category_type not in CATEGORIES:
        raise HTTPException(status_code=404, detail="Categoria não encontrada")
    
    cat = CATEGORIES[category_type]
    return {
        "category": category_type,
        "name": cat["name"],
        "icon": cat.get("icon", "🎨"),
        "subcategories": cat["subcategories"],
        "tipos_projeto": cat.get("tipos_projeto", [])
    }

@router.get(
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


# ============== WORKS ENDPOINTS ==============
@router.get(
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

@router.post(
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
        raise HTTPException(status_code=401, detail="Não autorizado")
    
    if Role.AUTHOR not in user.roles:
        raise HTTPException(status_code=403, detail="Apenas autores podem criar obras")
    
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

@router.get(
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
        raise HTTPException(status_code=404, detail="Obra não encontrada")
    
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
@router.post(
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
        raise HTTPException(status_code=401, detail="Não autorizado")
    
    # Verificar se a obra existe e se o usuário é o autor
    work_doc = await db.works.find_one({"id": work_id}, {"_id": 0})
    if not work_doc:
        raise HTTPException(status_code=404, detail="Obra não encontrada")
    
    if work_doc["author_id"] != user.id:
        raise HTTPException(status_code=403, detail="Esta não é a sua obra")
    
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
        raise HTTPException(status_code=400, detail="Arquivo muito grande (máximo 50MB)")
    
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

@router.get(
    "/works/{work_id}/demos",
    tags=["Demos"],
    summary="Listar Demos da Obra",
    description="Lista todos os demos de uma obra (públicos ou com acesso concedido)"
)
async def list_work_demos(work_id: str, user: Optional[User] = Depends(get_current_user)):
    """Lista demos de uma obra"""
    work_doc = await db.works.find_one({"id": work_id}, {"_id": 0})
    if not work_doc:
        raise HTTPException(status_code=404, detail="Obra não encontrada")
    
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

@router.get(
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
        raise HTTPException(status_code=404, detail="Demo não encontrado")
    
    demo = Demo(**deserialize_datetime(demo_doc, ['created_at', 'access_expires_at']))
    
    # Verificar permissão
    if not demo.is_public:
        if not user:
            raise HTTPException(status_code=401, detail="Autenticação obrigatória")
        
        # Verificar se é o autor
        work_doc = await db.works.find_one({"id": demo.work_id}, {"_id": 0})
        is_author = work_doc and work_doc['author_id'] == user.id
        
        # Verificar se tem acesso concedido
        has_access = user.id in demo.allowed_users
        
        if not is_author and not has_access:
            raise HTTPException(status_code=403, detail="Acesso negado")
        
        # Verificar expiração
        if demo.access_expires_at and demo.access_expires_at < datetime.now(timezone.utc):
            raise HTTPException(status_code=403, detail="Acesso expirado")
    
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
        raise HTTPException(status_code=404, detail="Arquivo não encontrado")
    
    return FileResponse(
        demo.file_path,
        media_type=demo.mime_type,
        filename=demo.file_name,
        headers={
            "X-User-ID": user.id if user else "anonymous",
            "X-Timestamp": datetime.now(timezone.utc).isoformat()
        }
    )

@router.post(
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
        raise HTTPException(status_code=401, detail="Não autorizado")
    
    # Buscar demo
    demo_doc = await db.demos.find_one({"id": demo_id}, {"_id": 0})
    if not demo_doc:
        raise HTTPException(status_code=404, detail="Demo não encontrado")
    
    # Verificar se é o autor
    work_doc = await db.works.find_one({"id": demo_doc["work_id"]}, {"_id": 0})
    if not work_doc or work_doc['author_id'] != user.id:
        raise HTTPException(status_code=403, detail="Apenas o autor pode conceder acesso")
    
    # Buscar usuário que receberá acesso
    target_user = await db.users.find_one({"email": user_email}, {"_id": 0})
    if not target_user:
        raise HTTPException(status_code=404, detail="Usuário não encontrado")
    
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


# ============== ADVANCED SEARCH & FILTERS ==============
@router.get(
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

@router.get(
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
@router.get(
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

@router.get(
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


# ============== FEATURED PROJECTS (Curadoria) ==============

@router.get("/featured", tags=["Destaque"])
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

@router.post("/featured", tags=["Destaque"])
async def feature_project(
    work_id: str,
    reason: str = "",
    order: int = 0,
    user: Optional[User] = Depends(get_current_user)
):
    """Admin destaca um projeto"""
    if not user or "ADMIN" not in (user.roles or []):
        raise HTTPException(status_code=403, detail="Apenas administradores")
    
    work = await db.works.find_one({"id": work_id}, {"_id": 0})
    if not work:
        raise HTTPException(status_code=404, detail="Obra não encontrada")
    
    existing = await db.featured_projects.find_one({"work_id": work_id, "active": True})
    if existing:
        raise HTTPException(status_code=400, detail="Projeto já está em destaque")
    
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

@router.delete("/featured/{featured_id}", tags=["Destaque"])
async def unfeature_project(
    featured_id: str,
    user: Optional[User] = Depends(get_current_user)
):
    """Admin remove destaque de um projeto"""
    if not user or "ADMIN" not in (user.roles or []):
        raise HTTPException(status_code=403, detail="Apenas administradores")
    
    result = await db.featured_projects.update_one(
        {"id": featured_id},
        {"$set": {"active": False}}
    )
    if result.modified_count == 0:
        raise HTTPException(status_code=404, detail="Destaque não encontrado")
    return {"ok": True}

# ============== COMMENTS ==============

@router.get("/works/{work_id}/comments", tags=["Comentarios"])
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

@router.post("/works/{work_id}/comments", tags=["Comentarios"])
async def create_comment(
    work_id: str,
    content: str,
    user: Optional[User] = Depends(get_current_user)
):
    """Cria um comentário em uma obra"""
    if not user:
        raise HTTPException(status_code=401, detail="Login necessário")
    
    work = await db.works.find_one({"id": work_id}, {"_id": 0})
    if not work:
        raise HTTPException(status_code=404, detail="Obra não encontrada")
    
    if not content or len(content.strip()) < 2:
        raise HTTPException(status_code=400, detail="Comentário muito curto")
    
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

@router.delete("/comments/{comment_id}", tags=["Comentarios"])
async def delete_comment(
    comment_id: str,
    user: Optional[User] = Depends(get_current_user)
):
    """Deleta um comentário (autor do comentário ou admin)"""
    if not user:
        raise HTTPException(status_code=401, detail="Login necessário")
    
    comment = await db.comments.find_one({"id": comment_id}, {"_id": 0})
    if not comment:
        raise HTTPException(status_code=404, detail="Comentário não encontrado")
    
    is_admin = "ADMIN" in (user.roles or [])
    if comment["user_id"] != user.id and not is_admin:
        raise HTTPException(status_code=403, detail="Não autorizado")
    
    await db.comments.update_one({"id": comment_id}, {"$set": {"deleted": True}})
    return {"ok": True}

@router.post("/comments/{comment_id}/like", tags=["Comentarios"])
async def like_comment(
    comment_id: str,
    user: Optional[User] = Depends(get_current_user)
):
    """Curtir um comentário"""
    if not user:
        raise HTTPException(status_code=401, detail="Login necessário")
    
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


