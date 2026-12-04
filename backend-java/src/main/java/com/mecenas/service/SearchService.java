package com.mecenas.service;

import com.fasterxml.jackson.databind.ObjectMapper;
import com.mecenas.common.OffsetPageRequest;
import com.mecenas.common.TextSearch;
import com.mecenas.domain.Campaign;
import com.mecenas.domain.Campaigns;
import com.mecenas.domain.CampaignStatus;
import com.mecenas.domain.Categories;
import com.mecenas.domain.Role;
import com.mecenas.domain.User;
import com.mecenas.domain.Work;
import com.mecenas.domain.WorkStatus;
import com.mecenas.repository.CampaignRepository;
import com.mecenas.repository.FollowRepository;
import com.mecenas.repository.PledgeRepository;
import com.mecenas.repository.UserRepository;
import com.mecenas.repository.WorkRepository;
import java.time.Duration;
import java.time.Instant;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.HashMap;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Objects;
import java.util.function.Function;
import java.util.stream.Collectors;
import org.springframework.data.domain.Sort;
import org.springframework.data.jpa.domain.Specification;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

/** Porte das buscas de routes/works.py: /search/works, /search/authors, /search/faceted, /feed. */
@Service
@Transactional(readOnly = true)
public class SearchService {

    private final WorkRepository workRepository;
    private final CampaignRepository campaignRepository;
    private final UserRepository userRepository;
    private final PledgeRepository pledgeRepository;
    private final FollowRepository followRepository;
    private final ObjectMapper objectMapper;

    public SearchService(WorkRepository workRepository,
                         CampaignRepository campaignRepository,
                         UserRepository userRepository,
                         PledgeRepository pledgeRepository,
                         FollowRepository followRepository,
                         ObjectMapper objectMapper) {
        this.workRepository = workRepository;
        this.campaignRepository = campaignRepository;
        this.userRepository = userRepository;
        this.pledgeRepository = pledgeRepository;
        this.followRepository = followRepository;
        this.objectMapper = objectMapper;
    }

    @SuppressWarnings("unchecked")
    private Map<String, Object> toMap(Object entity) {
        return objectMapper.convertValue(entity, Map.class);
    }

    private static double progressOf(Campaign campaign) {
        if (campaign == null || campaign.metaBrl <= 0) {
            return 0;
        }
        return Math.round(campaign.raisedBrl * 1000.0 / campaign.metaBrl) / 10.0;
    }

    private static long daysLeft(Campaign campaign) {
        if (campaign == null || campaign.deadlineAt == null) {
            return 999;
        }
        return Duration.between(Instant.now(), campaign.deadlineAt).toDays();
    }

    /**
     * Paginacao segura por skip/limit. skip/limit negativos (herdados da API
     * Python, que tolerava fatias negativas) nao podem virar subList com
     * indices invalidos -> 500; aqui sao clampeados.
     */
    private static <T> List<T> page(List<T> list, int skip, int limit) {
        int from = Math.min(Math.max(skip, 0), list.size());
        int size = Math.max(limit, 0);
        int to = Math.min(from + size, list.size());
        return list.subList(from, to);
    }


