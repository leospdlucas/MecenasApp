package com.mecenas.service;

import com.fasterxml.jackson.databind.ObjectMapper;
import com.mecenas.common.ApiException;
import com.mecenas.common.OffsetPageRequest;
import com.mecenas.domain.Achievements;
import com.mecenas.domain.Achievements.Achievement;
import com.mecenas.domain.Campaign;
import com.mecenas.domain.Campaigns;
import com.mecenas.domain.CampaignStatus;
import com.mecenas.domain.Categories;
import com.mecenas.domain.ChatMessage;
import com.mecenas.domain.Live;
import com.mecenas.domain.Notification;
import com.mecenas.domain.Pledge;
import com.mecenas.domain.Role;
import com.mecenas.domain.User;
import com.mecenas.domain.Work;
import com.mecenas.domain.WorkStatus;
import com.mecenas.repository.CampaignRepository;
import com.mecenas.repository.ChatMessageRepository;
import com.mecenas.repository.LiveRepository;
import com.mecenas.repository.NotificationRepository;
import com.mecenas.repository.PledgeRepository;
import com.mecenas.repository.UserRepository;
import com.mecenas.repository.WorkRepository;
import java.time.Instant;
import java.time.OffsetDateTime;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.LinkedHashMap;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Map;
import java.util.Objects;
import java.util.Set;
import java.util.function.Function;
import java.util.stream.Collectors;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.data.domain.Sort;
import org.springframework.data.jpa.domain.Specification;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

/** Porte de routes/social.py: gamificacao, chat, notificacoes, matching e lives. */
@Service
@Transactional
public class SocialService {

    private static final Logger log = LoggerFactory.getLogger(SocialService.class);

    // Constantes de pontuacao para matching
    private static final double MATCH_PARTNER_BASE = 0.7;
    private static final double MATCH_SPONSOR_BASE_NO_PREF = 0.6;
    private static final double MATCH_SPONSOR_BASE_WITH_PREF = 0.8;
    private static final double MATCH_TAG_BONUS = 0.15;
    private static final double MATCH_RAISED_BONUS = 0.1;
    private static final double MATCH_PROGRESS_BONUS = 0.1;
    private static final double MATCH_AUTHOR_PARTNER_SCORE = 0.75;
    private static final double MATCH_AUTHOR_SPONSOR_SCORE = 0.7;

    private final UserRepository userRepository;
    private final WorkRepository workRepository;
    private final CampaignRepository campaignRepository;
    private final PledgeRepository pledgeRepository;
    private final NotificationRepository notificationRepository;
    private final ChatMessageRepository chatMessageRepository;
    private final LiveRepository liveRepository;
    private final NotificationService notificationService;
    private final GamificationService gamificationService;
    private final ReputationService reputationService;
    private final EmailService emailService;
    private final ObjectMapper objectMapper;

    public SocialService(UserRepository userRepository,
                         WorkRepository workRepository,
                         CampaignRepository campaignRepository,
                         PledgeRepository pledgeRepository,
                         NotificationRepository notificationRepository,
                         ChatMessageRepository chatMessageRepository,
                         LiveRepository liveRepository,
                         NotificationService notificationService,
                         GamificationService gamificationService,
                         ReputationService reputationService,
                         EmailService emailService,
                         ObjectMapper objectMapper) {
        this.userRepository = userRepository;
        this.workRepository = workRepository;
        this.campaignRepository = campaignRepository;
        this.pledgeRepository = pledgeRepository;
        this.notificationRepository = notificationRepository;
        this.chatMessageRepository = chatMessageRepository;
        this.liveRepository = liveRepository;
        this.notificationService = notificationService;
        this.gamificationService = gamificationService;
        this.reputationService = reputationService;
        this.emailService = emailService;
        this.objectMapper = objectMapper;
    }

    @SuppressWarnings("unchecked")
    private Map<String, Object> toMap(Object entity) {
        return objectMapper.convertValue(entity, Map.class);
    }

