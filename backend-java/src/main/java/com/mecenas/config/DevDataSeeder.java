package com.mecenas.config;

import com.mecenas.domain.Campaign;
import com.mecenas.domain.CampaignStatus;
import com.mecenas.domain.Categories;
import com.mecenas.domain.FaqItem;
import com.mecenas.domain.FeaturedProject;
import com.mecenas.domain.Follow;
import com.mecenas.domain.PerkTier;
import com.mecenas.domain.Pledge;
import com.mecenas.domain.Role;
import com.mecenas.domain.User;
import com.mecenas.domain.Work;
import com.mecenas.domain.WorkStatus;
import com.mecenas.repository.CampaignRepository;
import com.mecenas.repository.FeaturedProjectRepository;
import com.mecenas.repository.FollowRepository;
import com.mecenas.repository.PledgeRepository;
import com.mecenas.repository.UserRepository;
import com.mecenas.repository.WorkRepository;
import java.time.Duration;
import java.time.Instant;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.boot.CommandLineRunner;
import org.springframework.boot.autoconfigure.condition.ConditionalOnProperty;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.stereotype.Component;

/**
 * Popula o banco com um cenário realista de pré-produção: 5 usuários por papel
 * (autores, apoiadores, leitores e parceiros com interesses de matching),
 * 5 obras em cada uma das 8 categorias e campanhas em todos os estágios do
 * ciclo de vida — do lançamento ao fracasso com estorno (tudo-ou-nada).
 * Doações são geradas por um gerador determinístico que bate exatamente com o
 * percentual arrecadado desejado; perks são temáticos por categoria.
 *
 * Ativado só com mecenas.seed.enabled=true (nunca em produção). Idempotente:
 * se o usuário admin de seed já existe, não faz nada. Senha de todos: "senha123".
 */
@Component
@ConditionalOnProperty(name = "mecenas.seed.enabled", havingValue = "true")
public class DevDataSeeder implements CommandLineRunner {

    private static final Logger log = LoggerFactory.getLogger(DevDataSeeder.class);
    private static final String SEED_PASSWORD = "senha123";
    private static final String ADMIN_EMAIL = "admin@mecenas.dev";

    private final UserRepository userRepository;
    private final WorkRepository workRepository;
    private final CampaignRepository campaignRepository;
    private final PledgeRepository pledgeRepository;
    private final FollowRepository followRepository;
    private final FeaturedProjectRepository featuredProjectRepository;
    private final PasswordEncoder passwordEncoder;

    /** Apoiadores + leitores que doam; o cursor gira para espalhar as doações. */
    private final List<User> doadores = new ArrayList<>();
    private int cursor = 0;

    public DevDataSeeder(UserRepository userRepository, WorkRepository workRepository,
                         CampaignRepository campaignRepository, PledgeRepository pledgeRepository,
                         FollowRepository followRepository,
                         FeaturedProjectRepository featuredProjectRepository,
                         PasswordEncoder passwordEncoder) {
        this.userRepository = userRepository;
        this.workRepository = workRepository;
        this.campaignRepository = campaignRepository;
        this.pledgeRepository = pledgeRepository;
        this.followRepository = followRepository;
        this.featuredProjectRepository = featuredProjectRepository;
        this.passwordEncoder = passwordEncoder;
    }