    /** Busca de obras com filtros (query no Postgres, campanhas/autores em lote). */
    public Map<String, Object> searchWorks(String q, String categoria, String subcategoria,
                                           String status, boolean hasCampaign,
                                           Integer minProgress, Integer maxProgress,
                                           Integer minGoal, Integer maxGoal,
                                           Integer deadlineWithinDays, String sort,
                                           int skip, int limit) {
        WorkStatus statusFilter;
        try {
            statusFilter = status != null && !status.isBlank()
                    ? WorkStatus.valueOf(status.toUpperCase())
                    : WorkStatus.ACTIVE;
        } catch (IllegalArgumentException e) {
            return emptySearchResponse(q, categoria, subcategoria, hasCampaign, sort, skip, limit);
        }

        Specification<Work> spec = (root, query, cb) -> cb.equal(root.get("status"), statusFilter);
        if (categoria != null && !categoria.isBlank()) {
            String cat = categoria.toUpperCase();
            spec = spec.and((root, query, cb) -> cb.equal(root.get("categoria"), cat));
        }
        if (subcategoria != null && !subcategoria.isBlank()) {
            spec = spec.and((root, query, cb) -> cb.equal(root.get("subcategoria"), subcategoria));
        }
        List<Work> works = workRepository.findAll(spec, Sort.by(Sort.Direction.DESC, "createdAt"));

        Map<String, Campaign> campaignsByWork = Campaigns.currentByWork(campaignRepository
                .findByWorkIdIn(works.stream().map(w -> w.id).collect(Collectors.toSet())));
        Map<String, User> authorsById = userRepository
                .findAllById(works.stream().map(w -> w.authorId).filter(Objects::nonNull)
                        .collect(Collectors.toSet()))
                .stream().collect(Collectors.toMap(u -> u.id, Function.identity()));

        List<Map<String, Object>> enriched = new ArrayList<>();
        List<String> tokens = TextSearch.tokens(q);
        String normalizedQuery = TextSearch.normalize(q);
        for (Work work : works) {
            int relevance = 0;
            if (!tokens.isEmpty()) {
                relevance = WorkSearch.score(work, authorsById.get(work.authorId), tokens, normalizedQuery);
                if (relevance == 0) {
                    continue;
                }
            }
            Campaign campaign = campaignsByWork.get(work.id);
            if (hasCampaign && campaign == null) {
                continue;
            }
            double progress = progressOf(campaign);
            if (minProgress != null && progress < minProgress) {
                continue;
            }
            if (maxProgress != null && progress > maxProgress) {
                continue;
            }
            if (campaign != null) {
                double goalBrl = campaign.metaBrl / 100.0; // em reais
                if (minGoal != null && goalBrl < minGoal) {
                    continue;
                }
                if (maxGoal != null && goalBrl > maxGoal) {
                    continue;
                }
            }
            if (deadlineWithinDays != null && campaign != null && campaign.deadlineAt != null) {
                long left = daysLeft(campaign);
                if (left > deadlineWithinDays || left < 0) {
                    continue;
                }
            }

            User author = authorsById.get(work.authorId);
            long donationsCount = campaign != null
                    ? pledgeRepository.countByCampaignIdAndStatus(campaign.id, "PAID")
                    : 0;

            Map<String, Object> doc = toMap(work);
            Map<String, Object> authorMap = new HashMap<>();
            authorMap.put("id", work.authorId);
            authorMap.put("name", author != null ? author.name : null);
            authorMap.put("email", author != null ? author.email : null);
            authorMap.put("followers_count", author != null ? author.followersCount : 0);
            doc.put("author", authorMap);
            doc.put("campaign", campaign == null ? null : toMap(campaign));
            doc.put("progress", progress);
            doc.put("donations_count", donationsCount);
            doc.put("relevance", relevance);
            enriched.add(doc);
        }

        sortWorkMaps(enriched, (sort == null || sort.isBlank()) ? (tokens.isEmpty() ? "recent" : "relevance") : sort);

        int total = enriched.size();
        List<Map<String, Object>> paginated =
                page(enriched, skip, limit);

        Map<String, Object> response = emptySearchResponse(q, categoria, subcategoria,
                hasCampaign, sort, skip, limit);
        response.put("works", paginated);
        response.put("total", total);
        return response;
    }

    private Map<String, Object> emptySearchResponse(String q, String categoria, String subcategoria,
                                                    boolean hasCampaign, String sort,
                                                    int skip, int limit) {
        Map<String, Object> filtersApplied = new LinkedHashMap<>();
        filtersApplied.put("q", q);
        filtersApplied.put("categoria", categoria);
        filtersApplied.put("subcategoria", subcategoria);
        filtersApplied.put("has_campaign", hasCampaign);
        filtersApplied.put("sort", sort);

        Map<String, Object> response = new LinkedHashMap<>();
        response.put("works", List.of());
        response.put("total", 0);
        response.put("skip", skip);
        response.put("limit", limit);
        response.put("filters_applied", filtersApplied);
        return response;
    }

