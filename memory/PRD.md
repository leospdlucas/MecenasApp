# Mecenas - Plataforma de Crowdfunding Cultural

## Problema Original
Plataforma de crowdfunding cultural com sistema de classificação de projetos granular (Categoria → Subcategoria → Tipo de Projeto → Tags + Classificação Cultural), busca facetada, notificações push e gamificação.

## Arquitetura
- **Backend:** FastAPI (`/app/backend/server.py`) + MongoDB
- **Frontend:** React + TailwindCSS + Shadcn UI
- **Auth:** JWT + Google OAuth (Emergent Auth)
- **Integrations:** Stripe, Resend, Google OAuth

## Status das Funcionalidades

### Implementado ✅
- Sistema completo de categorias (8 categorias, subcategorias, tipos, 62 tags)
- Busca facetada (`/api/search/faceted`)
- KYC e Reputação (P2)
- Gamificação: conquistas e ranking (P3)
- Sistema de notificações push (NEW_FOLLOWER, NEW_CAMPAIGN, ACHIEVEMENT, LEVEL_UP, etc.)
- Auth (JWT + Google OAuth)
- CRUD de obras e campanhas
- Sistema de seguir
- Chat e Lives

### Problemas Conhecidos ⚠️
- **Rotas protegidas (P1):** Redirecionamento prematuro para home em páginas protegidas. Precisa de componente `<ProtectedRoute>` centralizado.
- **server.py (Refatoração):** Arquivo com 5000+ linhas, precisa ser dividido com `APIRouter`.

## Backlog Priorizado
- **(P0)** Teste completo com testing_agent
- **(P1)** Projetos Destaque/Curadoria
- **(P1)** Corrigir rotas protegidas (ProtectedRoute)
- **(P2)** Relatórios para Autores
- **(P2)** Sistema de Comentários
- **(P2)** Compartilhamento Social
- **(P3)** Refatoração do server.py
- **(Futuro)** Sistema de Matching, PWA, Mecenas Corp

## Credenciais de Teste
- Registrar via `/api/auth/register` com role AUTHOR/SPONSOR
- Dev mode via header `X-Dev-Email` (cria usuário sem roles)
