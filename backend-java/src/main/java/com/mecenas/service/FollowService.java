package com.mecenas.service;

import com.mecenas.common.ApiException;
import com.mecenas.common.OffsetPageRequest;
import com.mecenas.domain.Follow;
import com.mecenas.domain.Role;
import com.mecenas.domain.User;
import com.mecenas.repository.FollowRepository;
import com.mecenas.repository.UserRepository;
import com.mecenas.repository.WorkRepository;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.HashSet;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Set;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

/** Porte do sistema de follows/favoritos de routes/users.py. */
@Service
@Transactional
public class FollowService {

    private static final Logger log = LoggerFactory.getLogger(FollowService.class);

    private final FollowRepository followRepository;
    private final UserRepository userRepository;
    private final WorkRepository workRepository;
    private final NotificationService notificationService;

    public FollowService(FollowRepository followRepository,
                         UserRepository userRepository,
                         WorkRepository workRepository,
                         NotificationService notificationService) {
        this.followRepository = followRepository;
        this.userRepository = userRepository;
        this.workRepository = workRepository;
        this.notificationService = notificationService;
    }

    public Map<String, Object> follow(User user, String authorId) {
        User author = userRepository.findById(authorId)
                .orElseThrow(() -> ApiException.notFound("Autor não encontrado"));
        if (!author.hasRole(Role.AUTHOR)) {
            throw ApiException.badRequest("O usuário não é um autor");
        }
        if (authorId.equals(user.id)) {
            throw ApiException.badRequest("Você não pode seguir a si mesmo");
        }
        if (followRepository.findByFollowerIdAndFollowedId(user.id, authorId).isPresent()) {
            return Map.of("ok", true, "message", "Already following", "following", true);
        }
        Follow follow = new Follow();
        follow.followerId = user.id;
        follow.followedId = authorId;
        followRepository.save(follow);

        userRepository.incrementFollowersCount(authorId, 1);
        userRepository.incrementFollowingCount(user.id, 1);
        notificationService.notifyNewFollower(authorId, user.id);
        log.info("Usuário {} passou a seguir autor {}", user.id, authorId);

        return Map.of("ok", true, "message", "Now following", "following", true);
    }

    public Map<String, Object> unfollow(User user, String authorId) {
        long deleted = followRepository.deleteByFollowerIdAndFollowedId(user.id, authorId);
        if (deleted > 0) {
            userRepository.incrementFollowersCount(authorId, -1);
            userRepository.incrementFollowingCount(user.id, -1);
            return Map.of("ok", true, "message", "Unfollowed", "following", false);
        }
        return Map.of("ok", true, "message", "Was not following", "following", false);
    }

    public Map<String, Object> followStatus(User userOrNull, String authorId) {
        if (userOrNull == null) {
            return Map.of("following", false);
        }
        boolean following = followRepository
                .findByFollowerIdAndFollowedId(userOrNull.id, authorId).isPresent();
        return Map.of("following", following);
    }

    private Map<String, User> usersByIdFor(List<Follow> follows,
                                           java.util.function.Function<Follow, String> idOf) {
        Set<String> ids = new HashSet<>();
        for (Follow f : follows) {
            ids.add(idOf.apply(f));
        }
        Map<String, User> byId = new HashMap<>();
        for (User u : userRepository.findAllById(ids)) {
            byId.put(u.id, u);
        }
        return byId;
    }

    public Map<String, Object> listFollowers(String authorId, int skip, int limit) {
        List<Follow> follows = followRepository.findByFollowedId(authorId,
                OffsetPageRequest.of(skip, limit));
        Map<String, User> followersById = usersByIdFor(follows, f -> f.followerId);

        List<Map<String, Object>> followers = new ArrayList<>();
        for (Follow follow : follows) {
            User follower = followersById.get(follow.followerId);
            if (follower == null) {
                continue;
            }
            Map<String, Object> entry = new LinkedHashMap<>();
            entry.put("user_id", follow.followerId);
            entry.put("email", follower.email);
            entry.put("name", follower.name);
            entry.put("reputation_level", follower.reputationLevel);
            entry.put("followed_at", follow.createdAt == null ? null : follow.createdAt.toString());
            followers.add(entry);
        }
        long total = followRepository.countByFollowedId(authorId);
        return Map.of("followers", followers, "total", total);
    }

    public Map<String, Object> listFollowing(User user, int skip, int limit) {
        List<Follow> follows = followRepository.findByFollowerId(user.id,
                OffsetPageRequest.of(skip, limit));
        Map<String, User> authorsById = usersByIdFor(follows, f -> f.followedId);

        // Contagem de obras por autor, em lote (evita N+1).
        Map<String, Long> worksByAuthor = new HashMap<>();
        for (Object[] row : workRepository.countWorksByAuthorIds(authorsById.keySet())) {
            worksByAuthor.put((String) row[0], (Long) row[1]);
        }

        List<Map<String, Object>> following = new ArrayList<>();
        for (Follow follow : follows) {
            User author = authorsById.get(follow.followedId);
            if (author == null) {
                continue;
            }
            Map<String, Object> entry = new LinkedHashMap<>();
            entry.put("author_id", follow.followedId);
            entry.put("email", author.email);
            entry.put("name", author.name);
            entry.put("followers_count", author.followersCount);
            entry.put("works_count", worksByAuthor.getOrDefault(follow.followedId, 0L));
            entry.put("followed_at", follow.createdAt == null ? null : follow.createdAt.toString());
            following.add(entry);
        }
        long total = followRepository.countByFollowerId(user.id);
        return Map.of("following", following, "total", total);
    }
}
