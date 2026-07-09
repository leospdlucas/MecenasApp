package com.mecenas.service;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.mecenas.common.ApiException;
import com.mecenas.domain.Campaign;
import com.mecenas.domain.Role;
import com.mecenas.domain.Sponsorship;
import com.mecenas.domain.SponsorshipPayment;
import com.mecenas.domain.SponsorshipStatus;
import com.mecenas.domain.SponsorshipTier;
import com.mecenas.domain.User;
import com.mecenas.domain.Work;
import com.mecenas.repository.CampaignRepository;
import com.mecenas.repository.PledgeRepository;
import com.mecenas.repository.SponsorshipPaymentRepository;
import com.mecenas.repository.SponsorshipRepository;
import com.mecenas.repository.SponsorshipTierRepository;
import com.mecenas.repository.UserRepository;
import com.mecenas.repository.WorkRepository;
import com.stripe.exception.SignatureVerificationException;
import com.stripe.exception.StripeException;
import com.stripe.model.Customer;
import com.stripe.model.Price;
import com.stripe.model.Subscription;
import com.stripe.model.checkout.Session;
import com.stripe.net.Webhook;
import com.stripe.param.CustomerCreateParams;
import com.stripe.param.PriceCreateParams;
import com.stripe.param.SubscriptionUpdateParams;
import com.stripe.param.checkout.SessionCreateParams;
import java.time.Duration;
import java.time.Instant;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.http.HttpStatus;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

/** Porte de routes/sponsorships.py: Padrinho do Artista (assinaturas mensais Stripe). */
@Service
@Transactional
public class SponsorshipService {

    private static final Logger log = LoggerFactory.getLogger(SponsorshipService.class);

    private final SponsorshipTierRepository tierRepository;
    private final SponsorshipRepository sponsorshipRepository;
    private final SponsorshipPaymentRepository paymentRepository;
    private final UserRepository userRepository;
    private final CampaignRepository campaignRepository;
    private final WorkRepository workRepository;
    private final PledgeRepository pledgeRepository;
    private final NotificationService notificationService;
    private final ReferralService referralService;
    private final ObjectMapper objectMapper;
    private final String webhookSecret;

    /**
     * Modo DEV (mecenas.stripe.dev-mode): simula o fluxo de subscription
     * (price/subscription IDs fake, ativacao imediata) para validar a UI sem
     * uma conta Stripe real. Deve ficar false em producao.
     */
    private final boolean stripeDevMode;

    public SponsorshipService(SponsorshipTierRepository tierRepository,
                              SponsorshipRepository sponsorshipRepository,
                              SponsorshipPaymentRepository paymentRepository,
                              UserRepository userRepository,
                              CampaignRepository campaignRepository,
                              WorkRepository workRepository,
                              PledgeRepository pledgeRepository,
                              NotificationService notificationService,
                              ReferralService referralService,
                              ObjectMapper objectMapper,
                              @Value("${mecenas.stripe.dev-mode:false}") boolean stripeDevMode,
                              @Value("${mecenas.stripe.webhook-secret}") String webhookSecret) {
        this.tierRepository = tierRepository;
        this.sponsorshipRepository = sponsorshipRepository;
        this.paymentRepository = paymentRepository;
        this.userRepository = userRepository;
        this.campaignRepository = campaignRepository;
        this.workRepository = workRepository;
        this.pledgeRepository = pledgeRepository;
        this.notificationService = notificationService;
        this.referralService = referralService;
        this.objectMapper = objectMapper;
        this.webhookSecret = webhookSecret;
        this.stripeDevMode = stripeDevMode;
    }

    // ===== Tiers (autor) =====