    // ===== Gamificacao =====

    public Map<String, Object> listAchievements() {
        return Map.of(
                "achievements", new ArrayList<>(Achievements.ALL.values()),
                "categories", List.of("donation", "engagement", "author", "account", "streak"));
    }

    public Map<String, Object> getUserAchievements(String userId) {
        User user = userRepository.findById(userId)
                .orElseThrow(() -> ApiException.notFound("Usuário não encontrado"));
        List<Achievement> unlocked = user.achievements.stream()
                .map(Achievements.ALL::get)
                .filter(Objects::nonNull)
                .toList();
        int total = Achievements.ALL.size();
        double percentage = Math.round(unlocked.size() * 1000.0 / total) / 10.0;

        Map<String, Object> response = new LinkedHashMap<>();
        response.put("user_id", userId);
        response.put("achievements", unlocked);
        response.put("total_points", user.points);
        response.put("progress", Map.of(
                "unlocked", unlocked.size(),
                "total", total,
                "percentage", percentage));
        response.put("streak_days", user.streakDays);
        return response;
    }

    public Map<String, Object> getLeaderboard(int limit) {
        Specification<User> hasPoints = (root, q, cb) -> cb.greaterThan(root.get("points"), 0);
        List<User> users = userRepository.findAll(hasPoints,
                        OffsetPageRequest.of(0, limit, Sort.by(Sort.Direction.DESC, "points")))
                .getContent();

        List<Map<String, Object>> leaderboard = new ArrayList<>();
        int rank = 1;
        for (User user : users) {
            Map<String, Object> entry = new LinkedHashMap<>();
            entry.put("rank", rank++);
            entry.put("user_id", user.id);
            entry.put("name", user.displayName());
            entry.put("points", user.points);
            entry.put("reputation_level", user.reputationLevel);
            entry.put("achievements_count", user.achievements.size());
            leaderboard.add(entry);
        }
        long totalParticipants = userRepository.count(hasPoints);
        return Map.of("leaderboard", leaderboard, "total_participants", totalParticipants);
    }

    public Map<String, Object> registerActivity(User user) {
        gamificationService.updateUserStreak(user.id);
        List<String> newAchievements = gamificationService.checkAndAwardAchievements(user.id);
        User fresh = userRepository.findById(user.id).orElse(user);

        Map<String, Object> response = new LinkedHashMap<>();
        response.put("streak_days", fresh.streakDays);
        response.put("new_achievements", newAchievements.stream()
                .map(Achievements.ALL::get).filter(Objects::nonNull).toList());
        response.put("total_points", fresh.points);
        return response;
    }

    public Map<String, Object> getUserReputation(String userId) {
        // Endpoint publico: NAO expor e-mail (era um vazamento de PII, qualquer
        // um enumerava IDs e coletava e-mails + total doado).
        if (!userRepository.existsById(userId)) {
            throw ApiException.notFound("Usuário não encontrado");
        }
        Map<String, Object> reputation = reputationService.updateUserReputation(userId);

        Map<String, Object> response = new LinkedHashMap<>();
        response.put("user_id", userId);
        response.put("reputation_level", reputation.get("level"));
        response.put("total_donated_brl", reputation.get("total_donated_brl"));
        response.put("campaigns_funded", reputation.get("campaigns_funded"));
        response.put("updated_at", Instant.now().toString());
        return response;
    }

    // ===== Chat =====

