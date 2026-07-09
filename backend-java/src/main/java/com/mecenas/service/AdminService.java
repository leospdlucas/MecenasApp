package com.mecenas.service;

import com.fasterxml.jackson.databind.ObjectMapper;
import com.mecenas.common.ApiException;
import com.mecenas.common.OffsetPageRequest;
import com.mecenas.domain.Campaign;
import com.mecenas.domain.CampaignStatus;
import com.mecenas.domain.Role;
import com.mecenas.domain.User;
import com.mecenas.domain.Work;
import com.mecenas.domain.WorkStatus;
import com.mecenas.repository.CampaignRepository;
import com.mecenas.repository.PledgeRepository;
import com.mecenas.repository.UserRepository;
import com.mecenas.repository.WorkRepository;
import java.time.Duration;
import java.time.Instant;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.HashSet;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Set;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.data.domain.PageRequest;
import org.springframework.data.domain.Sort;
import org.springframework.data.jpa.domain.Specification;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

/** Porte de routes/users.py (parte 2): dashboard admin, moderacao, KYC review, relatorios. */
@Service
@Transactional
public class AdminService {

    private static final Logger log = LoggerFactory.getLogger(AdminService.class);

    private final UserRepository userRepository;
    private final WorkRepository workRepository;
    private final CampaignRepository campaignRepository;
    private final PledgeRepository pledgeRepository;
    private final ObjectMapper objectMapper;

    public AdminService(UserRepository userRepository,
                        WorkRepository workRepository,
                        CampaignRepository campaignRepository,
                        PledgeRepository pledgeRepository,
                        ObjectMapper objectMapper) {
        this.userRepository = userRepository;
        this.workRepository = workRepository;
        this.campaignRepository = campaignRepository;
        this.pledgeRepository = pledgeRepository;
        this.objectMapper = objectMapper;
    }

    private static void requireAdmin(User user) {
        if (!user.hasRole(Role.ADMIN)) {
            throw ApiException.forbidden("Acesso de administrador necessário");
        }
    }

    @SuppressWarnings("unchecked")
    private Map<String, Object> toMap(Object entity) {
        return objectMapper.convertValue(entity, Map.class);
    }

    public Map<String, Object> getDashboard(User admin) {
        requireAdmin(admin);

        Map<String, Object> users = new LinkedHashMap<>();
        users.put("total", userRepository.count());
        users.put("authors", userRepository.countByRolesContaining(Role.AUTHOR));
        users.put("partners", userRepository.countByRolesContaining(Role.PARTNER));
        users.put("sponsors", userRepository.countByRolesContaining(Role.SPONSOR));

        Map<String, Object> content = new LinkedHashMap<>();
        content.put("works", workRepository.count());
        content.put("campaigns", campaignRepository.count());
        content.put("active_campaigns", campaignRepository.countByStatus(CampaignStatus.ACTIVE));

        Map<String, Object> financial = new LinkedHashMap<>();
        financial.put("total_donations", pledgeRepository.countByStatus("PAID"));
        financial.put("total_raised_brl", pledgeRepository.sumPaidTotal());

        Map<String, Object> moderation = Map.of("pending_kyc",
                userRepository.countByKycStatus("pending_review"));

        Sort recentFirst = Sort.by(Sort.Direction.DESC, "createdAt");
        List<Work> recentWorks = workRepository.findAll(PageRequest.of(0, 10, recentFirst))
                .getContent();
        List<Campaign> recentCampaigns = campaignRepository.findAll(PageRequest.of(0, 10, recentFirst))
                .getContent();

        Map<String, Object> stats = new LinkedHashMap<>();
        stats.put("users", users);
        stats.put("content", content);
        stats.put("financial", financial);
        stats.put("moderation", moderation);

        Map<String, Object> response = new LinkedHashMap<>();
        response.put("stats", stats);
        response.put("recent_works", recentWorks);
        response.put("recent_campaigns", recentCampaigns);
        return response;
    }

