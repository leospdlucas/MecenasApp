package com.mecenas.service;

import com.fasterxml.jackson.databind.ObjectMapper;
import com.mecenas.common.ApiException;
import com.mecenas.domain.Campaign;
import com.mecenas.domain.CampaignStatus;
import com.mecenas.domain.Role;
import com.mecenas.domain.SponsorshipStatus;
import com.mecenas.domain.User;
import com.mecenas.domain.Work;
import com.mecenas.domain.WorkStatus;
import com.mecenas.repository.CampaignRepository;
import com.mecenas.repository.CampaignUpdateRepository;
import com.mecenas.repository.FollowRepository;
import com.mecenas.repository.SponsorshipRepository;
import com.mecenas.repository.SponsorshipTierRepository;
import com.mecenas.repository.UserRepository;
import com.mecenas.repository.WorkRepository;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.function.Function;
import java.util.regex.Pattern;
import java.util.stream.Collectors;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.data.domain.PageRequest;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

/** Porte de routes/profiles.py: handle e perfil publico (/@handle). */
@Service
@Transactional
public class ProfileService {

    private static final Logger log = LoggerFactory.getLogger(ProfileService.class);

    private static final Pattern HANDLE_REGEX = Pattern.compile("^[a-z0-9][a-z0-9_.-]{2,29}$");

    private static final Set<String> RESERVED_HANDLES = Set.of(
            "admin", "api", "auth", "login", "logout", "register", "settings",
            "dashboard", "explore", "search", "matching", "lives", "galleries",
            "achievements", "reputation", "kyc", "chat", "works", "campaigns",
            "notifications", "me", "support", "help", "about", "contact", "terms",
            "privacy", "mecenas", "system", "root");

    private final UserRepository userRepository;
    private final WorkRepository workRepository;
    private final CampaignRepository campaignRepository;
    private final SponsorshipTierRepository tierRepository;
    private final SponsorshipRepository sponsorshipRepository;
    private final FollowRepository followRepository;
    private final CampaignUpdateRepository campaignUpdateRepository;
    private final ObjectMapper objectMapper;

    public ProfileService(UserRepository userRepository,
                          WorkRepository workRepository,
                          CampaignRepository campaignRepository,
                          SponsorshipTierRepository tierRepository,
                          SponsorshipRepository sponsorshipRepository,
                          FollowRepository followRepository,
                          CampaignUpdateRepository campaignUpdateRepository,
                          ObjectMapper objectMapper) {
        this.userRepository = userRepository;
        this.workRepository = workRepository;
        this.campaignRepository = campaignRepository;
        this.tierRepository = tierRepository;
        this.sponsorshipRepository = sponsorshipRepository;
        this.followRepository = followRepository;
        this.campaignUpdateRepository = campaignUpdateRepository;
        this.objectMapper = objectMapper;
    }

    // ===== Handle =====

    public Map<String, Object> checkHandle(String rawHandle) {
        String handle = rawHandle.toLowerCase().strip();
        if (!HANDLE_REGEX.matcher(handle).matches()) {
            return Map.of("available", false, "reason", "Formato inválido");
        }
        if (RESERVED_HANDLES.contains(handle)) {
            return Map.of("available", false, "reason", "Handle reservado");
        }
        if (userRepository.findByHandle(handle).isPresent()) {
            return Map.of("available", false, "reason", "Já em uso");
        }
        return Map.of("available", true);
    }

    public Map<String, Object> setHandle(User user, String rawHandle) {
        String handle = rawHandle.toLowerCase().strip();
        if (!HANDLE_REGEX.matcher(handle).matches()) {
            throw ApiException.badRequest(
                    "Handle inválido (3-30 caracteres, apenas letras, números, '_', '.', '-')");
        }
        if (RESERVED_HANDLES.contains(handle)) {
            throw ApiException.badRequest("Handle reservado pelo sistema");
        }
        boolean takenByOther = userRepository.findByHandle(handle)
                .map(existing -> !existing.id.equals(user.id))
                .orElse(false);
        if (takenByOther) {
            throw new ApiException(org.springframework.http.HttpStatus.CONFLICT, "Handle já em uso");
        }
        user.handle = handle;
        userRepository.save(user);
        log.info("Handle público definido usuário={} handle=@{}", user.id, handle);
        return Map.of("ok", true, "handle", handle);
    }