    public Map<String, Object> sendMessage(User user, String toUserEmail, String message,
                                           String workId) {
        User toUser = userRepository.findByEmail(toUserEmail)
                .orElseThrow(() -> ApiException.notFound("Usuário não encontrado"));

        ChatMessage chatMessage = new ChatMessage();
        chatMessage.fromUserId = user.id;
        chatMessage.toUserId = toUser.id;
        chatMessage.workId = workId;
        chatMessage.message = message;
        chatMessageRepository.save(chatMessage);
        log.info("Mensagem enviada id={} de={} para={} obra={}",
                chatMessage.id, user.id, toUser.id, workId);

        notificationService.createNotification(toUser.id, "new_message",
                "Nova mensagem",
                user.email + " enviou uma mensagem",
                "/chat/" + user.id, null);

        Boolean pref = toUser.emailPreferences == null ? null
                : toUser.emailPreferences.get("email_new_message");
        if (pref == null || pref) {
            String workTitle = null;
            if (workId != null) {
                workTitle = workRepository.findById(workId).map(w -> w.titulo).orElse(null);
            }
            emailService.sendNewMessageNotification(toUser.email,
                    user.email.split("@")[0], message, workTitle);
        }

        Map<String, Object> response = new LinkedHashMap<>();
        response.put("id", chatMessage.id);
        response.put("message", "Message sent");
        response.put("created_at", chatMessage.createdAt.toString());
        return response;
    }

    public List<Map<String, Object>> listConversations(User user) {
        List<ChatMessage> messages = chatMessageRepository
                .findTop100ByFromUserIdOrToUserIdOrderByCreatedAtDesc(user.id, user.id);

        Map<String, Map<String, Object>> conversations = new LinkedHashMap<>();
        for (ChatMessage msg : messages) {
            String otherUserId = msg.fromUserId.equals(user.id) ? msg.toUserId : msg.fromUserId;
            Map<String, Object> conversation = conversations.get(otherUserId);
            if (conversation == null) {
                User other = userRepository.findById(otherUserId).orElse(null);
                conversation = new LinkedHashMap<>();
                conversation.put("user_id", otherUserId);
                conversation.put("user_email", other == null ? null : other.email);
                conversation.put("user_name", other == null ? null : other.fullName);
                conversation.put("last_message", msg.message);
                conversation.put("last_message_at", msg.createdAt.toString());
                conversation.put("unread_count", 0);
                conversations.put(otherUserId, conversation);
            }
            if (msg.toUserId.equals(user.id) && !msg.read) {
                conversation.put("unread_count", (int) conversation.get("unread_count") + 1);
            }
        }
        return new ArrayList<>(conversations.values());
    }

    public List<ChatMessage> getConversationMessages(User user, String otherUserId) {
        // Marca como lida ANTES de carregar, para a resposta refletir read=true
        // (o UPDATE em massa nao atualiza entidades ja carregadas na sessao).
        chatMessageRepository.markConversationRead(otherUserId, user.id);
        return chatMessageRepository.findConversation(user.id, otherUserId);
    }

    // ===== Notificacoes =====

    public List<Notification> listNotifications(User user, int limit) {
        return notificationRepository.findByUserId(user.id,
                OffsetPageRequest.of(0, limit,
                        Sort.by(Sort.Order.asc("read"), Sort.Order.desc("createdAt"))));
    }

    public Map<String, Object> markNotificationRead(User user, String notificationId) {
        Notification notification = notificationRepository.findById(notificationId)
                .filter(n -> user.id.equals(n.userId))
                .orElseThrow(() -> ApiException.notFound("Notificação não encontrada"));
        notification.read = true;
        notificationRepository.save(notification);
        return Map.of("ok", true);
    }

    public Map<String, Object> countUnread(User user) {
        return Map.of("count", notificationRepository.countByUserIdAndReadIsFalse(user.id));
    }

    // ===== Matching e preferencias =====

    public Map<String, Object> setWorkPreferences(User user, String workId,
                                                  Map<String, Object> preferences) {
        Work work = workRepository.findById(workId).orElse(null);
        if (work == null || !work.authorId.equals(user.id)) {
            throw ApiException.forbidden("Esta não é a sua obra");
        }
        work.authorPreferences = preferences;
        workRepository.save(work);
        return Map.of("ok", true, "message", "Preferences updated");
    }

