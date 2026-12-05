# Migração do backend Python (FastAPI) para Java (Spring Boot)

> **2026-12-05 — limpeza do protótipo:** a pasta `backend/` (FastAPI/MongoDB da Emergent), os testes
> e relatórios em Python, `memory/` e `scripts/` foram removidos do repositório — a migração está
> concluída e nada em produção usava esse código. O documento de produto da Emergent foi guardado em
> `docs/PRD-prototipo-emergent.md`. Para consultar o código antigo: `git log -- backend/` e
> `git show <commit>:backend/<arquivo>` (está todo no histórico). Menções a `backend/` abaixo são registro histórico.

## Deploy grátis (pré-produção) — plano a executar numa sessão nova
Objetivo: colocar no ar de graça para o Leo testar. Recomendação:
- **Postgres**: **Neon** (free tier serverless, não expira como o do Render). Criar projeto, pegar a connection string.
- **Backend (Spring Boot)**: **Render** > New > Web Service, deploy por Docker (o `backend-java/` já tem `.gitignore`; falta um `Dockerfile` simples multi-stage com `mvnw package` + `java -jar`). Free tier hiberna após inatividade (cold start ~1min, aceitável em teste). Env vars a setar no Render: `POSTGRES_URL` (jdbc:postgresql://... do Neon, formato JDBC), `POSTGRES_USER`, `POSTGRES_PASSWORD`, `JWT_SECRET_KEY` (≥32 chars), `CORS_ORIGINS` (URL do frontend na Vercel), `SEED_ENABLED=true` (popular dados na 1ª subida), `DDL_AUTO=update`. Opcionais: `ASAAS_*`, `STRIPE_*`, `RESEND_API_KEY`.
- **Frontend (React)**: **Vercel** (ou Netlify), free, sem hibernação. Setar `REACT_APP_BACKEND_URL` = URL do backend no Render. Build: `yarn build` (já verificado).
- **Ordem**: Neon → Render (backend, pegar URL) → Vercel (frontend, apontar pro backend) → ajustar `CORS_ORIGINS` no Render com a URL da Vercel.
- **Pendências técnicas p/ deploy**: (a) criar `backend-java/Dockerfile`; (b) a connection string do Neon vem em formato `postgres://`, converter p/ JDBC (`jdbc:postgresql://host/db?user=..&password=..&sslmode=require`); (c) Neon exige SSL.

### Preparação do deploy (feita 2026-07-10 — lado repo 100% pronto)
- [x] `backend-java/Dockerfile` (multi-stage) — **imagem validada localmente**: build ok + smoke test `/api/health` → `{"status":"ok"}` contra o Postgres do Docker.
- [x] **Bug corrigido**: `mvnw` estava commitado sem bit de execução (100644) — o build no Render falharia com *permission denied*. Agora 100755.
- [x] `render.yaml` (blueprint na raiz): serviço Docker free, `rootDir: backend-java`, health check `/api/health`, `JWT_SECRET_KEY` gerada pelo Render, `SEED_ENABLED=true`, `DDL_AUTO=update`; só pede `POSTGRES_*` na criação. `CORS_ORIGINS`/`APP_BASE_URL` começam com placeholder localhost — trocar pela URL da Vercel depois.
- [x] `frontend/vercel.json`: rewrite SPA (react-router). Na Vercel: Root Directory = `frontend`, env `REACT_APP_BACKEND_URL` = URL do Render **sem `/api` e sem barra final** (o código já concatena `/api`).
- [x] **Migração para a conta dedicada** (2026-07-11): projeto agora vive em `mecenasapp/MecenasProject` (conta GitHub exclusiva, e-mail `mecenasapp@gmail.com`), histórico completo na branch **`main`** (a antiga `feat/backend-java-migration` virou o main; o repo antigo `leospdlucas/MecenasApp-emergent` está aposentado). Working copy local: `~/dev/MecenasProject` (git `user.name`/`user.email` locais já configurados para a conta nova).
- [ ] **Passos do Leo** (contas/OAuth — só ele pode): entrar no Neon, Render e Vercel **com o GitHub `mecenasapp`**; criar projeto no Neon e copiar a connection string; Render → New → Blueprint → repo `mecenasapp/MecenasProject`, branch `main` (repo é privado, precisa autorizar o GitHub App); Vercel → Import do mesmo repo (production branch já é `main`, Root Directory `frontend`); voltar no Render e ajustar `CORS_ORIGINS` + `APP_BASE_URL` com a URL da Vercel.
- Lembretes: free tier do Render hiberna (1ª request ~1min) e o disco é efêmero (uploads de demos somem em restart — ok p/ teste); PIX continua 503 sem `ASAAS_API_KEY` (ver "AÇÕES NECESSÁRIAS DO LEO").

### 🚀 DEPLOY NO AR (2026-07-11) — FASE CONCLUÍDA
- Backend: **https://mecenas-api.onrender.com** (Render blueprint, Docker free) + Neon Postgres. Frontend: **https://mecenas-project.vercel.app** (Vercel). CORS ok, login validado em produção.
- [x] **Região do banco corrigida** (2026-07-11): o 1º Neon foi criado em `sa-east-1` com o Render em Oregon — cada query cruzava continentes (`/api/campaigns` ~1,65s). Recriado o Neon em `aws-us-west-2` (mesma região do serviço) → **~0,7s** (~0,3s de banco). Lição: **o banco cola no backend**; usuário longe do backend custa 1 RTT por request, backend longe do banco custa 1 RTT por query. O projeto sa-east-1 pode ser deletado.
- [x] **Seed realista no ar** (banco novo, seed 2.0): 11 usuários (bio/avatar/handle), 8 obras em 6 categorias, campanhas em todos os estados — 15%, 38%, 62%, 74%, 85% c/ 3 dias restantes, 104%, FUNDED e FAILED c/ estornos —, 20 doações PIX/cartão escalonadas, perks por faixa, 13 follows. Verificado em produção (percentuais e UTF-8 conferidos nos bytes).
- **Tema visual "cores do Brasil"** (pedido do Leo): paleta verde-bandeira (#0A5C33 dominante) + ouro (#F5C518, só CTAs/destaques) + azul (links/info) substituiu o roxo em ~50 arquivos (ramps `verde`/`ouro` no Tailwind, `--primary`/`--ring` do shadcn, gradientes remapeados, listra tricolor na navbar, theme-color). Direção: tons profundos p/ elegância, nunca verde-amarelo saturado de clichê.
- Ruído silenciado: `UserDetailsServiceAutoConfiguration` excluído (o "Using generated security password" do log era o usuário em memória do Boot, que nada usa — auth é 100% JWT).
- Observações do log em produção: o frontend faz polling de `/api/notifications/unread/count` a cada 30s por aba aberta (mantém o free tier acordado e consome horas de compute do Neon — candidato a aumentar intervalo/pausar sem foco); `react-day-picker` gera warnings de peer dependency no build da Vercel mas **não é usado** (só o ícone `Calendar` do lucide) — candidato a remover do package.json.

## Seed de dados de teste (v3, 2026-07-11 — em produção)
`DevDataSeeder` (`@ConditionalOnProperty mecenas.seed.enabled=true`, env `SEED_ENABLED`). Idempotente (checa admin@mecenas.dev) — **para re-seedar é preciso zerar o banco** (`DROP SCHEMA public CASCADE; CREATE SCHEMA public;` + redeploy). Senha de todos: **senha123**.
- **21 usuários** (5 por papel + admin): autores `ana`/`joao`/`luiza`/`rafael`/`bia`@mecenas.dev; apoiadores `mecenas`(Marina)/`carlos`/`fernanda`/`instituto`/`teresa`; leitores `pedro`/`julia`/`marcos`/`sofia`/`tiago`; parceiros `editora`/`gravadora`/`produtora`/`galeria`/`festival` (com `partnerInterests.categories` p/ matching). Todos com bio, handle e avatar (dicebear).
- **40 obras, 5 por categoria** (8 categorias), 40 campanhas: 29 ACTIVE (8% a 110% da meta, uma com 3 dias restantes), 8 FUNDED e 3 FAILED com doações REFUNDED (tudo-ou-nada visível). 149 doações PIX/cartão escalonadas no tempo geradas por gerador determinístico que bate o percentual alvo; perks temáticos por categoria (3 faixas, valores proporcionais à meta); 34 follows; **3 destaques de curadoria** (featured_projects) p/ a seção da home.
- Lição de produção: um UPDATE de `raised_brl` pós-INSERT se perdeu (autocommit em conexão remota) → seeder agora grava o arrecadado **no INSERT**; dado corrigido via SQL de sincronização com as pledges.

## ⚠️ AÇÕES NECESSÁRIAS DO LEO (pendências que dependem de você)
- [ ] **Criar conta na Resend e pegar a API key** (resend.com, free 100 e-mails/dia, login com GitHub): definir a env `RESEND_API_KEY` no Render. **Sem isso os e-mails de verificação/reset não chegam** (novos cadastros não conseguem confirmar a conta; contas do seed já nascem verificadas).
- [ ] **Criar conta na Asaas e pegar a API key** (sandbox primeiro): painel Asaas → API key → definir a env `ASAAS_API_KEY`. **Sem isso o PIX não funciona** (retorna 503). Depois, repetir com a chave de produção quando for ao ar.
- [ ] **Definir `ASAAS_WEBHOOK_TOKEN`** (um segredo qualquer) e cadastrar no painel Asaas o webhook apontando para `https://SEU_DOMINIO/api/webhooks/asaas` com esse token.
- [ ] Definir `STRIPE_WEBHOOK_SECRET` (via `stripe listen` em dev, ou painel Stripe em prod) — os webhooks de cartão/assinatura são fail-closed sem ele.
- [ ] Decisão jurídica: enquadramento na **Resolução CVM 88/2022** caso haja retorno financeiro aos apoiadores (é a decisão mais importante antes de escalar).


## FASE ATUAL: Mongo → PostgreSQL (iniciada 2026-07-07)
Decisão aprovada pelo Leo: trocar MongoDB por PostgreSQL pela integridade transacional
(plataforma lida com dinheiro). Checklist desta fase:

- [x] 1. Postgres 16 via Docker (container `mecenas-postgres`, porta 5432, user/db `mecenas`, senha dev `mecenas_dev`)
- [x] 2. pom.xml: `spring-boot-starter-data-jpa` + driver `postgresql` (+ H2 nos testes) no lugar do starter Mongo
- [x] 3. `application.properties`: datasource Postgres (`POSTGRES_URL/USER/PASSWORD`), `ddl-auto=update` em dev
- [x] 4. `BaseEntity` (@MappedSuperclass, Persistable) — id String UUID, evita select-antes-de-insert
- [x] 5. 23 entidades convertidas: `@Document`→`@Entity`; listas consultadas = `@ElementCollection` (roles, tags, perks, attendees...); mapas livres = JSONB (`@JdbcTypeCode(SqlTypes.JSON)`); enums `@Enumerated(STRING)`; `order`→coluna `sort_order` (palavra reservada)
- [x] 6. Repositórios: `MongoRepository`→`JpaRepository`; incrementos atômicos em `@Modifying` JPQL (`raised_brl`, `likes`, `followers/following_count`, `total_paid_brl`, conversão de referral)
- [x] 7. Services: `MongoTemplate` eliminado (Specifications p/ filtros dinâmicos; JPQL/native p/ agregações — faceta de tags é query nativa em `work_tags`); `@Transactional` em todos os services (webhook de pagamento agora é atômico: pledge PAID + soma na campanha + referral na mesma transação)
- [x] 8. Build verde + teste de contexto (H2 em modo Postgres, `create-drop`)
- [x] 9. Smoke test real contra o Postgres do Docker (2026-07-08): health OK, register→login→/auth/me OK, 31 tabelas criadas pelo Hibernate, usuário e role AUTHOR conferidos via psql
- [x] 10. Instruções de execução atualizadas abaixo

Como rodar agora (Postgres):
```
docker start mecenas-postgres   # ou o docker run da nota abaixo, na 1ª vez
cd backend-java
$env:JWT_SECRET_KEY='sua-chave-com-no-minimo-32-caracteres'
.\mvnw.cmd spring-boot:run
```
Primeira vez (cria o container):
`docker run -d --name mecenas-postgres -e POSTGRES_USER=mecenas -e POSTGRES_PASSWORD=mecenas_dev -e POSTGRES_DB=mecenas -p 5432:5432 postgres:16`

Notas de conversão:
- Campo legado `followers` (lista no user) foi removido — a fonte de verdade é a tabela `follows`.
- Matching por `partner_interests.categories` (JSONB) é filtrado em Java (volume pequeno); otimizar com query nativa se crescer.


> **Arquivo de progresso.** Se a sessão do Claude for interrompida, retome a partir daqui.
> Última atualização: 2026-07-07 — **CONVERSÃO CONCLUÍDA** (todos os módulos portados, build verde,
> app sobe e responde /api/health e /api/categories idêntico ao Python). Restam os itens de "Depois da migração".

## Remoção do Emergent + correções de segurança (2026-07-08)
O protótipo veio da plataforma Emergent; toda referência foi removida do código vivo.
- **Backend**: excluídos `GoogleAuthService`, `UserSession`, `UserSessionRepository` e os endpoints `/auth/google/*` (o login Google apontava para `emergentagent.com` — serviço demo, também um risco de segurança). Campos `picture`/`googleId`/`lastLoginAt` removidos de `User`. Stripe "dev mode" agora é a flag `mecenas.stripe.dev-mode` (era detecção da chave `sk_test_emergent`). Gap tapado: e-mail de boas-vindas agora é enviado no cadastro e-mail/senha (antes só no login Google).
- **Frontend**: `index.html` limpo (removidos o script `assets.emergent.sh`, o PostHog que mandava dados dos usuários para o projeto Emergent, e o badge "Made with Emergent"). Login Google e o backdoor `X-Dev-Email` (que o backend já não aceita) removidos de `AuthContext`, `LoginDialog`, `Navbar`, `mecenas.js`, `DemoUpload`, `DemoViewer`; página `AuthCallback` e rota removidas. `craco.config.js` limpo e pastas `plugins/visual-edits` + `plugins/health-check` excluídas.
- **Repo**: removidos `.emergent/` (metadata da plataforma) e `.gitconfig` (fixava o autor git como `emergent-agent-e1`).
- **Auth resultante**: só e-mail/senha (JWT). "Sign in with Google" de verdade fica como tarefa futura (OAuth Google real).

### Correções de segurança da revisão (as 3 de alta gravidade — feitas e verificadas)
1. **Webhooks Stripe fail-closed**: `/webhooks/stripe` e `/webhooks/stripe-subscriptions` agora **rejeitam (503)** se `STRIPE_WEBHOOK_SECRET` não estiver definido (antes processavam sem verificar). Smoke test confirmou o 503.
2. **Idempotência da doação**: `handlePledgePaid` sai cedo se o pledge já está `PAID` (reentrega do Stripe não soma em dobro).
3. **Path traversal no upload**: extensão sanitizada para `[a-z0-9]` + verificação de que o destino fica dentro de `uploads/demos`.

### Correções de média gravidade (feitas 2026-07-08)
4. **KYC** grava `pending_review` no envio (antes `pending` — submissão nunca aparecia na fila do admin; destravou os upgrades de conta).
5. **`/users/{id}/reputation`** não expõe mais `user_email` (era vazamento de PII em rota pública).
6. **Chat**: `getConversationMessages` marca como lido ANTES de carregar → resposta reflete `read=true`.
7. **`skip/limit` negativos**: helper `page()` clampeia os índices nas 4 buscas (antes → HTTP 500).

### Correções de baixa gravidade / performance (feitas 2026-07-08)
8. **Idempotência de invoice**: `handleInvoicePaid` recusa evento sem `invoice.id` (não dá para deduplicar → evitaria duplicar pagamento).
9. **Coleções `User` LAZY**: `achievements` e `unlockedAchievements` viraram LAZY (só `roles` fica EAGER, necessária p/ authz) — cada request autenticado deixa de disparar selects extras. Verificado que `/auth/me` ainda serializa as coleções (open-in-view).
10. **N+1 reduzidos**: `AdminService.listWorks` e `FollowService.listFollowers/listFollowing` carregam usuários em lote (`findAllById`); `listFollowing` conta obras por autor com um `group by`; `SponsorshipService.myStats` soma via agregado JPQL (`sumPaidByAuthor`) em vez de carregar todo o histórico.

Verificado em runtime (smoke test contra Postgres, 2026-07-08): register/login/me OK com coleções LAZY; `/users/{id}/reputation` sem e-mail; `/search/works?limit=-5` → HTTP 200 (era 500); webhook sem secret → HTTP 503.

Restam apenas (opcionais, não bloqueantes): N+1 em `searchAuthors` e o full-scan de campanhas em `facetedSearch` (limitados pelo tamanho do resultado; precisam de queries agregadas dedicadas), o helper `toMap` duplicado em 4 services (cosmético — DTOs no lugar de `Map`), e um "Sign in with Google" real (OAuth Google) se desejado.

**Base considerada completa, coesa e funcional.**

## FASE: Novas funcionalidades

### PIX de entrada via Asaas (feito 2026-07-08)
Provedor escolhido pelo Leo: **Asaas** (repasse/split nativo, ideal p/ crowdfunding BR).
- **Abstração**: `com.mecenas.payments.PixGateway` (port) + records `PixChargeRequest`/`PixCharge`/`PixWebhookEvent`. Trocar de PSP mexe só no adapter.
- **Adapter**: `AsaasPixGateway` — cria customer + payment (billingType PIX) + busca QR code. **Valor em reais decimal** na Asaas (converte de centavos). Sandbox por padrão.
- **Endpoints**: `POST /campaigns/{id}/pledges/pix` (gera QR + copia-e-cola; pledge PENDING) e `POST /webhooks/asaas` (fail-closed por token `asaas-access-token`; ao confirmar chama `handlePledgePaid`, que já é idempotente).
- **Pledge**: novos campos `paymentMethod` (STRIPE_CARD/PIX) e `asaasPaymentId`.
- **Config**: `ASAAS_API_KEY`, `ASAAS_BASE_URL` (default sandbox), `ASAAS_WEBHOOK_TOKEN`.
- Verificado: fluxo autor→obra→campanha→PIX chega no gateway e retorna 503 gracioso sem key; webhook sem token → 503. `@Transactional` faz rollback do pledge se a cobrança falhar (sem pledge órfão).
- **Para ativar**: definir `ASAAS_API_KEY` (chave sandbox do painel Asaas), definir `ASAAS_WEBHOOK_TOKEN` e cadastrar o webhook no painel Asaas apontando para `/api/webhooks/asaas` com esse token.
- **UI no frontend** (feito 2026-07-08): `WorkDetail` tem botão "Pagar com PIX" ao lado de "Apoiar com Cartão"; componente `PixPaymentDialog` mostra QR code (base64) + copia-e-cola (com botão copiar) e faz **polling** de `GET /pledges/{id}` a cada 4s até `status=PAID`, então atualiza a campanha. Endpoint de status adicionado no backend (dono/admin only). Frontend builda com sucesso.
- **Pendências do PIX** (próximos passos): (b) cachear `asaasCustomerId` no User (hoje cria customer por doação); (c) coletar CPF do doador no checkout (obrigatório em prod); (d) **repasse/split automático aos autores** (feature maior, exige conta/KYC dos criadores na Asaas). E, claro, a conta Asaas + chaves (ver "AÇÕES NECESSÁRIAS DO LEO" no topo).

### Reembolso / fechamento de campanha (tudo-ou-nada) — feito 2026-07-10
- **Job agendado** `CampaignClosingScheduler` (cron `mecenas.campaign-closing.cron`, padrão de hora em hora): pega as campanhas ACTIVE vencidas e fecha cada uma. Roda pelo proxy do `CampaignService`, então cada campanha fecha na sua própria transação (falha de uma não afeta as outras).
- **Regra**: no prazo, se `raised >= meta` a campanha vira **FUNDED** (notifica o autor); senão vira **FAILED** e cada doação PAID é **estornada** ao apoiador (pledge -> REFUNDED, notifica). `closeCampaign` é idempotente (só age em ACTIVE).
- **Estorno por provedor**: Stripe (retrieve do Session -> PaymentIntent -> `Refund.create`) e PIX/Asaas (`refund()` no `PixGateway`, `POST /payments/{id}/refund`). Falha de um estorno isola: pledge fica **REFUND_FAILED** e sai como ERROR no log para a sustentação tratar.
- **Endpoint admin** `POST /campaigns/{id}/close`: força o fechamento agora (fora do prazo) OU reprocessa os estornos de uma campanha já FAILED (retry dos REFUND_FAILED). Exige ADMIN.
- **Correção de segurança**: `/auth/register` agora **rejeita papel ADMIN** (era possível se auto-registrar como admin). ADMIN só via `/users/promote` (por outro admin).
- Verificado em runtime: força-fechamento -> FAILED (meta não batida) e -> FUNDED (meta batida via `raised` simulado); register ADMIN -> 403.
- **Pendências**: coletar `payment_intent` no webhook do Stripe evitaria o retrieve extra no estorno; UI/aviso ao apoiador sobre o estorno no frontend.

### Verificação de e-mail + reset de senha + rate limiting (feito 2026-07-11)
- **Tokens de ação** (`AuthActionToken`): banco guarda só o SHA-256, uso único (`usedAt`), validade (verificação 3 dias, reset 1h); emitir um novo invalida os anteriores do mesmo tipo.
- **Verificação de e-mail**: enviada no cadastro (`/verificar-email?token=` no frontend → `POST /auth/verify-email`); reenvio autenticado em `POST /auth/verify-email/resend`. **Gate**: criar obra/campanha exige `email_verified` (403 "Confirme seu e-mail..."). Usar o link de reset também confirma o e-mail (provou posse da caixa). Coluna nova com `@ColumnDefault("false")` (ddl-auto consegue alterar tabela populada); em produção os usuários pré-existentes foram marcados como verificados via SQL.
- **Reset de senha**: `POST /auth/forgot-password` (resposta idêntica com ou sem cadastro — não enumera e-mails) → link `/redefinir-senha?token=` → `POST /auth/reset-password` (mín. 6 chars).
- **Rate limiting** (`RateLimiter`, janela fixa em memória — 1 réplica; trocar por Redis ao escalar): login 8/10min por conta + 30/15min por IP; registro 5/h por IP; forgot 3/15min por e-mail + 10/h por IP; reenvio 3/15min. HTTP 429. `server.forward-headers-strategy=framework` p/ IP real atrás do proxy do Render.
- **Frontend**: páginas `/verificar-email` e `/redefinir-senha`, "Esqueci minha senha" no LoginDialog, banner sob a navbar com reenvio enquanto não verificado. E-mails com o cabeçalho verde da marca.
- Verificado em runtime (banco local populado): migração da coluna, 403→verificação→obra criada, token não reutilizável, reset trocando a senha (401 antiga/200 nova), 429 na 9ª tentativa.
- ⚠️ **Sem `RESEND_API_KEY` os e-mails são apenas logados** — cadastro novo em produção não recebe o link até o Leo configurar o Resend (ver "AÇÕES NECESSÁRIAS DO LEO").

### LGPD — portabilidade e esquecimento (feito 2026-07-11)
- `GET /users/me/export`: JSON com tudo do titular (perfil, obras, campanhas, doações, patronagens, follows, notificações).
- `DELETE /users/me` (exige senha no corpo): **anonimiza** em vez de apagar — doações/pagamentos são retidos por obrigação fiscal, mas o usuário vira "Usuário excluído" (e-mail sintético, sem hash de senha → login impossível, dados pessoais zerados, roles→READER, accountStatus=deleted). Obras→DRAFT, campanhas ativas→DRAFT, follows removidos com contadores corrigidos, tokens invalidados. **Travas**: campanha ativa com arrecadação ou patronagem ativa bloqueiam a exclusão.
- Verificado em runtime: export completo, senha errada→401, exclusão→login 401 e linha anonimizada no banco. Aprendizado: coleção `@ElementCollection` não aceita `List.of()` imutável no merge (Hibernate chama `clear()`).
- Pendências LGPD (não bloqueantes): UI no frontend (botões de exportar/excluir no perfil), termos de uso com cláusula "apoio não é investimento" (ver CVM 88).

### Termos de uso + UI da LGPD (feito 2026-07-11)
- Páginas `/termos` (com a cláusula **"apoiar não é investir"** em destaque — CVM 88/2022) e `/privacidade` (dados coletados, operadores, direitos do titular, retenção). Versão 1.0 pré-produção, marcada p/ revisão jurídica antes do lançamento.
- **Aceite obrigatório no cadastro**: checkbox com links no LoginDialog; backend rejeita registro sem `terms_accepted` (400) e grava `termsAcceptedAt`/`privacyAcceptedAt`.
- **Página "Minha conta" (`/conta`)**: baixar meus dados (JSON via export LGPD) e excluir conta (senha + confirmação, logout automático). Link "Privacidade e dados" no menu do usuário.
- Verificado: registro sem aceite → 400; com aceite → token + timestamps no banco; build do frontend ok.

## 🗺️ ROADMAP "NÍVEL PROFISSIONAL" (criado 2026-07-12 — fazer item por item, nesta ordem)

**1. Capas de obra + prova social** (a cara do produto)
- [x] 1.1 Campo `coverUrl` na Work + exibição em cards/destaques/detalhe + seed com imagens reais (feito 2026-07-12; backfill não-destrutivo das 40 obras em produção via UPDATE com slug `translate()`)
- [x] 1.2 Nº de apoiadores por campanha exposto na API e visível nos cards/detalhe (feito 2026-07-13; `backers_count` = apoiadores distintos com pledge PAID, query em lote na listagem sem N+1; linha "N apoiadores" no CampaignCard; WorkDetail já lia o campo)
- [ ] 1.3 ⏸️ PENDENTE (bloqueado): upload real de capa no criar-obra via Cloudflare R2 — **depende de o Leo criar a conta R2 e passar as credenciais** (bucket, access key, secret, endpoint). Até lá, capas vêm do seed/URL. Ver "AÇÕES NECESSÁRIAS DO LEO".

**2. Página de campanha rica**
- [x] 2.1 Vídeo-pitch (campo `videoUrl`, embed YouTube na aba Sobre) — feito 2026-07-13; seed enriquece os 3 destaques
- [x] 2.2 Descrição em markdown (react-markdown + remark-gfm, seguro; estilos claro/escuro; removida a lista "Objetivos" fake). Correção junto: `setWork` no WorkDetail descartava `cover_url`/`video_url` (capa do detalhe caía no fallback) — feito 2026-07-13
- [x] 2.3 Updates públicos (CampaignUpdates já existia na aba) + FAQ da campanha (feito 2026-07-13): campo `faq` JSONB na Campaign (List<FaqItem>), accordion na aba Sobre; seed enriquece os 3 destaques
- [x] 2.4 Selo "criador verificado" (feito 2026-07-13): `kyc_verified` no autor do getWork → badge no WorkDetail; perfil público já mostrava "Verificado"

**3. Testes + CI** (seguro de vida)
- [x] 3.1 Suíte de integração (feito 2026-07-13): 13 testes verdes com MockMvc+H2 — `AuthFlowTests` (cadastro/termos/ADMIN/login/me), `CampaignClosingTests` (tudo-ou-nada FUNDED/FAILED+estorno/idempotência, PixGateway mockado), `AccountTests` (LGPD export/exclusão/anonimização + gate de e-mail). Base `AbstractIntegrationTest`; `RateLimiter.reset()` no `@BeforeEach`. **Atenção**: MockMvc chama sem o prefixo `/api` (context-path é do container, não do DispatcherServlet).
- [x] 3.2 GitHub Actions (`.github/workflows/ci.yml`): job backend (`mvnw test`, JDK 21) + job frontend (`yarn build`, Node 20) a cada push/PR na main. `CI=false` no build p/ warnings do CRA não falharem.

**4. Descoberta na home**
- [x] 4.1 Ordenações no servidor (`GET /campaigns?sort=`): popular (padrão), ending_soon, almost_funded, newest, relevance (padrão com busca) — feito 2026-12-04
- [x] 4.2 Categorias com rótulo/ícone (frontend `lib/categories.js`) + busca sem acento, multi-campo e ranqueada (`TextSearch` + `WorkSearch`: título 5, tags/artista 3, categoria/subcategoria 2, descrição 1; E lógico; plural simples) na home (`/campaigns?q=&categoria=`) e em `/search`/`/explore`. Escolha consciente: busca em Java (portátil p/ H2 nos testes) em vez de tsvector — migrar p/ tsvector+GIN se o catálogo passar de ~10 mil obras. — feito 2026-12-04
- [x] 4.3 Correções junto: home não mostra mais campanhas falsas quando a API falha (estado de erro + tentar novamente); **nova campanha p/ a mesma obra após encerramento** (bloqueia só se houver ACTIVE/DRAFT) com "campanha atual" (`Campaigns.current`) nas telas; totais de arrecadado ignoram campanhas FAILED (estornadas); capas com plano B (`CoverImage`) após o loremflickr cair. Revisão multi-agente: 8 achados confirmados, todos corrigidos. 26 testes.

**5. Split/repasse automático ao criador via Asaas** (⚠️ depende da conta Asaas do Leo)
- [ ] 5.1 Conta sandbox + `ASAAS_API_KEY`/`ASAAS_WEBHOOK_TOKEN` (Leo)
- [ ] 5.2 Subconta/KYC do criador na Asaas via API
- [ ] 5.3 Split na cobrança PIX + repasse no fechamento FUNDED

**6. Robustez**
- [x] 6.1 Sentry (feito 2026-12-04, **inerte até o Leo criar a conta**): backend `sentry-spring-boot-starter-jakarta` 8.67 + logback — todo log ERROR vira alerta, tag `requestId`, sem PII; frontend `@sentry/react` 11.23 ligado por `REACT_APP_SENTRY_DSN`. Junto: `AppErrorBoundary` — erro de renderização mostra "Algo deu errado / Recarregar" em vez de tela branca (funciona mesmo sem Sentry). **Pendente (Leo)**: criar projeto grátis no sentry.io e setar `SENTRY_DSN` (Render) e `REACT_APP_SENTRY_DSN` (Vercel).
- [x] 6.2 Flyway (feito 2026-12-04): `db/migration/V1__esquema_base.sql` = esquema que o Hibernate gera (pg_dump schema-only, 31 tabelas). `baseline-on-migrate` + `baseline-version=1`: banco vazio roda a V1; banco existente sem histórico (produção) é marcado como V1 sem executar. `ddl-auto` passa a **validate** (padrão e render.yaml). Testes H2 com Flyway desligado. Verificado: banco novo (V1 aplicada + seed) e cópia exata do esquema de produção (baseline + validate ok). **Regra a partir de agora**: mudou entidade → criar `V2__descricao.sql` junto (o validate derruba o boot se esquecer).

**7. Alcance** (decisões maiores)
- [ ] 7.1 Open Graph/SEO das páginas públicas — avaliar pré-render vs migração Next.js
- [ ] 7.2 Domínio próprio (site + api + e-mails `@mecenas.com.br`)

### Regras de ciclo de vida da campanha (feito 2026-07-14)
- Decisão do Leo (reafirmada): **manter tudo-ou-nada** (não adotar saque durante a campanha — seria incompatível com o estorno e com os termos). O requisito de "saldo sacável a qualquer momento" foi **descartado** por isso.
- **Encerrada não reabre**: já era garantido por design (transições só ACTIVE→FUNDED/FAILED; nenhum endpoint volta para ACTIVE). Reforçado: prolongar prazo só é permitido em ACTIVE.
- **Prolongar prazo** (`POST /campaigns/{id}/extend`, autor-only): `extendDeadline` exige campanha ACTIVE + nova data futura e posterior ao prazo atual (não encurta). Controle "Prolongar prazo" no WorkDetail visível só para o autor. 3 testes novos (prolonga; encerrada rejeita; não-autor rejeita) — 16 testes verdes no total.

### Próximas funcionalidades (ordem sugerida)
Bloco 4 (descoberta na home: ordenações + busca full-text), bloco 5 (split/repasse Asaas — repasse SÓ no fechamento FUNDED, nunca durante a campanha), bloco 6 (Sentry, Flyway). Miúdos: CPF no checkout PIX, aviso de estorno na UI, remover react-day-picker, espaçar polling de notificações.

## Observabilidade / Logs (para sustentação) — feito 2026-07-09
- **Correlação por requisição**: `RequestLoggingFilter` gera um `requestId` curto (MDC) e loga UMA linha por request ao final: `MÉTODO /rota -> status (Xms) user=email`. TODO log de serviço disparado durante a requisição sai com o mesmo `requestId` — dá pra seguir um fluxo de ponta a ponta grepando `req:<id>`. O e-mail do usuário entra no MDC quando o token JWT é válido (`JwtAuthenticationFilter`).
- **Padrão de log** (application.properties): `%5p [req:%X{requestId}, user:%X{user}] ...`.
- **Erros centralizados** (`GlobalExceptionHandler`): rejeições 4xx de negócio -> WARN (`Requisição rejeitada 403 -> ...`); 5xx/erro inesperado -> ERROR com stack trace. Não precisa logar antes de cada `throw` no serviço.
- **Logs de negócio** (INFO) nos serviços, nos eventos que sustentação rastreia, sempre com os IDs relevantes: pledge criado/pago (cartão e PIX), milestone de campanha, idempotência de webhook, patronagem criada/ativada/cancelada, pagamento mensal, KYC submetido/revisado, moderação de obra/usuário, upgrade de papel/plano, obra/demo/comentário criados, acesso a demo concedido, oferta de contrato, indicação registrada/convertida, follow, conquista/level up, mensagem/live, galeria/exposição, handle definido.
- **Níveis ajustáveis por env**: `LOG_LEVEL_MECENAS` (default INFO), `LOG_LEVEL_SQL` (default WARN; suba p/ DEBUG para ver o SQL do Hibernate numa investigação).
- Verificado em runtime: register/login/obra saem correlacionados por `requestId` + `user`.
- PII: CPF/CNPJ nunca são logados (só a presença); e-mail aparece nos eventos de auth (necessário para sustentação localizar a conta).

## Objetivo
Converter `backend/` (Python/FastAPI/MongoDB) para `backend-java/` (Java 21 + Spring Boot 3.5 + **PostgreSQL/JPA**), mantendo o contrato da API com o frontend React (`frontend/`) **sem alterações no frontend**. Correções de segurança e arquitetura são aplicadas durante a conversão (não no Python).

## Decisões de arquitetura
- **Spring Boot 3.5.3** (LTS; o Initializr gerou 4.1, foi rebaixado de propósito para estabilidade).
- JSON em **snake_case** (`spring.jackson.property-naming-strategy=SNAKE_CASE`) — mesmo contrato do Python.
- **PostgreSQL 16 + Spring Data JPA/Hibernate** (colunas em snake_case pelo naming strategy padrão do Boot; H2 modo Postgres nos testes).
- Entidades estendem `BaseEntity` (`@Id String id` UUID gerado na app + `Persistable`). Listas consultadas = `@ElementCollection`; estruturas livres (preferências, termos, endereço, perks de campanha) = **JSONB**.
- Datas como `Instant` (timestamptz).
- Dinheiro sempre em **centavos** (`long`).
- Erros no formato FastAPI: `{"detail": "..."}` via `ApiException` + `GlobalExceptionHandler`.
- Autorização fina nos services (como no Python, que tinha auth opcional em várias rotas); o `JwtAuthenticationFilter` só popula o contexto. `CurrentUserService.optional()/required()/requireRole()`.
- Entidades com campos públicos (sem getters/setters) + DTOs como records.
- Porta 8001, prefixo `/api` (context-path) — compatível com o frontend.

## Correções de segurança aplicadas (não existiam no Python)
1. Backdoor `X-Dev-Email` **removido** (autenticava qualquer um sem senha).
2. `JWT_SECRET_KEY` **obrigatória** (mín. 32 chars); app não sobe sem ela.
3. CORS restrito a `CORS_ORIGINS` (padrão localhost:3000); nunca `*` com credenciais.
4. Refresh token não pode ser usado como access token (claim `type` validada).

## Variáveis de ambiente
`POSTGRES_URL` (padrão jdbc:postgresql://localhost:5432/mecenas), `POSTGRES_USER`, `POSTGRES_PASSWORD`, `DDL_AUTO` (padrão update; produção = validate + Flyway), `JWT_SECRET_KEY` (obrigatória), `CORS_ORIGINS`, `STRIPE_SECRET_KEY`, `STRIPE_WEBHOOK_SECRET`, `RESEND_API_KEY`, `EMAIL_FROM`, `UPLOADS_DIR`, `PORT`.
(As antigas `MONGO_URL`/`DB_NAME` não são mais usadas.)

## Progresso por módulo (fonte Python → destino Java)

| Módulo Python | Status | Observações |
|---|---|---|
| Fundação (pom, config, security, exceptions) | ✅ feito | |
| `models.py` (entidades, enums, categorias, conquistas, planos) | ✅ feito | `domain/` |
| `helpers.py` (notificações, reputação, gamificação, CPF/CNPJ) | ✅ feito | `NotificationService`, `ReputationService`, `GamificationService`, `DocumentValidators` |
| `auth.py` + `routes/auth.py` (JWT, login, registro, Google OAuth) | ✅ feito | `AuthService`, `GoogleAuthService`, `AuthController`, `HealthController` |
| `email_service.py` (359 linhas, templates Resend) | ✅ feito | `EmailService` com todos os 7 templates (welcome, mensagem, doação, milestone, live, oferta, atualização) |
| `routes/referrals.py` (convites) | ✅ feito | `ReferralService`, `ReferralController`, entidade `Referral`; conversão na 1ª doação incluída |
| `routes/works.py` (obras, demos, categorias — 47KB) | ✅ feito | `WorkService`, `SearchService`, controllers Category/Work/Demo/Search; buscas com fetch em lote (N+1 reduzido); uploads em `UPLOADS_DIR/demos` |
| `routes/campaigns.py` (campanhas, pledges, checkout Stripe — 24KB) | ✅ feito | `CampaignService/Controller`, `OfferService/Controller`, `StripeWebhookController`, `EmailPreferencesController`; N+1 corrigido; **webhook agora verifica assinatura Stripe** |
| `routes/users.py` (KYC, roles, admin, follows, métricas — 50KB) | ✅ feito | `UserService`, `AdminService`, `FollowService`, `AuthorMetricsService` + controllers; **/users/promote agora exige ADMIN** (era público!) |
| `routes/social.py` (gamificação, chat, notificações, matching, lives — 26KB) | ✅ feito | `SocialService/Controller` |
| `routes/sponsorships.py` (patronagem Stripe subscriptions — 22KB) | ✅ feito | `SponsorshipService/Controller`; webhook fail-closed; modo dev via flag `mecenas.stripe.dev-mode` |
| `routes/profiles.py` (perfil público, handle — 9KB) | ✅ feito | `ProfileService/Controller`; corrigido bug do followers_count (consultava campo inexistente) |
| `routes/galleries.py` (galerias — 4KB) | ✅ feito | `GalleryService/Controller` + entidades Gallery/GalleryExhibition |
| `routes/subgoals.py` (sub-metas — 5KB) | ✅ feito | `SubgoalService/Controller` + entidade CampaignGoal |
| `routes/campaign_updates.py` (atualizações — 7KB) | ✅ feito | `CampaignUpdateService/Controller` + e-mail de atualização |
| Coleções extras | ✅ feito | Todas modeladas como entidades (`subscriptions` só é lida por count no relatório financeiro, sem entidade) |
| Testes | ✅ feito | suíte própria em Java (bloco 3 do roadmap): integração MockMvc+H2 dos fluxos críticos + unitários; a suíte pytest do protótipo não foi portada 1:1 |

## Correções extras aplicadas durante o porte
5. Webhooks Stripe (`/webhooks/stripe` e `/webhooks/stripe-subscriptions`) **verificam a assinatura** quando `STRIPE_WEBHOOK_SECRET` está definida (no Python qualquer um podia marcar doações como pagas).
6. `POST /users/promote` agora **exige role ADMIN** (no Python era público — qualquer um virava ADMIN). Para criar o primeiro admin, insira direto no Postgres: `INSERT INTO user_roles (user_id, role) VALUES ('<id do usuário>', 'ADMIN');`
7. Bug corrigido: contagem de seguidores do perfil público consultava campo inexistente (`author_id` em `follows`); agora usa `followed_id`.
8. N+1 corrigidos nas listagens principais (campanhas, buscas, perfis) com busca em lote (`$in`).

## Convenções (seguir ao portar os módulos restantes)
- Controller fino em `web/` → lógica em `service/` → dados em `repository/`.
- Entidades em `domain/` com **campos públicos**, `@Id String id = UUID...`, `Instant` para datas, `long` para centavos.
- DTOs como records em `web/dto/` (ou records aninhados no controller se pequenos); JSON é snake_case global — usar `@JsonProperty` só quando o frontend manda camelCase (ex.: `amountBrl`, `workId`, `expiraEm`).
- Respostas com campos extras (ex.: campanha + obra embutida): `objectMapper.convertValue(entity, Map.class)` e `put(...)` — chaves extras sempre snake_case manual.
- Erros: `ApiException.notFound/badRequest/unauthorized/forbidden("mesma mensagem PT do Python")`.
- Auth: `currentUser.required()` (401), `currentUser.requireRole(Role.X)` (403), `currentUser.optional()`.
- Incrementos/updates atômicos: métodos `@Modifying @Query` JPQL nos repositórios (ex.: `incrementRaised`); filtros dinâmicos com `Specification` + `OffsetPageRequest` (paginação skip/limit herdada do Python).
- Services anotados com `@Transactional` (fluxos multi-tabela são atômicos).
- Compilar após cada módulo: `.\mvnw.cmd -q compile` (cwd já costuma estar em backend-java).

## Como buildar / rodar
```
cd backend-java
.\mvnw.cmd compile          # compilar
.\mvnw.cmd test             # testes (H2, não precisa de Postgres)
.\mvnw.cmd spring-boot:run  # rodar (exige JWT_SECRET_KEY e o Postgres do Docker)
```

## Depois da migração (melhorias de produto, em ordem combinada com o Leo)
PIX (Mercado Pago/Pagar.me/Asaas), fluxo de reembolso p/ campanhas FAILED, verificação de e-mail + reset de senha + rate limiting, busca full-text, LGPD (exportação/exclusão de dados), atenção à Resolução CVM 88/2022 se houver retorno financeiro a apoiadores.
