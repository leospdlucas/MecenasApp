# Mecenas - Plataforma de Crowdfunding Cultural

## Problema Original
Plataforma de crowdfunding cultural com classificação granular de projetos, busca facetada, notificações, gamificação e ferramentas para artistas e patrocinadores.

## Arquitetura (Pós-Refatoração)
```
/app/backend/
  server.py          (48 linhas - orquestrador)
  database.py        (12 linhas - conexão MongoDB)
  models.py          (350 linhas - modelos, enums, constantes)
  helpers.py         (371 linhas - auth, notificações, reputação, gamificação refatorada)
  auth.py            (JWT/OAuth2)
  email_service.py   (Resend)
  routes/
    auth.py          (registro, login, Google OAuth)
    works.py         (obras, categorias, busca facetada, comentários, featured)
    campaigns.py     (campanhas, pledges, perks, subscriptions, webhooks)
    users.py         (KYC, follow, reputação, admin, reports, métricas refatoradas)
    social.py        (chat, notificações, matching refatorado, lives, gamificação)
    galleries.py     (diretório de galerias)
    subgoals.py      (sub-metas de campanhas)

/app/frontend/src/
  pages/             (todas <230 linhas após split)
  components/
    admin/           (AdminStatsCards, AdminOverviewTab, AdminUsersTab,
                      AdminWorksTab, AdminKYCTab, AdminModerationDialog)
    author/          (AuthorStatsCards, AuthorWorksTab, AuthorDemosTab,
                      AuthorPerksTab, AuthorOffersTab)
    search/          (SearchHeader, SearchFiltersPanel, SearchResults,
                      FacetedSearchHeader, FacetedSidebar, FacetedResults, FacetSection)
    navbar/          (NavLinks, LoginDialog, UserMenu)
```

## Funcionalidades Implementadas
- Auth JWT + Google OAuth + Dev Mode
- CRUD obras/campanhas (8 categorias, subcategorias, tipos, 62 tags)
- Busca facetada, sistema de seguir, chat, lives
- KYC, Reputação, Gamificação (conquistas/ranking)
- Notificações push (follow, campanha, conquista, level up, comentário, marcos)
- ProtectedRoute centralizado
- Projetos em Destaque / Curadoria
- Sistema de Comentários com likes
- Relatórios Analytics para Autores
- Compartilhamento Social
- Matching melhorado para sponsors
- PWA (manifest, service worker, OG meta tags)
- Diretório de Galerias Físicas (CRUD + filtros)
- Sub-Metas de Campanha (metas específicas por equipamento/produção/etc)

## Code Quality Refactoring (Feb 2026)
- **Backend**: `get_matching_suggestions` (28 → ~5 complexity) split em 4 helpers (`_format_author_summary`, `_build_work_suggestion`, `_suggestions_for_partner`, `_suggestions_for_sponsor`, `_suggestions_for_author`)
- **Backend**: Helpers `_calculate_summary`, `_build_timeline`, `_get_top_donors`, `_aggregate_by_campaign`, `_aggregate_by_category` adicionados em `routes/users.py` (consertou bug crítico 500 em /api/author/metrics)
- **Backend**: `check_and_award_achievements` e `get_author_metrics` previamente refatorados em sessão anterior
- **Frontend**: 5 componentes grandes divididos em 17 sub-componentes:
  - `AdminDashboard.js`: 606 → 225 linhas (-63%)
  - `AuthorDashboard.js`: 543 → 204 linhas (-62%)
  - `FacetedSearchPage.js`: 543 → 166 linhas (-69%)
  - `SearchPage.js`: 507 → 179 linhas (-65%)
  - `Navbar.js`: 380 → 100 linhas (-74%)
- **Testes**: 29/29 backend pytest passam (10 novos para metrics + 19 regressão matching)

## Code Quality - Round 2 (Feb 2026)
- **Backend N+1 fix**: `_suggestions_for_partner` e `_suggestions_for_sponsor` agora fazem batch fetch de campaigns/authors (3 queries em vez de até 31)
- **Score constants**: pesos de matching extraídos para constantes (`MATCH_PARTNER_BASE`, `MATCH_TAG_BONUS`, etc) em `social.py`
- **Lint warnings corrigidos** em `routes/users.py`: removidos `plan_type` não usado, import `status` não usado, e duplicação `notify_followers_new_work`
- **Tests datetime**: `datetime.now()` → `datetime.now(timezone.utc)` em `test_demos_chat_lives.py` e `test_p1_p2_p3_features.py`
- **Tradução PT-BR**: 152 mensagens `HTTPException detail` traduzidas de inglês para português em todos os routers (auth, works, campaigns, users, social, galleries, subgoals)

## Feature: Atualizações da Campanha (Campaign Updates) - Feb 2026
- **Backend**: novo router `/app/backend/routes/campaign_updates.py` com CRUD completo:
  - `POST /api/campaigns/{id}/updates` (201) - autor publica
  - `GET /api/campaigns/{id}/updates` - lista pública
  - `PATCH /api/updates/{id}` - autor edita
  - `DELETE /api/updates/{id}` - autor deleta
- **Notificações**: apoiadores com status=PAID recebem notificação in-app + email (via Resend respeitando `email_preferences.email_campaign_update`)
- **Email**: template `send_campaign_update_notification` em `email_service.py`
- **Frontend**: componente `components/CampaignUpdates.js` integrado à aba "Atualizações" em `WorkDetail.js`
  - Lista cards com título, data PT-BR, conteúdo e imagem opcional
  - Botão "Nova atualização" visível só para o autor
  - Edit/Delete inline só para o autor