    public Map<String, Object> setPartnerInterests(User user, Map<String, Object> interests) {
        if (!user.hasRole(Role.PARTNER)) {
            throw ApiException.forbidden("Apenas parceiros podem definir interesses");
        }
        user.partnerInterests = interests;
        userRepository.save(user);
        return Map.of("ok", true, "message", "Interests updated");
    }

    public List<Map<String, Object>> getMatchingSuggestions(User user) {
        User fresh = userRepository.findById(user.id).orElse(user);
        List<Map<String, Object>> suggestions;
        if (user.hasRole(Role.PARTNER)) {
            suggestions = suggestionsForPartner(fresh);
        } else if (user.hasRole(Role.SPONSOR)) {
            suggestions = suggestionsForSponsor(fresh);
        } else if (user.hasRole(Role.AUTHOR)) {
            suggestions = suggestionsForAuthor(fresh.id);
        } else {
            suggestions = new ArrayList<>();
        }
        suggestions.sort(Comparator.comparingDouble(
                s -> -((Number) s.getOrDefault("match_score", 0)).doubleValue()));
        return suggestions;
    }

    private Map<String, Object> authorSummary(User author) {
        if (author == null) {
            return Map.of();
        }
        Map<String, Object> summary = new LinkedHashMap<>();
        summary.put("name", author.displayName());
        summary.put("reputation_level", author.reputationLevel);
        return summary;
    }

    private record BatchData(Map<String, Campaign> campaignsByWork, Map<String, User> authorsById) {
    }

    private BatchData batchFetchCampaignsAndAuthors(List<Work> works) {
        Set<String> workIds = works.stream().map(w -> w.id).collect(Collectors.toSet());
        Set<String> authorIds = works.stream().map(w -> w.authorId)
                .filter(Objects::nonNull).collect(Collectors.toSet());
        Map<String, Campaign> campaignsByWork = campaignRepository.findByWorkIdIn(workIds).stream()
                .filter(c -> c.status == CampaignStatus.ACTIVE)
                .collect(Collectors.toMap(c -> c.workId, Function.identity(), (a, b) -> a));
        Map<String, User> authorsById = userRepository.findAllById(authorIds).stream()
                .collect(Collectors.toMap(u -> u.id, Function.identity()));
        return new BatchData(campaignsByWork, authorsById);
    }

    private Map<String, Object> buildWorkSuggestion(Work work, Campaign campaign, User author,
                                                    double score, String reason) {
        Map<String, Object> suggestion = new LinkedHashMap<>();
        suggestion.put("type", "work");
        suggestion.put("work", toMap(work));
        suggestion.put("campaign", campaign == null ? null : toMap(campaign));
        suggestion.put("author", authorSummary(author));
        suggestion.put("match_score", Math.min(Math.round(score * 100) / 100.0, 1.0));
        suggestion.put("reason", reason);
        return suggestion;
    }

    private static List<String> stringList(Object value) {
        if (value instanceof List<?> list) {
            return list.stream().map(String::valueOf).toList();
        }
        return List.of();
    }

    private List<Map<String, Object>> suggestionsForPartner(User user) {
        Map<String, Object> interests = user.partnerInterests == null
                ? Map.of() : user.partnerInterests;
        List<String> categories = stringList(interests.get("categories"));
        if (categories.isEmpty()) {
            return new ArrayList<>();
        }
        List<Work> works = workRepository.findByCategoriaInAndStatus(
                categories, WorkStatus.ACTIVE, OffsetPageRequest.of(0, 15));
        if (works.isEmpty()) {
            return new ArrayList<>();
        }
        BatchData batch = batchFetchCampaignsAndAuthors(works);
        List<String> interestTags = stringList(interests.get("tags"));

        List<Map<String, Object>> suggestions = new ArrayList<>();
        for (Work work : works) {
            double score = MATCH_PARTNER_BASE;
            if (work.tags != null && work.tags.stream().anyMatch(interestTags::contains)) {
                score += MATCH_TAG_BONUS;
            }
            Campaign campaign = batch.campaignsByWork().get(work.id);
            if (campaign != null && campaign.raisedBrl > 0) {
                score += MATCH_RAISED_BONUS;
            }
            Categories.CategoryInfo cat = Categories.CATEGORIES.get(work.categoria);
            String catName = cat != null ? cat.name() : work.categoria;
            suggestions.add(buildWorkSuggestion(work, campaign,
                    batch.authorsById().get(work.authorId), score, "Categoria: " + catName));
        }
        return suggestions;
    }

