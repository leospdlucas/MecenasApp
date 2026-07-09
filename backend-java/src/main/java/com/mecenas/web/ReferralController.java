package com.mecenas.web;

import com.mecenas.domain.User;
import com.mecenas.security.CurrentUserService;
import com.mecenas.service.ReferralService;
import jakarta.validation.constraints.NotBlank;
import java.util.List;
import java.util.Map;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RestController;

@RestController
public class ReferralController {

    private final ReferralService referralService;
    private final CurrentUserService currentUser;

    public ReferralController(ReferralService referralService, CurrentUserService currentUser) {
        this.referralService = referralService;
        this.currentUser = currentUser;
    }

    /** Corpo do POST /referrals/track (publico, sem auth). */
    public record ReferralTrackRequest(@NotBlank String referralCode,
                                       String sourceHandle,
                                       String landingUrl) {
    }

    @GetMapping("/me/referral-code")
    public Map<String, Object> myReferralCode() {
        User user = currentUser.required();
        return Map.of("code", referralService.getOrCreateReferralCode(user.id), "user_id", user.id);
    }

    @PostMapping("/referrals/track")
    public Map<String, Object> track(@RequestBody ReferralTrackRequest request) {
        return referralService.trackClick(request.referralCode(), request.sourceHandle());
    }

    @GetMapping("/referrals/me")
    public List<Map<String, Object>> myReferrals() {
        return referralService.listMyReferrals(currentUser.required().id);
    }

    @GetMapping("/referrals/stats")
    public Map<String, Object> stats() {
        return referralService.stats(currentUser.required().id);
    }
}
