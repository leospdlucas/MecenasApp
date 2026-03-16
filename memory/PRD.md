# Mecenas - Plataforma de Financiamento Coletivo para Artistas

## Problem Statement
Plataforma de crowdfunding cultural que conecta artistas (autores) com apoiadores (patrocinadores/leitores), permitindo financiamento coletivo de obras artísticas.

## User Personas
1. **AUTHOR** - Criadores de conteúdo (escritores, músicos, artistas visuais)
2. **READER** - Apoiadores/consumidores de conteúdo
3. **SPONSOR** - Patrocinadores frequentes/premium
4. **PARTNER** - Parceiros comerciais (editoras, produtoras)
5. **ADMIN** - Administradores da plataforma

## Estrutura de Categorização (Atualizada)

### Categorias Principais (8)
1. **Artes Visuais** - Pintura, Desenho, Escultura, Gravura, Ilustração, Fotografia, Arte digital, Arte urbana, Instalação
2. **Artes Cênicas** - Teatro, Dança, Performance, Circo, Teatro musical, Ópera
3. **Música** - MPB, Instrumental, Erudita, Coral, Produção musical, Composição
4. **Audiovisual** - Cinema, Curta-metragem, Documentário, Animação, Websérie, Videoclipe
5. **Literatura** - Romance, Conto, Poesia, Crônica, Literatura infantil, HQ, Ensaios
6. **Artesanato e Arte Tradicional** - Cerâmica, Madeira, Têxtil, Bordado, Arte indígena, Arte popular
7. **Arte Digital e Novas Mídias** - Arte digital, Game art, Arte interativa, VR, Motion design
8. **Patrimônio Cultural e Memória** - Restauro, Preservação histórica, Museologia, Cultura regional, Memória oral

### Tipos de Projeto por Categoria
- Produção de obra, Exposição, Série de obras, Livro de arte, Galeria virtual
- Montagem de espetáculo, Turnê, Festival, Formação artística
- Gravação de álbum, Videoclipe, Produção de single
- Produção de filme, Pós-produção, Distribuição
- Publicação de livro, Antologia, Revista literária, Audiolivro
- Coleção artesanal, Oficina cultural, Feira de artesanato
- Jogo independente, Experiência interativa, Exposição digital
- Restauro de obra, Exposição histórica, Documentação cultural, Arquivo digital

### Classificação Cultural (para editais e incentivos)
- 🎓 **Formação artística**
- 🎭 **Produção artística**
- 🏛️ **Preservação cultural**
- 🌎 **Difusão cultural**

### Tags Culturais (20)
Cultura indígena, Cultura nordestina, Cultura afro-brasileira, Arte cristã, Arte LGBTQIA+, Arte urbana, Arte experimental, Educação cultural, Arte sustentável, Cultura popular, Arte contemporânea, Arte clássica, Arte feminina, Arte periférica, Cultura amazônica, Cultura gaúcha, Cultura mineira, Cultura carioca, Cultura paulista, Arte acessível

## Core Features

### ✅ Implementado - P0 (Core)
- [x] Sistema de autenticação (JWT + Google OAuth)
- [x] Cadastro de obras com categorias estruturadas
- [x] Sistema de campanhas de crowdfunding
- [x] Integração Stripe para pagamentos
- [x] Sistema de Perks/Recompensas por tier
- [x] Dashboard do Autor com métricas
- [x] Dashboard do Patrocinador
- [x] Dashboard Admin
- [x] Sistema de Notificações
- [x] Integração Resend para emails
- [x] Sistema de Busca Avançada
- [x] Sistema de Seguir/Deixar de Seguir Autores

### ✅ Implementado - P1 (Comunicação & Demo)
- [x] Sistema de Demo (upload de arquivos)
- [x] Chat 1:1
- [x] Sistema de Lives

### ✅ Implementado - P2 (Verificação & Matching)
- [x] Sistema de Matching
- [x] Verificação KYC (CPF/CNPJ)
- [x] Sistema de Reputação (5 níveis)

### ✅ Implementado - P3 (Gamificação)
- [x] Sistema de Conquistas (12 conquistas)
- [x] Ranking/Leaderboard
- [x] Sistema de Pontos
- [x] Streak de Atividade

### ✅ Implementado - Estrutura de Categorias
- [x] 8 categorias principais com subcategorias
- [x] Tipos de projeto por categoria
- [x] 20 tags culturais
- [x] 4 classificações culturais
- [x] Componente CategorySelector

## Technical Architecture

### Stack
- **Frontend:** React, Vite, TailwindCSS, Shadcn UI
- **Backend:** FastAPI, Motor (MongoDB async)
- **Database:** MongoDB
- **Auth:** JWT + Google OAuth2
- **Payments:** Stripe
- **Email:** Resend

### Key API Endpoints

#### Categorias
- `GET /api/categories` - Lista categorias, subcategorias, tipos, tags e classificações
- `GET /api/categories/{type}/subcategories` - Detalhes de uma categoria
- `GET /api/tags` - Lista todas as tags culturais

### Database Schema (Obras)
```
Work {
  id: string
  author_id: string
  titulo: string
  categoria: string (ARTES_VISUAIS, ARTES_CENICAS, etc.)
  subcategoria: string (pintura, teatro, etc.)
  tipo_projeto: string (Exposição, Turnê, etc.)
  classificacao_cultural: string (FORMACAO, PRODUCAO, PRESERVACAO, DIFUSAO)
  tags: string[] (lista de tags culturais)
  descricao: string
  status: string
}
```

## Credentials
- **Stripe:** Chaves de teste configuradas
- **Resend:** Chave API configurada
- **Google OAuth:** Client ID/Secret configurados

## Test Results
- **Backend:** 100%
- **Frontend:** 95%

## Backlog Futuro
- [ ] PWA/Mobile App
- [ ] Gamificação avançada
- [ ] Crowdfunding para metas específicas
- [ ] Integração com galerias físicas
- [ ] Mecenas Corp