    @Override
    public void run(String... args) {
        if (userRepository.findByEmail(ADMIN_EMAIL).isPresent()) {
            log.info("[SEED] Dados de teste já existem; nada a fazer.");
            return;
        }
        log.info("[SEED] Populando banco com dados de teste (senha de todos: {})", SEED_PASSWORD);

        User admin = createUser(ADMIN_EMAIL, "Admin Mecenas", "admin",
                "Conta administrativa da plataforma.", List.of(Role.ADMIN, Role.READER), 150);

        // ----- 5 autores -----
        User ana = createAuthor("ana@mecenas.dev", "Ana Ribeiro", "ana",
                "Poeta e produtora cultural da zona leste de SP. Organizo saraus desde 2018.", 120);
        User joao = createAuthor("joao@mecenas.dev", "João Cordel", "joaocordel",
                "Cordelista e repentista de Caruaru (PE), misturando a tradição com o agora.", 115);
        User luiza = createAuthor("luiza@mecenas.dev", "Luiza Andrade", "luandrade",
                "Documentarista baiana. Conto histórias de quem o Brasil ainda não ouviu.", 100);
        User rafael = createAuthor("rafael@mecenas.dev", "Rafael Nunes", "rafanunes",
                "Dramaturgo e diretor de teatro de rua no Rio de Janeiro.", 95);
        User bia = createAuthor("bia@mecenas.dev", "Bia Ferraz", "biaferraz",
                "Ceramista no Vale do Jequitinhonha (MG). Barro, memória e futuro.", 80);

        // ----- 5 apoiadores -----
        User marina = createSponsor("mecenas@mecenas.dev", "Marina Patrona", "marina",
                "Apoio cultura independente desde sempre. Sarau, cordel e cinema de rua.", 125);
        User carlos = createSponsor("carlos@mecenas.dev", "Carlos Siqueira", "carlossiq",
                "Engenheiro de dia, mecenas de fim de semana.", 110);
        User fernanda = createSponsor("fernanda@mecenas.dev", "Fernanda Melo", "femelo",
                "Professora de literatura apaixonada por projetos que formam leitores.", 90);
        User instituto = createSponsor("instituto@mecenas.dev", "Instituto Raiz Viva", "raizviva",
                "Fomentamos arte popular brasileira em comunidades tradicionais.", 140);
        instituto.companyName = "Instituto Raiz Viva";
        userRepository.save(instituto);
        User teresa = createSponsor("teresa@mecenas.dev", "Teresa Campos", "teresacampos",
                "Colecionadora. Acredito que arte brasileira boa se paga em vida.", 75);

        // ----- 5 leitores -----
        User pedro = createReader("pedro@mecenas.dev", "Pedro Sales", "pedrosales",
                "Curioso profissional. Leio de cordel a ficção científica.", 60);
        User julia = createReader("julia@mecenas.dev", "Júlia Tavares", "juliatav",
                "Estudante de artes visuais em Recife.", 55);
        User marcos = createReader("marcos@mecenas.dev", "Marcos Paiva", "marcospaiva",
                "Historiador amador, apaixonado por memória e patrimônio.", 45);
        User sofia = createReader("sofia@mecenas.dev", "Sofia Brandão", "sofiabrandao",
                "Mãe de dois, caçadora de cultura infantil de qualidade.", 40);
        User tiago = createReader("tiago@mecenas.dev", "Tiago Moura", "tiagomoura",
                "Gamer e ilustrador nas horas vagas.", 30);

        // ----- 5 parceiros (com interesses p/ matching) -----
        createPartner("editora@mecenas.dev", "Editora Horizonte", "editorahorizonte",
                "Editora independente em busca de novas vozes da literatura brasileira.",
                List.of("LITERATURA"), 130);
        createPartner("gravadora@mecenas.dev", "Mangue Discos", "manguediscos",
                "Selo recifense de música autoral — do coco ao pós-punk.",
                List.of("MUSICA"), 105);
        createPartner("produtora@mecenas.dev", "Cine Aurora", "cineaurora",
                "Produtora audiovisual focada em documentário e curta de ficção.",
                List.of("AUDIOVISUAL"), 85);
        createPartner("galeria@mecenas.dev", "Galeria Mirante", "galeriamirante",
                "Galeria paulistana de arte contemporânea e novas mídias.",
                List.of("ARTES_VISUAIS", "ARTE_DIGITAL"), 70);
        createPartner("festival@mecenas.dev", "Festival Raízes", "festivalraizes",
                "Festival itinerante de cultura popular: palco, feira e memória.",
                List.of("ARTES_CENICAS", "PATRIMONIO", "ARTESANATO"), 65);

        doadores.addAll(List.of(marina, carlos, fernanda, instituto, teresa,
                pedro, julia, marcos, sofia, tiago));

        // ----- 40 obras: 5 por categoria -----
        // ARTES_VISUAIS
        seed(ana, "ARTES_VISUAIS", "arte_urbana", "Cores da Quebrada",
                "Série de murais em empenas cegas da zona leste, pintados com a vizinhança.",
                "Arte periférica", 1_800_000L, 68, 20, CampaignStatus.ACTIVE);
        seed(rafael, "ARTES_VISUAIS", "fotografia_artistica", "Retratos do Cais",
                "Ensaio fotográfico com os trabalhadores do porto e suas histórias de meio século.",
                "Cultura carioca", 900_000L, 42, 28, CampaignStatus.ACTIVE);
        seed(joao, "ARTES_VISUAIS", "gravura", "Xilogravuras do Agreste",
                "Coleção de 30 xilogravuras sobre o cotidiano do agreste pernambucano.",
                "Cultura nordestina", 700_000L, 118, -12, CampaignStatus.FUNDED);
        seed(bia, "ARTES_VISUAIS", "escultura", "Barro e Luz",
                "Esculturas cerâmicas com iluminação interna, entre o utilitário e o sagrado.",
                "Arte contemporânea", 1_100_000L, 25, 35, CampaignStatus.ACTIVE);
        seed(luiza, "ARTES_VISUAIS", "ilustracao", "Bichos do Sertão",
                "Bestiário ilustrado das criaturas do imaginário sertanejo, do Saci à Cabra Cabriola.",
                "Cultura sertaneja", 600_000L, 90, 4, CampaignStatus.ACTIVE);

        // ARTES_CENICAS
        seed(rafael, "ARTES_CENICAS", "teatro", "Auto da Rua Nova",
                "Montagem de teatro de rua inspirada nos autos populares, com temporada gratuita.",
                "Teatro de rua", 2_500_000L, 74, 25, CampaignStatus.ACTIVE);
        seed(joao, "ARTES_CENICAS", "danca", "Cortejo das Águas",
                "Espetáculo de dança que leva o maracatu rural para o palco contemporâneo.",
                "Cultura popular", 1_600_000L, 55, 30, CampaignStatus.ACTIVE);
        seed(bia, "ARTES_CENICAS", "circo", "Circo de Retalhos",
                "Circo itinerante que percorre cidades do interior de Minas com lona remendada e casa cheia.",
                "Cultura mineira", 2_000_000L, 12, 45, CampaignStatus.ACTIVE);
        seed(ana, "ARTES_CENICAS", "contacao_historias", "Vozes que Contam",
                "Circuito de contação de histórias em escolas públicas da periferia de São Paulo.",
                "Educação cultural", 500_000L, 105, -8, CampaignStatus.FUNDED);
        seed(luiza, "ARTES_CENICAS", "teatro_musical", "Ópera do Mangue",
                "Ópera popular sobre o manguebeat que não atingiu a meta — apoios estornados.",
                "Arte experimental", 4_000_000L, 35, -6, CampaignStatus.FAILED);

        // MUSICA
        seed(joao, "MUSICA", "eletronica", "Cordel Eletrônico",
                "Álbum que funde a métrica do cordel nordestino com síntese eletrônica.",
                "Cultura nordestina", 2_000_000L, 38, 33, CampaignStatus.ACTIVE);
        seed(luiza, "MUSICA", "instrumental", "Sinfonia do Sertão",
                "Suíte instrumental para orquestra de câmara e pífanos, gravada ao vivo em Feira de Santana.",
                "Arte clássica", 1_500_000L, 62, 18, CampaignStatus.ACTIVE);
        seed(rafael, "MUSICA", "coral", "Coral das Marés",
                "Disco do coral formado por mulheres de comunidades pesqueiras da Baía de Guanabara.",
                "Cultura litorânea", 800_000L, 88, 5, CampaignStatus.ACTIVE);
        seed(ana, "MUSICA", "rap_hiphop", "Vinil da Quebrada",
                "Coletânea em vinil com oito MCs da zona leste — prensagem nacional e lançamento em sarau.",
                "Cultura de rua", 1_200_000L, 122, -15, CampaignStatus.FUNDED);
        seed(bia, "MUSICA", "forro_regional", "Viola de Dez Cordas",
                "Registro das modas de viola do Vale do Jequitinhonha com os últimos mestres violeiros.",
                "Cultura sertaneja", 900_000L, 15, 40, CampaignStatus.ACTIVE);

        // AUDIOVISUAL
        Work vozesDoSertao = seed(luiza, "AUDIOVISUAL", "documentario", "Vozes do Sertão",
                "Longa documental sobre mestres e mestras da cultura popular do sertão baiano.",
                "Folclore brasileiro", 4_500_000L, 104, 12, CampaignStatus.ACTIVE);
        seed(rafael, "AUDIOVISUAL", "curta_metragem", "Maré Viva",
                "Curta de ficção rodado com elenco de moradores de uma colônia de pescadores.",
                "Cinema independente", 1_200_000L, 85, 3, CampaignStatus.ACTIVE);
        seed(ana, "AUDIOVISUAL", "webserie", "Beco das Sete Portas",
                "Websérie de suspense ambientada num cortiço centenário do centro de SP.",
                "Cultura paulista", 2_200_000L, 47, 22, CampaignStatus.ACTIVE);
        seed(joao, "AUDIOVISUAL", "podcast", "Prosa de Feira",
                "Podcast gravado ao vivo nas feiras do interior, colhendo causos e cantoria.",
                "Cultura popular", 400_000L, 110, -20, CampaignStatus.FUNDED);
        seed(bia, "AUDIOVISUAL", "animacao", "Moringa",
                "Curta de animação em stop motion com bonecos de cerâmica — meta não atingida, apoios estornados.",
                "Arte infantil", 3_000_000L, 28, -10, CampaignStatus.FAILED);

        // LITERATURA
        Work sarauNaPraca = seed(ana, "LITERATURA", "poesia", "Sarau na Praça",
                "Coletânea de poesia periférica com saraus mensais abertos na praça do bairro.",
                "Arte periférica", 800_000L, 62, 18, CampaignStatus.ACTIVE);
        seed(rafael, "LITERATURA", "hq_quadrinhos", "Serrote & Cia.",
                "Graphic novel de 160 páginas sobre uma família de retirantes no sul do país.",
                "Arte figurativa", 1_800_000L, 112, -10, CampaignStatus.FUNDED);
        seed(joao, "LITERATURA", "cordel", "Contos da Várzea",
                "Folhetos de cordel com histórias do rio Capibaribe, ilustrados em xilogravura.",
                "Cordel", 500_000L, 33, 26, CampaignStatus.ACTIVE);
        seed(bia, "LITERATURA", "literatura_infantil", "A Costureira de Palavras",
                "Livro infantil sobre uma avó que costura histórias em retalhos de chita.",
                "Para crianças", 700_000L, 78, 14, CampaignStatus.ACTIVE);
        seed(luiza, "LITERATURA", "cronica", "Cadernos do Recôncavo",
                "Crônicas semanais sobre a vida nas cidades do Recôncavo Baiano, agora em livro.",
                "Cultura popular", 600_000L, 8, 50, CampaignStatus.ACTIVE);

        // ARTESANATO
        seed(bia, "ARTESANATO", "ceramica", "Barro que Canta",
                "Coleção de peças sonoras em cerâmica — assobios, ocarinas e moringas do Jequitinhonha.",
                "Arte popular brasileira", 650_000L, 15, 40, CampaignStatus.ACTIVE);
        seed(bia, "ARTESANATO", "textil", "Fios da Terra",
                "Tecelagem manual com tintura natural de plantas do cerrado mineiro.",
                "Arte sustentável", 850_000L, 52, 24, CampaignStatus.ACTIVE);
        seed(luiza, "ARTESANATO", "bordado", "Rendas do Litoral",
                "Renda de bilro das rendeiras de Saubara: coleção nova e oficinas para meninas da vila.",
                "Cultura litorânea", 550_000L, 95, 6, CampaignStatus.ACTIVE);
        seed(joao, "ARTESANATO", "madeira", "Madeira de Lei",
                "Brinquedos populares de madeira torneada, do pião ao mané-gostoso.",
                "Cultura popular", 480_000L, 101, -18, CampaignStatus.FUNDED);
        seed(joao, "ARTESANATO", "couro", "Couro & Cantiga",
                "Gibões, chapéus e alforjes de couro trançado feitos por vaqueiros do sertão do Pajeú.",
                "Cultura sertaneja", 750_000L, 20, 38, CampaignStatus.ACTIVE);

        // ARTE_DIGITAL
        Work sertaoPixelado = seed(rafael, "ARTE_DIGITAL", "game_art", "Sertão Pixelado",
                "Jogo indie de plataforma inspirado na literatura de cordel e na arte de Ariano Suassuna.",
                "Cultura digital", 3_500_000L, 66, 27, CampaignStatus.ACTIVE);
        seed(ana, "ARTE_DIGITAL", "arte_generativa", "Floresta Generativa",
                "Instalação de arte generativa que cresce uma floresta virtual com dados de reflorestamento reais.",
                "Arte ambiental", 2_800_000L, 30, 32, CampaignStatus.ACTIVE);
        seed(rafael, "ARTE_DIGITAL", "realidade_virtual", "Carnaval em RV",
                "Experiência imersiva do desfile por dentro da bateria — meta não atingida, apoios estornados.",
                "Arte experimental", 5_000_000L, 45, -7, CampaignStatus.FAILED);
        seed(ana, "ARTE_DIGITAL", "motion_design", "Cartas Animadas",
                "Série de cartas animadas que dão vida a correspondências históricas brasileiras.",
                "Arte moderna", 1_000_000L, 110, 9, CampaignStatus.ACTIVE);
        seed(luiza, "ARTE_DIGITAL", "arte_interativa", "Museu de Bolso",
                "Aplicativo que transforma o celular em museu de cultura popular com acervo colaborativo.",
                "Cultura colaborativa", 2_400_000L, 108, -14, CampaignStatus.FUNDED);

        // PATRIMONIO
        seed(rafael, "PATRIMONIO", "restauro_artistico", "Casarão da Estação",
                "Restauro dos painéis internos do casarão ferroviário de 1912, futuro centro cultural.",
                "Preservação", 5_000_000L, 58, 42, CampaignStatus.ACTIVE);
        seed(bia, "PATRIMONIO", "memoria_oral", "Memória das Benzedeiras",
                "Registro em vídeo e livro dos saberes das benzedeiras do Vale do Jequitinhonha.",
                "Cultura mineira", 1_300_000L, 82, 7, CampaignStatus.ACTIVE);
        seed(joao, "PATRIMONIO", "acervo_digital", "Acervo do Rádio Velho",
                "Digitalização das fitas da rádio comunitária que gravou 40 anos de cantoria de viola.",
                "Memória", 1_700_000L, 18, 48, CampaignStatus.ACTIVE);
        seed(luiza, "PATRIMONIO", "cultura_regional", "Rota dos Quilombos",
                "Mapeamento cultural e roteiro turístico comunitário de sete quilombos do Recôncavo.",
                "Cultura quilombola", 2_600_000L, 115, -22, CampaignStatus.FUNDED);
        seed(ana, "PATRIMONIO", "preservacao_historica", "Ladrilhos de Ontem",
                "Inventário fotográfico e restauro de fachadas azulejadas do centro histórico de Santos.",
                "Preservação", 1_400_000L, 40, 36, CampaignStatus.ACTIVE);

        // ----- Destaques da home (curadoria), com vídeo-pitch e descrição rica -----
        destaque(vozesDoSertao, admin, "Três anos de pesquisa em 12 comunidades", 1);
        destaque(sarauNaPraca, admin, "A poesia que financia a própria praça", 2);
        destaque(sertaoPixelado, admin, "Cordel vira jogo — e já passou da metade", 3);
        enriquecer(vozesDoSertao, "https://www.youtube.com/watch?v=ScMzIvxBSi4", """
                ## Sobre o documentário

                **Vozes do Sertão** percorre o sertão baiano ouvindo mestres e mestras que
                carregam a cultura popular na memória e no corpo: rezadeiras, violeiros,
                mestres de reisado e contadores de causos.

                ### O que o seu apoio financia
                - Finalização da montagem e correção de cor das 12 histórias
                - Trilha original com músicos das próprias comunidades
                - Circulação gratuita em praças e escolas do interior

                > "Enquanto houver quem conte, o sertão não se cala."

                Cada real vai direto para colocar essas vozes na tela — e mantê-las vivas.""");
        enriquecer(sarauNaPraca, "https://www.youtube.com/watch?v=ScMzIvxBSi4", """
                ## Poesia que volta pra praça

                O **Sarau na Praça** reúne 40 vozes da periferia num livro que, a cada
                exemplar vendido, financia a próxima edição do sarau aberto no bairro.

                ### Recompensas
                - **Zine digital** para todo apoiador
                - **Livro físico** autografado a partir de R$ 120
                - **Poema dedicado** a você nas cotas maiores

                É literatura que não fica na estante: vira encontro, microfone aberto e roda.""");
        enriquecer(sertaoPixelado, "https://www.youtube.com/watch?v=ScMzIvxBSi4", """
                ## Um jogo com sotaque nordestino

                **Sertão Pixelado** é um jogo de plataforma inspirado na literatura de cordel
                e no universo de Ariano Suassuna, com arte em pixel feita à mão e trilha de
                viola e rabeca.

                ### Em que estamos
                Já passamos da metade da meta! O apoio agora garante:
                - As três fases finais e o chefe (o *Cão Coariry*)
                - Localização em português e dublagem dos repentes
                - Lançamento simultâneo em PC e mobile""");

        // ----- Rede de seguidores: cada não-autor segue 2 autores (rotativo) -----
        List<User> autores = List.of(ana, joao, luiza, rafael, bia);
        List<User> seguidores = userRepository.findAll().stream()
                .filter(u -> !u.roles.contains(Role.AUTHOR) && !u.roles.contains(Role.ADMIN))
                .toList();
        int i = 0;
        for (User seguidor : seguidores) {
            follow(seguidor, autores.get(i % 5));
            follow(seguidor, autores.get((i + 2) % 5));
            i++;
        }
        follow(ana, joao); follow(joao, ana); follow(bia, luiza); follow(rafael, ana);

        log.info("[SEED] Concluído: {} usuários, {} obras, {} campanhas, {} doações, {} follows.",
                userRepository.count(), workRepository.count(), campaignRepository.count(),
                pledgeRepository.count(), followRepository.count());
        log.info("[SEED] Logins principais: {} (ADMIN), ana@mecenas.dev (AUTHOR), "
                + "mecenas@mecenas.dev (SPONSOR), pedro@mecenas.dev (READER), "
                + "editora@mecenas.dev (PARTNER) — 21 contas no total, mesma senha.", ADMIN_EMAIL);
    }

