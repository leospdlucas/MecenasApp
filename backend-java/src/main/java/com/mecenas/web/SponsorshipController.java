package com.mecenas.web;

import com.mecenas.domain.SponsorshipTier;
import com.mecenas.security.CurrentUserService;
import com.mecenas.service.SponsorshipService;
import jakarta.validation.Valid;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Positive;
import java.util.List;
import java.util.Map;
import org.springframework.http.HttpStatus;
import org.springframework.web.bind.annotation.DeleteMapping;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PatchMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestHeader;
import org.springframework.web.bind.annotation.ResponseStatus;
import org.springframework.web.bind.annotation.RestController;

@RestController
public class SponsorshipController {

    private final SponsorshipService sponsorshipService;
    private final CurrentUserService currentUser;

    public SponsorshipController(SponsorshipService sponsorshipService,
                                 CurrentUserService currentUser) {
        this.sponsorshipService = sponsorshipService;
        this.currentUser = currentUser;
    }

    /** Corpo do POST /me/tiers (JSON snake_case: price_brl_monthly, sort_order). */
    public record TierCreateRequest(@NotBlank String name,
                                    @Positive long priceBrlMonthly,
                                    @NotBlank String description,
                                    List<String> perks,
                                    Integer sortOrder) {
    }

    /** Corpo do PATCH /me/tiers/{id} — todos opcionais. */
    public record TierEditRequest(String name, String description, List<String> perks,
                                  Boolean isActive, Integer sortOrder) {
    }

    /** Corpo do POST /sponsorships/checkout. */
    public record SponsorshipCheckoutRequest(@NotBlank String tierId,
                                             String campaignId,
                                             @NotBlank String originUrl) {
    }

    // ===== Tiers =====

    @PostMapping("/me/tiers")
    @ResponseStatus(HttpStatus.CREATED)
    public SponsorshipTier createTier(@Valid @RequestBody TierCreateRequest request) {
        return sponsorshipService.createTier(currentUser.required(), request.name(),
                request.priceBrlMonthly(), request.description(), request.perks(),
                request.sortOrder() == null ? 0 : request.sortOrder());
    }

    @GetMapping("/authors/{authorId}/tiers")
    public List<SponsorshipTier> listAuthorTiers(@PathVariable String authorId) {
        return sponsorshipService.listAuthorTiers(authorId);
    }

    @PatchMapping("/me/tiers/{tierId}")
    public Map<String, Object> editTier(@PathVariable String tierId,
                                        @RequestBody TierEditRequest request) {
        return sponsorshipService.editTier(currentUser.required(), tierId, request.name(),
                request.description(), request.perks(), request.isActive(), request.sortOrder());
    }

    @DeleteMapping("/me/tiers/{tierId}")
    public Map<String, Object> deactivateTier(@PathVariable String tierId) {
        return sponsorshipService.deactivateTier(currentUser.required(), tierId);
    }

    // ===== Checkout e gestao =====

    @PostMapping("/sponsorships/checkout")
    public Map<String, Object> checkout(@Valid @RequestBody SponsorshipCheckoutRequest request) {
        return sponsorshipService.createCheckout(currentUser.required(), request.tierId(),
                request.campaignId(), request.originUrl());
    }

    @GetMapping("/sponsorships/me")
    public List<Map<String, Object>> listMySponsorships() {
        return sponsorshipService.listMySponsorships(currentUser.required());
    }

    @DeleteMapping("/sponsorships/{sponsorshipId}")
    public Map<String, Object> cancelSponsorship(@PathVariable String sponsorshipId) {
        return sponsorshipService.cancelSponsorship(currentUser.required(), sponsorshipId);
    }

    @GetMapping("/me/sponsors")
    public List<Map<String, Object>> listMyPatrons() {
        return sponsorshipService.listMyPatrons(currentUser.required());
    }

    @GetMapping("/me/sponsorship-stats")
    public Map<String, Object> myStats() {
        return sponsorshipService.myStats(currentUser.required());
    }

    // ===== Webhook =====

    @PostMapping("/webhooks/stripe-subscriptions")
    public Map<String, Object> stripeSubscriptionsWebhook(
            @RequestBody String payload,
            @RequestHeader(value = "Stripe-Signature", required = false) String signature) {
        return sponsorshipService.handleWebhook(payload, signature);
    }
}
