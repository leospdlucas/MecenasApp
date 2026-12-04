package com.mecenas.service;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.mecenas.common.ApiException;
import com.mecenas.common.TextSearch;
import com.mecenas.domain.Categories;
import com.mecenas.domain.Campaign;
import com.mecenas.domain.CampaignStatus;
import com.mecenas.domain.PerkTier;
import com.mecenas.domain.PlatformPlans;
import com.mecenas.domain.Pledge;
import com.mecenas.domain.Role;
import com.mecenas.domain.User;
import com.mecenas.domain.Work;
import com.mecenas.payments.PixCharge;
import com.mecenas.payments.PixChargeRequest;
import com.mecenas.payments.PixGateway;
import com.mecenas.repository.CampaignRepository;
import com.mecenas.repository.PledgeRepository;
import com.mecenas.repository.UserRepository;
import com.mecenas.repository.WorkRepository;
import com.stripe.exception.SignatureVerificationException;
import com.stripe.exception.StripeException;
import com.stripe.model.Refund;
import com.stripe.model.checkout.Session;
import com.stripe.net.Webhook;
import com.stripe.param.RefundCreateParams;
import com.stripe.param.checkout.SessionCreateParams;
import java.time.Duration;
import java.time.Instant;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.LinkedHashMap;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Set;
import java.util.function.Function;
import java.util.stream.Collectors;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.http.HttpStatus;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

/** Porte de routes/campaigns.py: campanhas, doacoes (pledges), perks e webhook Stripe. */
@Service
@Transactional
public class CampaignService {

    private static final Logger log = LoggerFactory.getLogger(CampaignService.class);

    private final CampaignRepository campaignRepository;
    private final WorkRepository workRepository;
    private final PledgeRepository pledgeRepository;
    private final UserRepository userRepository;
    private final NotificationService notificationService;
    private final ReferralService referralService;
    private final PixGateway pixGateway;
    private final ObjectMapper objectMapper;
    private final String appBaseUrl;
    private final String webhookSecret;
    private final String asaasWebhookToken;

    public CampaignService(CampaignRepository campaignRepository,
                           WorkRepository workRepository,
                           PledgeRepository pledgeRepository,
                           UserRepository userRepository,
                           NotificationService notificationService,
                           ReferralService referralService,
                           PixGateway pixGateway,
                           ObjectMapper objectMapper,
                           @Value("${mecenas.app-base-url}") String appBaseUrl,
                           @Value("${mecenas.stripe.webhook-secret}") String webhookSecret,
                           @Value("${mecenas.asaas.webhook-token:}") String asaasWebhookToken) {
        this.campaignRepository = campaignRepository;
        this.workRepository = workRepository;
        this.pledgeRepository = pledgeRepository;
        this.userRepository = userRepository;
        this.notificationService = notificationService;
        this.referralService = referralService;
        this.pixGateway = pixGateway;
        this.objectMapper = objectMapper;
        this.appBaseUrl = appBaseUrl;
        this.webhookSecret = webhookSecret;
        this.asaasWebhookToken = asaasWebhookToken;
    }

    @SuppressWarnings("unchecked")
    private Map<String, Object> toMap(Object entity) {
        return objectMapper.convertValue(entity, Map.class);
    }

    /** Lista campanhas com a obra embutida (busca em lote, corrige o N+1 do Python). */
    public List<Map<String, Object>> listCampaigns(String status) {
        return listCampaigns(status, null, null, null);
    }