    public Map<String, Object> listUsers(User admin, String role, String kycStatus,
                                         String search, int skip, int limit) {
        requireAdmin(admin);
        Specification<User> spec = (root, q, cb) -> cb.conjunction();
        if (role != null && !role.isBlank()) {
            Role roleEnum;
            try {
                roleEnum = Role.valueOf(role.toUpperCase());
            } catch (IllegalArgumentException e) {
                return Map.of("users", List.of(), "total", 0, "skip", skip, "limit", limit);
            }
            spec = spec.and((root, q, cb) -> cb.isMember(roleEnum, root.get("roles")));
        }
        if (kycStatus != null && !kycStatus.isBlank()) {
            spec = spec.and((root, q, cb) -> cb.equal(root.get("kycStatus"), kycStatus));
        }
        if (search != null && !search.isBlank()) {
            String like = "%" + search.toLowerCase() + "%";
            spec = spec.and((root, q, cb) -> cb.or(
                    cb.like(cb.lower(root.get("email")), like),
                    cb.like(cb.lower(cb.coalesce(root.get("fullName"), "")), like)));
        }
        long total = userRepository.count(spec);
        List<User> users = userRepository.findAll(spec,
                        OffsetPageRequest.of(skip, limit, Sort.by(Sort.Direction.DESC, "createdAt")))
                .getContent();

        Map<String, Object> response = new LinkedHashMap<>();
        response.put("users", users);
        response.put("total", total);
        response.put("skip", skip);
        response.put("limit", limit);
        return response;
    }

    public Map<String, Object> listWorks(User admin, String status, String categoria,
                                         int skip, int limit) {
        requireAdmin(admin);
        Specification<Work> spec = (root, q, cb) -> cb.conjunction();
        if (status != null && !status.isBlank()) {
            WorkStatus workStatus;
            try {
                workStatus = WorkStatus.valueOf(status.toUpperCase());
            } catch (IllegalArgumentException e) {
                return Map.of("works", List.of(), "total", 0, "skip", skip, "limit", limit);
            }
            WorkStatus finalStatus = workStatus;
            spec = spec.and((root, q, cb) -> cb.equal(root.get("status"), finalStatus));
        }
        if (categoria != null && !categoria.isBlank()) {
            spec = spec.and((root, q, cb) -> cb.equal(root.get("categoria"), categoria.toUpperCase()));
        }
        long total = workRepository.count(spec);
        List<Work> works = workRepository.findAll(spec,
                        OffsetPageRequest.of(skip, limit, Sort.by(Sort.Direction.DESC, "createdAt")))
                .getContent();

        // Autores em lote (evita N+1: 1 query em vez de 1 por obra).
        Set<String> authorIds = new HashSet<>();
        for (Work work : works) {
            if (work.authorId != null) {
                authorIds.add(work.authorId);
            }
        }
        Map<String, User> authorsById = new HashMap<>();
        for (User author : userRepository.findAllById(authorIds)) {
            authorsById.put(author.id, author);
        }

        List<Map<String, Object>> enriched = new ArrayList<>();
        for (Work work : works) {
            Map<String, Object> doc = toMap(work);
            User author = authorsById.get(work.authorId);
            if (author != null) {
                Map<String, Object> authorMap = new LinkedHashMap<>();
                authorMap.put("email", author.email);
                authorMap.put("full_name", author.fullName);
                doc.put("author", authorMap);
            } else {
                doc.put("author", null);
            }
            enriched.add(doc);
        }

        Map<String, Object> response = new LinkedHashMap<>();
        response.put("works", enriched);
        response.put("total", total);
        response.put("skip", skip);
        response.put("limit", limit);
        return response;
    }

    public Map<String, Object> moderateWork(User admin, String workId, String action, String reason) {
        requireAdmin(admin);
        List<String> validActions = List.of("approve", "suspend", "reject");
        if (!validActions.contains(action)) {
            throw ApiException.badRequest("Invalid action. Must be one of: " + validActions);
        }
        Work work = workRepository.findById(workId)
                .orElseThrow(() -> ApiException.notFound("Obra não encontrada"));

        WorkStatus newStatus = switch (action) {
            case "approve" -> WorkStatus.ACTIVE;
            case "suspend" -> WorkStatus.DRAFT;      // volta para rascunho
            default -> WorkStatus.COMPLETED;         // reject: marca como encerrada
        };
        work.status = newStatus;
        work.moderationAction = action;
        work.moderationReason = reason;
        work.moderatedBy = admin.id;
        work.moderatedAt = Instant.now();
        workRepository.save(work);
        log.info("Admin {} moderou obra {} ação={} novoStatus={} motivo={}",
                admin.id, workId, action, newStatus, reason);

        return Map.of("ok", true, "action", action, "new_status", newStatus.name());
    }