    private List<Map<String, Object>> suggestionsForSponsor(User user) {
        Map<String, Object> prefs = user.sponsorPreferences == null
                ? Map.of() : user.sponsorPreferences;
        List<String> favCats = stringList(prefs.get("favorite_categories"));

        Specification<Work> spec = (root, q, cb) -> cb.equal(root.get("status"), WorkStatus.ACTIVE);
        if (!favCats.isEmpty()) {
            spec = spec.and((root, q, cb) -> root.get("categoria").in(favCats));
        }
        List<Work> works = workRepository.findAll(spec,
                        OffsetPageRequest.of(0, 15, Sort.by(Sort.Direction.DESC, "createdAt")))
                .getContent();
        if (works.isEmpty()) {
            return new ArrayList<>();
        }
        BatchData batch = batchFetchCampaignsAndAuthors(works);

        List<Map<String, Object>> suggestions = new ArrayList<>();
        for (Work work : works) {
            double score = favCats.isEmpty() ? MATCH_SPONSOR_BASE_NO_PREF : MATCH_SPONSOR_BASE_WITH_PREF;
            Campaign campaign = batch.campaignsByWork().get(work.id);
            if (campaign != null && campaign.metaBrl > 0) {
                double progress = campaign.raisedBrl * 100.0 / campaign.metaBrl;
                if (progress > 20 && progress < 80) {
                    score += MATCH_PROGRESS_BONUS;
                }
            }
            Categories.CategoryInfo cat = Categories.CATEGORIES.get(work.categoria);
            String catName = cat != null ? cat.name()
                    : work.categoria == null ? "Projeto" : work.categoria;
            suggestions.add(buildWorkSuggestion(work, campaign,
                    batch.authorsById().get(work.authorId), score, catName));
        }
        return suggestions;
    }

    private List<Map<String, Object>> suggestionsForAuthor(String userId) {
        List<Work> works = workRepository.findByAuthorId(userId);
        List<String> authorCategories = works.stream().map(w -> w.categoria)
                .filter(Objects::nonNull).distinct().toList();
        if (authorCategories.isEmpty()) {
            return new ArrayList<>();
        }
        List<Map<String, Object>> suggestions = new ArrayList<>();

        String catsLabel = authorCategories.stream().limit(3)
                .map(c -> {
                    Categories.CategoryInfo cat = Categories.CATEGORIES.get(c);
                    return cat != null ? cat.name() : c;
                })
                .collect(Collectors.joining(", "));

        // Interesses/preferencias sao JSONB; o filtro de categorias e feito em
        // memoria (volume pequeno). Otimizar com query nativa se crescer.
        List<User> partners = userRepository
                .findByRolesContaining(Role.PARTNER, OffsetPageRequest.of(0, 200)).stream()
                .filter(p -> stringList(p.partnerInterests == null
                        ? null : p.partnerInterests.get("categories"))
                        .stream().anyMatch(authorCategories::contains))
                .limit(10).toList();
        for (User partner : partners) {
            Map<String, Object> partnerMap = new LinkedHashMap<>();
            partnerMap.put("id", partner.id);
            partnerMap.put("email", partner.email);
            partnerMap.put("company_name", partner.companyName);
            partnerMap.put("reputation_level", partner.reputationLevel);

            Map<String, Object> suggestion = new LinkedHashMap<>();
            suggestion.put("type", "partner");
            suggestion.put("partner", partnerMap);
            suggestion.put("match_score", MATCH_AUTHOR_PARTNER_SCORE);
            suggestion.put("reason", "Interesse em: " + catsLabel);
            suggestions.add(suggestion);
        }

        List<User> sponsors = userRepository
                .findByRolesContaining(Role.SPONSOR, OffsetPageRequest.of(0, 200)).stream()
                .filter(s -> stringList(s.sponsorPreferences == null
                        ? null : s.sponsorPreferences.get("favorite_categories"))
                        .stream().anyMatch(authorCategories::contains))
                .limit(10).toList();
        for (User sponsor : sponsors) {
            Map<String, Object> sponsorMap = new LinkedHashMap<>();
            sponsorMap.put("id", sponsor.id);
            sponsorMap.put("name", sponsor.displayName());
            sponsorMap.put("reputation_level", sponsor.reputationLevel);
            sponsorMap.put("total_donated_brl", sponsor.totalDonatedBrl);

            Map<String, Object> suggestion = new LinkedHashMap<>();
            suggestion.put("type", "sponsor");
            suggestion.put("sponsor", sponsorMap);
            suggestion.put("match_score", MATCH_AUTHOR_SPONSOR_SCORE);
            suggestion.put("reason", "Apoiador interessado em suas categorias");
            suggestions.add(suggestion);
        }
        return suggestions;
    }

