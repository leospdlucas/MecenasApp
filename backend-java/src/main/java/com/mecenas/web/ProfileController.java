package com.mecenas.web;

import com.mecenas.security.CurrentUserService;
import com.mecenas.service.ProfileService;
import jakarta.validation.constraints.NotBlank;
import java.util.Map;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PatchMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

@RestController
public class ProfileController {

    private final ProfileService profileService;
    private final CurrentUserService currentUser;

    public ProfileController(ProfileService profileService, CurrentUserService currentUser) {
        this.profileService = profileService;
        this.currentUser = currentUser;
    }

    /** Corpo do PATCH /me/handle. */
    public record HandleUpdateRequest(@NotBlank String handle) {
    }

    @GetMapping("/handle/check")
    public Map<String, Object> checkHandle(@RequestParam String handle) {
        return profileService.checkHandle(handle);
    }

    @PatchMapping("/me/handle")
    public Map<String, Object> setHandle(@RequestBody HandleUpdateRequest request) {
        return profileService.setHandle(currentUser.required(), request.handle());
    }

    @PostMapping("/me/handle/auto")
    public Map<String, Object> autoGenerateHandle() {
        return profileService.autoGenerateHandle(currentUser.required());
    }

    @GetMapping("/profiles/by-handle/{handle}")
    public Map<String, Object> getPublicProfile(@PathVariable String handle) {
        return profileService.getPublicProfile(handle);
    }

    @PatchMapping("/me/profile")
    public Map<String, Object> updateMyProfile(@RequestBody Map<String, Object> payload) {
        return profileService.updateMyProfile(currentUser.required(), payload);
    }
}
