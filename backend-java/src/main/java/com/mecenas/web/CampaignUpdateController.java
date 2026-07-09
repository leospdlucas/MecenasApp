package com.mecenas.web;

import com.mecenas.domain.CampaignUpdate;
import com.mecenas.security.CurrentUserService;
import com.mecenas.service.CampaignUpdateService;
import jakarta.validation.constraints.NotBlank;
import java.util.List;
import java.util.Map;
import org.springframework.http.HttpStatus;
import org.springframework.web.bind.annotation.DeleteMapping;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PatchMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.ResponseStatus;
import org.springframework.web.bind.annotation.RestController;

@RestController
public class CampaignUpdateController {

    private final CampaignUpdateService updateService;
    private final CurrentUserService currentUser;

    public CampaignUpdateController(CampaignUpdateService updateService,
                                    CurrentUserService currentUser) {
        this.updateService = updateService;
        this.currentUser = currentUser;
    }

    /** Corpo do POST (JSON snake_case: image_url). */
    public record CampaignUpdateCreateRequest(@NotBlank String title,
                                              @NotBlank String content,
                                              String imageUrl) {
    }

    /** Corpo do PATCH — todos opcionais. */
    public record CampaignUpdateEditRequest(String title, String content, String imageUrl) {
    }

    @GetMapping("/campaigns/{campaignId}/updates")
    public List<CampaignUpdate> listUpdates(@PathVariable String campaignId) {
        return updateService.listUpdates(campaignId);
    }

    @PostMapping("/campaigns/{campaignId}/updates")
    @ResponseStatus(HttpStatus.CREATED)
    public Map<String, Object> createUpdate(@PathVariable String campaignId,
                                            @RequestBody CampaignUpdateCreateRequest request) {
        return updateService.createUpdate(currentUser.required(), campaignId,
                request.title(), request.content(), request.imageUrl());
    }

    @PatchMapping("/updates/{updateId}")
    public Map<String, Object> editUpdate(@PathVariable String updateId,
                                          @RequestBody CampaignUpdateEditRequest request) {
        return updateService.editUpdate(currentUser.required(), updateId,
                request.title(), request.content(), request.imageUrl());
    }

    @DeleteMapping("/updates/{updateId}")
    public Map<String, Object> deleteUpdate(@PathVariable String updateId) {
        return updateService.deleteUpdate(currentUser.required(), updateId);
    }
}