    /**
     * Cria obra + campanha + doações que somam exatamente pct% da meta.
     * deadlineDays negativo = prazo vencido (FUNDED/FAILED); em FAILED as
     * doações ficam REFUNDED (tudo-ou-nada).
     */
    private Work seed(User autor, String categoria, String sub, String titulo, String desc,
                      String tag, long metaBrl, int pct, int deadlineDays, CampaignStatus status) {
        int idadeDias = Math.max(deadlineDays < 0 ? 30 - deadlineDays : 60 - deadlineDays, 5);

        Work w = new Work();
        w.authorId = autor.id;
        w.titulo = titulo;
        w.categoria = categoria;
        w.subcategoria = sub;
        w.descricao = desc;
        // Capa temática por categoria (loremflickr), estável por obra via lock.
        w.coverUrl = coverUrl(categoria, titulo);
        w.status = WorkStatus.ACTIVE;
        w.tags = new ArrayList<>(List.of(tag, Categories.CATEGORIES.get(categoria).name()));
        w.createdAt = daysAgo(idadeDias + 2);
        workRepository.save(w);

        Campaign c = new Campaign();
        c.workId = w.id;
        c.metaBrl = metaBrl;
        c.minPledgeBrl = 2_000L; // R$ 20 — piso realista de doação
        c.deadlineAt = Instant.now().plus(Duration.ofDays(deadlineDays));
        c.status = status;
        c.createdAt = daysAgo(idadeDias);
        c.perks = perksPara(categoria, metaBrl);
        long alvo = metaBrl * pct / 100;
        boolean estornada = status == CampaignStatus.FAILED;
        // Arrecadado gravado já no INSERT: em produção um UPDATE posterior
        // chegou a se perder (autocommit sobre conexão remota).
        c.raisedBrl = alvo;
        if (!estornada) c.platformFeeCollectedBrl = alvo / 10;
        campaignRepository.save(c);
        // Divide o arrecadado em até 4 doações (50/25/15/10%), giradas entre os doadores.
        long[] fatias = alvo >= 200_000L ? new long[]{50, 25, 15, 10}
                : alvo >= 50_000L ? new long[]{60, 40} : new long[]{100};
        long acumulado = 0;
        for (int f = 0; f < fatias.length; f++) {
            long valor = (f == fatias.length - 1) ? alvo - acumulado : alvo * fatias[f] / 100;
            acumulado += valor;
            if (valor <= 0) continue;
            User doador = doadores.get(cursor % doadores.size());
            String metodo = (cursor % 3 == 0) ? "STRIPE_CARD" : "PIX";
            int diasAtras = Math.min(idadeDias - 1, 2 + (cursor * 3) % 25);
            cursor++;
            pledge(c, doador, valor, estornada ? "REFUNDED" : "PAID", metodo, diasAtras);
            if (!estornada) {
                doador.totalDonatedBrl += valor;
                doador.campaignsFunded += 1;
                userRepository.save(doador);
            }
        }
        return w;
    }

