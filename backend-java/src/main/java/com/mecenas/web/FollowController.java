package com.mecenas.web;

import com.mecenas.security.CurrentUserService;
import com.mecenas.service.FollowService;
import java.util.Map;
import org.springframework.web.bind.annotation.DeleteMapping;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

@RestController
public class FollowController {

    private final FollowService followService;
    private final CurrentUserService currentUser;

    public FollowController(FollowService followService, CurrentUserService currentUser) {
        this.followService = followService;
        this.currentUser = currentUser;
    }

    /** Rota fixa antes de /users/{authorId}/... — precisa vir mapeada explicitamente. */
    @GetMapping("/users/me/following")
    public Map<String, Object> listFollowing(
            @RequestParam(defaultValue = "0") int skip,
            @RequestParam(defaultValue = "20") int limit) {
        return followService.listFollowing(currentUser.required(), skip, limit);
    }

    @PostMapping("/users/{authorId}/follow")
    public Map<String, Object> follow(@PathVariable String authorId) {
        return followService.follow(currentUser.required(), authorId);
    }

    @DeleteMapping("/users/{authorId}/follow")
    public Map<String, Object> unfollow(@PathVariable String authorId) {
        return followService.unfollow(currentUser.required(), authorId);
    }

    @GetMapping("/users/{authorId}/follow/status")
    public Map<String, Object> followStatus(@PathVariable String authorId) {
        return followService.followStatus(currentUser.optional().orElse(null), authorId);
    }

    @GetMapping("/users/{authorId}/followers")
    public Map<String, Object> listFollowers(
            @PathVariable String authorId,
            @RequestParam(defaultValue = "0") int skip,
            @RequestParam(defaultValue = "20") int limit) {
        return followService.listFollowers(authorId, skip, limit);
    }
}
