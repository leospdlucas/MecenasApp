# Mecenas - Plataforma de Crowdfunding Cultural

## Problema Original
Plataforma de crowdfunding cultural com sistema de classificação granular, busca facetada, notificações, gamificação e ferramentas para autores e patrocinadores.

## Arquitetura
- **Backend:** FastAPI (`/app/backend/server.py`) + MongoDB
- **Frontend:** React + TailwindCSS + Shadcn UI
- **Auth:** JWT + Google OAuth (Emergent Auth)
- **Integrations:** Stripe, Resend, Google OAuth

## Funcionalidades Implementadas

### Core (P0)
- Auth JWT + Google OAuth + Dev Mode
- CRUD de obras e campanhas com nova estrutura de categorias (8 categorias, subcategorias, tipos, 62 tags)
- Busca facetada (`/api/search/faceted`)
- Sistema de seguir autores
- Chat e Lives
- Stripe checkout para doações

### P1-P3
- KYC e Reputação
- Gamificação (conquistas e ranking)
- Notificações push (follow, campanha, conquista, level up, comentário)

### Implementado em 14/04/2026
- ProtectedRoute centralizado (resolve bug crônico de redirecionamento)
- Projetos em Destaque / Curadoria (admin CRUD + seção na Home)
- Sistema de Comentários (CRUD + likes + notificações)
- Relatórios Analytics para Autores (métricas, receita mensal, tabela campanhas)
- Compartilhamento Social (WhatsApp, Twitter, Facebook, LinkedIn)
- Notificações de Marcos de Campanha (25%, 50%, 75%, 100% via Stripe webhook)

## Backlog
- **(P2)** Refatoração do server.py em múltiplos arquivos com APIRouter
- **(Futuro)** Sistema de Matching automático, PWA, Mecenas Corp

## Credenciais de Teste
- author2@test.com / Test1234! (AUTHOR)
- reader@test.com / Test1234! (READER)
- admin2@test.com / Test1234! (ADMIN)
- testsponsor@mecenas.com / Test1234! (SPONSOR)