    @SuppressWarnings("unchecked")
    private static void sortWorkMaps(List<Map<String, Object>> works, String sort) {
        Comparator<Map<String, Object>> comparator = switch (sort == null ? "recent" : sort) {
            case "relevance" -> Comparator.comparingInt(
                    w -> -((Number) w.getOrDefault("relevance", 0)).intValue());
            case "popular" -> Comparator.comparingLong(
                    w -> -((Number) w.getOrDefault("donations_count", 0)).longValue());
            case "ending_soon" -> Comparator.comparing(w -> {
                Map<String, Object> c = (Map<String, Object>) w.get("campaign");
                Object d = c == null ? null : c.get("deadline_at");
                return d == null ? "9999-12-31" : d.toString();
            });
            case "most_funded" -> Comparator.comparingDouble(
                    w -> -((Number) w.getOrDefault("progress", 0)).doubleValue());
            case "goal_asc", "goal_desc" -> {
                Comparator<Map<String, Object>> byGoal = Comparator.comparingLong(w -> {
                    Map<String, Object> c = (Map<String, Object>) w.get("campaign");
                    return c == null ? 0 : ((Number) c.getOrDefault("meta_brl", 0)).longValue();
                });
                yield "goal_desc".equals(sort) ? byGoal.reversed() : byGoal;
            }
            default -> Comparator.comparing( // recent
                    w -> String.valueOf(w.getOrDefault("created_at", "")),
                    Comparator.reverseOrder());
        };
        works.sort(comparator);
    }

    /** Busca de autores com estatisticas. */
    public Map<String, Object> searchAuthors(String q, String categoria, Integer minFollowers,
                                             String sort, int skip, int limit) {
        Specification<User> spec = (root, query, cb) -> cb.isMember(Role.AUTHOR, root.get("roles"));
        if (q != null && !q.isBlank()) {
            String like = "%" + q.toLowerCase() + "%";
            spec = spec.and((root, query, cb) -> cb.or(
                    cb.like(cb.lower(root.get("email")), like),
                    cb.like(cb.lower(cb.coalesce(root.get("name"), "")), like)));
        }
        if (minFollowers != null) {
            spec = spec.and((root, query, cb) ->
                    cb.greaterThanOrEqualTo(root.get("followersCount"), minFollowers));
        }
        List<User> authors = userRepository.findAll(spec, OffsetPageRequest.of(0, 200)).getContent();

        List<Map<String, Object>> enriched = new ArrayList<>();
        for (User author : authors) {
            List<Work> works = workRepository.findByAuthorId(author.id);
            long worksCount = categoria != null && !categoria.isBlank()
                    ? works.stream().filter(w -> categoria.toUpperCase().equals(w.categoria)).count()
                    : works.size();
            if (categoria != null && !categoria.isBlank() && worksCount == 0) {
                continue;
            }
            long totalRaised = works.isEmpty() ? 0
                    : campaignRepository.findByWorkIdIn(works.stream().map(w -> w.id).toList())
                            .stream().filter(c -> c.status != CampaignStatus.FAILED)
                            .mapToLong(c -> c.raisedBrl).sum();

            Map<String, Object> entry = new LinkedHashMap<>();
            entry.put("id", author.id);
            entry.put("email", author.email);
            entry.put("name", author.name);
            entry.put("followers_count", author.followersCount);
            entry.put("works_count", worksCount);
            entry.put("total_raised_brl", totalRaised);
            entry.put("reputation_level", author.reputationLevel);
            entry.put("created_at", author.createdAt == null ? null : author.createdAt.toString());
            enriched.add(entry);
        }

        Comparator<Map<String, Object>> comparator = switch (sort == null ? "popular" : sort) {
            case "recent" -> Comparator.comparing(
                    a -> String.valueOf(a.getOrDefault("created_at", "")), Comparator.reverseOrder());
            case "most_works" -> Comparator.comparingLong(
                    a -> -((Number) a.getOrDefault("works_count", 0)).longValue());
            case "most_funded" -> Comparator.comparingLong(
                    a -> -((Number) a.getOrDefault("total_raised_brl", 0)).longValue());
            default -> Comparator.comparingLong( // popular
                    a -> -((Number) a.getOrDefault("followers_count", 0)).longValue());
        };
        enriched.sort(comparator);

        int total = enriched.size();
        List<Map<String, Object>> paginated =
                page(enriched, skip, limit);

        Map<String, Object> response = new LinkedHashMap<>();
        response.put("authors", paginated);
        response.put("total", total);
        response.put("skip", skip);
        response.put("limit", limit);
        return response;
    }