    public SponsorshipTier createTier(User user, String name, long priceBrlMonthly,
                                      String description, List<String> perks, int sortOrder) {
        if (!user.hasRole(Role.AUTHOR)) {
            throw ApiException.forbidden("Apenas autores podem criar tiers");
        }
        if (priceBrlMonthly < 500) {
            throw ApiException.badRequest("Valor mínimo do tier é R$ 5,00 (500 centavos)");
        }
        if (name == null || name.strip().isEmpty()
                || description == null || description.strip().isEmpty()) {
            throw ApiException.badRequest("Nome e descrição são obrigatórios");
        }

        SponsorshipTier tier = new SponsorshipTier();
        tier.authorId = user.id;
        tier.name = name.strip();
        tier.priceBrlMonthly = priceBrlMonthly;
        tier.description = description.strip();
        tier.perks = perks == null ? new ArrayList<>() : new ArrayList<>(perks);
        tier.sortOrder = sortOrder;

        if (stripeDevMode) {
            tier.stripePriceId = "price_dev_" + tier.id.substring(0, 12);
        } else {
            try {
                Price price = Price.create(PriceCreateParams.builder()
                        .setUnitAmount(priceBrlMonthly)
                        .setCurrency("brl")
                        .setRecurring(PriceCreateParams.Recurring.builder()
                                .setInterval(PriceCreateParams.Recurring.Interval.MONTH)
                                .build())
                        .setProductData(PriceCreateParams.ProductData.builder()
                                .setName("Patronagem: " + tier.name)
                                .build())
                        .putMetadata("tier_id", tier.id)
                        .putMetadata("author_id", user.id)
                        .build());
                tier.stripePriceId = price.getId();
            } catch (StripeException e) {
                log.error("Stripe Price.create failed: {}", e.getMessage());
                throw new ApiException(HttpStatus.BAD_GATEWAY, "Erro ao criar tier no Stripe");
            }
        }
        tierRepository.save(tier);
        log.info("Tier de patronagem criado id={} autor={} preço={}c/mês stripePrice={}",
                tier.id, user.id, priceBrlMonthly, tier.stripePriceId);
        return tier;
    }

    public List<SponsorshipTier> listAuthorTiers(String authorId) {
        return tierRepository.findByAuthorIdAndIsActiveIsTrueOrderBySortOrderAscPriceBrlMonthlyAsc(authorId);
    }

    public Map<String, Object> editTier(User user, String tierId, String name, String description,
                                        List<String> perks, Boolean isActive, Integer sortOrder) {
        SponsorshipTier tier = tierRepository.findById(tierId)
                .orElseThrow(() -> ApiException.notFound("Tier não encontrado"));
        if (!tier.authorId.equals(user.id)) {
            throw ApiException.forbidden("Apenas o autor pode editar");
        }
        List<String> updatedFields = new ArrayList<>();
        if (name != null) {
            tier.name = name;
            updatedFields.add("name");
        }
        if (description != null) {
            tier.description = description;
            updatedFields.add("description");
        }
        if (perks != null) {
            tier.perks = new ArrayList<>(perks);
            updatedFields.add("perks");
        }
        if (isActive != null) {
            tier.isActive = isActive;
            updatedFields.add("is_active");
        }
        if (sortOrder != null) {
            tier.sortOrder = sortOrder;
            updatedFields.add("sort_order");
        }
        if (updatedFields.isEmpty()) {
            return Map.of("ok", true);
        }
        tierRepository.save(tier);
        return Map.of("ok", true, "updated_fields", updatedFields);
    }

    /** Desativa o tier (preserva historico) e cancela as patronagens ativas dele. */
    public Map<String, Object> deactivateTier(User user, String tierId) {
        SponsorshipTier tier = tierRepository.findById(tierId)
                .orElseThrow(() -> ApiException.notFound("Tier não encontrado"));
        if (!tier.authorId.equals(user.id)) {
            throw ApiException.forbidden("Apenas o autor pode desativar");
        }
        tier.isActive = false;
        tierRepository.save(tier);

        int canceled = 0;
        for (Sponsorship sub : sponsorshipRepository
                .findByTierIdAndStatus(tierId, SponsorshipStatus.ACTIVE)) {
            if (sub.stripeSubscriptionId != null && !stripeDevMode) {
                try {
                    Subscription.retrieve(sub.stripeSubscriptionId)
                            .update(SubscriptionUpdateParams.builder()
                                    .setCancelAtPeriodEnd(true)
                                    .build());
                } catch (StripeException e) {
                    log.error("Stripe cancel on tier deactivation failed: {}", e.getMessage());
                }
            }
            sub.status = SponsorshipStatus.CANCELED;
            sub.canceledAt = Instant.now();
            sponsorshipRepository.save(sub);
            canceled++;
        }
        // Regra: desativar o tier cancela as patronagens ativas que dependem dele.
        log.info("Tier {} desativado por autor={}; {} patronagem(ns) cancelada(s)",
                tierId, user.id, canceled);
        return Map.of("ok", true, "canceled_sponsorships", canceled);
    }