    /** Dá a uma obra em destaque um vídeo-pitch, descrição em markdown e FAQ (showcase). */
    private void enriquecer(Work work, String videoUrl, String descricaoMarkdown) {
        work.videoUrl = videoUrl;
        work.descricao = descricaoMarkdown;
        workRepository.save(work);
        campaignRepository.findByWorkId(work.id).stream().findFirst().ifPresent(c -> {
            c.faq = new java.util.ArrayList<>(List.of(
                    new FaqItem("Quando recebo minha recompensa?",
                            "Assim que a campanha for concluída com sucesso, começamos a produção. "
                                    + "As recompensas são enviadas em até 60 dias após o encerramento."),
                    new FaqItem("E se a meta não for atingida?",
                            "O Mecenas é tudo-ou-nada: se a meta não for alcançada no prazo, "
                                    + "todo o valor é estornado automaticamente para você, pelo mesmo meio de pagamento."),
                    new FaqItem("Posso apoiar com PIX?",
                            "Sim! Aceitamos PIX (aprovação na hora) e cartão de crédito.")));
            campaignRepository.save(c);
        });
    }

    private void destaque(Work work, User admin, String motivo, int ordem) {
        FeaturedProject f = new FeaturedProject();
        f.workId = work.id;
        f.reason = motivo;
        f.order = ordem;
        f.featuredBy = admin.id;
        featuredProjectRepository.save(f);
    }

