package com.mecenas.service;

import com.mecenas.common.ApiException;
import com.mecenas.domain.Campaign;
import com.mecenas.domain.CampaignUpdate;
import com.mecenas.domain.Pledge;
import com.mecenas.domain.User;
import com.mecenas.domain.Work;
import com.mecenas.repository.CampaignRepository;
import com.mecenas.repository.CampaignUpdateRepository;
import com.mecenas.repository.PledgeRepository;
import com.mecenas.repository.UserRepository;
import com.mecenas.repository.WorkRepository;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

/** Porte de routes/campaign_updates.py: atualizacoes do autor para apoiadores. */
@Service
@Transactional
public class CampaignUpdateService {

    private static final Logger log = LoggerFactory.getLogger(CampaignUpdateService.class);

    private final CampaignRepository campaignRepository;
    private final WorkRepository workRepository;
    private final CampaignUpdateRepository updateRepository;
    private final PledgeRepository pledgeRepository;
    private final UserRepository userRepository;
    private final NotificationService notificationService;
    private final EmailService emailService;

    public CampaignUpdateService(CampaignRepository campaignRepository,
                                 WorkRepository workRepository,
                                 CampaignUpdateRepository updateRepository,
                                 PledgeRepository pledgeRepository,
                                 UserRepository userRepository,
                                 NotificationService notificationService,
                                 EmailService emailService) {
        this.campaignRepository = campaignRepository;
        this.workRepository = workRepository;
        this.updateRepository = updateRepository;
        this.pledgeRepository = pledgeRepository;
        this.userRepository = userRepository;
        this.notificationService = notificationService;
        this.emailService = emailService;
    }

    public List<CampaignUpdate> listUpdates(String campaignId) {
        return updateRepository.findByCampaignIdOrderByCreatedAtDesc(campaignId);
    }

    public Map<String, Object> createUpdate(User user, String campaignId, String title,
                                            String content, String imageUrl) {
        if (title == null || title.strip().isEmpty()
                || content == null || content.strip().isEmpty()) {
            throw ApiException.badRequest("Título e conteúdo são obrigatórios");
        }
        Campaign campaign = campaignRepository.findById(campaignId)
                .orElseThrow(() -> ApiException.notFound("Campanha não encontrada"));
        Work work = workRepository.findById(campaign.workId)
                .orElseThrow(() -> ApiException.notFound("Obra não encontrada"));
        if (!work.authorId.equals(user.id)) {
            throw ApiException.forbidden("Apenas o autor pode publicar atualizações");
        }

        CampaignUpdate update = new CampaignUpdate();
        update.campaignId = campaignId;
        update.workId = work.id;
        update.authorId = user.id;
        update.title = title.strip();
        update.content = content.strip();
        update.imageUrl = imageUrl;
        updateRepository.save(update);
        log.info("Atualização publicada id={} campanha={} autor={} (notificando apoiadores)",
                update.id, campaignId, user.id);

        String authorName = user.fullName != null && !user.fullName.isBlank()
                ? user.fullName
                : user.email.split("@")[0];
        notifyBackers(campaignId, work, update, authorName);

        Map<String, Object> response = new LinkedHashMap<>();
        response.put("id", update.id);
        response.put("campaign_id", update.campaignId);
        response.put("work_id", update.workId);
        response.put("title", update.title);
        response.put("content", update.content);
        response.put("image_url", update.imageUrl);
        response.put("created_at", update.createdAt.toString());
        return response;
    }

    private void notifyBackers(String campaignId, Work work, CampaignUpdate update,
                               String authorName) {
        Set<String> backerIds = new LinkedHashSet<>();
        for (Pledge pledge : pledgeRepository.findByCampaignIdAndStatus(campaignId, "PAID")) {
            if (pledge.userId != null) {
                backerIds.add(pledge.userId);
            }
        }
        if (backerIds.isEmpty()) {
            return;
        }
        String workTitle = work.titulo == null ? "o projeto" : work.titulo;

        for (String backerId : backerIds) {
            notificationService.createNotification(backerId, "campaign_update",
                    "Nova atualização de " + authorName,
                    "\"" + update.title + "\" em " + workTitle,
                    "/works/" + work.id + "?tab=updates",
                    Map.of("update_id", update.id, "campaign_id", campaignId));
        }

        for (User backer : userRepository.findAllById(backerIds)) {
            Boolean pref = backer.emailPreferences == null ? null
                    : backer.emailPreferences.get("email_campaign_update");
            if (pref == null || pref) {
                emailService.sendCampaignUpdateNotification(backer.email, authorName,
                        update.title, workTitle, work.id);
            }
        }
    }

    public Map<String, Object> editUpdate(User user, String updateId, String title,
                                          String content, String imageUrl) {
        CampaignUpdate update = updateRepository.findById(updateId)
                .orElseThrow(() -> ApiException.notFound("Atualização não encontrada"));
        if (!update.authorId.equals(user.id)) {
            throw ApiException.forbidden("Apenas o autor pode editar");
        }
        List<String> updatedFields = new ArrayList<>();
        if (title != null) {
            update.title = title;
            updatedFields.add("title");
        }
        if (content != null) {
            update.content = content;
            updatedFields.add("content");
        }
        if (imageUrl != null) {
            update.imageUrl = imageUrl;
            updatedFields.add("image_url");
        }
        if (updatedFields.isEmpty()) {
            return Map.of("ok", true, "message", "Nada a atualizar");
        }
        updateRepository.save(update);
        return Map.of("ok", true, "updated_fields", updatedFields);
    }

    public Map<String, Object> deleteUpdate(User user, String updateId) {
        CampaignUpdate update = updateRepository.findById(updateId)
                .orElseThrow(() -> ApiException.notFound("Atualização não encontrada"));
        if (!update.authorId.equals(user.id)) {
            throw ApiException.forbidden("Apenas o autor pode deletar");
        }
        updateRepository.deleteById(updateId);
        return Map.of("ok", true);
    }
}
