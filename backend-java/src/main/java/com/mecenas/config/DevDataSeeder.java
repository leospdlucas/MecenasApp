package com.mecenas.config;

import com.mecenas.domain.Campaign;
import com.mecenas.domain.CampaignStatus;
import com.mecenas.domain.Pledge;
import com.mecenas.domain.Role;
import com.mecenas.domain.User;
import com.mecenas.domain.Work;
import com.mecenas.domain.WorkStatus;
import com.mecenas.repository.CampaignRepository;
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
 * Popula o banco com dados de teste (usuários com login, obras, campanhas e
 * doações) para exercitar as consultas em pré-produção.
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
    private final PasswordEncoder passwordEncoder;

    public DevDataSeeder(UserRepository userRepository, WorkRepository workRepository,
                         CampaignRepository campaignRepository, PledgeRepository pledgeRepository,
                         PasswordEncoder passwordEncoder) {
        this.userRepository = userRepository;
        this.workRepository = workRepository;
        this.campaignRepository = campaignRepository;
        this.pledgeRepository = pledgeRepository;
        this.passwordEncoder = passwordEncoder;
    }

    @Override
    public void run(String... args) {
        if (userRepository.findByEmail(ADMIN_EMAIL).isPresent()) {
            log.info("[SEED] Dados de teste já existem; nada a fazer.");
            return;
        }
        log.info("[SEED] Populando banco com dados de teste (senha de todos: {})", SEED_PASSWORD);

        User admin = createUser(ADMIN_EMAIL, "Admin Mecenas", "admin", List.of(Role.ADMIN, Role.READER));
        User author1 = createAuthor("ana@mecenas.dev", "Ana Ribeiro", "ana");
        User author2 = createAuthor("joao@mecenas.dev", "João Cordel", "joaocordel");
        User sponsor = createUser("mecenas@mecenas.dev", "Marina Patrona", "marina",
                List.of(Role.SPONSOR, Role.READER));

        // Campanha 1: literatura, ~60% da meta (aparece em buscas por progresso).
        Work livro = createWork(author1, "Sarau na Praça", "LITERATURA", "poesia",
                "Coletânea de poesia periférica com saraus mensais.", List.of("Arte periférica", "Poesia"));
        Campaign campLivro = createCampaign(livro, 500_000L, 300_000L, 25);
        createPaidPledge(campLivro, sponsor, 300_000L);

        // Campanha 2: música, recém-criada, 0% (testa lista de ativas / feed).
        Work album = createWork(author2, "Cordel Eletrônico", "MUSICA", "mpb",
                "Álbum que funde cordel nordestino com música eletrônica.", List.of("Cultura nordestina"));
        createCampaign(album, 2_000_000L, 50_000L, 40);

        // Campanha 3: audiovisual, já bateu a meta (testa progresso >100%).
        Work doc = createWork(author1, "Vozes do Sertão", "AUDIOVISUAL", "documentario",
                "Documentário sobre mestres da cultura popular do sertão.", List.of("Folclore brasileiro"));
        Campaign campDoc = createCampaign(doc, 1_000_000L, 100_000L, 15);
        createPaidPledge(campDoc, sponsor, 1_200_000L);

        log.info("[SEED] Concluído: {} usuários, {} obras, {} campanhas.",
                userRepository.count(), workRepository.count(), campaignRepository.count());
        log.info("[SEED] Logins: {} (ADMIN), ana@mecenas.dev (AUTHOR), "
                + "joao@mecenas.dev (AUTHOR), mecenas@mecenas.dev (SPONSOR)", ADMIN_EMAIL);
    }

    private User createUser(String email, String name, String handle, List<Role> roles) {
        User u = new User();
        u.email = email;
        u.passwordHash = passwordEncoder.encode(SEED_PASSWORD);
        u.name = name;
        u.fullName = name;
        u.handle = handle;
        u.roles = roles;
        u.kycStatus = "approved";
        return userRepository.save(u);
    }

    private User createAuthor(String email, String name, String handle) {
        return createUser(email, name, handle, List.of(Role.AUTHOR, Role.READER));
    }

    private Work createWork(User author, String titulo, String categoria, String subcategoria,
                            String descricao, List<String> tags) {
        Work w = new Work();
        w.authorId = author.id;
        w.titulo = titulo;
        w.categoria = categoria;
        w.subcategoria = subcategoria;
        w.descricao = descricao;
        w.status = WorkStatus.ACTIVE;
        w.tags = new java.util.ArrayList<>(tags);
        return workRepository.save(w);
    }

    private Campaign createCampaign(Work work, long metaBrl, long minPledgeBrl, int deadlineDays) {
        Campaign c = new Campaign();
        c.workId = work.id;
        c.metaBrl = metaBrl;
        c.minPledgeBrl = minPledgeBrl;
        c.deadlineAt = Instant.now().plus(Duration.ofDays(deadlineDays));
        c.status = CampaignStatus.ACTIVE;
        return campaignRepository.save(c);
    }

    /** Cria uma doação já paga e reflete o valor no arrecadado da campanha. */
    private void createPaidPledge(Campaign campaign, User backer, long amountBrl) {
        long fee = amountBrl / 10; // 10% (plano free)
        Pledge p = new Pledge();
        p.campaignId = campaign.id;
        p.userId = backer.id;
        p.valorBrl = amountBrl;
        p.platformFeeBrl = fee;
        p.authorReceivesBrl = amountBrl - fee;
        p.status = "PAID";
        pledgeRepository.save(p);

        campaign.raisedBrl += amountBrl;
        campaignRepository.save(campaign);
    }
}