    /** Três faixas de recompensa temáticas, com valores proporcionais à meta. */
    private List<PerkTier> perksPara(String categoria, long metaBrl) {
        String[][] temas = switch (categoria) {
            case "LITERATURA" -> new String[][]{{"Versão digital", "E-book antes do lançamento"},
                    {"Exemplar autografado", "Livro físico dedicado", "E-book"},
                    {"Kit do apoiador", "Livro + brinde exclusivo", "Nome nos agradecimentos"}};
            case "MUSICA" -> new String[][]{{"Download do álbum", "Álbum digital antecipado"},
                    {"Disco físico", "CD/vinil autografado", "Encarte especial"},
                    {"Ensaio exclusivo", "Convite para ensaio/show", "Disco físico"}};
            case "AUDIOVISUAL" -> new String[][]{{"Acesso antecipado", "Sessão online antes da estreia"},
                    {"Créditos + pôster", "Nome nos créditos", "Pôster digital"},
                    {"Bastidores", "Encontro com a equipe", "Créditos + pôster"}};
            case "ARTES_CENICAS" -> new String[][]{{"Programa digital", "Programa + agradecimento"},
                    {"Ingresso duplo", "Par de ingressos da temporada", "Programa"},
                    {"Ensaio aberto", "Convite de ensaio + bastidores", "Ingressos"}};
            case "ARTES_VISUAIS" -> new String[][]{{"Print digital", "Arte em alta resolução"},
                    {"Print numerado", "Impressão assinada e numerada"},
                    {"Obra original", "Peça única da série", "Convite da abertura"}};
            case "ARTESANATO" -> new String[][]{{"Cartão + agradecimento", "Cartão feito à mão"},
                    {"Peça numerada", "Peça artesanal exclusiva"},
                    {"Oficina com o artista", "Vaga na oficina presencial/online", "Peça numerada"}};
            case "ARTE_DIGITAL" -> new String[][]{{"Wallpapers + devlog", "Pacote digital + bastidores"},
                    {"Acesso beta", "Versão beta/edição digital"},
                    {"Sessão criativa", "Encontro online com o estúdio", "Acesso beta"}};
            default -> new String[][]{{"Relatório do projeto", "Relatório ilustrado do trabalho"},
                    {"Visita guiada", "Visita com a equipe do projeto"},
                    {"Placa de apoiadores", "Nome na placa permanente", "Visita guiada"}};
        };
        List<PerkTier> tiers = new ArrayList<>();
        long[] minimos = {arredonda(metaBrl / 100), arredonda(metaBrl / 40), arredonda(metaBrl / 8)};
        Integer[] limites = {null, null, 20};
        for (int t = 0; t < 3; t++) {
            PerkTier tier = new PerkTier();
            tier.tierName = temas[t][0];
            tier.minAmountBrl = Math.max(minimos[t], 2_000L);
            tier.limit = limites[t];
            tier.rewards = new ArrayList<>(List.of(temas[t]).subList(1, temas[t].length));
            tiers.add(tier);
        }
        return tiers;
    }

