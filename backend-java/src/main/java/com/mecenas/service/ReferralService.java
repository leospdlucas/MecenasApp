package com.mecenas.service;

import com.fasterxml.jackson.databind.ObjectMapper;
import com.mecenas.common.ApiException;
import com.mecenas.domain.Achievements;
import com.mecenas.domain.Achievements.Achievement;
import com.mecenas.domain.Referral;
import com.mecenas.domain.User;
import com.mecenas.repository.ReferralRepository;
import com.mecenas.repository.UserRepository;
import java.security.SecureRandom;
import java.time.Instant;
import java.util.ArrayList;
import java.util.Base64;
import java.util.HashMap;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

/** Porte de routes/referrals.py - sistema "Convide um Amigo" / Embaixadores. */
@Service
@Transactional
public class ReferralService {

    private static final Logger log = LoggerFactory.getLogger(ReferralService.class);
    private static final SecureRandom RANDOM = new SecureRandom();

    private final UserRepository userRepository;
    private final ReferralRepository referralRepository;
    private final NotificationService notificationService;
    private final ObjectMapper objectMapper;

    public ReferralService(UserRepository userRepository,
                           ReferralRepository referralRepository,
                           NotificationService notificationService,
                           ObjectMapper objectMapper) {
        this.userRepository = userRepository;
        this.referralRepository = referralRepository;
        this.notificationService = notificationService;
        this.objectMapper = objectMapper;
    }

    /** Codigo curto e legivel (8 chars), como o token_urlsafe do Python. */
    private static String generateReferralCode() {
        byte[] bytes = new byte[6];
        RANDOM.nextBytes(bytes);
        String code = Base64.getUrlEncoder().withoutPadding().encodeToString(bytes);
        return code.substring(0, Math.min(8, code.length()))
                .toLowerCase()
                .replace("_", "x")
                .replace("-", "y");
    }

    public String getOrCreateReferralCode(String userId) {
        User user = userRepository.findById(userId).orElse(null);
        if (user != null && user.referralCode != null && !user.referralCode.isBlank()) {
            return user.referralCode;
        }
        for (int i = 0; i < 10; i++) {
            String code = generateReferralCode();
            if (userRepository.findByReferralCode(code).isEmpty()) {
                if (user != null) {
                    user.referralCode = code;
                    userRepository.save(user);
                }
                return code;
            }
        }
        throw new ApiException(org.springframework.http.HttpStatus.INTERNAL_SERVER_ERROR,
                "Falha ao gerar código de indicação");
    }

    public Map<String, Object> trackClick(String referralCode, String sourceHandle) {
        String code = referralCode.strip().toLowerCase();
        User referrer = userRepository.findByReferralCode(code).orElse(null);
        if (referrer == null) {
            return Map.of("ok", false, "reason", "Código inválido");
        }
        Map<String, Object> response = new LinkedHashMap<>();
        response.put("ok", true);
        response.put("referrer_id", referrer.id);
        response.put("source_handle", sourceHandle);
        return response;
    }

    public List<Map<String, Object>> listMyReferrals(String userId) {
        List<Referral> referrals = referralRepository.findByReferrerIdOrderByCreatedAtDesc(userId);
        List<Map<String, Object>> result = new ArrayList<>();
        for (Referral referral : referrals) {
            @SuppressWarnings("unchecked")
            Map<String, Object> doc = objectMapper.convertValue(referral, Map.class);
            Map<String, Object> referredUser = null;
            if (referral.referredUserId != null) {
                User u = userRepository.findById(referral.referredUserId).orElse(null);
                if (u != null) {
                    referredUser = new HashMap<>();
                    referredUser.put("name", u.name);
                    referredUser.put("full_name", u.fullName);
                    referredUser.put("email", u.email);
                    referredUser.put("handle", u.handle);
                    referredUser.put("avatar_url", u.avatarUrl);
                }
            }
            doc.put("referred_user", referredUser);
            result.add(doc);
        }
        return result;
    }