    // ===== Checkout =====

    private String getOrCreateStripeCustomer(User user) {
        User fresh = userRepository.findById(user.id).orElse(user);
        if (fresh.stripeCustomerId != null && !fresh.stripeCustomerId.isBlank()) {
            return fresh.stripeCustomerId;
        }
        String customerId;
        if (stripeDevMode) {
            customerId = "cus_dev_" + user.id.substring(0, 12);
        } else {
            try {
                Customer customer = Customer.create(CustomerCreateParams.builder()
                        .setEmail(user.email)
                        .setName(fresh.fullName)
                        .putMetadata("user_id", user.id)
                        .build());
                customerId = customer.getId();
            } catch (StripeException e) {
                log.error("Stripe Customer.create failed: {}", e.getMessage());
                throw new ApiException(HttpStatus.BAD_GATEWAY, "Erro ao criar cliente no Stripe");
            }
        }
        fresh.stripeCustomerId = customerId;
        userRepository.save(fresh);
        return customerId;
    }

    private SponsorshipTier validateCheckout(User user, String tierId, String campaignId) {
        SponsorshipTier tier = tierRepository.findByIdAndIsActiveIsTrue(tierId)
                .orElseThrow(() -> ApiException.notFound("Tier não encontrado"));
        if (tier.stripePriceId == null || tier.stripePriceId.isBlank()) {
            throw ApiException.badRequest("Tier sem preço no Stripe");
        }
        if (tier.authorId.equals(user.id)) {
            throw ApiException.badRequest("Você não pode patrocinar a si mesmo");
        }
        if (campaignId != null && !campaignId.isBlank()) {
            Campaign campaign = campaignRepository.findById(campaignId)
                    .orElseThrow(() -> ApiException.notFound("Campanha não encontrada"));
            Work work = workRepository.findById(campaign.workId).orElse(null);
            if (work == null || !work.authorId.equals(tier.authorId)) {
                throw ApiException.badRequest("Campanha não pertence a este autor");
            }
        }
        return tier;
    }

    public Map<String, Object> createCheckout(User user, String tierId, String campaignId,
                                              String originUrl) {
        SponsorshipTier tier = validateCheckout(user, tierId, campaignId);
        String customerId = getOrCreateStripeCustomer(user);

        Sponsorship sponsorship = new Sponsorship();
        sponsorship.sponsorId = user.id;
        sponsorship.authorId = tier.authorId;
        sponsorship.tierId = tier.id;
        sponsorship.campaignId = campaignId;
        sponsorship.amountBrlMonthly = tier.priceBrlMonthly;
        sponsorship.stripeCustomerId = customerId;
        sponsorship.status = SponsorshipStatus.INCOMPLETE;
        sponsorshipRepository.save(sponsorship);

        String origin = originUrl.replaceAll("/+$", "");
        String successUrl = origin + "/dashboard/sponsorships?status=success&sid=" + sponsorship.id;
        String cancelUrl = origin + "/dashboard/sponsorships?status=cancel";

        if (stripeDevMode) {
            return activateSponsorshipDevMode(sponsorship, tier, user, successUrl);
        }

        try {
            Session session = Session.create(SessionCreateParams.builder()
                    .setMode(SessionCreateParams.Mode.SUBSCRIPTION)
                    .setCustomer(customerId)
                    .addLineItem(SessionCreateParams.LineItem.builder()
                            .setPrice(tier.stripePriceId)
                            .setQuantity(1L)
                            .build())
                    .setSuccessUrl(successUrl)
                    .setCancelUrl(cancelUrl)
                    .putMetadata("sponsorship_id", sponsorship.id)
                    .putMetadata("sponsor_id", user.id)
                    .putMetadata("author_id", tier.authorId)
                    .putMetadata("tier_id", tier.id)
                    .putMetadata("campaign_id", campaignId == null ? "" : campaignId)
                    .build());
            sponsorship.stripeCheckoutSessionId = session.getId();
            sponsorshipRepository.save(sponsorship);
            log.info("Checkout de patronagem criado sponsorship={} sponsor={} autor={} tier={} session={}",
                    sponsorship.id, user.id, tier.authorId, tier.id, session.getId());

            Map<String, Object> response = new LinkedHashMap<>();
            response.put("url", session.getUrl());
            response.put("session_id", session.getId());
            response.put("sponsorship_id", sponsorship.id);
            return response;
        } catch (StripeException e) {
            log.error("Falha ao criar checkout de patronagem sponsorship={}: {}",
                    sponsorship.id, e.getMessage());
            throw new ApiException(HttpStatus.BAD_GATEWAY, "Erro ao criar checkout no Stripe");
        }
    }

