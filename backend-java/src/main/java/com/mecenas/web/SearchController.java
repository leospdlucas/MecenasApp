package com.mecenas.web;

import com.mecenas.security.CurrentUserService;
import com.mecenas.service.SearchService;
import java.util.Map;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

@RestController
public class SearchController {

    private final SearchService searchService;
    private final CurrentUserService currentUser;

    public SearchController(SearchService searchService, CurrentUserService currentUser) {
        this.searchService = searchService;
        this.currentUser = currentUser;
    }

    @GetMapping("/search/works")
    public Map<String, Object> searchWorks(
            @RequestParam(required = false) String q,
            @RequestParam(required = false) String categoria,
            @RequestParam(required = false) String subcategoria,
            @RequestParam(required = false) String status,
            @RequestParam(name = "has_campaign", defaultValue = "false") boolean hasCampaign,
            @RequestParam(name = "min_progress", required = false) Integer minProgress,
            @RequestParam(name = "max_progress", required = false) Integer maxProgress,
            @RequestParam(name = "min_goal", required = false) Integer minGoal,
            @RequestParam(name = "max_goal", required = false) Integer maxGoal,
            @RequestParam(name = "deadline_within_days", required = false) Integer deadlineWithinDays,
            @RequestParam(value = "sort", required = false) String sort,
            @RequestParam(defaultValue = "0") int skip,
            @RequestParam(defaultValue = "20") int limit) {
        return searchService.searchWorks(q, categoria, subcategoria, status, hasCampaign,
                minProgress, maxProgress, minGoal, maxGoal, deadlineWithinDays, sort, skip, limit);
    }

    @GetMapping("/search/authors")
    public Map<String, Object> searchAuthors(
            @RequestParam(required = false) String q,
            @RequestParam(required = false) String categoria,
            @RequestParam(name = "min_followers", required = false) Integer minFollowers,
            @RequestParam(defaultValue = "popular") String sort,
            @RequestParam(defaultValue = "0") int skip,
            @RequestParam(defaultValue = "20") int limit) {
        return searchService.searchAuthors(q, categoria, minFollowers, sort, skip, limit);
    }

    @GetMapping("/search/faceted")
    public Map<String, Object> facetedSearch(
            @RequestParam(required = false) String q,
            @RequestParam(required = false) String categoria,
            @RequestParam(required = false) String subcategoria,
            @RequestParam(name = "tipo_projeto", required = false) String tipoProjeto,
            @RequestParam(name = "classificacao_cultural", required = false) String classificacaoCultural,
            @RequestParam(required = false) String tags,
            @RequestParam(name = "faixa_meta", required = false) String faixaMeta,
            @RequestParam(name = "faixa_progresso", required = false) String faixaProgresso,
            @RequestParam(required = false) String prazo,
            @RequestParam(name = "has_campaign", defaultValue = "true") boolean hasCampaign,
            @RequestParam(value = "sort", required = false) String sort,
            @RequestParam(defaultValue = "0") int skip,
            @RequestParam(defaultValue = "20") int limit) {
        return searchService.facetedSearch(q, categoria, subcategoria, tipoProjeto,
                classificacaoCultural, tags, faixaMeta, faixaProgresso, prazo,
                hasCampaign, sort, skip, limit);
    }

    @GetMapping("/feed")
    public Map<String, Object> getFeed(
            @RequestParam(defaultValue = "0") int skip,
            @RequestParam(defaultValue = "20") int limit) {
        return searchService.getFeed(currentUser.optional().orElse(null), skip, limit);
    }
}