    /** Busca facetada com contadores dinamicos. */
    public Map<String, Object> facetedSearch(String q, String categoria, String subcategoria,
                                             String tipoProjeto, String classificacaoCultural,
                                             String tags, String faixaMeta, String faixaProgresso,
                                             String prazo, boolean hasCampaign, String sort,
                                             int skip, int limit) {
        Specification<Work> spec = (root, query, cb) -> cb.equal(root.get("status"), WorkStatus.ACTIVE);
        if (categoria != null && !categoria.isBlank()) {
            String cat = categoria.toUpperCase();
            spec = spec.and((root, query, cb) -> cb.equal(root.get("categoria"), cat));
        }
        if (subcategoria != null && !subcategoria.isBlank()) {
            spec = spec.and((root, query, cb) -> cb.equal(root.get("subcategoria"), subcategoria));
        }
        if (tipoProjeto != null && !tipoProjeto.isBlank()) {
            spec = spec.and((root, query, cb) -> cb.equal(root.get("tipoProjeto"), tipoProjeto));
        }
        if (classificacaoCultural != null && !classificacaoCultural.isBlank()) {
            String cls = classificacaoCultural.toUpperCase();
            spec = spec.and((root, query, cb) -> cb.equal(root.get("classificacaoCultural"), cls));
        }
        if (tags != null && !tags.isBlank()) {
            List<String> tagList = List.of(tags.split(",")).stream().map(String::strip).toList();
            spec = spec.and((root, query, cb) -> {
                query.distinct(true);
                return root.join("tags").in(tagList);
            });
        }
        List<Work> allWorks = workRepository.findAll(spec, Sort.by(Sort.Direction.DESC, "createdAt"));

        Map<String, Campaign> campaignsByWork = Campaigns.currentByWork(campaignRepository
                .findByWorkIdIn(allWorks.stream().map(w -> w.id).collect(Collectors.toSet())));
        Map<String, User> authorsById = userRepository
                .findAllById(allWorks.stream().map(w -> w.authorId).filter(Objects::nonNull)
                        .collect(Collectors.toSet()))
                .stream().collect(Collectors.toMap(u -> u.id, Function.identity()));

        List<Map<String, Object>> filtered = new ArrayList<>();
        List<String> tokens = TextSearch.tokens(q);
        String normalizedQuery = TextSearch.normalize(q);
        for (Work work : allWorks) {
            int relevance = 0;
            if (!tokens.isEmpty()) {
                relevance = WorkSearch.score(work, authorsById.get(work.authorId), tokens, normalizedQuery);
                if (relevance == 0) {
                    continue;
                }
            }
            Campaign campaign = campaignsByWork.get(work.id);
            if (hasCampaign && campaign == null) {
                continue;
            }
            double goalBrl = campaign == null ? 0 : campaign.metaBrl / 100.0;
            double progress = progressOf(campaign);
            long left = campaign == null ? 999 : Math.max(0, daysLeft(campaign));

            if (faixaMeta != null && !faixaMeta.isBlank()) {
                boolean skip1 = switch (faixaMeta) {
                    case "ate_5k" -> goalBrl > 5000;
                    case "5k_20k" -> goalBrl < 5000 || goalBrl > 20000;
                    case "20k_50k" -> goalBrl < 20000 || goalBrl > 50000;
                    case "mais_50k" -> goalBrl < 50000;
                    default -> false;
                };
                if (skip1) {
                    continue;
                }
            }
            if (faixaProgresso != null && !faixaProgresso.isBlank()) {
                boolean skip2 = switch (faixaProgresso) {
                    case "0_25" -> progress > 25;
                    case "25_50" -> progress < 25 || progress > 50;
                    case "50_75" -> progress < 50 || progress > 75;
                    case "75_100" -> progress < 75;
                    default -> false;
                };
                if (skip2) {
                    continue;
                }
            }
            if (prazo != null && !prazo.isBlank()) {
                boolean skip3 = switch (prazo) {
                    case "7_dias" -> left > 7;
                    case "30_dias" -> left > 30;
                    case "mais_30_dias" -> left <= 30;
                    default -> false;
                };
                if (skip3) {
                    continue;
                }
            }

            User author = authorsById.get(work.authorId);
            Map<String, Object> doc = toMap(work);
            if (campaign != null) {
                Map<String, Object> campaignMap = new LinkedHashMap<>();
                campaignMap.put("id", campaign.id);
                campaignMap.put("meta_brl", campaign.metaBrl);
                campaignMap.put("raised_brl", campaign.raisedBrl);
                campaignMap.put("progress", progress);
                campaignMap.put("days_left", left);
                doc.put("campaign", campaignMap);
            } else {
                doc.put("campaign", null);
            }
            Map<String, Object> authorMap = new HashMap<>();
            authorMap.put("id", work.authorId);
            authorMap.put("name", author != null ? author.name : null);
            authorMap.put("email", author != null ? author.email : null);
            doc.put("author", authorMap);
            doc.put("relevance", relevance);
            filtered.add(doc);
        }

        // ===== Facetas =====
        Map<String, Object> categoryCounts = new LinkedHashMap<>();
        for (Map.Entry<String, Categories.CategoryInfo> e : Categories.CATEGORIES.entrySet()) {
            long count = workRepository.countByCategoriaAndStatus(e.getKey(), WorkStatus.ACTIVE);
            categoryCounts.put(e.getKey(), Map.of(
                    "name", e.getValue().name(),
                    "icon", e.getValue().icon(),
                    "count", count));
        }

        Map<String, Object> subcategoryCounts = new LinkedHashMap<>();
        Map<String, Object> tipoProjetoCounts = new LinkedHashMap<>();
        if (categoria != null && Categories.CATEGORIES.containsKey(categoria.toUpperCase())) {
            String cat = categoria.toUpperCase();
            Categories.CategoryInfo catData = Categories.CATEGORIES.get(cat);
            for (Map.Entry<String, String> sub : catData.subcategories().entrySet()) {
                long count = workRepository.countByCategoriaAndSubcategoriaAndStatus(
                        cat, sub.getKey(), WorkStatus.ACTIVE);
                subcategoryCounts.put(sub.getKey(), Map.of("name", sub.getValue(), "count", count));
            }
            for (String tipo : catData.tiposProjeto()) {
                long count = workRepository.countByCategoriaAndTipoProjetoAndStatus(
                        cat, tipo, WorkStatus.ACTIVE);
                if (count > 0) {
                    tipoProjetoCounts.put(tipo, count);
                }
            }
        }

        Map<String, Object> classificacaoCounts = new LinkedHashMap<>();
        for (String cls : List.of("FORMACAO", "PRODUCAO", "PRESERVACAO", "DIFUSAO")) {
            classificacaoCounts.put(cls,
                    workRepository.countByClassificacaoCulturalAndStatus(cls, WorkStatus.ACTIVE));
        }

        Map<String, Object> tagCounts = new LinkedHashMap<>();
        for (Object[] row : workRepository.topActiveTags()) {
            tagCounts.put(String.valueOf(row[0]), ((Number) row[1]).longValue());
        }

        Map<String, Long> metaCounts = new LinkedHashMap<>(Map.of(
                "ate_5k", 0L, "5k_20k", 0L, "20k_50k", 0L, "mais_50k", 0L));
        Map<String, Long> progressCounts = new LinkedHashMap<>(Map.of(
                "0_25", 0L, "25_50", 0L, "50_75", 0L, "75_100", 0L));
        for (Campaign c : campaignRepository.findAll()) {
            double goal = c.metaBrl / 100.0;
            String metaKey = goal <= 5000 ? "ate_5k" : goal <= 20000 ? "5k_20k"
                    : goal <= 50000 ? "20k_50k" : "mais_50k";
            metaCounts.merge(metaKey, 1L, Long::sum);
            if (c.metaBrl > 0) {
                double prog = c.raisedBrl * 100.0 / c.metaBrl;
                String progKey = prog <= 25 ? "0_25" : prog <= 50 ? "25_50"
                        : prog <= 75 ? "50_75" : "75_100";
                progressCounts.merge(progKey, 1L, Long::sum);
            }
        }

        sortFacetedWorks(filtered, (sort == null || sort.isBlank()) ? (tokens.isEmpty() ? "recent" : "relevance") : sort);

        int total = filtered.size();
        List<Map<String, Object>> paginated =
                page(filtered, skip, limit);

        Map<String, Object> facets = new LinkedHashMap<>();
        facets.put("categorias", categoryCounts);
        facets.put("subcategorias", subcategoryCounts);
        facets.put("tipos_projeto", tipoProjetoCounts);
        facets.put("classificacao_cultural", classificacaoCounts);
        facets.put("tags", tagCounts);
        facets.put("faixa_meta", Map.of(
                "ate_5k", Map.of("label", "Até R$ 5.000", "count", metaCounts.get("ate_5k")),
                "5k_20k", Map.of("label", "R$ 5.000 - R$ 20.000", "count", metaCounts.get("5k_20k")),
                "20k_50k", Map.of("label", "R$ 20.000 - R$ 50.000", "count", metaCounts.get("20k_50k")),
                "mais_50k", Map.of("label", "Mais de R$ 50.000", "count", metaCounts.get("mais_50k"))));
        facets.put("faixa_progresso", Map.of(
                "0_25", Map.of("label", "0% - 25%", "count", progressCounts.get("0_25")),
                "25_50", Map.of("label", "25% - 50%", "count", progressCounts.get("25_50")),
                "50_75", Map.of("label", "50% - 75%", "count", progressCounts.get("50_75")),
                "75_100", Map.of("label", "75% - 100%", "count", progressCounts.get("75_100"))));
        facets.put("prazo", Map.of(
                "7_dias", Map.of("label", "Termina em 7 dias", "count", 0),
                "30_dias", Map.of("label", "Termina em 30 dias", "count", 0),
                "mais_30_dias", Map.of("label", "Mais de 30 dias", "count", 0)));

        Map<String, Object> appliedFilters = new LinkedHashMap<>();
        appliedFilters.put("q", q);
        appliedFilters.put("categoria", categoria);
        appliedFilters.put("subcategoria", subcategoria);
        appliedFilters.put("tipo_projeto", tipoProjeto);
        appliedFilters.put("classificacao_cultural", classificacaoCultural);
        appliedFilters.put("tags", tags);
        appliedFilters.put("faixa_meta", faixaMeta);
        appliedFilters.put("faixa_progresso", faixaProgresso);
        appliedFilters.put("prazo", prazo);

        Map<String, Object> response = new LinkedHashMap<>();
        response.put("works", paginated);
        response.put("total", total);
        response.put("skip", skip);
        response.put("limit", limit);
        response.put("facets", facets);
        response.put("applied_filters", appliedFilters);
        return response;
    }

