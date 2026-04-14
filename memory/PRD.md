# Mecenas - Plataforma de Crowdfunding Cultural

## Problema Original
Plataforma de crowdfunding cultural com classificação granular de projetos, busca facetada, notificações, gamificação e ferramentas para autores e patrocinadores.

## Arquitetura
- **Backend:** FastAPI (server.py + database.py + models.py + helpers.py) + MongoDB
- **Frontend:** React + TailwindCSS + Shadcn UI
- **Auth:** JWT + Google OAuth (Emergent Auth)
- **Integrations:** Stripe, Resend, Google OAuth

## Funcionalidades Implementadas

### Core (P0)
- Auth JWT + Google OAuth + Dev Mode
- CRUD obras/campanhas com estrutura de categorias (8 categorias, subcategorias, tipos, 62 tags)
- Busca facetada, sistema de seguir, chat, lives, Stripe checkout

### P1-P3
- KYC e Reputação, Gamificação (conquistas/ranking)
- Notificações push (follow, campanha, conquista, level up, comentário)

### Implementado em 14/04/2026
- ProtectedRoute centralizado (resolveu bug crônico de redirecionamento)
- Projetos em Destaque / Curadoria (admin CRUD + seção na Home)
- Sistema de Comentários (CRUD + likes + notificações)
- Relatórios Analytics para Autores
- Compartilhamento Social (WhatsApp, Twitter, Facebook, LinkedIn)
- Notificações de Marcos de Campanha (25%, 50%, 75%, 100%)
- **Refatoração do server.py** (5420 -> 4227 linhas): extraídos database.py, models.py, helpers.py
- **Matching melhorado**: sugestões para SPONSOR baseadas em categorias favoritas
- **PWA**: manifest.json, service worker, meta tags OG para social sharing

## Backlog
- **(Futuro)** Continuar refatoração: extrair rotas do server.py em routes/*.py
- **(Futuro)** Sistema de Matching com IA
- **(Futuro)** Mecenas Corp (mecenato corporativo)

## Credenciais de Teste
- author2@test.com / Test1234! (AUTHOR)
- reader@test.com / Test1234! (READER)
- admin2@test.com / Test1234! (ADMIN)
- testsponsor@mecenas.com / Test1234! (SPONSOR)