    public Map<String, Object> moderateUser(User admin, String userId, String action, String reason) {
        requireAdmin(admin);
        List<String> validActions = List.of("ban", "suspend", "activate");
        if (!validActions.contains(action)) {
            throw ApiException.badRequest("Invalid action. Must be one of: " + validActions);
        }
        User target = userRepository.findById(userId)
                .orElseThrow(() -> ApiException.notFound("Usuário não encontrado"));

        String newStatus = switch (action) {
            case "ban" -> "banned";
            case "suspend" -> "suspended";
            default -> "active";
        };
        target.accountStatus = newStatus;
        target.moderationAction = action;
        target.moderationReason = reason;
        target.moderatedBy = admin.id;
        target.moderatedAt = Instant.now();
        userRepository.save(target);
        log.info("Admin {} moderou usuário {} ação={} novoStatus={} motivo={}",
                admin.id, userId, action, newStatus, reason);

        return Map.of("ok", true, "action", action, "new_status", newStatus);
    }

    public Map<String, Object> listPendingKyc(User admin, int skip, int limit) {
        requireAdmin(admin);
        List<User> users = userRepository.findByKycStatus("pending_review",
                OffsetPageRequest.of(skip, limit));
        long total = userRepository.countByKycStatus("pending_review");
        return Map.of("users", users, "total", total);
    }

    public Map<String, Object> reviewKyc(User admin, String userId, String action, String reason) {
        requireAdmin(admin);
        if (!"approve".equals(action) && !"reject".equals(action)) {
            throw ApiException.badRequest("A ação deve ser 'approve' ou 'reject'");
        }
        User target = userRepository.findById(userId)
                .orElseThrow(() -> ApiException.notFound("Usuário não encontrado"));

        String newStatus = "approve".equals(action) ? "approved" : "rejected";
        target.kycStatus = newStatus;
        target.kycReviewedBy = admin.id;
        target.kycReviewedAt = Instant.now();
        target.kycRejectionReason = "reject".equals(action) ? reason : null;
        userRepository.save(target);
        log.info("Admin {} revisou KYC do usuário {} -> {} motivo={}",
                admin.id, userId, newStatus, reason);

        return Map.of("ok", true, "user_id", userId, "new_kyc_status", newStatus);
    }

    public Map<String, Object> getFinancialReport(User admin, String period) {
        requireAdmin(admin);
        Instant now = Instant.now();
        Instant startDate = switch (period) {
            case "week" -> now.minus(Duration.ofDays(7));
            case "year" -> now.minus(Duration.ofDays(365));
            default -> now.minus(Duration.ofDays(30));
        };

        long count = 0;
        long totalBrl = 0;
        long feesBrl = 0;
        List<Object[]> summary = pledgeRepository.financialSummarySince(startDate);
        if (!summary.isEmpty()) {
            Object[] row = summary.get(0);
            count = ((Number) row[0]).longValue();
            totalBrl = ((Number) row[1]).longValue();
            feesBrl = ((Number) row[2]).longValue();
        }

        Map<String, Object> donations = new LinkedHashMap<>();
        donations.put("count", count);
        donations.put("total_brl", totalBrl);
        donations.put("platform_fees_brl", feesBrl);

        Map<String, Object> response = new LinkedHashMap<>();
        response.put("period", period);
        response.put("start_date", startDate.toString());
        response.put("end_date", now.toString());
        response.put("donations", donations);
        // Colecao legada "subscriptions" nao existe no Postgres; nada a contar.
        response.put("subscriptions", Map.of("active_count", 0));
        return response;
    }
}
