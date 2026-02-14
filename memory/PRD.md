# Mecenas - Plataforma de Financiamento Coletivo para Artistas

## Problem Statement
Plataforma de crowdfunding cultural que conecta artistas (autores) com apoiadores (patrocinadores/leitores), permitindo financiamento coletivo de obras artísticas.

## User Personas
1. **AUTHOR** - Criadores de conteúdo (escritores, músicos, artistas visuais)
2. **READER** - Apoiadores/consumidores de conteúdo
3. **SPONSOR** - Patrocinadores frequentes/premium
4. **PARTNER** - Parceiros comerciais (editoras, produtoras)
5. **ADMIN** - Administradores da plataforma

## Core Features

### Implemented
- [x] Sistema de autenticação (JWT + Google OAuth)
- [x] Cadastro de obras com categorias (VISUAL, PERFORMANCE, NARRATIVA, AUDIOVISUAL)
- [x] Sistema de campanhas de crowdfunding
- [x] Integração Stripe para pagamentos
- [x] Sistema de Perks/Recompensas por tier
- [x] Dashboard do Autor com métricas
- [x] Dashboard do Patrocinador
- [x] Dashboard Admin
- [x] Sistema de Notificações
- [x] Integração Resend para emails
- [x] **Sistema de Busca Avançada** (filtros por categoria, texto, progresso, meta, prazo)
- [x] **Sistema de Seguir/Deixar de Seguir Autores**
- [x] Página de detalhe da obra com dados reais da API

### In Progress
- [ ] Sistema de Demo (upload de arquivos)
- [ ] Chat 1:1
- [ ] Sistema de Lives

### Backlog (P1)
- [ ] Sistema de Matching automático
- [ ] Validação KYC/CPF/CNPJ
- [ ] Sistema de reputação (níveis)

### Future (P2)
- [ ] Gamificação (conquistas, rankings)
- [ ] PWA/Mobile App
- [ ] Crowdfunding para metas específicas
- [ ] Integração com galerias físicas
- [ ] Conteúdo educacional
- [ ] Mecenas Corp (plataforma corporativa)

## Technical Architecture

### Stack
- **Frontend:** React, Vite, TailwindCSS, Shadcn UI
- **Backend:** FastAPI, Motor (MongoDB async)
- **Database:** MongoDB
- **Auth:** JWT + Google OAuth2
- **Payments:** Stripe
- **Email:** Resend

### Key API Endpoints
- `GET /api/search/works` - Busca avançada de obras
- `GET /api/search/authors` - Busca de autores
- `POST/DELETE /api/users/{id}/follow` - Seguir/deixar de seguir
- `GET /api/users/{id}/follow/status` - Status do follow
- `GET /api/works/{id}` - Detalhes da obra (com autor e campanha)
- `GET /api/campaigns/{id}` - Detalhes da campanha
- `POST /api/campaigns/{id}/perks` - Gerenciar perks

## Credentials
- **Stripe:** Chaves de teste configuradas
- **Resend:** Chave API configurada
- **Google OAuth:** Client ID/Secret configurados
