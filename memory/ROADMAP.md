# ROADMAP - Mecenas

## 🇧🇷 Específicas do contexto brasileiro
- **A) Recibo Fiscal Lei Rouanet / Lei de Incentivo à Cultura**
  - Gerar PDF automático com CNPJ do projeto, valor doado, base legal (Lei 8.313/91)
  - Campos para autor cadastrar nº do PRONAC + prestação de contas
  - Diferencial competitivo: Catarse/Vakinha/Benfeitoria não fazem bem
  - Estimativa: 4-6h

- **B) Selo "Verificado" / "Curado pela equipe"**
  - Distintivo visual para autores com KYC aprovado + classificação cultural validada
  - Aumenta confiança, reduz fraude

## 🚀 Engajamento e sustentabilidade
- ~~**C) Updates / Atualizações da Campanha**~~ ✅ IMPLEMENTADO (Feb 2026)

- ~~**D) Doação Recorrente Mensal ("Padrinho do Artista")**~~ ✅ IMPLEMENTADO (Feb 2026)

- **E) Q&A público nos projetos**
  - Modelo Patreon: apoiador doa R$ 5-50/mês para autor favorito
  - Stripe Subscriptions já configurado (só ativar no frontend)
  - Receita recorrente + churn reduzido
  - Estimativa: 3-4h

- **E) Q&A público nos projetos**
  - Aba "Perguntas e Respostas" separada dos comentários
  - Reduz ansiedade pré-doação

## 📈 Crescimento e descoberta
- ~~**F) Perfil público do autor (landing page)**~~ ✅ IMPLEMENTADO (Feb 2026)

- ~~**G) Sistema "Convide um Amigo" / Embaixadores**~~ ✅ IMPLEMENTADO (Feb 2026) — inclui ShareProfileButton com UTM tracking + link captura `?ref=` + conversão ao 1º pledge/sponsorship + achievements ambassador/super_ambassador

- **H) Newsletter semanal automatizada**
  - URL: `/@nome-autor` mostra obras, conquistas, total arrecadado, timeline
  - SEO + compartilhamento social
  - Dados já existem: works, campaigns, achievements, reputação

- **G) Sistema "Convide um Amigo" / Embaixadores**
  - Link único por apoiador; conquista "Embaixador" se trouxer 1ª doação
  - Reaproveita gamificação + notificações
  - Coeficiente viral para growth orgânico

- **H) Newsletter semanal automatizada**
  - Drip via Resend para followers de cada autor
  - Resumo semanal das campanhas que segue

## 🎯 Modelo de negócio
- **I) Modalidade "Tudo ou Nada" (All-or-Nothing) opcional**
  - Autor escolhe KIA (atual) ou AON ("não bateu meta, devolve")
  - Catarse usa AON e converte mais

- **J) Marketplace pós-campanha**
  - Após campanha bem-sucedida, produto (livro/CD/ingresso) fica à venda
  - Captura long tail de quem perdeu a campanha

## Backlog técnico (já documentado no PRD)
- [P1] Sistema de Matching com IA (LLM)
- [P1] Mecenas Corp (mecenato corporativo)
- [P2] Migrar localStorage → httpOnly cookies (adiado pelo usuário)
- [P3] PWA push notifications nativas (Web Push + VAPID)
- [P3] Integração com galerias físicas (extensões do diretório)
