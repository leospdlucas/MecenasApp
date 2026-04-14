# Mecenas - Plataforma de Crowdfunding Cultural

## Problema Original
Plataforma de crowdfunding cultural com sistema de classificação de projetos granular (Categoria -> Subcategoria -> Tipo de Projeto -> Tags + Classificação Cultural), busca facetada, notificações push, gamificação e mais.

## Arquitetura
- **Backend:** FastAPI (`/app/backend/server.py`) + MongoDB
- **Frontend:** React + TailwindCSS + Shadcn UI
- **Auth:** JWT + Google OAuth (Emergent Auth)
- **Integrations:** Stripe, Resend, Google OAuth

## Status das Funcionalidades

### Implementado (P0-P3)
- Sistema completo de categorias (8 categorias, subcategorias, tipos, 62 tags)
- Busca facetada (`/api/search/faceted`)
- KYC e Reputacao (P2)
- Gamificacao: conquistas e ranking (P3)
- Sistema de notificacoes push (NEW_FOLLOWER, NEW_CAMPAIGN, ACHIEVEMENT, LEVEL_UP)
- Auth (JWT + Google OAuth)
- CRUD de obras e campanhas
- Sistema de seguir
- Chat e Lives

### Implementado (14/04/2026)
- **ProtectedRoute centralizado:** Componente reutilizavel que elimina logica de auth duplicada em paginas protegidas
- **Projetos em Destaque (Curadoria):** Endpoints admin + secao na Home page (`/api/featured`)
- **Sistema de Comentarios:** CRUD completo com likes e notificacoes ao autor (`/api/works/{id}/comments`)
- **Relatorios para Autores:** Dashboard de analytics com metricas, receita mensal e tabela de campanhas (`/api/author/reports`)
- **Compartilhamento Social:** Botao com dropdown (WhatsApp, Twitter, Facebook, LinkedIn, copiar link) na pagina de obra

### Problemas Conhecidos
- **Rotas protegidas:** RESOLVIDO com ProtectedRoute centralizado
- **server.py (Refatoracao):** Arquivo com 5400+ linhas, precisa ser dividido com APIRouter

## Backlog Priorizado
- **(P2)** Refatoracao do server.py em multiplos arquivos com APIRouter
- **(Futuro)** Sistema de Matching automatico
- **(Futuro)** PWA (Progressive Web App)
- **(Futuro)** Crowdfunding para metas especificas
- **(Futuro)** Integracao com galerias fisicas
- **(Futuro)** Mecenas Corp (mecenato corporativo)

## Credenciais de Teste
- author2@test.com / Test1234! (AUTHOR)
- reader@test.com / Test1234! (READER)
- admin2@test.com / Test1234! (ADMIN)
- testsponsor@mecenas.com / Test1234! (SPONSOR)

## Endpoints Chave
- `POST /api/auth/register` - Registro com {email, password, role}
- `POST /api/auth/login` - Login (form-data)
- `GET /api/featured` - Projetos destaque
- `POST /api/featured` - Destacar projeto (admin)
- `GET /api/works/{id}/comments` - Listar comentarios
- `POST /api/works/{id}/comments?content=` - Criar comentario
- `POST /api/comments/{id}/like` - Curtir comentario
- `GET /api/author/reports` - Relatorios do autor
- `POST /api/search/faceted` - Busca facetada
- `GET /api/categories/structure` - Estrutura de categorias
