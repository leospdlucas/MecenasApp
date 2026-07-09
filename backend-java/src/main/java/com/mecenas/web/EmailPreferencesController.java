package com.mecenas.web;

import com.mecenas.domain.User;
import com.mecenas.repository.UserRepository;
import com.mecenas.security.CurrentUserService;
import com.mecenas.service.EmailService;
import com.mecenas.web.dto.EmailNotificationPreferences;
import java.util.LinkedHashMap;
import java.util.Map;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

/** Preferencias de notificacao por e-mail (portado de campaigns.py). */
@RestController
@RequestMapping("/notifications/email")
public class EmailPreferencesController {

    private final CurrentUserService currentUser;
    private final UserRepository userRepository;
    private final EmailService emailService;

    public EmailPreferencesController(CurrentUserService currentUser,
                                      UserRepository userRepository,
                                      EmailService emailService) {
        this.currentUser = currentUser;
        this.userRepository = userRepository;
        this.emailService = emailService;
    }

    @PostMapping("/preferences")
    public Map<String, Object> setPreferences(@RequestBody EmailNotificationPreferences preferences) {
        User user = currentUser.required();
        user.emailPreferences = preferences.toMap();
        userRepository.save(user);
        return Map.of("ok", true, "message", "Email preferences updated");
    }

    @GetMapping("/preferences")
    public Map<String, Boolean> getPreferences() {
        User user = currentUser.required();
        if (user.emailPreferences != null && !user.emailPreferences.isEmpty()) {
            return user.emailPreferences;
        }
        Map<String, Boolean> defaults = new LinkedHashMap<>();
        defaults.put("email_new_message", true);
        defaults.put("email_donation_received", true);
        defaults.put("email_campaign_milestone", true);
        defaults.put("email_live_reminder", true);
        defaults.put("email_new_offer", true);
        return defaults;
    }

    @PostMapping("/test")
    public Map<String, Object> sendTestEmail() {
        User user = currentUser.required();
        emailService.sendWelcomeEmail(user.email, user.email.split("@")[0]);
        return Map.of("ok", true, "message", "Test email queued for " + user.email);
    }
}
