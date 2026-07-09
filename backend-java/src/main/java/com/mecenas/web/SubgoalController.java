package com.mecenas.web;

import com.mecenas.security.CurrentUserService;
import com.mecenas.service.SubgoalService;
import java.util.Map;
import org.springframework.web.bind.annotation.DeleteMapping;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.PutMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

@RestController
public class SubgoalController {

    private final SubgoalService subgoalService;
    private final CurrentUserService currentUser;

    public SubgoalController(SubgoalService subgoalService, CurrentUserService currentUser) {
        this.subgoalService = subgoalService;
        this.currentUser = currentUser;
    }

    @GetMapping("/campaigns/{campaignId}/goals")
    public Map<String, Object> getGoals(@PathVariable String campaignId) {
        return subgoalService.getCampaignGoals(campaignId);
    }

    @PostMapping("/campaigns/{campaignId}/goals")
    public Map<String, Object> createGoal(
            @PathVariable String campaignId,
            @RequestParam String title,
            @RequestParam(defaultValue = "") String description,
            @RequestParam(name = "amount_brl", defaultValue = "0") long amountBrl,
            @RequestParam(defaultValue = "0") int order) {
        return subgoalService.createGoal(currentUser.required(), campaignId, title,
                description, amountBrl, order);
    }

    @PutMapping("/campaigns/{campaignId}/goals/{goalId}")
    public Map<String, Object> updateGoal(
            @PathVariable String campaignId,
            @PathVariable String goalId,
            @RequestParam(required = false) String title,
            @RequestParam(required = false) String description,
            @RequestParam(name = "amount_brl", required = false) Long amountBrl,
            @RequestParam(required = false) Integer order) {
        return subgoalService.updateGoal(currentUser.required(), campaignId, goalId,
                title, description, amountBrl, order);
    }

    @DeleteMapping("/campaigns/{campaignId}/goals/{goalId}")
    public Map<String, Object> deleteGoal(@PathVariable String campaignId,
                                          @PathVariable String goalId) {
        return subgoalService.deleteGoal(currentUser.required(), campaignId, goalId);
    }
}
