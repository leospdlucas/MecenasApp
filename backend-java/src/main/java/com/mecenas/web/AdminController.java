package com.mecenas.web;

import com.mecenas.security.CurrentUserService;
import com.mecenas.service.AdminService;
import java.util.Map;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

@RestController
@RequestMapping("/admin")
public class AdminController {

    private final AdminService adminService;
    private final CurrentUserService currentUser;

    public AdminController(AdminService adminService, CurrentUserService currentUser) {
        this.adminService = adminService;
        this.currentUser = currentUser;
    }

    @GetMapping("/dashboard")
    public Map<String, Object> dashboard() {
        return adminService.getDashboard(currentUser.required());
    }

    @GetMapping("/users")
    public Map<String, Object> listUsers(
            @RequestParam(required = false) String role,
            @RequestParam(name = "kyc_status", required = false) String kycStatus,
            @RequestParam(required = false) String search,
            @RequestParam(defaultValue = "0") int skip,
            @RequestParam(defaultValue = "20") int limit) {
        return adminService.listUsers(currentUser.required(), role, kycStatus, search, skip, limit);
    }

    @GetMapping("/works")
    public Map<String, Object> listWorks(
            @RequestParam(required = false) String status,
            @RequestParam(required = false) String categoria,
            @RequestParam(defaultValue = "0") int skip,
            @RequestParam(defaultValue = "20") int limit) {
        return adminService.listWorks(currentUser.required(), status, categoria, skip, limit);
    }

    @PostMapping("/works/{workId}/moderate")
    public Map<String, Object> moderateWork(
            @PathVariable String workId,
            @RequestParam String action,
            @RequestParam(required = false) String reason) {
        return adminService.moderateWork(currentUser.required(), workId, action, reason);
    }

    @PostMapping("/users/{userId}/moderate")
    public Map<String, Object> moderateUser(
            @PathVariable String userId,
            @RequestParam String action,
            @RequestParam(required = false) String reason) {
        return adminService.moderateUser(currentUser.required(), userId, action, reason);
    }

    @GetMapping("/kyc/pending")
    public Map<String, Object> listPendingKyc(
            @RequestParam(defaultValue = "0") int skip,
            @RequestParam(defaultValue = "20") int limit) {
        return adminService.listPendingKyc(currentUser.required(), skip, limit);
    }

    @PostMapping("/kyc/{userId}/review")
    public Map<String, Object> reviewKyc(
            @PathVariable String userId,
            @RequestParam String action,
            @RequestParam(required = false) String reason) {
        return adminService.reviewKyc(currentUser.required(), userId, action, reason);
    }

    @GetMapping("/reports/financial")
    public Map<String, Object> financialReport(
            @RequestParam(defaultValue = "month") String period) {
        return adminService.getFinancialReport(currentUser.required(), period);
    }
}
