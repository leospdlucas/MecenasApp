package com.mecenas.payments;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.mecenas.common.ApiException;
import java.math.BigDecimal;
import java.time.Instant;
import java.time.LocalDate;
import java.time.LocalDateTime;
import java.time.ZoneId;
import java.time.format.DateTimeFormatter;
import java.util.LinkedHashMap;
import java.util.Map;
import java.util.Optional;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.http.HttpStatus;
import org.springframework.stereotype.Component;
import org.springframework.web.client.RestClient;

/**
 * Adapter PIX da Asaas (https://docs.asaas.com). Fluxo: cria/usa um customer,
 * cria uma cobranca billingType=PIX e busca o QR code dinamico.
 *
 * Trocar de PSP = criar outro {@link PixGateway}; nada fora deste pacote muda.
 *
 * TODO(prod): cachear o customer da Asaas em User.asaasCustomerId para nao
 * recriar um customer a cada doacao; coletar CPF do doador (obrigatorio em prod).
 */
@Component
public class AsaasPixGateway implements PixGateway {

    private static final Logger log = LoggerFactory.getLogger(AsaasPixGateway.class);
    private static final DateTimeFormatter DUE_DATE = DateTimeFormatter.ofPattern("yyyy-MM-dd");

    private final RestClient http;
    private final ObjectMapper objectMapper;
    private final boolean configured;

    public AsaasPixGateway(RestClient.Builder builder,
                           ObjectMapper objectMapper,
                           @Value("${mecenas.asaas.base-url:https://api-sandbox.asaas.com/v3}") String baseUrl,
                           @Value("${mecenas.asaas.api-key:}") String apiKey) {
        this.objectMapper = objectMapper;
        this.configured = apiKey != null && !apiKey.isBlank();
        this.http = builder
                .baseUrl(baseUrl)
                .defaultHeader("access_token", apiKey == null ? "" : apiKey)
                .build();
    }

    @Override
    public PixCharge createPixCharge(PixChargeRequest request) {
        if (!configured) {
            throw new ApiException(HttpStatus.SERVICE_UNAVAILABLE,
                    "PIX indisponível: ASAAS_API_KEY não configurada");
        }
        try {
            String customerId = createCustomer(request);
            JsonNode payment = createPayment(customerId, request);
            String paymentId = payment.path("id").asText();
            return fetchQrCode(paymentId);
        } catch (ApiException e) {
            throw e;
        } catch (Exception e) {
            log.error("Falha ao criar cobrança PIX na Asaas: {}", e.getMessage());
            throw new ApiException(HttpStatus.BAD_GATEWAY, "Erro ao gerar cobrança PIX");
        }
    }

    private String createCustomer(PixChargeRequest request) {
        Map<String, Object> body = new LinkedHashMap<>();
        body.put("name", request.payerName() == null ? "Apoiador Mecenas" : request.payerName());
        if (request.payerEmail() != null) {
            body.put("email", request.payerEmail());
        }
        if (request.payerCpfCnpj() != null && !request.payerCpfCnpj().isBlank()) {
            body.put("cpfCnpj", request.payerCpfCnpj().replaceAll("\\D", ""));
        }
        JsonNode resp = http.post().uri("/customers").body(body).retrieve().body(JsonNode.class);
        return resp == null ? null : resp.path("id").asText();
    }

    private JsonNode createPayment(String customerId, PixChargeRequest request) {
        Map<String, Object> body = new LinkedHashMap<>();
        body.put("customer", customerId);
        body.put("billingType", "PIX");
        // Asaas usa valor em reais (decimal), nao centavos.
        body.put("value", BigDecimal.valueOf(request.amountBrl()).movePointLeft(2));
        body.put("dueDate", LocalDate.now().plusDays(1).format(DUE_DATE));
        body.put("description", request.description());
        body.put("externalReference", request.externalReference());
        return http.post().uri("/payments").body(body).retrieve().body(JsonNode.class);
    }

    private PixCharge fetchQrCode(String paymentId) {
        JsonNode qr = http.get().uri("/payments/{id}/pixQrCode", paymentId)
                .retrieve().body(JsonNode.class);
        String encodedImage = qr == null ? null : qr.path("encodedImage").asText(null);
        String payload = qr == null ? null : qr.path("payload").asText(null);
        Instant expiresAt = parseExpiration(qr == null ? null : qr.path("expirationDate").asText(null));
        return new PixCharge(paymentId, encodedImage, payload, expiresAt);
    }

    private static Instant parseExpiration(String raw) {
        if (raw == null || raw.isBlank()) {
            return null;
        }
        try {
            return LocalDateTime.parse(raw, DateTimeFormatter.ofPattern("yyyy-MM-dd HH:mm:ss"))
                    .atZone(ZoneId.of("America/Sao_Paulo")).toInstant();
        } catch (Exception e) {
            return null;
        }
    }

    @Override
    public void refund(String providerPaymentId) {
        if (!configured) {
            throw new ApiException(HttpStatus.SERVICE_UNAVAILABLE,
                    "Estorno PIX indisponível: ASAAS_API_KEY não configurada");
        }
        try {
            // Estorno total: Asaas devolve o valor da cobrança ao pagador.
            http.post().uri("/payments/{id}/refund", providerPaymentId)
                    .retrieve().toBodilessEntity();
            log.info("Estorno PIX solicitado à Asaas payment={}", providerPaymentId);
        } catch (Exception e) {
            log.error("Falha ao estornar PIX payment={}: {}", providerPaymentId, e.getMessage());
            throw new ApiException(HttpStatus.BAD_GATEWAY, "Erro ao estornar cobrança PIX");
        }
    }

    @Override
    public Optional<PixWebhookEvent> parseWebhook(String payload) {
        try {
            JsonNode root = objectMapper.readTree(payload);
            String event = root.path("event").asText("");
            JsonNode payment = root.path("payment");
            String externalReference = payment.path("externalReference").asText(null);
            if (externalReference == null || externalReference.isBlank()) {
                return Optional.empty();
            }
            // Asaas confirma PIX com PAYMENT_RECEIVED ou PAYMENT_CONFIRMED.
            boolean paid = "PAYMENT_RECEIVED".equals(event) || "PAYMENT_CONFIRMED".equals(event);
            return Optional.of(new PixWebhookEvent(externalReference, paid));
        } catch (Exception e) {
            log.warn("Webhook Asaas com payload inválido: {}", e.getMessage());
            return Optional.empty();
        }
    }
}