    public Map<String, Object> autoGenerateHandle(User user) {
        if (user.handle != null && !user.handle.isBlank()) {
            return Map.of("ok", true, "handle", user.handle);
        }
        String source = user.fullName != null && !user.fullName.isBlank()
                ? user.fullName
                : user.email.split("@")[0];
        String base = slugify(source);
        if (RESERVED_HANDLES.contains(base) || base.length() < 3) {
            base = "user-" + user.id.substring(0, 8);
        }
        String handle = ensureUniqueHandle(base);
        user.handle = handle;
        userRepository.save(user);
        log.info("Handle público definido usuário={} handle=@{}", user.id, handle);
        return Map.of("ok", true, "handle", handle);
    }

    private static String slugify(String text) {
        String slug = text.toLowerCase().replaceAll("[^a-z0-9]+", "-");
        slug = slug.replaceAll("^-+|-+$", "");
        if (slug.length() > 30) {
            slug = slug.substring(0, 30);
        }
        return slug.isEmpty() ? "user" : slug;
    }

    private String ensureUniqueHandle(String base) {
        String candidate = base;
        int suffix = 0;
        while (userRepository.findByHandle(candidate).isPresent()) {
            suffix++;
            candidate = base + suffix;
        }
        return candidate;
    }

    // ===== Perfil publico =====

    @SuppressWarnings("unchecked")
    private Map<String, Object> toMap(Object entity) {
        return objectMapper.convertValue(entity, Map.class);
    }

    public Map<String, Object> getPublicProfile(String rawHandle) {
        String handle = rawHandle.toLowerCase().strip();
        User user = userRepository.findByHandle(handle)
                .orElseThrow(() -> ApiException.notFound("Perfil não encontrado"));
        boolean isAuthor = user.hasRole(Role.AUTHOR);

        List<Map<String, Object>> works = isAuthor ? loadAuthorWorks(user.id) : List.of();
        List<?> tiers = isAuthor
                ? tierRepository.findByAuthorIdAndIsActiveIsTrueOrderBySortOrderAscPriceBrlMonthlyAsc(user.id)
                : List.of();
        Map<String, Object> stats = calculateStats(user.id, works, isAuthor);
        List<?> recentUpdates = isAuthor ? loadRecentUpdates(works) : List.of();

        Map<String, Object> response = new LinkedHashMap<>();
        response.put("user", buildPublicUser(user));
        response.put("works", works);
        response.put("tiers", tiers);
        response.put("stats", stats);
        response.put("recent_updates", recentUpdates);
        return response;
    }

    /** Dados publicos do usuario, nunca expoe email/senha/CPF/CNPJ. */
    private Map<String, Object> buildPublicUser(User user) {
        Map<String, Object> publicUser = new LinkedHashMap<>();
        publicUser.put("id", user.id);
        publicUser.put("handle", user.handle);
        publicUser.put("name", user.fullName != null && !user.fullName.isBlank()
                ? user.fullName : user.displayName());
        publicUser.put("bio", user.bio);
        publicUser.put("avatar_url", user.avatarUrl);
        publicUser.put("cover_url", user.coverUrl);
        publicUser.put("social_links", user.socialLinks == null ? Map.of() : user.socialLinks);
        publicUser.put("reputation_level", user.reputationLevel);
        publicUser.put("achievements", user.achievements == null ? List.of() : user.achievements);
        publicUser.put("is_kyc_verified", "approved".equals(user.kycStatus));
        publicUser.put("roles", user.roles);
        publicUser.put("created_at", user.createdAt == null ? null : user.createdAt.toString());
        return publicUser;
    }