    /**
     * Vitrine de campanhas: filtro por status/categoria, busca textual (ignora
     * acento; título, tags, autor, categoria e descrição) e ordenação.
     * Ordenações: popular (padrão), relevance (padrão com busca), ending_soon,
     * almost_funded, newest.
     */
    public List<Map<String, Object>> listCampaigns(String status, String q, String categoria, String sort) {
        CampaignStatus filter = CampaignStatus.ACTIVE;
        if (status != null && !status.isBlank()) {
            try {
                filter = CampaignStatus.valueOf(status.toUpperCase(Locale.ROOT));
            } catch (IllegalArgumentException e) {
                return List.of();
            }
        }
        List<Campaign> campaigns = campaignRepository.findByStatus(filter);

        Set<String> workIds = campaigns.stream().map(c -> c.workId).collect(Collectors.toSet());
        Map<String, Work> worksById = workRepository.findAllById(workIds).stream()
                .collect(Collectors.toMap(w -> w.id, Function.identity()));
        Map<String, User> authorsById = userRepository.findAllById(worksById.values().stream()
                        .map(w -> w.authorId).filter(java.util.Objects::nonNull).collect(Collectors.toSet()))
                .stream().collect(Collectors.toMap(u -> u.id, Function.identity()));

        // Apoiadores por campanha em uma query só (evita N+1 na listagem).
        Set<String> campaignIds = campaigns.stream().map(c -> c.id).collect(Collectors.toSet());
        Map<String, Long> backersByCampaign = new java.util.HashMap<>();
        if (!campaignIds.isEmpty()) {
            for (Object[] row : pledgeRepository.countBackersByCampaignIds(campaignIds)) {
                backersByCampaign.put((String) row[0], (Long) row[1]);
            }
        }

        String cat = categoria == null || categoria.isBlank() ? null : categoria.toUpperCase(Locale.ROOT);
        List<String> tokens = TextSearch.tokens(q);
        String normalizedQuery = TextSearch.normalize(q);

        record Item(Campaign c, Work w, User author, long backers, int score) {
        }
        List<Item> items = new ArrayList<>();
        for (Campaign campaign : campaigns) {
            Work work = worksById.get(campaign.workId);
            if (work == null || (cat != null && !cat.equals(work.categoria))) {
                continue;
            }
            User author = authorsById.get(work.authorId);
            int score = 0;
            if (!tokens.isEmpty()) {
                score = WorkSearch.score(work, author, tokens, normalizedQuery);
                if (score == 0) {
                    continue;
                }
            }
            items.add(new Item(campaign, work, author, backersByCampaign.getOrDefault(campaign.id, 0L), score));
        }

        String order = sort == null || sort.isBlank() ? (tokens.isEmpty() ? "popular" : "relevance") : sort;
        Comparator<Item> byPopular = Comparator.comparingLong((Item i) -> -i.backers())
                .thenComparingLong(i -> -i.c().raisedBrl);
        Comparator<Item> comparator = switch (order) {
            case "relevance" -> Comparator.comparingInt((Item i) -> -i.score()).thenComparing(byPopular);
            case "ending_soon" -> Comparator.comparing((Item i) ->
                    i.c().deadlineAt == null ? java.time.Instant.MAX : i.c().deadlineAt);
            // Mais perto da meta primeiro; as que já bateram vão para o fim.
            case "almost_funded" -> Comparator.comparing((Item i) -> progress(i.c()) >= 1.0)
                    .thenComparingDouble(i -> -progress(i.c()));
            case "newest" -> Comparator.comparing((Item i) ->
                    i.c().createdAt == null ? java.time.Instant.EPOCH : i.c().createdAt, Comparator.reverseOrder());
            default -> byPopular;
        };
        items.sort(comparator);

        List<Map<String, Object>> result = new ArrayList<>();
        for (Item i : items) {
            Map<String, Object> doc = toMap(i.c());
            Map<String, Object> workDoc = toMap(i.w());
            if (i.author() != null) {
                workDoc.put("author", Map.of("id", i.author().id,
                        "name", i.author().name == null ? "" : i.author().name));
            }
            doc.put("work", workDoc);
            doc.put("backers_count", i.backers());
            result.add(doc);
        }
        return result;
    }

    private static double progress(Campaign c) {
        return c.metaBrl > 0 ? (double) c.raisedBrl / c.metaBrl : 0;
    }

    public Map<String, Object> getCampaign(String campaignId) {
        Campaign campaign = campaignRepository.findById(campaignId)
                .orElseThrow(() -> ApiException.notFound("Campanha não encontrada"));
        Map<String, Object> doc = toMap(campaign);
        workRepository.findById(campaign.workId).ifPresent(work -> doc.put("work", toMap(work)));
        doc.put("backers_count", pledgeRepository.countBackers(campaign.id));
        return doc;
    }

