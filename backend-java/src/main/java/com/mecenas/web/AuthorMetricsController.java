package com.mecenas.web;

import com.mecenas.security.CurrentUserService;
import com.mecenas.service.AuthorMetricsService;
import java.util.Map;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

@RestController
public class AuthorMetricsController {

    private final AuthorMetricsService metricsService;
    private final CurrentUserService currentUser;

    public AuthorMetricsController(AuthorMetricsService metricsService,
                                   CurrentUserService currentUser) {
        this.metricsService = metricsService;
        this.currentUser = currentUser;
    }

    @GetMapping("/author/metrics")
    public Map<String, Object> authorMetrics(
            @RequestParam(defaultValue = "month") String period) {
        return metricsService.getAuthorMetrics(currentUser.required(), period);
    }

    @GetMapping("/works/{workId}/metrics")
    public Map<String, Object> workMetrics(@PathVariable String workId) {
        return metricsService.getWorkMetrics(workId);
    }

    @GetMapping("/author/reports")
    public Map<String, Object> authorReports() {
        return metricsService.getAuthorReports(currentUser.required());
    }
}