    private List<Map<String, Object>> loadAuthorWorks(String userId) {
        List<Work> works = workRepository.findByAuthorIdAndStatusOrderByCreatedAtDesc(
                userId, WorkStatus.ACTIVE, PageRequest.of(0, 50));
        if (works.isEmpty()) {
            return List.of();
        }
        Map<String, Campaign> campaignsByWork = campaignRepository
                .findByWorkIdIn(works.stream().map(w -> w.id).collect(Collectors.toSet()))
                .stream()
                .filter(c -> c.status == CampaignStatus.ACTIVE)
                .collect(Collectors.toMap(c -> c.workId, Function.identity(), (a, b) -> a));

        List<Map<String, Object>> result = new ArrayList<>();
        for (Work work : works) {
            Map<String, Object> doc = toMap(work);
            Campaign campaign = campaignsByWork.get(work.id);
            doc.put("campaign", campaign == null ? null : toMap(campaign));
            result.add(doc);
        }
        return result;
    }

    private Map<String, Object> calculateStats(String userId, List<Map<String, Object>> works,
                                               boolean isAuthor) {
        // O Python contava follows por "author_id", campo que nem existe na
        // tabela (sempre dava zero). Aqui usamos followed_id, que é o correto.
        long followersCount = followRepository.countByFollowedId(userId);
        Map<String, Object> stats = new LinkedHashMap<>();
        if (!isAuthor) {
            stats.put("works_count", 0);
            stats.put("followers_count", followersCount);
            stats.put("total_raised_brl", 0);
            stats.put("active_patrons", 0);
            return stats;
        }
        List<String> workIds = works.stream()
                .map(w -> String.valueOf(w.get("id"))).toList();
        long totalRaised = workIds.isEmpty() ? 0
                : campaignRepository.findByWorkIdIn(workIds).stream()
                        // campanha FAILED foi estornada: não conta como arrecadado
                        .filter(c -> c.status != CampaignStatus.FAILED)
                        .mapToLong(c -> c.raisedBrl).sum();
        long activePatrons = sponsorshipRepository
                .countByAuthorIdAndStatus(userId, SponsorshipStatus.ACTIVE);

        stats.put("works_count", works.size());
        stats.put("followers_count", followersCount);
        stats.put("total_raised_brl", totalRaised);
        stats.put("active_patrons", activePatrons);
        return stats;
    }

    private List<?> loadRecentUpdates(List<Map<String, Object>> works) {
        if (works.isEmpty()) {
            return List.of();
        }
        List<String> workIds = works.stream()
                .map(w -> String.valueOf(w.get("id"))).toList();
        return campaignUpdateRepository
                .findByWorkIdInOrderByCreatedAtDesc(workIds, PageRequest.of(0, 10));
    }

    // ===== Editar perfil =====

    public Map<String, Object> updateMyProfile(User user, Map<String, Object> payload) {
        List<String> updatedFields = new ArrayList<>();
        if (payload.containsKey("bio")) {
            String bio = payload.get("bio") == null ? null : String.valueOf(payload.get("bio"));
            if (bio != null && bio.length() > 500) {
                throw ApiException.badRequest("Bio muito longa (máx 500 caracteres)");
            }
            user.bio = bio;
            updatedFields.add("bio");
        }
        if (payload.containsKey("avatar_url")) {
            user.avatarUrl = payload.get("avatar_url") == null
                    ? null : String.valueOf(payload.get("avatar_url"));
            updatedFields.add("avatar_url");
        }
        if (payload.containsKey("cover_url")) {
            user.coverUrl = payload.get("cover_url") == null
                    ? null : String.valueOf(payload.get("cover_url"));
            updatedFields.add("cover_url");
        }
        if (payload.containsKey("social_links") && payload.get("social_links") instanceof Map<?, ?> links) {
            Map<String, String> socialLinks = new HashMap<>();
            links.forEach((k, v) -> socialLinks.put(String.valueOf(k), String.valueOf(v)));
            user.socialLinks = socialLinks;
            updatedFields.add("social_links");
        }
        if (updatedFields.isEmpty()) {
            return Map.of("ok", true, "message", "Nada a atualizar");
        }
        userRepository.save(user);
        return Map.of("ok", true, "updated_fields", updatedFields);
    }
}