    /** Arredonda para o R$ 5,00 mais próximo (valores de recompensa "limpos"). */
    private long arredonda(long centavos) {
        return Math.max(centavos / 500 * 500, 500);
    }

    private void pledge(Campaign campaign, User backer, long amountBrl,
                        String status, String method, int daysAgo) {
        long fee = amountBrl / 10; // 10% (plano free)
        Pledge p = new Pledge();
        p.campaignId = campaign.id;
        p.userId = backer.id;
        p.valorBrl = amountBrl;
        p.platformFeeBrl = fee;
        p.authorReceivesBrl = amountBrl - fee;
        p.status = status;
        p.paymentMethod = method;
        p.createdAt = daysAgo(daysAgo);
        pledgeRepository.save(p);
    }

    private User createUser(String email, String name, String handle, String bio,
                            List<Role> roles, int daysAgo) {
        User u = new User();
        u.email = email;
        u.passwordHash = passwordEncoder.encode(SEED_PASSWORD);
        u.name = name;
        u.fullName = name;
        u.handle = handle;
        u.bio = bio;
        u.avatarUrl = "https://api.dicebear.com/9.x/initials/svg?seed=" + handle + "&backgroundColor=0a5c33";
        u.roles = roles;
        u.kycStatus = "approved";
        u.emailVerified = true;
        u.termsAccepted = true;
        u.privacyAccepted = true;
        u.createdAt = daysAgo(daysAgo);
        u.lastActivity = daysAgo(0);
        return userRepository.save(u);
    }

