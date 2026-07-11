package com.mecenas.web;

import com.mecenas.domain.Role;
import com.mecenas.security.CurrentUserService;
import com.mecenas.service.LgpdService;
import com.mecenas.service.UserService;
import com.mecenas.web.dto.DeleteAccountRequest;
import com.mecenas.web.dto.KycSubmissionRequest;
import jakarta.validation.Valid;
import java.util.Map;
import org.springframework.web.bind.annotation.DeleteMapping;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

@RestController
public class UserController {

    private final UserService userService;
    private final LgpdService lgpdService;
    private final CurrentUserService currentUser;

    public UserController(UserService userService, LgpdService lgpdService,
                          CurrentUserService currentUser) {
        this.userService = userService;
        this.lgpdService = lgpdService;
        this.currentUser = currentUser;
    }

    // ===== LGPD =====

    /** Exporta todos os dados do titular (portabilidade, LGPD art. 18). */
    @GetMapping("/users/me/export")
    public Map<String, Object> exportMyData() {
        return lgpdService.exportData(currentUser.required().email);
    }

    /** Exclui a conta do titular (anonimização; exige a senha no corpo). */
    @DeleteMapping("/users/me")
    public Map<String, Object> deleteMyAccount(@Valid @RequestBody DeleteAccountRequest request) {
        return lgpdService.deleteAccount(currentUser.required().email, request.password());
    }

    // ===== KYC =====

    @PostMapping("/kyc/submit")
    public Map<String, Object> submitKyc(@Valid @RequestBody KycSubmissionRequest request) {
        return userService.submitKyc(currentUser.required(), request);
    }

    @GetMapping("/kyc/status")
    public Map<String, Object> kycStatus() {
        return userService.getKycStatus(currentUser.required());
    }

    // ===== Roles =====

    @PostMapping("/users/upgrade-role")
    public Map<String, Object> upgradeRole(@RequestParam("target_role") Role targetRole) {
        return userService.upgradeRole(currentUser.required(), targetRole);
    }

    /** Correcao de seguranca: no Python este endpoint nao exigia autenticacao. */
    @PostMapping("/users/promote")
    public Map<String, Object> promoteUser(@RequestParam String email,
                                           @RequestParam Role role) {
        return userService.promoteUser(currentUser.required(), email, role);
    }

    // ===== Sponsors =====

    @PostMapping("/sponsors/preferences")
    public Map<String, Object> setSponsorPreferences(@RequestBody Map<String, Object> preferences) {
        return userService.setSponsorPreferences(currentUser.required(), preferences);
    }

    @GetMapping("/sponsors/dashboard")
    public Map<String, Object> sponsorDashboard() {
        return userService.getSponsorDashboard(currentUser.required());
    }

    // ===== Planos =====

    @GetMapping("/plans/info")
    public Map<String, Object> plansInfo() {
        return userService.getPlansInfo();
    }

    @GetMapping("/plans/my-plan")
    public Map<String, Object> myPlan() {
        return userService.getMyPlan(currentUser.required());
    }

    @PostMapping("/plans/upgrade/checkout")
    public Map<String, Object> planUpgradeCheckout(@RequestParam("plan_period") String planPeriod) {
        return userService.createPlanUpgradeCheckout(currentUser.required(), planPeriod);
    }
}
