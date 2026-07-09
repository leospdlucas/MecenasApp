package com.mecenas.service;

import com.fasterxml.jackson.databind.ObjectMapper;
import com.mecenas.common.ApiException;
import com.mecenas.domain.Campaign;
import com.mecenas.domain.PlatformPlans;
import com.mecenas.domain.Pledge;
import com.mecenas.domain.Role;
import com.mecenas.domain.User;
import com.mecenas.domain.Work;
import com.mecenas.repository.CampaignRepository;
import com.mecenas.repository.PledgeRepository;
import com.mecenas.repository.UserRepository;
import com.mecenas.repository.WorkRepository;
import com.mecenas.util.DocumentValidators;
import com.mecenas.web.dto.KycSubmissionRequest;
import com.stripe.exception.StripeException;
import com.stripe.model.checkout.Session;
import com.stripe.param.checkout.SessionCreateParams;
import java.time.Instant;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.http.HttpStatus;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

/** Porte de routes/users.py (parte 1): KYC, roles, sponsors, planos. */
@Service
@Transactional
public class UserService {

    private static final Logger log = LoggerFactory.getLogger(UserService.class);

    private final UserRepository userRepository;
    private final WorkRepository workRepository;
    private final CampaignRepository campaignRepository;
    private final PledgeRepository pledgeRepository;
    private final ObjectMapper objectMapper;
    private final String appBaseUrl;

    public UserService(UserRepository userRepository,
                       WorkRepository workRepository,
                       CampaignRepository campaignRepository,
                       PledgeRepository pledgeRepository,
                       ObjectMapper objectMapper,
                       @Value("${mecenas.app-base-url}") String appBaseUrl) {
        this.userRepository = userRepository;
        this.workRepository = workRepository;
        this.campaignRepository = campaignRepository;
        this.pledgeRepository = pledgeRepository;
        this.objectMapper = objectMapper;
        this.appBaseUrl = appBaseUrl;
    }

    // ===== KYC =====

    public Map<String, Object> submitKyc(User user, KycSubmissionRequest kyc) {
        if (!kyc.termsAccepted() || !kyc.privacyAccepted()) {
            throw ApiException.badRequest("Você deve aceitar os termos e a política de privacidade");
        }
        if (kyc.cpf() != null && !kyc.cpf().isBlank() && !DocumentValidators.validateCpf(kyc.cpf())) {
            throw ApiException.badRequest("CPF inválido");
        }
        if (kyc.cnpj() != null && !kyc.cnpj().isBlank()) {
            if (!DocumentValidators.validateCnpj(kyc.cnpj())) {
                throw ApiException.badRequest("CNPJ inválido");
            }
            if (kyc.companyName() == null || kyc.companyName().isBlank()) {
                throw ApiException.badRequest("Razão social obrigatória para CNPJ");
            }
        }
        boolean hasCpf = kyc.cpf() != null && !kyc.cpf().isBlank();
        boolean hasCnpj = kyc.cnpj() != null && !kyc.cnpj().isBlank();
        if (!hasCpf && !hasCnpj) {
            throw ApiException.badRequest("CPF or CNPJ required");
        }

        Instant now = Instant.now();
        user.fullName = kyc.fullName();
        user.cpf = kyc.cpf();
        user.cnpj = kyc.cnpj();
        user.companyName = kyc.companyName();
        user.birthDate = kyc.birthDate();
        user.phone = kyc.phone();
        user.address = kyc.address();
        user.termsAccepted = true;
        user.termsAcceptedAt = now;
        user.privacyAccepted = true;
        user.privacyAcceptedAt = now;
        // "pending_review" = enviado, aguardando admin. O default "pending" do
        // User significa "ainda nao enviou". O admin (listPendingKyc/dashboard)
        // filtra por "pending_review" — antes gravavamos "pending" e a submissao
        // nunca aparecia na fila, travando os upgrades de conta.
        user.kycStatus = "pending_review";
        userRepository.save(user);
        // Não logamos CPF/CNPJ (PII) — só a presença, suficiente para sustentação.
        log.info("KYC submetido id={} temCpf={} temCnpj={} -> pending_review",
                user.id, hasCpf, hasCnpj);

        return Map.of("ok", true, "message", "KYC submitted successfully",
                "status", "pending_review");
    }

    public Map<String, Object> getKycStatus(User user) {
        Map<String, Object> response = new LinkedHashMap<>();
        response.put("kyc_status", user.kycStatus);
        response.put("kyc_verified_at", user.kycVerifiedAt == null ? null : user.kycVerifiedAt.toString());
        response.put("kyc_rejection_reason", user.kycRejectionReason);
        response.put("cpf_provided", user.cpf != null && !user.cpf.isBlank());
        response.put("cnpj_provided", user.cnpj != null && !user.cnpj.isBlank());
        response.put("terms_accepted", user.termsAccepted);
        response.put("privacy_accepted", user.privacyAccepted);
        return response;
    }

    // ===== Upgrade de role (autoatendimento) =====