    public Map<String, Object> createCampaign(User user, String workId, long metaBrl,
                                              long minPledgeBrl, int deadlineDays) {
        com.mecenas.common.Guards.requireVerifiedEmail(user, "criar campanhas");
        Work work = workRepository.findById(workId)
                .orElseThrow(() -> ApiException.notFound("Obra não encontrada"));
        if (!work.authorId.equals(user.id)) {
            throw ApiException.forbidden("Esta não é a sua obra");
        }
        // Uma campanha em andamento por obra. Encerrada (FUNDED/FAILED) não reabre:
        // o artista abre uma nova campanha para a mesma obra.
        boolean emAndamento = campaignRepository.findByWorkId(workId).stream()
                .anyMatch(c -> c.status == CampaignStatus.ACTIVE || c.status == CampaignStatus.DRAFT);
        if (emAndamento) {
            throw ApiException.badRequest("Esta obra já tem uma campanha em andamento");
        }
        Campaign campaign = new Campaign();
        campaign.workId = workId;
        campaign.metaBrl = metaBrl;
        campaign.minPledgeBrl = minPledgeBrl;
        campaign.deadlineAt = Instant.now().plus(Duration.ofDays(deadlineDays));
        campaignRepository.save(campaign);
        log.info("Campanha criada id={} obra={} autor={} meta={}c prazo={}d",
                campaign.id, workId, user.id, metaBrl, deadlineDays);

        notificationService.notifyFollowersNewCampaign(user.id, work.titulo, work.id);

        return Map.of("id", campaign.id, "message", "Campaign created successfully");
    }

    /**
     * Prolonga o prazo de uma campanha ainda em andamento. Só o autor da obra
     * pode, só enquanto a campanha está ACTIVE (encerrada não reabre) e a nova
     * data tem de ser futura e posterior ao prazo atual (não dá para encurtar).
     */
    public Map<String, Object> extendDeadline(User user, String campaignId, Instant newDeadline) {
        Campaign campaign = campaignRepository.findById(campaignId)
                .orElseThrow(() -> ApiException.notFound("Campanha não encontrada"));
        Work work = workRepository.findById(campaign.workId)
                .orElseThrow(() -> ApiException.notFound("Obra não encontrada"));
        if (!work.authorId.equals(user.id)) {
            throw ApiException.forbidden("Esta não é a sua campanha");
        }
        if (campaign.status != CampaignStatus.ACTIVE) {
            throw ApiException.badRequest("Só é possível prolongar uma campanha em andamento");
        }
        if (newDeadline == null || !newDeadline.isAfter(Instant.now())) {
            throw ApiException.badRequest("A nova data precisa estar no futuro");
        }
        if (!newDeadline.isAfter(campaign.deadlineAt)) {
            throw ApiException.badRequest("A nova data precisa ser posterior ao prazo atual");
        }
        Instant anterior = campaign.deadlineAt;
        campaign.deadlineAt = newDeadline;
        campaignRepository.save(campaign);
        log.info("Campanha {} teve o prazo prolongado de {} para {} pelo autor {}",
                campaignId, anterior, newDeadline, user.id);
        return Map.of("ok", true, "campaign_id", campaignId,
                "deadline_at", newDeadline.toString());
    }