    // ===== Lives =====

    public Map<String, Object> createLive(User user, String title, String description,
                                          String platform, String link, String scheduledAt,
                                          String workId) {
        if (!user.hasRole(Role.AUTHOR)) {
            throw ApiException.forbidden("Apenas autores podem criar lives");
        }
        Live live = new Live();
        live.authorId = user.id;
        live.workId = workId;
        live.title = title;
        live.description = description;
        live.platform = platform;
        live.link = link;
        live.scheduledAt = parseIso(scheduledAt);
        liveRepository.save(live);
        log.info("Live agendada id={} autor={} obra={} plataforma={} em={}",
                live.id, user.id, workId, platform, scheduledAt);

        if (workId != null && !workId.isBlank()) {
            // Avisa os apoiadores de todas as campanhas da obra (inclusive as já encerradas).
            {
                Set<String> supporterIds = new LinkedHashSet<>();
                for (Campaign campaign : campaignRepository.findByWorkId(workId)) {
                    for (Pledge pledge : pledgeRepository
                            .findByCampaignIdAndStatus(campaign.id, "PAID")) {
                        supporterIds.add(pledge.userId);
                    }
                }
                for (String supporterId : supporterIds) {
                    notificationService.createNotification(supporterId, "live_scheduled",
                            "Nova Live: " + title,
                            user.email + " agendou uma live para " + scheduledAt,
                            "/lives/" + live.id, null);
                }
            }
        }
        return Map.of("id", live.id, "message", "Live created", "link", link);
    }

    private static Instant parseIso(String iso) {
        try {
            return OffsetDateTime.parse(iso).toInstant();
        } catch (Exception e) {
            try {
                return java.time.LocalDateTime.parse(iso).toInstant(java.time.ZoneOffset.UTC);
            } catch (Exception e2) {
                throw ApiException.badRequest("Data inválida: " + iso);
            }
        }
    }

    public List<Live> listLives(boolean upcomingOnly) {
        Sort sort = Sort.by(Sort.Direction.ASC, "scheduledAt");
        if (upcomingOnly) {
            return liveRepository.findByScheduledAtGreaterThanEqual(
                    Instant.now(), OffsetPageRequest.of(0, 50, sort));
        }
        return liveRepository.findAll(OffsetPageRequest.of(0, 50, sort)).getContent();
    }

    public Map<String, Object> registerForLive(User user, String liveId) {
        Live live = liveRepository.findById(liveId)
                .orElseThrow(() -> ApiException.notFound("Live não encontrada"));
        if (!live.attendees.contains(user.id)) {
            live.attendees.add(user.id);
            liveRepository.save(live);
        }
        return Map.of("ok", true, "message", "Registered for live");
    }
}