    public Map<String, Object> upgradeRole(User user, Role targetRole) {
        if (user.hasRole(targetRole)) {
            return Map.of("ok", true, "message", "Role already assigned",
                    "roles", user.roles.stream().map(Enum::name).toList());
        }
        if (targetRole == Role.ADMIN) {
            throw ApiException.forbidden("A função ADMIN requer aprovação de um administrador");
        }
        boolean kycApproved = "approved".equals(user.kycStatus);
        boolean hasCnpj = user.cnpj != null && !user.cnpj.isBlank();

        switch (targetRole) {
            case SPONSOR -> {
                if (!kycApproved) {
                    throw ApiException.badRequest(
                            "KYC verification required to become a SPONSOR. Please submit your KYC data first.");
                }
            }
            case AUTHOR -> {
                if (!kycApproved) {
                    throw ApiException.badRequest("KYC verification required to become an AUTHOR.");
                }
                if (!user.termsAccepted) {
                    throw ApiException.badRequest(
                            "Você deve aceitar os termos de serviço para se tornar um autor.");
                }
            }
            case PARTNER -> {
                if (!kycApproved) {
                    throw ApiException.badRequest("KYC verification required to become a PARTNER.");
                }
                if (!hasCnpj) {
                    throw ApiException.badRequest(
                            "CNPJ is required to become a PARTNER. Please update your KYC with company information.");
                }
            }
            default -> {
            }
        }
        user.roles = new ArrayList<>(user.roles);
        user.roles.add(targetRole);
        userRepository.save(user);
        log.info("Upgrade de papel (autoatendimento) id={} novoPapel={}", user.id, targetRole);

        return Map.of("ok", true,
                "message", "Successfully upgraded to " + targetRole.name(),
                "roles", user.roles.stream().map(Enum::name).toList());
    }

    /**
     * Adiciona um role a um usuario existente.
     * Correcao de seguranca: o Python deixava este endpoint SEM autenticacao
     * (qualquer um podia virar ADMIN); aqui exige role ADMIN. Para criar o
     * primeiro admin, insira direto no Postgres:
     * INSERT INTO user_roles (user_id, role) VALUES ('&lt;id&gt;', 'ADMIN');
     */
    public Map<String, Object> promoteUser(User adminUser, String email, Role role) {
        if (!adminUser.hasRole(Role.ADMIN)) {
            throw ApiException.forbidden("Acesso de administrador necessário");
        }
        User target = userRepository.findByEmail(email)
                .orElseThrow(() -> ApiException.notFound("Usuário não encontrado"));
        if (!target.hasRole(role)) {
            target.roles = new ArrayList<>(target.roles);
            target.roles.add(role);
            userRepository.save(target);
            log.info("Admin {} promoveu usuário {} ao papel {}", adminUser.id, target.id, role);
        }
        return Map.of("ok", true, "roles", target.roles.stream().map(Enum::name).toList());
    }

    // ===== Sponsors =====

    public Map<String, Object> setSponsorPreferences(User user, Map<String, Object> preferences) {
        if (!user.hasRole(Role.SPONSOR)) {
            throw ApiException.forbidden("Apenas patrocinadores podem definir preferências");
        }
        user.sponsorPreferences = preferences;
        userRepository.save(user);
        return Map.of("ok", true, "message", "Preferences updated");
    }

    @SuppressWarnings("unchecked")
    private Map<String, Object> toMap(Object entity) {
        return objectMapper.convertValue(entity, Map.class);
    }

    public Map<String, Object> getSponsorDashboard(User user) {
        List<Pledge> pledges = pledgeRepository.findByUserId(user.id).stream()
                .sorted((a, b) -> b.createdAt.compareTo(a.createdAt))
                .toList();

        long totalDonated = pledges.stream()
                .filter(p -> "PAID".equals(p.status)).mapToLong(p -> p.valorBrl).sum();
        long totalPledges = pledges.stream().filter(p -> "PAID".equals(p.status)).count();
        long pendingPledges = pledges.stream().filter(p -> "PENDING".equals(p.status)).count();

        List<Map<String, Object>> enriched = new ArrayList<>();
        for (Pledge pledge : pledges.stream().limit(20).toList()) {
            Campaign campaign = campaignRepository.findById(pledge.campaignId).orElse(null);
            if (campaign == null) {
                continue;
            }
            Work work = workRepository.findById(campaign.workId).orElse(null);
            Map<String, Object> doc = toMap(pledge);
            doc.put("campaign", toMap(campaign));
            doc.put("work", work == null ? null : toMap(work));
            enriched.add(doc);
        }

        Map<String, Object> stats = new LinkedHashMap<>();
        stats.put("total_donated_brl", totalDonated);
        stats.put("total_pledges", totalPledges);
        stats.put("pending_pledges", pendingPledges);
        stats.put("reputation_level", user.reputationLevel);
        stats.put("campaigns_funded", user.campaignsFunded);

        Map<String, Object> response = new LinkedHashMap<>();
        response.put("stats", stats);
        response.put("recent_donations", enriched);
        response.put("preferences", user.sponsorPreferences == null ? Map.of() : user.sponsorPreferences);
        return response;
    }