    public Map<String, Object> createPledgeCheckout(User user, String campaignId, long amountBrl) {
        Campaign campaign = campaignRepository.findById(campaignId)
                .orElseThrow(() -> ApiException.notFound("Campanha não encontrada"));
        if (amountBrl < campaign.minPledgeBrl) {
            throw ApiException.badRequest(String.format(Locale.US,
                    "Minimum pledge is R$ %.2f", campaign.minPledgeBrl / 100.0));
        }

        Work work = workRepository.findById(campaign.workId).orElse(null);
        String workTitle = work != null ? work.titulo : "Projeto Cultural";
        User author = work != null ? userRepository.findById(work.authorId).orElse(null) : null;
        String authorPlan = author != null ? author.planType : "free";

        int platformFeePercent = "premium".equals(authorPlan)
                ? PlatformPlans.PLATFORM_FEE_PREMIUM_PLAN
                : PlatformPlans.PLATFORM_FEE_FREE_PLAN;
        long platformFeeBrl = amountBrl * platformFeePercent / 100;
        long authorReceivesBrl = amountBrl - platformFeeBrl;

        // Pledge nasce PENDING; só vira PAID quando o webhook do Stripe confirmar.
        // Taxa da plataforma: 10% no plano free do autor, 0% no premium.
        Pledge pledge = new Pledge();
        pledge.campaignId = campaignId;
        pledge.userId = user.id;
        pledge.valorBrl = amountBrl;
        pledge.platformFeeBrl = platformFeeBrl;
        pledge.authorReceivesBrl = authorReceivesBrl;
        pledgeRepository.save(pledge);
        log.info("Pledge CARTÃO criado id={} campanha={} apoiador={} valor={}c taxa={}c ({}%)",
                pledge.id, campaignId, user.id, amountBrl, platformFeeBrl, platformFeePercent);

        try {
            SessionCreateParams params = SessionCreateParams.builder()
                    .addPaymentMethodType(SessionCreateParams.PaymentMethodType.CARD)
                    .addLineItem(SessionCreateParams.LineItem.builder()
                            .setQuantity(1L)
                            .setPriceData(SessionCreateParams.LineItem.PriceData.builder()
                                    .setCurrency("brl")
                                    .setUnitAmount(amountBrl)
                                    .setProductData(SessionCreateParams.LineItem.PriceData.ProductData.builder()
                                            .setName("Doação: " + workTitle)
                                            .setDescription(platformFeePercent > 0
                                                    ? "Taxa da plataforma: " + platformFeePercent + "%"
                                                    : "Sem taxa da plataforma")
                                            .build())
                                    .build())
                            .build())
                    .setMode(SessionCreateParams.Mode.PAYMENT)
                    .setSuccessUrl(appBaseUrl + "/works/" + campaign.workId + "?paid=1")
                    .setCancelUrl(appBaseUrl + "/works/" + campaign.workId + "?canceled=1")
                    .putMetadata("pledge_id", pledge.id)
                    .putMetadata("platform_fee_brl", String.valueOf(platformFeeBrl))
                    .putMetadata("author_receives_brl", String.valueOf(authorReceivesBrl))
                    .build();
            Session session = Session.create(params);

            pledge.stripeSessionId = session.getId();
            pledgeRepository.save(pledge);
            log.info("Checkout Stripe criado pledge={} session={}", pledge.id, session.getId());

            Map<String, Object> response = new LinkedHashMap<>();
            response.put("url", session.getUrl());
            response.put("platform_fee_percent", platformFeePercent);
            response.put("platform_fee_brl", platformFeeBrl);
            response.put("author_receives_brl", authorReceivesBrl);
            return response;
        } catch (StripeException e) {
            log.error("Falha ao criar checkout Stripe pledge={}: {}", pledge.id, e.getMessage());
            throw new ApiException(HttpStatus.INTERNAL_SERVER_ERROR, "Erro ao processar pagamento");
        }
    }

    // ===== PIX (Asaas) =====

