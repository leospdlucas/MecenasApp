package com.mecenas.service;

import com.mecenas.common.ApiException;
import com.mecenas.domain.AuthActionToken;
import com.mecenas.domain.Campaign;
import com.mecenas.domain.CampaignStatus;
import com.mecenas.domain.Follow;
import com.mecenas.domain.Role;
import com.mecenas.domain.SponsorshipStatus;
import com.mecenas.domain.User;
import com.mecenas.domain.Work;
import com.mecenas.domain.WorkStatus;
import com.mecenas.repository.AuthActionTokenRepository;
import com.mecenas.repository.CampaignRepository;
import com.mecenas.repository.FollowRepository;
import com.mecenas.repository.NotificationRepository;
import com.mecenas.repository.PledgeRepository;
import com.mecenas.repository.SponsorshipRepository;
import com.mecenas.repository.UserRepository;
import com.mecenas.repository.WorkRepository;
import java.time.Instant;
import java.util.HashMap;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

/**
 * LGPD: portabilidade (exportação de todos os dados do titular) e direito ao
 * esquecimento (exclusão de conta). A exclusão ANONIMIZA o usuário em vez de
 * apagar a linha: doações e pagamentos são retidos por obrigação legal/fiscal,
 * mas deixam de apontar para uma pessoa identificável.
 */
@Service
@Transactional
public class LgpdService {

    private static final Logger log = LoggerFactory.getLogger(LgpdService.class);

    private final UserRepository userRepository;
    private final WorkRepository workRepository;
    private final CampaignRepository campaignRepository;
    private final PledgeRepository pledgeRepository;
    private final SponsorshipRepository sponsorshipRepository;
    private final FollowRepository followRepository;
    private final NotificationRepository notificationRepository;
    private final AuthActionTokenRepository tokenRepository;
    private final PasswordEncoder passwordEncoder;

    public LgpdService(UserRepository userRepository, WorkRepository workRepository,
                       CampaignRepository campaignRepository, PledgeRepository pledgeRepository,
                       SponsorshipRepository sponsorshipRepository, FollowRepository followRepository,
                       NotificationRepository notificationRepository,
                       AuthActionTokenRepository tokenRepository, PasswordEncoder passwordEncoder) {
        this.userRepository = userRepository;
        this.workRepository = workRepository;
        this.campaignRepository = campaignRepository;
        this.pledgeRepository = pledgeRepository;
        this.sponsorshipRepository = sponsorshipRepository;
        this.followRepository = followRepository;
        this.notificationRepository = notificationRepository;
        this.tokenRepository = tokenRepository;
        this.passwordEncoder = passwordEncoder;
    }

    /** Tudo que a plataforma guarda sobre o titular, num JSON só (LGPD art. 18). */
    public Map<String, Object> exportData(String email) {
        User user = requireUser(email);
        List<Work> works = workRepository.findByAuthorId(user.id);
        List<Campaign> campaigns = campaignRepository.findByWorkIdIn(works.stream().map(w -> w.id).toList());

        Map<String, Object> export = new LinkedHashMap<>();
        export.put("gerado_em", Instant.now());
        export.put("usuario", user); // passwordHash não sai (@JsonIgnore)
        export.put("obras", works);
        export.put("campanhas", campaigns);
        export.put("doacoes", pledgeRepository.findByUserId(user.id));
        export.put("patronagens_como_apoiador", sponsorshipRepository.findBySponsorId(user.id));
        export.put("patronagens_como_autor", sponsorshipRepository.findByAuthorId(user.id));
        export.put("seguindo", followRepository.findByFollowerId(user.id));
        export.put("seguidores", followRepository.findByFollowedId(user.id));
        export.put("notificacoes", notificationRepository.findByUserIdOrderByCreatedAtDesc(user.id));
        log.info("LGPD: exportação de dados id={} email={}", user.id, user.email);
        return export;
    }

