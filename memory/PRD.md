# Mecenas - Plataforma de Crowdfunding Cultural

## Problema Original
Plataforma de crowdfunding cultural com classificação granular de projetos, busca facetada, notificações, gamificação e ferramentas para artistas e patrocinadores.

## Arquitetura (Refatorada)
```
/app/backend/
  server.py          (48 linhas - orquestrador)
  database.py         (12 linhas - conexão MongoDB)
  models.py          (350 linhas - modelos, enums, constantes)
  helpers.py         (320 linhas - auth, notificações, reputação, gamificação)
  auth.py            (existente - JWT/OAuth2)
  email_service.py   (existente - Resend)
  routes/
    auth.py          (421 linhas - health, registro, login, Google OAuth)
    works.py         (883 linhas - obras, categorias, busca, facetada, comentários, featured)
    campaigns.py     (575 linhas - campanhas, pledges, perks, subscriptions, webhooks)
    users.py         (1404 linhas - KYC, follow, reputação, admin, reports)
    social.py        (668 linhas - chat, notificações, matching, lives, gamificação)
    galleries.py     (novo - diretório de galerias)
    subgoals.py      (novo - sub-metas de campanhas)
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

## Credenciais de Teste
- author2@test.com / Test1234! (AUTHOR)
- reader@test.com / Test1234! (READER)
- admin2@test.com / Test1234! (ADMIN)
- testsponsor@mecenas.com / Test1234! (SPONSOR)

## Backlog
- PWA com notificações push nativas (Web Push API + VAPID)
- Sistema de Matching com IA (integração LLM)
- Mecenas Corp (mecenato corporativo)