    /**
     * Cria uma doacao paga via PIX: gera o pledge PENDING e devolve o QR code /
     * copia-e-cola. O pledge so vira PAID quando o webhook da Asaas confirmar.
     */
    public Map<String, Object> createPixPledge(User user, String campaignId, long amountBrl) {
        Campaign campaign = campaignRepository.findById(campaignId)
                .orElseThrow(() -> ApiException.notFound("Campanha não encontrada"));
        if (amountBrl < campaign.minPledgeBrl) {
            throw ApiException.badRequest(String.format(Locale.US,
                    "Minimum pledge is R$ %.2f", campaign.minPledgeBrl / 100.0));
        }

        Work work = workRepository.findById(campaign.workId).orElse(null);
        String workTitle = work != null ? work.titulo : "Projeto Cultural";
        User author = work != null ? userRepository.findById(work.authorId).orElse(null) : null;
        String authorPlan = author != null ? author.planType : "free";

        int platformFeePercent = "premium".equals(authorPlan)
                ? PlatformPlans.PLATFORM_FEE_PREMIUM_PLAN
                : PlatformPlans.PLATFORM_FEE_FREE_PLAN;
        long platformFeeBrl = amountBrl * platformFeePercent / 100;
        long authorReceivesBrl = amountBrl - platformFeeBrl;

        Pledge pledge = new Pledge();
        pledge.campaignId = campaignId;
        pledge.userId = user.id;
        pledge.valorBrl = amountBrl;
        pledge.platformFeeBrl = platformFeeBrl;
        pledge.authorReceivesBrl = authorReceivesBrl;
        pledge.paymentMethod = "PIX";
        pledgeRepository.save(pledge);
        log.info("Pledge PIX criado id={} campanha={} apoiador={} valor={}c taxa={}c ({}%)",
                pledge.id, campaignId, user.id, amountBrl, platformFeeBrl, platformFeePercent);

        // Chamada externa à Asaas. Se falhar (ApiException), o @Transactional
        // do serviço faz rollback do pledge. Sem doação órfã PENDING no banco.
        PixCharge charge = pixGateway.createPixCharge(new PixChargeRequest(
                amountBrl, "Doação: " + workTitle, pledge.id,
                user.displayName(), user.cpf, user.email));
        pledge.asaasPaymentId = charge.providerPaymentId();
        pledgeRepository.save(pledge);
        log.info("Cobrança PIX gerada pledge={} asaasPayment={}", pledge.id, charge.providerPaymentId());

        Map<String, Object> response = new LinkedHashMap<>();
        response.put("pledge_id", pledge.id);
        response.put("pix_qr_code_base64", charge.qrCodeBase64());
        response.put("pix_copia_e_cola", charge.copiaECola());
        response.put("expires_at", charge.expiresAt() == null ? null : charge.expiresAt().toString());
        response.put("amount_brl", amountBrl);
        response.put("platform_fee_brl", platformFeeBrl);
        response.put("author_receives_brl", authorReceivesBrl);
        return response;
    }

    /**
     * Webhook da Asaas. Autenticado por token estatico (fail-closed, como o
     * Stripe). Ao confirmar o pagamento, reaproveita handlePledgePaid, que ja
     * e idempotente (sai cedo se o pledge ja esta PAID).
     */
    public Map<String, Object> handleAsaasWebhook(String payload, String tokenHeader) {
        if (asaasWebhookToken == null || asaasWebhookToken.isBlank()) {
            log.error("ASAAS_WEBHOOK_TOKEN não configurado; webhook PIX rejeitado");
            throw new ApiException(HttpStatus.SERVICE_UNAVAILABLE, "Webhook não configurado");
        }
        if (!asaasWebhookToken.equals(tokenHeader)) {
            throw ApiException.badRequest("Token do webhook inválido");
        }
        pixGateway.parseWebhook(payload).ifPresent(event -> {
            log.info("Webhook Asaas recebido pledge={} pago={}",
                    event.externalReference(), event.paid());
            if (event.paid()) {
                handlePledgePaid(event.externalReference());
            }
        });
        return Map.of("ok", true);
    }

    /** Status de um pledge (para o frontend fazer polling do PIX). Só o dono ou admin. */
    public Map<String, Object> getPledgeStatus(User user, String pledgeId) {
        Pledge pledge = pledgeRepository.findById(pledgeId)
                .orElseThrow(() -> ApiException.notFound("Doação não encontrada"));
        if (!pledge.userId.equals(user.id) && !user.hasRole(Role.ADMIN)) {
            throw ApiException.forbidden("Acesso negado");
        }
        Map<String, Object> response = new LinkedHashMap<>();
        response.put("id", pledge.id);
        response.put("status", pledge.status);
        response.put("valor_brl", pledge.valorBrl);
        response.put("payment_method", pledge.paymentMethod);
        return response;
    }

