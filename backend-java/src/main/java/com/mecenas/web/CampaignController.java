package com.mecenas.web;

import com.mecenas.domain.PerkTier;
import com.mecenas.domain.Role;
import com.mecenas.domain.User;
import com.mecenas.security.CurrentUserService;
import com.mecenas.service.CampaignService;
import com.mecenas.web.dto.CampaignCreateRequest;
import com.mecenas.web.dto.PledgeCheckoutRequest;
import jakarta.validation.Valid;
import java.util.List;
import java.util.Map;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

@RestController
public class CampaignController {

    private final CampaignService campaignService;
    private final CurrentUserService currentUser;

    public CampaignController(CampaignService campaignService, CurrentUserService currentUser) {
        this.campaignService = campaignService;
        this.currentUser = currentUser;
    }

    @GetMapping("/campaigns")
    public List<Map<String, Object>> listCampaigns(
            @RequestParam(value = "status", required = false) String status,
            @RequestParam(value = "q", required = false) String q,
            @RequestParam(value = "categoria", required = false) String categoria,
            @RequestParam(value = "sort", required = false) String sort) {
        return campaignService.listCampaigns(status, q, categoria, sort);
    }

    @GetMapping("/campaigns/{campaignId}")
    public Map<String, Object> getCampaign(@PathVariable String campaignId) {
        return campaignService.getCampaign(campaignId);
    }

    @PostMapping("/campaigns")
    public Map<String, Object> createCampaign(@Valid @RequestBody CampaignCreateRequest request) {
        User user = currentUser.required();
        return campaignService.createCampaign(user, request.workId(), request.metaBrl(),
                request.minPledgeOrDefault(), request.deadlineDaysOrDefault());
    }

    @PostMapping("/campaigns/{campaignId}/pledges/checkout")
    public Map<String, Object> pledgeCheckout(@PathVariable String campaignId,
                                              @Valid @RequestBody PledgeCheckoutRequest request) {
        User user = currentUser.required();
        return campaignService.createPledgeCheckout(user, campaignId, request.amountBrl());
    }

    /** Doação via PIX: devolve QR code + copia-e-cola (confirmação vem por webhook). */
    @PostMapping("/campaigns/{campaignId}/pledges/pix")
    public Map<String, Object> pledgePix(@PathVariable String campaignId,
                                         @Valid @RequestBody PledgeCheckoutRequest request) {
        User user = currentUser.required();
        return campaignService.createPixPledge(user, campaignId, request.amountBrl());
    }

    /** Status de um pledge, o frontend faz polling após gerar o PIX. */
    @GetMapping("/pledges/{pledgeId}")
    public Map<String, Object> getPledge(@PathVariable String pledgeId) {
        return campaignService.getPledgeStatus(currentUser.required(), pledgeId);
    }

    /**
     * Admin: fecha uma campanha agora (fora do prazo) ou reprocessa os estornos
     * de uma campanha FAILED. O fechamento normal é automático (job agendado).
     */
    @PostMapping("/campaigns/{campaignId}/close")
    public Map<String, Object> closeCampaign(@PathVariable String campaignId) {
        return campaignService.forceCloseCampaign(currentUser.required(), campaignId);
    }

    /** Corpo do POST /campaigns/{id}/extend (data ISO-8601, ex.: 2026-12-01T00:00:00Z). */
    public record ExtendRequest(@jakarta.validation.constraints.NotNull java.time.Instant deadlineAt) {
    }

    /** Prolonga o prazo da campanha (autor, só enquanto ACTIVE). */
    @PostMapping("/campaigns/{campaignId}/extend")
    public Map<String, Object> extendCampaign(@PathVariable String campaignId,
                                              @Valid @RequestBody ExtendRequest request) {
        return campaignService.extendDeadline(currentUser.required(), campaignId, request.deadlineAt());
    }

    // ===== Perks =====

    /** Corpo do POST /campaigns/{id}/perks. */
    public record PerksUpdateRequest(List<PerkTier> perks) {
    }

    @GetMapping("/campaigns/{campaignId}/perks")
    public Map<String, Object> getPerks(@PathVariable String campaignId) {
        return campaignService.getCampaignPerks(campaignId);
    }

    @PostMapping("/campaigns/{campaignId}/perks")
    public Map<String, Object> setPerks(@PathVariable String campaignId,
                                        @RequestBody PerksUpdateRequest request) {
        User user = currentUser.required();
        return campaignService.setCampaignPerks(user, campaignId,
                request.perks() == null ? List.of() : request.perks());
    }

    @GetMapping("/pledges/{pledgeId}/perks")
    public Map<String, Object> getPledgePerks(@PathVariable String pledgeId) {
        return campaignService.getPledgePerks(pledgeId);
    }
}
