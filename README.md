# Mecenas 🇧🇷

**Quem ama a cultura, financia.** Plataforma de financiamento coletivo para projetos culturais brasileiros — pessoas apoiando artistas diretamente, sem edital e sem espera.

🌐 **App**: https://mecenas-project.vercel.app · **API**: https://mecenas-api.onrender.com/api/health

> Apoiar no Mecenas é **doação com recompensa** (exemplar, experiência, agradecimento) — nunca investimento. Não há retorno financeiro ao apoiador, o que mantém a plataforma fora do escopo da Resolução CVM 88/2022.

## Como funciona

1. **Autores** publicam obras (música, literatura, audiovisual, teatro, artesanato, arte digital, patrimônio...) e abrem campanhas com meta e prazo.
2. **Apoiadores** doam via PIX ou cartão e escolhem faixas de recompensa.
3. **Tudo-ou-nada**: bateu a meta no prazo → o autor recebe (menos a taxa da plataforma); não bateu → todos os apoios são **estornados automaticamente**.
4. **Patronagem**: apoio mensal recorrente a um artista (estilo "padrinho"), via assinatura.

Ao redor disso: perfis públicos com handle, seguidores, chat, notificações, gamificação (conquistas/pontos), verificação KYC para criadores, matching entre parceiros comerciais (editoras, gravadoras...) e obras, galerias virtuais e lives.

## Stack

| Camada | Tecnologia | Hospedagem |
|---|---|---|
| Frontend | React 19 (CRA + craco), Tailwind, shadcn/ui | Vercel |
| Backend | Java 21, Spring Boot 3.5, Spring Data JPA | Render (Docker) |
| Banco | PostgreSQL 16 | Neon |
| Pagamentos | Stripe (cartão/assinaturas) + Asaas (PIX) | — |
| E-mail | Resend | — |

```
React (Vercel) ──HTTPS──▶ Spring Boot /api (Render) ──JDBC──▶ PostgreSQL (Neon)
                               ▲                │
        Stripe/Asaas ──webhooks┘                └──▶ Resend (e-mails transacionais)
```

Decisões de arquitetura, histórico da migração Python→Java e diário técnico: **[JAVA_MIGRATION.md](JAVA_MIGRATION.md)**.

## Rodando localmente

Pré-requisitos: Java 21, Node 20+, Docker.

**Banco:**
```bash
docker run -d --name mecenas-postgres -e POSTGRES_USER=mecenas \
  -e POSTGRES_PASSWORD=mecenas_dev -e POSTGRES_DB=mecenas -p 5432:5432 postgres:16
```

**Backend** (porta 8001, prefixo `/api`):
```bash
cd backend-java
export JWT_SECRET_KEY='uma-chave-qualquer-com-no-minimo-32-caracteres'
export SEED_ENABLED=true        # popula dados de teste na 1ª subida
./mvnw spring-boot:run          # Windows: .\mvnw.cmd spring-boot:run
```

**Frontend** (porta 3000):
```bash
cd frontend
yarn install && yarn start
```

**Testes**: `./mvnw test` (usa H2, não precisa do Postgres).

## Dados de teste (seed)

Com `SEED_ENABLED=true` e banco vazio, sobem 21 usuários (5 por papel), 40 obras em 8 categorias e campanhas em todos os estados — incluindo financiadas e fracassadas com estorno. Senha de todos: `senha123`.

| Papel | Login |
|---|---|
| Admin | `admin@mecenas.dev` |
| Autora | `ana@mecenas.dev` |
| Apoiadora | `mecenas@mecenas.dev` |
| Leitor | `pedro@mecenas.dev` |
| Parceira (editora) | `editora@mecenas.dev` |

## Variáveis de ambiente (backend)

| Variável | Obrigatória | Descrição |
|---|---|---|
| `JWT_SECRET_KEY` | ✅ (≥32 chars) | Assinatura dos tokens — o app não sobe sem ela |
| `POSTGRES_URL` / `POSTGRES_USER` / `POSTGRES_PASSWORD` | prod | Conexão JDBC (default: localhost) |
| `CORS_ORIGINS` | prod | Origens permitidas (default: `http://localhost:3000`) |
| `APP_BASE_URL` | prod | URL do frontend (links de e-mail e redirects de checkout) |
| `SEED_ENABLED` | — | `true` popula dados de teste (nunca em produção) |
| `RESEND_API_KEY` / `EMAIL_FROM` | — | Sem a chave, e-mails são apenas logados |
| `STRIPE_SECRET_KEY` / `STRIPE_WEBHOOK_SECRET` | — | Cartão/assinaturas (webhooks são fail-closed) |
| `ASAAS_API_KEY` / `ASAAS_WEBHOOK_TOKEN` / `ASAAS_BASE_URL` | — | PIX (sandbox por default; 503 sem a chave) |

Frontend: `REACT_APP_BACKEND_URL` = URL do backend **sem** `/api` (ex.: `https://mecenas-api.onrender.com`).

## Deploy

- **Backend**: blueprint em [render.yaml](render.yaml) — Render → New → Blueprint, preencher só as `POSTGRES_*` do Neon.
- **Frontend**: importar o repo na Vercel com Root Directory `frontend` e a env `REACT_APP_BACKEND_URL`.
- Passo a passo completo e lições aprendidas (região do banco!, mvnw +x): [JAVA_MIGRATION.md](JAVA_MIGRATION.md).

## Segurança & LGPD

- Auth 100% JWT; senhas com BCrypt; verificação de e-mail obrigatória para criar obras/campanhas; reset de senha com tokens de uso único (hash no banco, consumo atômico); rate limiting nos endpoints de auth.
- Webhooks de pagamento verificam assinatura e são fail-closed.
- LGPD: exportação de todos os dados e exclusão de conta (anonimização) em `/conta`; [termos de uso](https://mecenas-project.vercel.app/termos) e [política de privacidade](https://mecenas-project.vercel.app/privacidade) com aceite registrado no cadastro.

## Estrutura

```
backend-java/   API Spring Boot (domain/ entidades · service/ regra de negócio ·
                web/ controllers · repository/ JPA · config/ seed e agendadores)
frontend/       SPA React (pages/ · components/ · context/ · api/)
render.yaml     Blueprint de deploy do backend
JAVA_MIGRATION.md  Diário técnico e decisões de arquitetura
```

---

© 2026 Mecenas — todos os direitos reservados. Projeto em pré-produção.