    // ===== Fechamento de campanha (tudo-ou-nada) + reembolso =====

    /** IDs de campanhas ACTIVE cujo prazo já venceu (o scheduler fecha cada uma). */
    public List<String> findExpiredActiveCampaignIds() {
        return campaignRepository
                .findByStatusAndDeadlineAtBefore(CampaignStatus.ACTIVE, Instant.now())
                .stream().map(c -> c.id).toList();
    }

    /**
     * Fecha a campanha no fim do prazo (modelo tudo-ou-nada): se bateu a meta
     * vira FUNDED; se não bateu vira FAILED e cada doação paga é estornada ao
     * apoiador. Idempotente: só age em campanha ACTIVE.
     */
    public void closeCampaign(String campaignId) {
        Campaign campaign = campaignRepository.findById(campaignId).orElse(null);
        if (campaign == null || campaign.status != CampaignStatus.ACTIVE) {
            return;
        }
        if (campaign.raisedBrl >= campaign.metaBrl) {
            campaign.status = CampaignStatus.FUNDED;
            campaignRepository.save(campaign);
            log.info("Campanha FUNDED id={} arrecadado={}c meta={}c",
                    campaign.id, campaign.raisedBrl, campaign.metaBrl);
            notifyCampaignAuthor(campaign, "campaign_success", "Campanha financiada! 🎉",
                    "Sua campanha atingiu a meta.");
        } else {
            campaign.status = CampaignStatus.FAILED;
            campaignRepository.save(campaign);
            log.info("Campanha FAILED id={} arrecadado={}c meta={}c; iniciando estornos",
                    campaign.id, campaign.raisedBrl, campaign.metaBrl);
            refundAllBackers(campaign);
        }
    }

    /**
     * Ação de admin: fecha uma campanha ACTIVE agora (fora do prazo) ou, se ela
     * já está FAILED, reprocessa os estornos que ficaram pendentes.
     */
    public Map<String, Object> forceCloseCampaign(User admin, String campaignId) {
        if (!admin.hasRole(Role.ADMIN)) {
            throw ApiException.forbidden("Acesso de administrador necessário");
        }
        Campaign campaign = campaignRepository.findById(campaignId)
                .orElseThrow(() -> ApiException.notFound("Campanha não encontrada"));
        if (campaign.status == CampaignStatus.ACTIVE) {
            log.info("Admin {} forçou fechamento da campanha {}", admin.id, campaignId);
            closeCampaign(campaignId);
        } else if (campaign.status == CampaignStatus.FAILED) {
            log.info("Admin {} reprocessou estornos da campanha FAILED {}", admin.id, campaignId);
            refundAllBackers(campaign);
        } else {
            throw ApiException.badRequest("Campanha não está ACTIVE nem FAILED (status="
                    + campaign.status + ")");
        }
        return Map.of("ok", true, "campaign_id", campaignId,
                "status", campaignRepository.findById(campaignId)
                        .map(c -> c.status.name()).orElse("UNKNOWN"));
    }

    /** Estorna cada doação ainda paga (ou que falhou antes) da campanha. */
    private void refundAllBackers(Campaign campaign) {
        List<Pledge> toRefund = pledgeRepository.findByCampaignIdAndStatusIn(
                campaign.id, List.of("PAID", "REFUND_FAILED"));
        for (Pledge pledge : toRefund) {
            refundPledge(campaign, pledge);
        }
    }