    /** Em modo dev: ativa imediatamente, notifica autor e converte referral. */
    private Map<String, Object> activateSponsorshipDevMode(Sponsorship sponsorship,
                                                           SponsorshipTier tier, User user,
                                                           String successUrl) {
        sponsorship.stripeSubscriptionId = "sub_dev_" + sponsorship.id.substring(0, 12);
        sponsorship.status = SponsorshipStatus.ACTIVE;
        sponsorship.currentPeriodEnd = Instant.now().plus(Duration.ofDays(30));
        sponsorshipRepository.save(sponsorship);
        log.info("[DEV MODE] Patronagem ativada sem Stripe real sponsorship={} sponsor={} autor={}",
                sponsorship.id, user.id, tier.authorId);

        String sponsorName = user.fullName != null && !user.fullName.isBlank() ? user.fullName
                : user.name != null && !user.name.isBlank() ? user.name
                : user.email.split("@")[0];

        notificationService.createNotification(tier.authorId, "new_sponsor",
                "Novo padrinho! 🎉",
                sponsorName + " começou a apoiar você mensalmente",
                "/dashboard/my-patrons",
                Map.of("sponsorship_id", sponsorship.id));

        tryConvertReferralOnSponsorship(user.id, sponsorship.id, tier.priceBrlMonthly);

        Map<String, Object> response = new LinkedHashMap<>();
        response.put("url", successUrl + "&dev=1");
        response.put("session_id", sponsorship.stripeSubscriptionId);
        response.put("sponsorship_id", sponsorship.id);
        response.put("dev_mode", true);
        return response;
    }

    /** Converte referral se for a 1a "doacao" do sponsor. */
    private void tryConvertReferralOnSponsorship(String userId, String sponsorshipId, long amount) {
        try {
            long priorPaid = pledgeRepository.findByUserIdAndStatus(userId, "PAID").size();
            long priorSponsor = sponsorshipRepository
                    .countBySponsorIdAndStatus(userId, SponsorshipStatus.ACTIVE);
            if (priorPaid == 0 && priorSponsor == 1) {
                referralService.convertReferralOnFirstDonation(userId,
                        "sponsorship:" + sponsorshipId, amount);
            }
        } catch (Exception e) {
            log.warn("Falha ao converter referral na patronagem: {}", e.getMessage());
        }
    }

    // ===== Gestao =====

    @SuppressWarnings("unchecked")
    private Map<String, Object> toMap(Object entity) {
        return objectMapper.convertValue(entity, Map.class);
    }

    public List<Map<String, Object>> listMySponsorships(User user) {
        List<Map<String, Object>> result = new ArrayList<>();
        for (Sponsorship s : sponsorshipRepository.findBySponsorIdOrderByStartedAtDesc(user.id)) {
            Map<String, Object> doc = toMap(s);
            SponsorshipTier tier = tierRepository.findById(s.tierId).orElse(null);
            doc.put("tier", tier == null ? null
                    : Map.of("name", tier.name, "perks", tier.perks));
            User author = userRepository.findById(s.authorId).orElse(null);
            if (author != null) {
                Map<String, Object> authorMap = new HashMap<>();
                authorMap.put("name", author.name);
                authorMap.put("email", author.email);
                authorMap.put("handle", author.handle);
                authorMap.put("avatar_url", author.avatarUrl);
                doc.put("author", authorMap);
            } else {
                doc.put("author", null);
            }
            result.add(doc);
        }
        return result;
    }

