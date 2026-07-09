package com.mecenas.web;

import com.mecenas.service.CampaignService;
import java.util.Map;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestHeader;
import org.springframework.web.bind.annotation.RestController;

/** Webhook de pagamentos PIX (Asaas). Autenticado pelo header asaas-access-token. */
@RestController
public class AsaasWebhookController {

    private final CampaignService campaignService;

    public AsaasWebhookController(CampaignService campaignService) {
        this.campaignService = campaignService;
    }

    @PostMapping("/webhooks/asaas")
    public Map<String, Object> asaasWebhook(
            @RequestBody String payload,
            @RequestHeader(value = "asaas-access-token", required = false) String token) {
        return campaignService.handleAsaasWebhook(payload, token);
    }
}
