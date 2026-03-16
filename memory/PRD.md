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

### ✅ Implementado - P0 (Core)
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
- [x] Sistema de Busca Avançada (filtros por categoria, texto, progresso, meta, prazo)
- [x] Sistema de Seguir/Deixar de Seguir Autores

### ✅ Implementado - P1 (Comunicação & Demo)
- [x] **Sistema de Demo**: Upload de arquivos (PDF, imagem, áudio, vídeo), visualização, controle de acesso
- [x] **Chat 1:1**: Conversas entre usuários, busca de usuários, nova conversa
- [x] **Sistema de Lives**: Criar, listar, participar de transmissões ao vivo

### ✅ Implementado - P2 (Verificação & Matching)
- [x] **Sistema de Matching**: Conectar autores com parceiros baseado em interesses mútuos
- [x] **Verificação KYC**: Validação de CPF/CNPJ brasileiros, formulários para PF e PJ
- [x] **Sistema de Reputação**: 5 níveis (Standard, Bronze, Silver, Gold, Diamond)

### ✅ Implementado - P3 (Gamificação)
- [x] **Sistema de Conquistas**: 12 conquistas em 5 categorias (Doações, Engajamento, Artista, Conta, Sequência)
- [x] **Ranking/Leaderboard**: Top usuários por pontos
- [x] **Sistema de Pontos**: Ganhar pontos ao desbloquear conquistas
- [x] **Streak de Atividade**: Dias consecutivos de uso

### Backlog - Futuro
- [ ] Gamificação avançada (níveis de usuário, badges)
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

#### Gamificação
- `GET /api/achievements` - Listar todas conquistas
- `GET /api/users/{id}/achievements` - Conquistas do usuário
- `GET /api/leaderboard` - Ranking de usuários
- `POST /api/users/activity` - Registrar atividade (streak)

#### KYC & Reputação
- `POST /api/kyc/submit` - Submeter dados KYC
- `GET /api/kyc/status` - Status da verificação
- `GET /api/users/{id}/reputation` - Dados de reputação

#### Matching
- `GET /api/matching/suggestions` - Sugestões baseadas em interesses
- `POST /api/partners/interests` - Definir interesses do parceiro

#### Demo & Comunicação
- `POST /api/demos/upload` - Upload de demo
- `GET /api/works/{id}/demos` - Listar demos da obra
- `POST /api/chat/send` - Enviar mensagem
- `GET /api/chat/conversations` - Listar conversas
- `POST /api/lives/create` - Criar live
- `GET /api/lives` - Listar lives

## Credentials
- **Stripe:** Chaves de teste configuradas em `/app/backend/.env`
- **Resend:** Chave API configurada
- **Google OAuth:** Client ID/Secret configurados

## Test Results
- **Backend:** 100% (28/28 testes passaram)
- **Frontend:** 95% (todas páginas funcionando)

## Pages Created
- `/search` - Busca avançada
- `/kyc` - Verificação de identidade
- `/reputation` - Sistema de reputação
- `/achievements` - Conquistas e ranking
- `/chat` - Chat 1:1
- `/lives` - Sistema de lives
- `/matching` - Sistema de matching
- `/author/dashboard` - Dashboard do autor (com aba Demos)