    /** Exclui a conta (exige a senha; anonimiza o titular e desativa o conteúdo). */
    public Map<String, Object> deleteAccount(String email, String password) {
        User user = requireUser(email);
        if (password == null || user.passwordHash == null
                || !passwordEncoder.matches(password, user.passwordHash)) {
            throw ApiException.unauthorized("Senha incorreta");
        }

        // Travas: nada de sumir com dinheiro em movimento.
        List<Work> works = workRepository.findByAuthorId(user.id);
        List<Campaign> campaigns = campaignRepository.findByWorkIdIn(works.stream().map(w -> w.id).toList());
        boolean campanhaAtivaComArrecadacao = campaigns.stream()
                .anyMatch(c -> c.status == CampaignStatus.ACTIVE && c.raisedBrl > 0);
        if (campanhaAtivaComArrecadacao) {
            throw ApiException.badRequest(
                    "Você tem campanhas ativas com arrecadação. Encerre-as antes de excluir a conta");
        }
        boolean patronagemAtiva = sponsorshipRepository.findBySponsorId(user.id).stream()
                .anyMatch(s -> s.status == SponsorshipStatus.ACTIVE)
                || sponsorshipRepository.findByAuthorId(user.id).stream()
                        .anyMatch(s -> s.status == SponsorshipStatus.ACTIVE);
        if (patronagemAtiva) {
            throw ApiException.badRequest(
                    "Você tem patronagens ativas. Cancele-as antes de excluir a conta");
        }

        // Conteúdo público sai do ar (sem apagar histórico financeiro).
        works.forEach(w -> w.status = WorkStatus.DRAFT);
        workRepository.saveAll(works);
        campaigns.stream().filter(c -> c.status == CampaignStatus.ACTIVE)
                .forEach(c -> c.status = CampaignStatus.DRAFT);
        campaignRepository.saveAll(campaigns);

        // Rede social: remove follows e conserta os contadores dos outros.
        for (Follow f : followRepository.findByFollowerId(user.id)) {
            userRepository.findById(f.followedId).ifPresent(u -> {
                u.followersCount = Math.max(0, u.followersCount - 1);
                userRepository.save(u);
            });
            followRepository.delete(f);
        }
        for (Follow f : followRepository.findByFollowedId(user.id)) {
            userRepository.findById(f.followerId).ifPresent(u -> {
                u.followingCount = Math.max(0, u.followingCount - 1);
                userRepository.save(u);
            });
            followRepository.delete(f);
        }
        notificationRepository.deleteAll(notificationRepository.findByUserIdOrderByCreatedAtDesc(user.id));
        tokenRepository.invalidateAllForUser(user.id, AuthActionToken.EMAIL_VERIFY, Instant.now());
        tokenRepository.invalidateAllForUser(user.id, AuthActionToken.PASSWORD_RESET, Instant.now());

        // Anonimização: a linha fica (doações/pagamentos apontam p/ ela), a pessoa some.
        String idAnonimo = "excluido-" + user.id + "@anonimo.mecenas.dev";
        log.info("LGPD: conta excluída id={} (era {})", user.id, user.email);
        user.email = idAnonimo;
        user.name = "Usuário excluído";
        user.fullName = "Usuário excluído";
        user.passwordHash = null; // impossibilita login
        user.cpf = null;
        user.cnpj = null;
        user.companyName = null;
        user.birthDate = null;
        user.phone = null;
        user.address = null;
        user.bio = null;
        user.avatarUrl = null;
        user.coverUrl = null;
        user.handle = null;
        user.socialLinks = new HashMap<>();
        user.partnerInterests = new HashMap<>();
        user.sponsorPreferences = new HashMap<>();
        user.emailPreferences = new HashMap<>();
        user.referralCode = null;
        user.stripeCustomerId = null;
        user.roles = new java.util.ArrayList<>(List.of(Role.READER));
        user.emailVerified = false;
        user.accountStatus = "deleted";
        userRepository.save(user);

        return Map.of("ok", true, "detail",
                "Conta excluída. Seus dados pessoais foram anonimizados; registros financeiros "
                        + "são retidos apenas pelo prazo de obrigações legais");
    }

    private User requireUser(String email) {
        return userRepository.findByEmail(email)
                .orElseThrow(() -> ApiException.notFound("Usuário não encontrado"));
    }
}