    private User createAuthor(String email, String name, String handle, String bio, int daysAgo) {
        User u = createUser(email, name, handle, bio, List.of(Role.AUTHOR, Role.READER), daysAgo);
        u.points = 150 + daysAgo * 3;
        return userRepository.save(u);
    }

    private User createSponsor(String email, String name, String handle, String bio, int daysAgo) {
        return createUser(email, name, handle, bio, List.of(Role.SPONSOR, Role.READER), daysAgo);
    }

    private User createReader(String email, String name, String handle, String bio, int daysAgo) {
        return createUser(email, name, handle, bio, List.of(Role.READER), daysAgo);
    }

    private void createPartner(String email, String name, String handle, String bio,
                               List<String> categorias, int daysAgo) {
        User u = createUser(email, name, handle, bio, List.of(Role.PARTNER, Role.READER), daysAgo);
        u.companyName = name;
        u.partnerInterests = Map.of("categories", categorias);
        userRepository.save(u);
    }

    private void follow(User follower, User followed) {
        Follow f = new Follow();
        f.followerId = follower.id;
        f.followedId = followed.id;
        followRepository.save(f);
        follower.followingCount += 1;
        followed.followersCount += 1;
        userRepository.save(follower);
        userRepository.save(followed);
    }

    private Instant daysAgo(int days) {
        return Instant.now().minus(Duration.ofDays(days));
    }

    /**
     * Foto de capa temática por categoria (loremflickr entrega fotos reais do
     * Flickr por palavra-chave). O lock fixa a foto por obra — sem ele, a
     * imagem mudaria a cada carregamento.
     */
    private static String coverUrl(String categoria, String titulo) {
        String tema = switch (categoria) {
            case "ARTES_VISUAIS" -> "painting,art";
            case "ARTES_CENICAS" -> "theatre,stage";
            case "MUSICA" -> "concert,music";
            case "AUDIOVISUAL" -> "cinema,film";
            case "LITERATURA" -> "books,library";
            case "ARTESANATO" -> "handicraft,pottery";
            case "ARTE_DIGITAL" -> "technology,digital";
            case "PATRIMONIO" -> "architecture,heritage";
            default -> "culture,brazil";
        };
        int lock = Math.abs(titulo.hashCode()) % 100000;
        return "https://loremflickr.com/800/450/" + tema + "?lock=" + lock;
    }
}