    // ===== Planos =====

    public Map<String, Object> getPlansInfo() {
        Map<String, Object> free = new LinkedHashMap<>();
        free.put("name", "Grátis");
        free.put("price_brl", 0);
        free.put("platform_fee_percent", PlatformPlans.PLATFORM_FEE_FREE_PLAN);
        free.put("limits", PlatformPlans.FREE_PLAN_LIMITS);
        free.put("features", List.of(
                "Criar até 3 campanhas",
                "Até 5 demos por obra",
                "Receber doações",
                "Chat com apoiadores"));

        Map<String, Object> premium = new LinkedHashMap<>();
        premium.put("name", "Premium");
        premium.put("prices", PlatformPlans.AUTHOR_PLAN_PRICES);
        premium.put("platform_fee_percent", PlatformPlans.PLATFORM_FEE_PREMIUM_PLAN);
        premium.put("features", List.of(
                "Sem taxa sobre doações",
                "Campanhas ilimitadas",
                "Demos ilimitados",
                "Recursos CNPJ desbloqueados",
                "Relatórios avançados",
                "Suporte prioritário"));

        return Map.of("plans", Map.of("free", free, "premium", premium));
    }

    public Map<String, Object> getMyPlan(User user) {
        String planType = user.planType == null ? "free" : user.planType;
        List<String> workIds = workRepository.findByAuthorId(user.id).stream()
                .map(w -> w.id).toList();
        long campaignsCount = workIds.isEmpty() ? 0 : campaignRepository.countByWorkIdIn(workIds);

        Map<String, Object> usage = new LinkedHashMap<>();
        usage.put("campaigns_count", campaignsCount);
        usage.put("campaigns_limit", "premium".equals(planType)
                ? null : PlatformPlans.FREE_PLAN_LIMITS.get("max_campaigns"));

        Map<String, Object> response = new LinkedHashMap<>();
        response.put("plan_type", planType);
        response.put("plan_expires_at", user.planExpiresAt == null ? null : user.planExpiresAt.toString());
        response.put("platform_fee_percent", "premium".equals(planType)
                ? PlatformPlans.PLATFORM_FEE_PREMIUM_PLAN
                : PlatformPlans.PLATFORM_FEE_FREE_PLAN);
        response.put("usage", usage);
        response.put("can_upgrade", "free".equals(planType));
        response.put("cnpj_features_available", "premium".equals(planType));
        return response;
    }

    public Map<String, Object> createPlanUpgradeCheckout(User user, String planPeriod) {
        Long priceBrl = PlatformPlans.AUTHOR_PLAN_PRICES.get(planPeriod);
        if (priceBrl == null) {
            throw ApiException.badRequest("Período de plano inválido. Use 'monthly' ou 'annual'");
        }
        try {
            String periodLabel = planPeriod.substring(0, 1).toUpperCase() + planPeriod.substring(1);
            Session session = Session.create(SessionCreateParams.builder()
                    .addPaymentMethodType(SessionCreateParams.PaymentMethodType.CARD)
                    .addLineItem(SessionCreateParams.LineItem.builder()
                            .setQuantity(1L)
                            .setPriceData(SessionCreateParams.LineItem.PriceData.builder()
                                    .setCurrency("brl")
                                    .setUnitAmount(priceBrl)
                                    .setRecurring(SessionCreateParams.LineItem.PriceData.Recurring.builder()
                                            .setInterval("monthly".equals(planPeriod)
                                                    ? SessionCreateParams.LineItem.PriceData.Recurring.Interval.MONTH
                                                    : SessionCreateParams.LineItem.PriceData.Recurring.Interval.YEAR)
                                            .build())
                                    .setProductData(SessionCreateParams.LineItem.PriceData.ProductData.builder()
                                            .setName("Mecenas Premium - " + periodLabel)
                                            .setDescription("Sem taxas sobre doações + recursos ilimitados")
                                            .build())
                                    .build())
                            .build())
                    .setMode(SessionCreateParams.Mode.SUBSCRIPTION)
                    .setSuccessUrl(appBaseUrl + "/author/dashboard?plan_upgraded=1")
                    .setCancelUrl(appBaseUrl + "/author/dashboard?plan_upgrade_canceled=1")
                    .putMetadata("user_id", user.id)
                    .putMetadata("plan_period", planPeriod)
                    .putMetadata("upgrade_type", "author_premium")
                    .build());

            log.info("Checkout de upgrade de plano criado usuário={} período={} preço={}c session={}",
                    user.id, planPeriod, priceBrl, session.getId());
            Map<String, Object> response = new LinkedHashMap<>();
            response.put("url", session.getUrl());
            response.put("price_brl", priceBrl);
            response.put("plan_period", planPeriod);
            return response;
        } catch (StripeException e) {
            log.error("Stripe error: {}", e.getMessage());
            throw new ApiException(HttpStatus.INTERNAL_SERVER_ERROR, "Erro ao processar pagamento");
        }
    }
}
