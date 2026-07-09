package com.mecenas.web;

import com.mecenas.service.CampaignService;
import java.util.Map;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestHeader;
import org.springframework.web.bind.annotation.RestController;

@RestController
public class StripeWebhookController {

    private final CampaignService campaignService;

    public StripeWebhookController(CampaignService campaignService) {
        this.campaignService = campaignService;
    }

    /** Webhook de checkout (doacoes). O corpo cru e necessario para verificar a assinatura. */
    @PostMapping("/webhooks/stripe")
    public Map<String, Object> stripeWebhook(
            @RequestBody String payload,
            @RequestHeader(value = "Stripe-Signature", required = false) String signature) {
        return campaignService.handleStripeWebhook(payload, signature);
    }
}