    @SuppressWarnings("unchecked")
    private static void sortFacetedWorks(List<Map<String, Object>> works, String sort) {
        Function<Map<String, Object>, Map<String, Object>> campaignOf =
                w -> (Map<String, Object>) w.get("campaign");
        Comparator<Map<String, Object>> comparator = switch (sort == null ? "recent" : sort) {
            case "relevance" -> Comparator.comparingInt(
                    w -> -((Number) w.getOrDefault("relevance", 0)).intValue());
            case "popular" -> Comparator.comparingLong(w -> {
                Map<String, Object> c = campaignOf.apply(w);
                return c == null ? 0 : -((Number) c.getOrDefault("raised_brl", 0)).longValue();
            });
            case "ending_soon" -> Comparator.comparingLong(w -> {
                Map<String, Object> c = campaignOf.apply(w);
                return c == null ? 999 : ((Number) c.getOrDefault("days_left", 999)).longValue();
            });
            case "most_funded" -> Comparator.comparingDouble(w -> {
                Map<String, Object> c = campaignOf.apply(w);
                return c == null ? 0 : -((Number) c.getOrDefault("progress", 0)).doubleValue();
            });
            case "goal_asc", "goal_desc" -> {
                Comparator<Map<String, Object>> byGoal = Comparator.comparingLong(w -> {
                    Map<String, Object> c = campaignOf.apply(w);
                    return c == null ? 0 : ((Number) c.getOrDefault("meta_brl", 0)).longValue();
                });
                yield "goal_desc".equals(sort) ? byGoal.reversed() : byGoal;
            }
            default -> Comparator.comparing(
                    w -> String.valueOf(w.getOrDefault("created_at", "")),
                    Comparator.reverseOrder());
        };
        works.sort(comparator);
    }