    public Map<String, Object> stats(String userId) {
        List<Referral> all = referralRepository.findByReferrerId(userId);
        int total = all.size();
        long converted = all.stream().filter(r -> "CONVERTED".equals(r.status)).count();
        long totalGeneratedBrl = all.stream().mapToLong(r -> r.firstDonationAmountBrl).sum();
        double conversionRate = total > 0 ? Math.round(converted * 1000.0 / total) / 10.0 : 0;

        Map<String, Object> response = new LinkedHashMap<>();
        response.put("referral_code", getOrCreateReferralCode(userId));
        response.put("total_invited", total);
        response.put("total_converted", converted);
        response.put("conversion_rate", conversionRate);
        response.put("total_generated_brl", totalGeneratedBrl);
        return response;
    }

    /**
     * Registra a indicacao no cadastro. Retorna false para codigo invalido,
     * auto-indicacao ou duplicata.
     */
    public boolean registerReferralOnSignup(String referredUserId, String referralCode, String sourceHandle) {
        String code = referralCode.strip().toLowerCase();
        User referrer = userRepository.findByReferralCode(code).orElse(null);
        if (referrer == null || referrer.id.equals(referredUserId)) {
            return false;
        }
        if (referralRepository.findByReferrerIdAndReferredUserId(referrer.id, referredUserId).isPresent()) {
            return false;
        }
        Referral referral = new Referral();
        referral.referrerId = referrer.id;
        referral.referredUserId = referredUserId;
        referral.referralCode = code;
        referral.sourceHandle = sourceHandle;
        referralRepository.save(referral);
        log.info("Indicação registrada no cadastro: referrer={} convidado={} código={}",
                referrer.id, referredUserId, code);
        return true;
    }

    /**
     * Chamado quando alguem faz a 1a doacao: marca a indicacao como CONVERTED
     * (update atomico para evitar dupla conversao) e premia o referrer.
     */
    public void convertReferralOnFirstDonation(String donorUserId, String pledgeId, long amountBrl) {
        Referral referral = referralRepository
                .findFirstByReferredUserIdAndStatus(donorUserId, "PENDING").orElse(null);
        if (referral == null) {
            return;
        }
        // Update atômico PENDING->CONVERTED: em corrida, só a 1ª chamada premia.
        int converted = referralRepository.convertPending(
                referral.id, Instant.now(), pledgeId, amountBrl);
        if (converted == 0) {
            return;
        }
        log.info("Indicação CONVERTIDA referral={} doador={} valor={}c (embaixador premiado)",
                referral.id, donorUserId, amountBrl);

        String referrerId = referral.referrerId;
        User donor = userRepository.findById(donorUserId).orElse(null);
        String donorName = donor != null ? donor.displayName() : "Seu convidado";

        notificationService.createNotification(referrerId, "ambassador_conversion",
                "Seu convidado doou! 🎉",
                donorName + " fez sua primeira doação via seu link. Obrigado por trazer novos apoiadores!",
                "/dashboard/invites",
                Map.of("referral_id", referral.id, "amount_brl", amountBrl));

        long convertedCount = referralRepository.countByReferrerIdAndStatus(referrerId, "CONVERTED");
        User referrer = userRepository.findById(referrerId).orElse(null);
        if (referrer == null) {
            return;
        }
        List<String> newAchievements = new ArrayList<>();
        if (convertedCount >= 1 && !referrer.unlockedAchievements.contains("ambassador")) {
            newAchievements.add("ambassador");
        }
        if (convertedCount >= 10 && !referrer.unlockedAchievements.contains("super_ambassador")) {
            newAchievements.add("super_ambassador");
        }
        if (!newAchievements.isEmpty()) {
            referrer.unlockedAchievements.addAll(newAchievements);
            userRepository.save(referrer);
            for (String achievementId : newAchievements) {
                Achievement achievement = Achievements.ALL.get(achievementId);
                if (achievement != null) {
                    notificationService.createNotification(referrerId, "achievement_unlocked",
                            "Conquista desbloqueada: " + achievement.name() + "!",
                            achievement.description(),
                            "/achievements",
                            Map.of("achievement_id", achievementId));
                }
            }
        }
    }
}