    /**
     * Estorna uma doação pelo provedor de origem. A falha de um estorno é
     * isolada (não derruba os demais nem o status FAILED da campanha): o pledge
     * fica REFUND_FAILED e é logado como ERROR para a sustentação tratar (ou o
     * admin reprocessar via forceCloseCampaign).
     */
    private void refundPledge(Campaign campaign, Pledge pledge) {
        try {
            if ("PIX".equals(pledge.paymentMethod)) {
                if (pledge.asaasPaymentId == null) {
                    throw ApiException.badRequest("Doação PIX sem id de cobrança");
                }
                pixGateway.refund(pledge.asaasPaymentId);
            } else {
                refundStripe(pledge);
            }
            pledge.status = "REFUNDED";
            pledgeRepository.save(pledge);
            log.info("Doação estornada pledge={} valor={}c via {}",
                    pledge.id, pledge.valorBrl, pledge.paymentMethod);
            notificationService.createNotification(pledge.userId, "campaign_refund",
                    "Doação devolvida",
                    "A campanha não atingiu a meta e sua doação foi estornada.",
                    "/works/" + campaign.workId,
                    Map.of("pledge_id", pledge.id, "amount_brl", pledge.valorBrl));
        } catch (Exception e) {
            pledge.status = "REFUND_FAILED";
            pledgeRepository.save(pledge);
            log.error("ESTORNO FALHOU pledge={} valor={}c via {}: {} (requer ação manual)",
                    pledge.id, pledge.valorBrl, pledge.paymentMethod, e.getMessage());
        }
    }

    private void refundStripe(Pledge pledge) throws StripeException {
        // Guardamos o Checkout Session; o estorno é sobre o PaymentIntent dele.
        Session session = Session.retrieve(pledge.stripeSessionId);
        String paymentIntentId = session.getPaymentIntent();
        Refund.create(RefundCreateParams.builder().setPaymentIntent(paymentIntentId).build());
    }

    private void notifyCampaignAuthor(Campaign campaign, String type, String title, String message) {
        workRepository.findById(campaign.workId).ifPresent(work ->
                notificationService.createNotification(work.authorId, type, title, message,
                        "/works/" + campaign.workId, Map.of("campaign_id", campaign.id)));
    }

    // ===== Perks =====

    public Map<String, Object> getCampaignPerks(String campaignId) {
        Campaign campaign = campaignRepository.findById(campaignId)
                .orElseThrow(() -> ApiException.notFound("Campanha não encontrada"));
        return Map.of("campaign_id", campaignId,
                "perks", campaign.perks == null ? List.of() : campaign.perks);
    }

    public Map<String, Object> setCampaignPerks(User user, String campaignId, List<PerkTier> perks) {
        Campaign campaign = campaignRepository.findById(campaignId)
                .orElseThrow(() -> ApiException.notFound("Campanha não encontrada"));
        Work work = workRepository.findById(campaign.workId).orElse(null);
        if (work == null || !work.authorId.equals(user.id)) {
            throw ApiException.forbidden("Apenas o autor pode editar recompensas");
        }
        List<PerkTier> sorted = perks.stream()
                .sorted(Comparator.comparingLong(p -> p.minAmountBrl))
                .toList();
        campaign.perks = new ArrayList<>(sorted);
        campaignRepository.save(campaign);
        return Map.of("ok", true, "perks", sorted);
    }

    /** Tier mais alto que o doador alcancou + uniao das recompensas dos tiers abaixo. */
    public Map<String, Object> getPledgePerks(String pledgeId) {
        Pledge pledge = pledgeRepository.findById(pledgeId)
                .orElseThrow(() -> ApiException.notFound("Doação não encontrada"));
        Campaign campaign = campaignRepository.findById(pledge.campaignId)
                .orElseThrow(() -> ApiException.notFound("Campanha não encontrada"));

        List<PerkTier> perks = campaign.perks == null ? List.of() : campaign.perks;
        long amount = pledge.valorBrl;

        PerkTier earnedTier = perks.stream()
                .filter(p -> amount >= p.minAmountBrl)
                .max(Comparator.comparingLong(p -> p.minAmountBrl))
                .orElse(null);
        Set<String> earnedRewards = new LinkedHashSet<>();
        if (earnedTier != null) {
            for (PerkTier perk : perks) {
                if (perk.minAmountBrl <= amount && perk.rewards != null) {
                    earnedRewards.addAll(perk.rewards);
                }
            }
        }
        Map<String, Object> response = new LinkedHashMap<>();
        response.put("pledge_id", pledgeId);
        response.put("amount_brl", amount);
        response.put("earned_tier", earnedTier);
        response.put("all_rewards", new ArrayList<>(earnedRewards));
        return response;
    }

