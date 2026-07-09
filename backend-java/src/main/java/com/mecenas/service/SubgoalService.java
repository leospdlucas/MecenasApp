package com.mecenas.service;

import com.fasterxml.jackson.databind.ObjectMapper;
import com.mecenas.common.ApiException;
import com.mecenas.domain.Campaign;
import com.mecenas.domain.CampaignGoal;
import com.mecenas.domain.User;
import com.mecenas.domain.Work;
import com.mecenas.repository.CampaignGoalRepository;
import com.mecenas.repository.CampaignRepository;
import com.mecenas.repository.WorkRepository;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

/** Porte de routes/subgoals.py: sub-metas da campanha. */
@Service
@Transactional
public class SubgoalService {

    private static final Logger log = LoggerFactory.getLogger(SubgoalService.class);

    private final CampaignRepository campaignRepository;
    private final WorkRepository workRepository;
    private final CampaignGoalRepository goalRepository;
    private final ObjectMapper objectMapper;

    public SubgoalService(CampaignRepository campaignRepository,
                          WorkRepository workRepository,
                          CampaignGoalRepository goalRepository,
                          ObjectMapper objectMapper) {
        this.campaignRepository = campaignRepository;
        this.workRepository = workRepository;
        this.goalRepository = goalRepository;
        this.objectMapper = objectMapper;
    }

    @SuppressWarnings("unchecked")
    public Map<String, Object> getCampaignGoals(String campaignId) {
        Campaign campaign = campaignRepository.findById(campaignId)
                .orElseThrow(() -> ApiException.notFound("Campanha não encontrada"));
        List<CampaignGoal> goals = goalRepository.findByCampaignIdOrderByOrderAsc(campaignId);

        long raised = campaign.raisedBrl;
        long cumulative = 0;
        List<Map<String, Object>> goalMaps = new ArrayList<>();
        for (CampaignGoal goal : goals) {
            cumulative += goal.amountBrl;
            Map<String, Object> doc = objectMapper.convertValue(goal, Map.class);
            doc.put("cumulative_target", cumulative);
            doc.put("reached", raised >= cumulative);
            double progress = 0;
            if (goal.amountBrl > 0) {
                double raw = Math.max(raised - (cumulative - goal.amountBrl), 0)
                        * 100.0 / goal.amountBrl;
                progress = Math.min(Math.round(raw * 10) / 10.0, 100);
            }
            doc.put("progress", progress);
            goalMaps.add(doc);
        }

        Map<String, Object> response = new LinkedHashMap<>();
        response.put("campaign_id", campaignId);
        response.put("total_goal", campaign.metaBrl);
        response.put("total_raised", raised);
        response.put("goals", goalMaps);
        return response;
    }

    private void requireCampaignAuthor(User user, String campaignId, String forbiddenMessage) {
        Campaign campaign = campaignRepository.findById(campaignId)
                .orElseThrow(() -> ApiException.notFound("Campanha não encontrada"));
        Work work = workRepository.findById(campaign.workId).orElse(null);
        if (work == null || !work.authorId.equals(user.id)) {
            throw ApiException.forbidden(forbiddenMessage);
        }
    }

    public Map<String, Object> createGoal(User user, String campaignId, String title,
                                          String description, long amountBrl, int order) {
        requireCampaignAuthor(user, campaignId, "Apenas o autor pode adicionar metas");
        CampaignGoal goal = new CampaignGoal();
        goal.campaignId = campaignId;
        goal.title = title;
        goal.description = description;
        goal.amountBrl = amountBrl;
        goal.order = order;
        goalRepository.save(goal);
        log.info("Sub-meta criada id={} campanha={} valor={}c por autor={}",
                goal.id, campaignId, amountBrl, user.id);
        return Map.of("ok", true, "id", goal.id);
    }

    public Map<String, Object> updateGoal(User user, String campaignId, String goalId,
                                          String title, String description,
                                          Long amountBrl, Integer order) {
        requireCampaignAuthor(user, campaignId, "Apenas o autor pode editar metas");
        boolean hasChanges = title != null || description != null || amountBrl != null || order != null;
        if (hasChanges) {
            CampaignGoal goal = goalRepository.findByIdAndCampaignId(goalId, campaignId)
                    .orElseThrow(() -> ApiException.notFound("Meta não encontrada"));
            if (title != null) {
                goal.title = title;
            }
            if (description != null) {
                goal.description = description;
            }
            if (amountBrl != null) {
                goal.amountBrl = amountBrl;
            }
            if (order != null) {
                goal.order = order;
            }
            goalRepository.save(goal);
        }
        return Map.of("ok", true);
    }

    public Map<String, Object> deleteGoal(User user, String campaignId, String goalId) {
        requireCampaignAuthor(user, campaignId, "Apenas o autor pode remover metas");
        long deleted = goalRepository.deleteByIdAndCampaignId(goalId, campaignId);
        if (deleted == 0) {
            throw ApiException.notFound("Meta não encontrada");
        }
        return Map.of("ok", true);
    }
}