    public Map<String, Object> cancelSponsorship(User user, String sponsorshipId) {
        Sponsorship s = sponsorshipRepository.findById(sponsorshipId)
                .orElseThrow(() -> ApiException.notFound("Patronagem não encontrada"));
        if (!s.sponsorId.equals(user.id)) {
            throw ApiException.forbidden("Apenas o padrinho pode cancelar");
        }
        if (s.status == SponsorshipStatus.CANCELED) {
            return Map.of("ok", true, "message", "Já cancelada");
        }
        if (s.stripeSubscriptionId != null && !stripeDevMode) {
            try {
                Subscription.retrieve(s.stripeSubscriptionId)
                        .update(SubscriptionUpdateParams.builder()
                                .setCancelAtPeriodEnd(true)
                                .build());
            } catch (StripeException e) {
                log.error("Stripe cancel failed: {}", e.getMessage());
            }
        }
        s.status = SponsorshipStatus.CANCELED;
        s.canceledAt = Instant.now();
        sponsorshipRepository.save(s);
        log.info("Patronagem cancelada sponsorship={} sponsor={} autor={} (vale até fim do ciclo)",
                s.id, s.sponsorId, s.authorId);
        return Map.of("ok", true, "message", "Patronagem cancelada (válida até o fim do ciclo)");
    }

    public List<Map<String, Object>> listMyPatrons(User user) {
        if (!user.hasRole(Role.AUTHOR)) {
            throw ApiException.forbidden("Apenas autores podem ver padrinhos");
        }
        List<Map<String, Object>> result = new ArrayList<>();
        for (Sponsorship s : sponsorshipRepository.findByAuthorIdAndStatusInOrderByStartedAtDesc(
                user.id, List.of(SponsorshipStatus.ACTIVE, SponsorshipStatus.PAST_DUE))) {
            Map<String, Object> doc = toMap(s);
            User sponsor = userRepository.findById(s.sponsorId).orElse(null);
            if (sponsor != null) {
                Map<String, Object> sponsorMap = new HashMap<>();
                sponsorMap.put("name", sponsor.name);
                sponsorMap.put("email", sponsor.email);
                sponsorMap.put("handle", sponsor.handle);
                sponsorMap.put("avatar_url", sponsor.avatarUrl);
                sponsorMap.put("reputation_level", sponsor.reputationLevel);
                doc.put("sponsor", sponsorMap);
            } else {
                doc.put("sponsor", null);
            }
            SponsorshipTier tier = tierRepository.findById(s.tierId).orElse(null);
            doc.put("tier", tier == null ? null : Map.of("name", tier.name));
            result.add(doc);
        }
        return result;
    }

    public Map<String, Object> myStats(User user) {
        if (!user.hasRole(Role.AUTHOR)) {
            throw ApiException.forbidden("Apenas autores");
        }
        List<Sponsorship> active = sponsorshipRepository
                .findByAuthorIdAndStatus(user.id, SponsorshipStatus.ACTIVE);
        long mrr = active.stream().mapToLong(s -> s.amountBrlMonthly).sum();
        long total = paymentRepository.sumPaidByAuthor(user.id);

        Map<String, Object> response = new LinkedHashMap<>();
        response.put("active_patrons", active.size());
        response.put("mrr_brl", mrr);
        response.put("total_received_brl", total);
        response.put("annual_run_rate_brl", mrr * 12);
        return response;
    }

    // ===== Webhook (ciclo de vida das subscriptions) =====

    /**
     * A assinatura Stripe-Signature e SEMPRE verificada; sem
     * STRIPE_WEBHOOK_SECRET o webhook e rejeitado (fail-closed).
     */
    public Map<String, Object> handleWebhook(String payload, String signatureHeader) {
        if (webhookSecret == null || webhookSecret.isBlank()) {
            log.error("STRIPE_WEBHOOK_SECRET não configurada; webhook de assinatura rejeitado");
            throw new ApiException(HttpStatus.SERVICE_UNAVAILABLE, "Webhook não configurado");
        }
        try {
            Webhook.constructEvent(payload, signatureHeader, webhookSecret);
        } catch (SignatureVerificationException e) {
            throw ApiException.badRequest("Assinatura do webhook inválida");
        }

        JsonNode root;
        try {
            root = objectMapper.readTree(payload);
        } catch (Exception e) {
            throw ApiException.badRequest("Payload inválido");
        }
        String eventType = root.path("type").asText();
        JsonNode obj = root.path("data").path("object");
        log.info("Webhook Stripe assinatura recebido evento={}", eventType);

        switch (eventType) {
            case "checkout.session.completed" -> {
                if ("subscription".equals(obj.path("mode").asText())) {
                    String subscriptionId = obj.path("subscription").asText(null);
                    String sponsorshipId = obj.path("metadata").path("sponsorship_id").asText(null);
                    if (subscriptionId != null) {
                        try {
                            Subscription subscription = Subscription.retrieve(subscriptionId);
                            handleSubscriptionCreated(sponsorshipId, subscription);
                        } catch (StripeException e) {
                            log.error("failed retrieving subscription {}: {}", subscriptionId,
                                    e.getMessage());
                        }
                    }
                }
            }
            case "invoice.paid" -> handleInvoicePaid(obj);
            case "customer.subscription.deleted" -> handleSubscriptionCanceled(obj);
            case "customer.subscription.updated" -> {
                if ("canceled".equals(obj.path("status").asText())) {
                    handleSubscriptionCanceled(obj);
                }
            }
            default -> {
            }
        }
        return Map.of("ok", true);
    }