    // ===== Webhook Stripe =====

    /**
     * Processa o webhook de checkout do Stripe. A assinatura Stripe-Signature
     * e SEMPRE verificada; sem STRIPE_WEBHOOK_SECRET o webhook e rejeitado
     * (fail-closed), nunca se confia num payload nao assinado numa rota que
     * movimenta dinheiro. Em dev, defina o secret com `stripe listen`.
     */
    public Map<String, Object> handleStripeWebhook(String payload, String signatureHeader) {
        if (webhookSecret == null || webhookSecret.isBlank()) {
            log.error("STRIPE_WEBHOOK_SECRET não configurada; webhook de doação rejeitado");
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
        // Só nos interessa o checkout concluído; demais eventos são ignorados (200).
        if (!"checkout.session.completed".equals(eventType)) {
            log.debug("Webhook Stripe ignorado (evento={})", eventType);
            return Map.of("ok", true);
        }
        String pledgeId = root.path("data").path("object").path("metadata").path("pledge_id").asText(null);
        log.info("Webhook Stripe checkout.completed pledge={}", pledgeId);
        if (pledgeId != null) {
            handlePledgePaid(pledgeId);
        }
        return Map.of("ok", true);
    }

    /** Marca o pledge como pago e reflete o valor na campanha. Idempotente. */
    private void handlePledgePaid(String pledgeId) {
        Pledge pledge = pledgeRepository.findById(pledgeId).orElse(null);
        if (pledge == null) {
            log.warn("Confirmação de pagamento para pledge inexistente id={}", pledgeId);
            return;
        }
        // Idempotencia: o Stripe/Asaas reentregam eventos (garantia "pelo menos
        // uma vez"). Sem esta guarda, uma reentrega somaria a doacao de novo no
        // total da campanha e poderia re-disparar notificacoes de milestone.
        if ("PAID".equals(pledge.status)) {
            log.info("Pledge {} já estava PAID; reentrega ignorada (idempotência)", pledgeId);
            return;
        }
        pledge.status = "PAID";
        pledgeRepository.save(pledge);

        // Incremento atômico do arrecadado (UPDATE no banco, sem corrida).
        campaignRepository.incrementRaised(pledge.campaignId, pledge.valorBrl);
        log.info("Pledge PAGO id={} campanha={} valor={}c via {}",
                pledgeId, pledge.campaignId, pledge.valorBrl, pledge.paymentMethod);

        campaignRepository.findById(pledge.campaignId)
                .ifPresent(campaign -> checkMilestoneNotifications(campaign, pledge.valorBrl));

        tryConvertReferral(pledge);
    }

    /** Dispara notificacoes dos milestones (25/50/75/100%) cruzados pela doacao. */
    private void checkMilestoneNotifications(Campaign campaign, long pledgeValue) {
        if (campaign.metaBrl <= 0) {
            return;
        }
        double progress = campaign.raisedBrl * 100.0 / campaign.metaBrl;
        double prevProgress = (campaign.raisedBrl - pledgeValue) * 100.0 / campaign.metaBrl;
        for (int milestone : new int[]{25, 50, 75, 100}) {
            if (prevProgress < milestone && milestone <= progress) {
                log.info("Campanha {} cruzou milestone {}% (arrecadado={}c meta={}c)",
                        campaign.id, milestone, campaign.raisedBrl, campaign.metaBrl);
                notificationService.notifyCampaignMilestone(campaign.id, milestone);
            }
        }
    }

    /** Converte referral se este for o 1o pledge PAID do usuario. */
    private void tryConvertReferral(Pledge pledge) {
        try {
            long paidCount = pledgeRepository.findByUserIdAndStatus(pledge.userId, "PAID").size();
            if (paidCount == 1) {
                referralService.convertReferralOnFirstDonation(pledge.userId, pledge.id, pledge.valorBrl);
            }
        } catch (Exception e) {
            log.warn("Falha ao converter referral: {}", e.getMessage());
        }
    }
}