- **Testes**: 16 testes pytest em `/app/backend/tests/test_campaign_updates.py` (100% pass)

## Feature: Padrinho do Artista (Doação Recorrente) - Feb 2026
- **Backend**: novo router `routes/sponsorships.py` com fluxo completo:
  - `POST /api/me/tiers` (201) — autor cria tier mensal (gera Stripe Price)
  - `GET /api/authors/{id}/tiers` — lista pública
  - `PATCH /api/me/tiers/{id}` — edita
  - `DELETE /api/me/tiers/{id}` — desativa + cancela patronagens ativas
  - `POST /api/sponsorships/checkout` — sponsor inicia (mode=subscription)
  - `GET /api/sponsorships/me` — patronagens do sponsor
  - `DELETE /api/sponsorships/{id}` — sponsor cancela (cancel_at_period_end)
  - `GET /api/me/sponsors` — autor vê seus padrinhos
  - `GET /api/me/sponsorship-stats` — MRR, ARR, total recebido
  - `POST /api/webhooks/stripe-subscriptions` — handler de invoice.paid + lifecycle
- **Modelos**: `SponsorshipTier`, `Sponsorship`, `SponsorshipPayment` em `models.py`
- **Frontend**: 3 páginas + 2 componentes: `MyTiersPage`, `MySponsorshipsPage`, `TierCard`, `TierEditor`
- **STRIPE_DEV_MODE**: detecta chave mockada (`sk_test_emergent`) e simula price/customer/subscription IDs (ativação imediata em vez de redirect Stripe). Em produção, basta trocar por uma chave real do Stripe e o código real é ativado automaticamente.
- **Testes**: 31 testes pytest em `/app/backend/tests/test_sponsorships.py` (100% pass)

## Feature: Perfil Público do Autor (Estilo Instagram) - Feb 2026
- **Backend**: novo router `routes/profiles.py`:
  - `GET /api/handle/check?handle=` — checa disponibilidade
  - `PATCH /api/me/handle` — define/altera handle (regex, reservados, conflito)
  - `POST /api/me/handle/auto` — gera automaticamente do email/nome
  - `GET /api/profiles/by-handle/{handle}` — perfil público completo (user, works, tiers, stats, recent_updates)
  - `PATCH /api/me/profile` — edita bio, avatar_url, cover_url, social_links
- **User schema**: novos campos `handle`, `bio`, `avatar_url`, `cover_url`, `social_links`, `stripe_customer_id`
- **Frontend**: página `/app/frontend/src/pages/AuthorPublicProfile.js` na URL `/@handle` com cover gradient, avatar, bio, badges (Verificado/Reputação), stats (obras, seguidores, arrecadado, padrinhos), seção "Apoie mensalmente" com tiers, grid de obras, timeline de updates recentes
- **Roteamento**: `App.js` usa `path="/:atHandle"` parseado no componente para suportar `@` na URL (React Router v7)
- **Testes**: 23 testes pytest em `/app/backend/tests/test_profiles.py` (100% pass)

## Feature: Convide um Amigo + Share Profile (Embaixadores) - Feb 2026
- **Backend**: novo router `routes/referrals.py`:
  - `GET /api/me/referral-code` — retorna/gera código único (8 chars lowercase)
  - `POST /api/referrals/track` — público, valida código e retorna referrer_id
  - `GET /api/referrals/me` — lista de convidados + hydrate do referred_user
  - `GET /api/referrals/stats` — {code, total_invited, total_converted, conversion_rate, total_generated_brl}
- **Hooks de conversão**:
  - `auth.py` register: cria `db.referrals` com status=PENDING se `referral_code` passado no payload
  - `campaigns.py` webhook Stripe (pledge PAID): se paid_count==1 → converte referral
  - `sponsorships.py` dev_mode checkout: se prior_paid==0 e prior_sponsor==1 → converte referral
- **Achievements novos**: `ambassador` (1 convertido) e `super_ambassador` (10 convertidos) em `models.py`
- **Frontend**:
  - `components/ShareProfileButton.js` — dialog com link UTM + WhatsApp/Twitter/Facebook (integrado ao AuthorPublicProfile)
  - `lib/referralTracking.js` — captura `?ref=<code>` no App boot e salva em localStorage
  - `context/AuthContext.js` — registerOAuth lê localStorage e inclui `referral_code`+`source_handle` no signup
  - `pages/InvitesPage.js` — dashboard `/dashboard/invites`: link pessoal (root + `/@handle`), 4 stats cards, lista de convidados
  - UserMenu: novo item "Convide um amigo"
- **Testes**: 16 testes pytest em `/app/backend/tests/test_referrals.py` (100% pass)

## Credenciais de Teste
- author2@test.com / Test1234! (AUTHOR)
- reader@test.com / Test1234! (READER)
- admin2@test.com / Test1234! (ADMIN)
- testsponsor@mecenas.com / Test1234! (SPONSOR)

## Backlog (P1/P2/P3)
- [P1] Sistema de Matching com IA (integração LLM)
- [P1] Mecenas Corp (mecenato corporativo)
- [P2] Migrar localStorage → httpOnly cookies (adiado pelo usuário até pré-PRD)
- [P2] Mover helpers de métricas para `/app/backend/services/author_metrics.py` se reutilizados
- [P3] PWA com notificações push nativas (Web Push API + VAPID)
- [P3] Integração com galerias físicas (além do diretório)
- [P3] Crowdfunding por equipamento específico (extensão das sub-metas)