    private void handleSubscriptionCreated(String sponsorshipId, Subscription subscription) {
        if (sponsorshipId == null || sponsorshipId.isBlank()) {
            return;
        }
        Sponsorship s = sponsorshipRepository.findById(sponsorshipId).orElse(null);
        if (s == null) {
            log.warn("sponsorship {} not found in webhook", sponsorshipId);
            return;
        }
        if (s.status == SponsorshipStatus.ACTIVE) {
            log.info("Patronagem {} já ativa; reentrega ignorada (idempotência)", sponsorshipId);
            return;
        }
        s.status = SponsorshipStatus.ACTIVE;
        s.stripeSubscriptionId = subscription.getId();
        if (subscription.getCurrentPeriodEnd() != null) {
            s.currentPeriodEnd = Instant.ofEpochSecond(subscription.getCurrentPeriodEnd());
        }
        sponsorshipRepository.save(s);
        log.info("Patronagem ATIVADA sponsorship={} sponsor={} autor={} subscription={}",
                s.id, s.sponsorId, s.authorId, subscription.getId());

        User sponsor = userRepository.findById(s.sponsorId).orElse(null);
        String sponsorName = sponsor != null && sponsor.name != null && !sponsor.name.isBlank()
                ? sponsor.name : "Um apoiador";
        notificationService.createNotification(s.authorId, "new_sponsor",
                "Novo padrinho! 🎉",
                sponsorName + " começou a apoiar você mensalmente",
                "/dashboard/my-patrons",
                Map.of("sponsorship_id", sponsorshipId));
    }

    private void handleInvoicePaid(JsonNode invoice) {
        String subscriptionId = invoice.path("subscription").asText(null);
        if (subscriptionId == null) {
            return;
        }
        Sponsorship s = sponsorshipRepository.findByStripeSubscriptionId(subscriptionId).orElse(null);
        if (s == null) {
            return;
        }
        String invoiceId = invoice.path("id").asText(null);
        // Sem invoice id nao ha como deduplicar; um evento malformado/replay
        // criaria pagamento duplicado. Recusamos em vez de registrar.
        if (invoiceId == null || invoiceId.isBlank()) {
            log.warn("invoice.paid sem id para sponsorship {}; ignorado", s.id);
            return;
        }
        // idempotencia: nao duplicar pagamento
        boolean alreadyRecorded = paymentRepository
                .findBySponsorshipIdOrderByPaidAtDesc(s.id).stream()
                .anyMatch(p -> invoiceId.equals(p.stripeInvoiceId));
        if (alreadyRecorded) {
            return;
        }
        long amount = invoice.path("amount_paid").asLong(0);

        SponsorshipPayment payment = new SponsorshipPayment();
        payment.sponsorshipId = s.id;
        payment.sponsorId = s.sponsorId;
        payment.authorId = s.authorId;
        payment.amountBrl = amount;
        payment.stripeInvoiceId = invoiceId;
        paymentRepository.save(payment);

        sponsorshipRepository.incrementTotalPaid(s.id, amount);
        log.info("Pagamento mensal de patronagem registrado sponsorship={} autor={} valor={}c invoice={}",
                s.id, s.authorId, amount, invoiceId);
    }

    private void handleSubscriptionCanceled(JsonNode subscription) {
        String subId = subscription.path("id").asText(null);
        if (subId == null) {
            return;
        }
        sponsorshipRepository.findByStripeSubscriptionId(subId).ifPresent(s -> {
            s.status = SponsorshipStatus.CANCELED;
            s.canceledAt = Instant.now();
            sponsorshipRepository.save(s);
            log.info("Patronagem cancelada via webhook sponsorship={} subscription={}", s.id, subId);
        });
    }
}