    /** Feed personalizado: obras de quem o usuario segue + populares. */
    public Map<String, Object> getFeed(User userOrNull, int skip, int limit) {
        List<String> followingIds = new ArrayList<>();
        if (userOrNull != null) {
            followingIds = followRepository.findByFollowerId(userOrNull.id).stream()
                    .map(f -> f.followedId).toList();
        }

        List<Work> works = new ArrayList<>();
        Map<String, String> feedTypes = new HashMap<>();

        if (!followingIds.isEmpty()) {
            List<Work> followingWorks = workRepository.findByAuthorIdInAndStatusOrderByCreatedAtDesc(
                    followingIds, WorkStatus.ACTIVE, OffsetPageRequest.of(0, limit));
            followingWorks.forEach(w -> feedTypes.put(w.id, "following"));
            works.addAll(followingWorks);
        }

        if (works.size() < limit) {
            int remaining = limit - works.size();
            List<String> existingIds = works.stream().map(w -> w.id).collect(Collectors.toList());

            List<Campaign> popularCampaigns = campaignRepository.findByStatus(CampaignStatus.ACTIVE,
                    OffsetPageRequest.of(0, remaining * 2,
                            Sort.by(Sort.Direction.DESC, "raisedBrl")));
            for (Campaign campaign : popularCampaigns) {
                if (works.size() >= limit) {
                    break;
                }
                if (existingIds.contains(campaign.workId)) {
                    continue;
                }
                workRepository.findById(campaign.workId).ifPresent(work -> {
                    feedTypes.put(work.id, "popular");
                    works.add(work);
                    existingIds.add(work.id);
                });
            }
        }

        Map<String, Campaign> campaignsByWork = Campaigns.currentByWork(campaignRepository
                .findByWorkIdIn(works.stream().map(w -> w.id).collect(Collectors.toSet())));

        List<Map<String, Object>> enriched = new ArrayList<>();
        for (Work work : works) {
            Campaign campaign = campaignsByWork.get(work.id);
            User author = work.authorId == null ? null
                    : userRepository.findById(work.authorId).orElse(null);

            Map<String, Object> doc = toMap(work);
            if (author != null) {
                Map<String, Object> authorMap = new HashMap<>();
                authorMap.put("email", author.email);
                authorMap.put("name", author.name);
                doc.put("author", authorMap);
            } else {
                doc.put("author", null);
            }
            doc.put("campaign", campaign == null ? null : toMap(campaign));
            doc.put("progress", progressOf(campaign));
            doc.put("feed_type", feedTypes.getOrDefault(work.id, "other"));
            enriched.add(doc);
        }

        int total = enriched.size();
        List<Map<String, Object>> items = page(enriched, skip, limit);

        Map<String, Object> response = new LinkedHashMap<>();
        response.put("items", items);
        response.put("total", total);
        response.put("has_following", !followingIds.isEmpty());
        return response;
    }
}
