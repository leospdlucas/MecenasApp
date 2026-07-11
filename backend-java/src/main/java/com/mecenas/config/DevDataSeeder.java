package com.mecenas.config;

import com.mecenas.domain.Campaign;
import com.mecenas.domain.CampaignStatus;
import com.mecenas.domain.Follow;
import com.mecenas.domain.PerkTier;
import com.mecenas.domain.Pledge;
import com.mecenas.domain.Role;
import com.mecenas.domain.User;
import com.mecenas.domain.Work;
import com.mecenas.domain.WorkStatus;
import com.mecenas.repository.CampaignRepository;
import com.mecenas.repository.FollowRepository;
import com.mecenas.repository.PledgeRepository;
import com.mecenas.repository.UserRepository;
import com.mecenas.repository.WorkRepository;
import java.time.Duration;
import java.time.Instant;
import java.util.List;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.boot.CommandLineRunner;
import org.springframework.boot.autoconfigure.condition.ConditionalOnProperty;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.stereotype.Component;

/**
 * Popula o banco com um cenário realista de pré-produção: autores com perfil
 * completo, campanhas em todos os estágios do ciclo de vida (recém-criada,
 * meio do caminho, reta final, acima da meta, financiada e fracassada com
 * estorno), doações PIX/cartão espalhadas no tempo e rede de seguidores.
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
    private final PasswordEncoder passwordEncoder;

    public DevDataSeeder(UserRepository userRepository, WorkRepository workRepository,
                         CampaignRepository campaignRepository, PledgeRepository pledgeRepository,
                         FollowRepository followRepository, PasswordEncoder passwordEncoder) {
        this.userRepository = userRepository;
        this.workRepository = workRepository;
        this.campaignRepository = campaignRepository;
        this.pledgeRepository = pledgeRepository;
        this.followRepository = followRepository;
        this.passwordEncoder = passwordEncoder;
    }

    @Override
    public void run(String... args) {
        if (userRepository.findByEmail(ADMIN_EMAIL).isPresent()) {
            log.info("[SEED] Dados de teste já existem; nada a fazer.");
            return;
        }
        log.info("[SEED] Populando banco com dados de teste (senha de todos: {})", SEED_PASSWORD);

        createUser(ADMIN_EMAIL, "Admin Mecenas", "admin",
                "Conta administrativa da plataforma.", List.of(Role.ADMIN, Role.READER), 120);

        // ----- Autores -----
        User ana = createAuthor("ana@mecenas.dev", "Ana Ribeiro", "ana",
                "Poeta e produtora cultural da zona leste de SP. Organizo saraus desde 2018.", 90);
        User joao = createAuthor("joao@mecenas.dev", "João Cordel", "joaocordel",
                "Cordelista e repentista de Caruaru (PE), misturando a tradição com o agora.", 85);
        User luiza = createAuthor("luiza@mecenas.dev", "Luiza Andrade", "luandrade",
                "Documentarista baiana. Conto histórias de quem o Brasil ainda não ouviu.", 70);
        User rafael = createAuthor("rafael@mecenas.dev", "Rafael Nunes", "rafanunes",
                "Dramaturgo e diretor de teatro de rua no Rio de Janeiro.", 65);
        User bia = createAuthor("bia@mecenas.dev", "Bia Ferraz", "biaferraz",
                "Ceramista no Vale do Jequitinhonha (MG). Barro, memória e futuro.", 50);
        User caio = createAuthor("caio@mecenas.dev", "Caio Lima", "caiolima",
                "Quadrinista de Porto Alegre. HQs sobre o Brasil profundo.", 100);

        // ----- Apoiadores -----
        User marina = createSponsor("mecenas@mecenas.dev", "Marina Patrona", "marina",
                "Apoio cultura independente desde sempre. Sarau, cordel e cinema de rua.", 95);
        User carlos = createSponsor("carlos@mecenas.dev", "Carlos Siqueira", "carlossiq",
                "Engenheiro de dia, mecenas de fim de semana.", 80);
        User fernanda = createSponsor("fernanda@mecenas.dev", "Fernanda Melo", "femelo",
                "Professora de literatura apaixonada por projetos que formam leitores.", 60);
        User instituto = createSponsor("instituto@mecenas.dev", "Instituto Raiz Viva", "raizviva",
                "Fomentamos arte popular brasileira em comunidades tradicionais.", 110);
        instituto.companyName = "Instituto Raiz Viva";
        userRepository.save(instituto);

        // ----- Campanha ativa no meio do caminho (~62%) -----
        Work sarau = createWork(ana, "Sarau na Praça", "LITERATURA", "poesia",
                "Coletânea de poesia periférica com saraus mensais abertos na praça do bairro. "
                        + "O livro reúne 40 vozes da quebrada e cada exemplar financia a próxima edição do sarau.",
                List.of("Arte periférica", "Poesia", "São Paulo"), 30);
        Campaign campSarau = createCampaign(sarau, 800_000L, 18, CampaignStatus.ACTIVE, 28,
                perk("Zine do sarau", 5_000L, null, "Zine digital + agradecimento no livro"),
                perk("Livro + zine", 12_000L, null, "Exemplar físico autografado", "Zine digital"),
                perk("Verso dedicado", 30_000L, 20, "Poema dedicado a você", "Exemplar físico", "Convite VIP do lançamento"));
        paidPledge(campSarau, marina, 150_000L, "PIX", 12);
        paidPledge(campSarau, carlos, 90_000L, "STRIPE_CARD", 9);
        paidPledge(campSarau, fernanda, 60_000L, "PIX", 6);
        paidPledge(campSarau, instituto, 200_000L, "STRIPE_CARD", 3);

        // ----- Campanha ativa mais cedo (~38%) -----
        Work cordel = createWork(joao, "Cordel Eletrônico", "MUSICA", "eletronica",
                "Álbum que funde a métrica do cordel nordestino com síntese eletrônica. "
                        + "Oito faixas gravadas entre Caruaru e Recife, com participação de mestres repentistas.",
                List.of("Cultura nordestina", "Cordel", "Música eletrônica"), 20);
        Campaign campCordel = createCampaign(cordel, 2_000_000L, 33, CampaignStatus.ACTIVE, 18,
                perk("Download do álbum", 3_000L, null, "Álbum digital antes do lançamento"),
                perk("Vinil + cordel impresso", 18_000L, 100, "Vinil autografado", "Folheto de cordel exclusivo"),
                perk("Show na sua cidade", 500_000L, 2, "Apresentação ao vivo", "Vinil", "Créditos no encarte"));
        paidPledge(campCordel, fernanda, 250_000L, "PIX", 5);
        paidPledge(campCordel, carlos, 500_000L, "STRIPE_CARD", 2);

        // ----- Campanha acima da meta ainda no prazo (~104%) -----
        Work vozes = createWork(luiza, "Vozes do Sertão", "AUDIOVISUAL", "documentario",
                "Longa documental sobre mestres e mestras da cultura popular do sertão baiano. "
                        + "Três anos de pesquisa, 12 comunidades visitadas e um acervo que não pode se perder.",
                List.of("Folclore brasileiro", "Documentário", "Bahia"), 45);
        Campaign campVozes = createCampaign(vozes, 4_500_000L, 12, CampaignStatus.ACTIVE, 40,
                perk("Nome nos créditos", 10_000L, null, "Seu nome nos agradecimentos do filme"),
                perk("Pré-estreia online", 25_000L, null, "Acesso à pré-estreia", "Créditos"),
                perk("Sessão com a diretora", 150_000L, 30, "Sessão + conversa com a equipe", "Pôster assinado"));
        paidPledge(campVozes, instituto, 3_000_000L, "STRIPE_CARD", 20);
        paidPledge(campVozes, marina, 800_000L, "PIX", 8);
        paidPledge(campVozes, carlos, 900_000L, "PIX", 1);

        // ----- Campanha na reta final (~85%, 3 dias restantes) -----
        Work mare = createWork(luiza, "Maré Viva", "AUDIOVISUAL", "curta_metragem",
                "Curta de ficção rodado com elenco de moradores de uma colônia de pescadores no Recôncavo. "
                        + "Faltam os últimos dias para fechar a pós-produção.",
                List.of("Cinema independente", "Recôncavo"), 35);
        Campaign campMare = createCampaign(mare, 1_200_000L, 3, CampaignStatus.ACTIVE, 32,
                perk("Making of", 5_000L, null, "Acesso ao making of"),
                perk("Créditos + pôster", 20_000L, 50, "Nome nos créditos", "Pôster digital"));
        paidPledge(campMare, marina, 400_000L, "PIX", 10);
        paidPledge(campMare, fernanda, 300_000L, "STRIPE_CARD", 4);
        paidPledge(campMare, carlos, 320_000L, "PIX", 1);

        // ----- Campanha ativa (~74%) -----
        Work auto = createWork(rafael, "Auto da Rua Nova", "ARTES_CENICAS", "teatro",
                "Montagem de teatro de rua inspirada nos autos populares, com elenco de 14 atores "
                        + "e temporada gratuita em praças da zona portuária do Rio.",
                List.of("Teatro de rua", "Cultura popular", "Rio de Janeiro"), 25);
        Campaign campAuto = createCampaign(auto, 2_500_000L, 25, CampaignStatus.ACTIVE, 22,
                perk("Programa da peça", 4_000L, null, "Programa digital + agradecimento"),
                perk("Ensaio aberto", 15_000L, 40, "Convite para ensaio aberto", "Programa impresso"));
        paidPledge(campAuto, instituto, 1_500_000L, "STRIPE_CARD", 15);
        paidPledge(campAuto, fernanda, 350_000L, "PIX", 7);

        // ----- Campanha recém-criada (~15%) -----
        Work barro = createWork(bia, "Barro que Canta", "ARTESANATO", "ceramica",
                "Coleção de peças sonoras em cerâmica — assobios, ocarinas e moringas — feita com "
                        + "argila do Jequitinhonha e técnicas passadas por três gerações.",
                List.of("Arte popular brasileira", "Cerâmica", "Minas Gerais"), 8);
        Campaign campBarro = createCampaign(barro, 650_000L, 40, CampaignStatus.ACTIVE, 7,
                perk("Assobio de barro", 8_000L, null, "Assobio artesanal numerado"),
                perk("Ocarina + oficina online", 25_000L, 30, "Ocarina exclusiva", "Oficina de modelagem ao vivo"));
        paidPledge(campBarro, carlos, 100_000L, "PIX", 1);

        // ----- Campanha FINANCIADA (encerrada com sucesso, ~112%) -----
        Work hq = createWork(caio, "Serrote & Cia.", "LITERATURA", "hq_quadrinhos",
                "Graphic novel de 160 páginas sobre uma família de retirantes no sul do país. "
                        + "Campanha financiada — em fase de impressão e envio das recompensas.",
                List.of("HQ nacional", "Quadrinhos"), 75);
        Campaign campHq = createCampaign(hq, 1_800_000L, -10, CampaignStatus.FUNDED, 70,
                perk("HQ digital", 5_000L, null, "PDF em alta resolução"),
                perk("HQ impressa", 15_000L, null, "Exemplar físico com marcador"),
                perk("Arte original", 120_000L, 10, "Página original a nanquim", "Exemplar autografado"));
        paidPledge(campHq, marina, 600_000L, "PIX", 40);
        paidPledge(campHq, carlos, 700_000L, "STRIPE_CARD", 35);
        paidPledge(campHq, instituto, 720_000L, "STRIPE_CARD", 32);

        // ----- Campanha FRACASSADA (tudo-ou-nada: doações estornadas) -----
        Work ocupacao = createWork(rafael, "Ocupação Poética", "ARTES_CENICAS", "performance_artistica",
                "Ciclo de performances em prédios históricos abandonados do centro. "
                        + "A campanha não atingiu a meta e os apoios foram estornados — exemplo real do tudo-ou-nada.",
                List.of("Performance", "Ocupação urbana"), 60);
        Campaign campOcupacao = createCampaign(ocupacao, 3_000_000L, -5, CampaignStatus.FAILED, 55);
        refundedPledge(campOcupacao, fernanda, 500_000L, 30);
        refundedPledge(campOcupacao, marina, 430_000L, 25);

        // ----- Rede de seguidores -----
        follow(marina, ana); follow(marina, joao); follow(marina, luiza);
        follow(carlos, ana); follow(carlos, caio);
        follow(fernanda, luiza); follow(fernanda, rafael);
        follow(instituto, luiza); follow(instituto, rafael); follow(instituto, bia);
        follow(ana, joao); follow(joao, ana); follow(caio, ana);

        log.info("[SEED] Concluído: {} usuários, {} obras, {} campanhas, {} doações, {} follows.",
                userRepository.count(), workRepository.count(), campaignRepository.count(),
                pledgeRepository.count(), followRepository.count());
        log.info("[SEED] Logins principais: {} (ADMIN), ana@mecenas.dev (AUTHOR), "
                + "joao@mecenas.dev (AUTHOR), mecenas@mecenas.dev (SPONSOR) — e mais 7 contas, "
                + "todas com a mesma senha.", ADMIN_EMAIL);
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

    private Work createWork(User author, String titulo, String categoria, String subcategoria,
                            String descricao, List<String> tags, int daysAgo) {
        Work w = new Work();
        w.authorId = author.id;
        w.titulo = titulo;
        w.categoria = categoria;
        w.subcategoria = subcategoria;
        w.descricao = descricao;
        w.status = WorkStatus.ACTIVE;
        w.tags = new java.util.ArrayList<>(tags);
        w.createdAt = daysAgo(daysAgo);
        return workRepository.save(w);
    }

    /** deadlineDays negativo = prazo já vencido (campanhas encerradas). */
    private Campaign createCampaign(Work work, long metaBrl, int deadlineDays,
                                    CampaignStatus status, int createdDaysAgo, PerkTier... perks) {
        Campaign c = new Campaign();
        c.workId = work.id;
        c.metaBrl = metaBrl;
        c.minPledgeBrl = 2_000L; // R$ 20 — piso realista de doação
        c.deadlineAt = Instant.now().plus(Duration.ofDays(deadlineDays));
        c.status = status;
        c.createdAt = daysAgo(createdDaysAgo);
        c.perks = new java.util.ArrayList<>(List.of(perks));
        return campaignRepository.save(c);
    }

    private PerkTier perk(String nome, long minBrl, Integer limite, String... recompensas) {
        PerkTier t = new PerkTier();
        t.tierName = nome;
        t.minAmountBrl = minBrl;
        t.limit = limite;
        t.rewards = new java.util.ArrayList<>(List.of(recompensas));
        return t;
    }

    /** Doação paga: reflete no arrecadado da campanha e na reputação do apoiador. */
    private void paidPledge(Campaign campaign, User backer, long amountBrl, String method, int daysAgo) {
        savePledge(campaign, backer, amountBrl, "PAID", method, daysAgo);
        campaign.raisedBrl += amountBrl;
        campaign.platformFeeCollectedBrl += amountBrl / 10;
        campaignRepository.save(campaign);
        backer.totalDonatedBrl += amountBrl;
        backer.campaignsFunded += 1;
        userRepository.save(backer);
    }

    /** Doação estornada (campanha FAILED): mantém o histórico, sem contar na reputação. */
    private void refundedPledge(Campaign campaign, User backer, long amountBrl, int daysAgo) {
        savePledge(campaign, backer, amountBrl, "REFUNDED", "PIX", daysAgo);
        campaign.raisedBrl += amountBrl; // histórico do quanto chegou a arrecadar
        campaignRepository.save(campaign);
    }

    private void savePledge(Campaign campaign, User backer, long amountBrl,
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
}
