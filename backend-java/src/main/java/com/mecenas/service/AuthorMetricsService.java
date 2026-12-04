package com.mecenas.service;

import com.mecenas.common.ApiException;
import com.mecenas.domain.Campaign;
import com.mecenas.domain.Campaigns;
import com.mecenas.domain.CampaignStatus;
import com.mecenas.domain.Categories;
import com.mecenas.domain.Pledge;
import com.mecenas.domain.Role;
import com.mecenas.domain.User;
import com.mecenas.domain.Work;
import com.mecenas.repository.CampaignRepository;
import com.mecenas.repository.CommentRepository;
import com.mecenas.repository.FollowRepository;
import com.mecenas.repository.PledgeRepository;
import com.mecenas.repository.UserRepository;
import com.mecenas.repository.WorkRepository;
import java.time.Duration;
import java.time.Instant;
import java.time.ZoneOffset;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.HashSet;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Objects;
import java.util.Set;
import java.util.TreeMap;
import java.util.function.Function;
import java.util.stream.Collectors;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

/** Porte das metricas/relatorios do autor de routes/users.py. */
@Service
@Transactional
public class AuthorMetricsService {

    private final WorkRepository workRepository;
    private final CampaignRepository campaignRepository;
    private final PledgeRepository pledgeRepository;
    private final UserRepository userRepository;
    private final FollowRepository followRepository;
    private final CommentRepository commentRepository;

    public AuthorMetricsService(WorkRepository workRepository,
                                CampaignRepository campaignRepository,
                                PledgeRepository pledgeRepository,
                                UserRepository userRepository,
                                FollowRepository followRepository,
                                CommentRepository commentRepository) {
        this.workRepository = workRepository;
        this.campaignRepository = campaignRepository;
        this.pledgeRepository = pledgeRepository;
        this.userRepository = userRepository;
        this.followRepository = followRepository;
        this.commentRepository = commentRepository;
    }

    private List<Pledge> paidPledgesByCampaigns(List<String> campaignIds) {
        if (campaignIds.isEmpty()) {
            return List.of();
        }
        return pledgeRepository.findByCampaignIdInAndStatus(campaignIds, "PAID");
    }

    public Map<String, Object> getAuthorMetrics(User user, String period) {
        if (!user.hasRole(Role.AUTHOR)) {
            throw ApiException.forbidden("Apenas autores podem acessar métricas");
        }
        List<Work> works = workRepository.findByAuthorId(user.id);
        if (works.isEmpty()) {
            Map<String, Object> emptySummary = new LinkedHashMap<>();
            emptySummary.put("total_raised_brl", 0);
            emptySummary.put("total_donors", 0);
            emptySummary.put("total_donations", 0);
            emptySummary.put("active_campaigns", 0);
            emptySummary.put("completed_campaigns", 0);
            emptySummary.put("average_donation_brl", 0);
            Map<String, Object> empty = new LinkedHashMap<>();
            empty.put("summary", emptySummary);
            empty.put("timeline", List.of());
            empty.put("top_donors", List.of());
            empty.put("by_campaign", List.of());
            empty.put("by_category", List.of());
            return empty;
        }
        List<Campaign> campaigns = campaignRepository
                .findByWorkIdIn(works.stream().map(w -> w.id).toList());
        List<Pledge> pledges = paidPledgesByCampaigns(campaigns.stream().map(c -> c.id).toList());

        List<Map<String, Object>> timeline = buildTimeline(pledges);

        Map<String, Object> response = new LinkedHashMap<>();
        response.put("summary", calculateSummary(pledges, campaigns));
        response.put("timeline", timeline.subList(Math.max(0, timeline.size() - 30), timeline.size()));
        response.put("top_donors", topDonors(pledges, 10));
        response.put("by_campaign", aggregateByCampaign(campaigns, pledges, works));
        response.put("by_category", aggregateByCategory(works, campaigns, pledges));
        return response;
    }

    private Map<String, Object> calculateSummary(List<Pledge> pledges, List<Campaign> campaigns) {
        long totalRaised = pledges.stream().mapToLong(p -> p.valorBrl).sum();
        long totalDonors = pledges.stream().map(p -> p.userId)
                .filter(Objects::nonNull).distinct().count();
        int totalDonations = pledges.size();
        long activeCampaigns = campaigns.stream()
                .filter(c -> c.status == CampaignStatus.ACTIVE).count();
        long completedCampaigns = campaigns.stream()
                .filter(c -> c.status == CampaignStatus.FUNDED
                        || c.status == CampaignStatus.FAILED).count();

        Map<String, Object> summary = new LinkedHashMap<>();
        summary.put("total_raised_brl", totalRaised);
        summary.put("total_donors", totalDonors);
        summary.put("total_donations", totalDonations);
        summary.put("active_campaigns", activeCampaigns);
        summary.put("completed_campaigns", completedCampaigns);
        summary.put("average_donation_brl", totalDonations > 0
                ? Math.round((double) totalRaised / totalDonations) : 0);
        return summary;
    }

    private List<Map<String, Object>> buildTimeline(List<Pledge> pledges) {
        Map<String, long[]> byDate = new TreeMap<>();
        for (Pledge pledge : pledges) {
            if (pledge.createdAt == null) {
                continue;
            }
            String date = pledge.createdAt.atZone(ZoneOffset.UTC).toLocalDate().toString();
            long[] entry = byDate.computeIfAbsent(date, k -> new long[2]);
            entry[0] += pledge.valorBrl;
            entry[1] += 1;
        }
        List<Map<String, Object>> timeline = new ArrayList<>();
        for (Map.Entry<String, long[]> e : byDate.entrySet()) {
            Map<String, Object> entry = new LinkedHashMap<>();
            entry.put("date", e.getKey());
            entry.put("amount_brl", e.getValue()[0]);
            entry.put("count", e.getValue()[1]);
            timeline.add(entry);
        }
        return timeline;
    }

    private List<Map<String, Object>> topDonors(List<Pledge> pledges, int limit) {
        Map<String, long[]> byUser = new LinkedHashMap<>();
        for (Pledge pledge : pledges) {
            if (pledge.userId == null) {
                continue;
            }
            long[] entry = byUser.computeIfAbsent(pledge.userId, k -> new long[2]);
            entry[0] += pledge.valorBrl;
            entry[1] += 1;
        }
        List<Map.Entry<String, long[]>> top = byUser.entrySet().stream()
                .sorted(Comparator.comparingLong((Map.Entry<String, long[]> e) -> e.getValue()[0])
                        .reversed())
                .limit(limit).toList();

        Map<String, User> usersById = userRepository
                .findAllById(top.stream().map(Map.Entry::getKey).toList()).stream()
                .collect(Collectors.toMap(u -> u.id, Function.identity()));

        List<Map<String, Object>> result = new ArrayList<>();
        for (Map.Entry<String, long[]> e : top) {
            Map<String, Object> donor = new LinkedHashMap<>();
            donor.put("user_id", e.getKey());
            donor.put("total_brl", e.getValue()[0]);
            donor.put("count", e.getValue()[1]);
            User u = usersById.get(e.getKey());
            if (u != null) {
                donor.put("name", u.name);
                donor.put("email", u.email);
                donor.put("reputation_level", u.reputationLevel);
            }
            result.add(donor);
        }
        return result;
    }

    private List<Map<String, Object>> aggregateByCampaign(List<Campaign> campaigns,
                                                          List<Pledge> pledges, List<Work> works) {
        Map<String, Work> worksById = works.stream()
                .collect(Collectors.toMap(w -> w.id, Function.identity()));
        List<Map<String, Object>> result = new ArrayList<>();
        for (Campaign campaign : campaigns) {
            List<Pledge> campaignPledges = pledges.stream()
                    .filter(p -> campaign.id.equals(p.campaignId)).toList();
            long raised = campaignPledges.stream().mapToLong(p -> p.valorBrl).sum();
            long donors = campaignPledges.stream().map(p -> p.userId)
                    .filter(Objects::nonNull).distinct().count();
            double progress = campaign.metaBrl > 0
                    ? Math.round(raised * 1000.0 / campaign.metaBrl) / 10.0 : 0;
            Work work = worksById.get(campaign.workId);

            Map<String, Object> entry = new LinkedHashMap<>();
            entry.put("campaign_id", campaign.id);
            entry.put("work_title", work != null ? work.titulo : "Campanha");
            entry.put("status", campaign.status.name());
            entry.put("meta_brl", campaign.metaBrl);
            entry.put("raised_brl", raised);
            entry.put("donors_count", donors);
            entry.put("progress_percent", progress);
            result.add(entry);
        }
        result.sort(Comparator.comparingLong(
                (Map<String, Object> e) -> ((Number) e.get("raised_brl")).longValue()).reversed());
        return result;
    }

    private List<Map<String, Object>> aggregateByCategory(List<Work> works,
                                                          List<Campaign> campaigns,
                                                          List<Pledge> pledges) {
        Map<String, Long> pledgesByCampaign = pledges.stream()
                .filter(p -> p.campaignId != null)
                .collect(Collectors.groupingBy(p -> p.campaignId,
                        Collectors.summingLong(p -> p.valorBrl)));
        Map<String, Long> raisedByWork = new LinkedHashMap<>();
        for (Campaign campaign : campaigns) {
            raisedByWork.merge(campaign.workId,
                    pledgesByCampaign.getOrDefault(campaign.id, 0L), Long::sum);
        }
        Map<String, Map<String, Object>> byCategory = new LinkedHashMap<>();
        for (Work work : works) {
            if (work.categoria == null) {
                continue;
            }
            Categories.CategoryInfo cat = Categories.CATEGORIES.get(work.categoria);
            String catName = cat != null ? cat.name() : work.categoria;
            Map<String, Object> entry = byCategory.computeIfAbsent(catName, k -> {
                Map<String, Object> m = new LinkedHashMap<>();
                m.put("category", k);
                m.put("works_count", 0);
                m.put("raised_brl", 0L);
                return m;
            });
            entry.put("works_count", (int) entry.get("works_count") + 1);
            entry.put("raised_brl", (long) entry.get("raised_brl")
                    + raisedByWork.getOrDefault(work.id, 0L));
        }
        return byCategory.values().stream()
                .sorted(Comparator.comparingLong(
                        (Map<String, Object> e) -> ((Number) e.get("raised_brl")).longValue())
                        .reversed())
                .toList();
    }

    public Map<String, Object> getWorkMetrics(String workId) {
        workRepository.findById(workId)
                .orElseThrow(() -> ApiException.notFound("Obra não encontrada"));
        Campaign campaign = Campaigns.current(campaignRepository.findByWorkId(workId)).orElse(null);
        if (campaign == null) {
            Map<String, Object> response = new LinkedHashMap<>();
            response.put("work_id", workId);
            response.put("has_campaign", false);
            response.put("metrics", null);
            return response;
        }
        List<Pledge> pledges = pledgeRepository.findByCampaignIdAndStatus(campaign.id, "PAID");
        long totalRaised = pledges.stream().mapToLong(p -> p.valorBrl).sum();
        long uniqueDonors = pledges.stream().map(p -> p.userId).distinct().count();
        double progress = campaign.metaBrl > 0
                ? Math.round(totalRaised * 1000.0 / campaign.metaBrl) / 10.0 : 0;
        long daysRemaining = campaign.deadlineAt != null
                ? Math.max(0, Duration.between(Instant.now(), campaign.deadlineAt).toDays()) : 0;

        Map<String, Object> metrics = new LinkedHashMap<>();
        metrics.put("total_raised_brl", totalRaised);
        metrics.put("meta_brl", campaign.metaBrl);
        metrics.put("progress_percent", progress);
        metrics.put("donors_count", uniqueDonors);
        metrics.put("donations_count", pledges.size());
        metrics.put("days_remaining", daysRemaining);
        metrics.put("average_donation_brl", pledges.isEmpty() ? 0 : totalRaised / pledges.size());
        metrics.put("perks", campaign.perks == null ? List.of() : campaign.perks);

        Map<String, Object> response = new LinkedHashMap<>();
        response.put("work_id", workId);
        response.put("has_campaign", true);
        response.put("metrics", metrics);
        return response;
    }

    public Map<String, Object> getAuthorReports(User user) {
        if (!user.hasRole(Role.AUTHOR)) {
            throw ApiException.forbidden("Apenas autores");
        }
        List<Work> works = workRepository.findByAuthorId(user.id);
        List<String> workIds = works.stream().map(w -> w.id).toList();
        List<Campaign> campaigns = workIds.isEmpty() ? List.of()
                : campaignRepository.findByWorkIdIn(workIds);

        // Campanhas FAILED foram estornadas: fora do arrecadado e da meta agregada.
        long totalRaised = campaigns.stream().filter(c -> c.status != CampaignStatus.FAILED)
                .mapToLong(c -> c.raisedBrl).sum();
        long totalGoal = campaigns.stream().filter(c -> c.status != CampaignStatus.FAILED)
                .mapToLong(c -> c.metaBrl).sum();
        long activeCampaigns = campaigns.stream()
                .filter(c -> c.status == CampaignStatus.ACTIVE).count();
        long completedCampaigns = campaigns.stream()
                .filter(c -> c.status == CampaignStatus.FUNDED).count();

        List<String> campaignIds = campaigns.stream().map(c -> c.id).toList();
        List<Pledge> pledges = campaignIds.isEmpty() ? List.of()
                : pledgeRepository.findByCampaignIdIn(campaignIds);
        Set<String> uniqueBackers = new HashSet<>();
        pledges.stream().map(p -> p.userId).filter(Objects::nonNull).forEach(uniqueBackers::add);

        long followersCount = followRepository.countByFollowedId(user.id);
        long totalComments = workIds.isEmpty() ? 0
                : commentRepository.countByWorkIdInAndDeletedIsFalse(workIds);

        Map<String, Work> worksById = works.stream()
                .collect(Collectors.toMap(w -> w.id, Function.identity()));
        List<Map<String, Object>> campaignDetails = new ArrayList<>();
        for (Campaign campaign : campaigns) {
            long backers = pledges.stream()
                    .filter(p -> campaign.id.equals(p.campaignId))
                    .map(p -> p.userId).filter(Objects::nonNull).distinct().count();
            Work work = worksById.get(campaign.workId);

            Map<String, Object> entry = new LinkedHashMap<>();
            entry.put("id", campaign.id);
            entry.put("work_title", work != null ? work.titulo : "—");
            entry.put("status", campaign.status.name());
            entry.put("goal", campaign.metaBrl);
            entry.put("raised", campaign.raisedBrl);
            entry.put("backers", backers);
            entry.put("progress", campaign.metaBrl > 0
                    ? Math.round(campaign.raisedBrl * 1000.0 / campaign.metaBrl) / 10.0 : 0);
            entry.put("deadline", campaign.deadlineAt == null ? null : campaign.deadlineAt.toString());
            entry.put("created_at", campaign.createdAt == null ? null : campaign.createdAt.toString());
            campaignDetails.add(entry);
        }

        Map<String, Long> monthly = new TreeMap<>();
        for (Pledge pledge : pledges) {
            if (pledge.createdAt == null) {
                continue;
            }
            String monthKey = pledge.createdAt.atZone(ZoneOffset.UTC).toLocalDate()
                    .toString().substring(0, 7);
            monthly.merge(monthKey, pledge.valorBrl, Long::sum);
        }
        List<Map<String, Object>> monthlyRevenue = new ArrayList<>();
        for (Map.Entry<String, Long> e : monthly.entrySet()) {
            monthlyRevenue.add(Map.of("month", e.getKey(), "amount", e.getValue()));
        }

        Map<String, Object> summary = new LinkedHashMap<>();
        summary.put("total_works", works.size());
        summary.put("total_campaigns", campaigns.size());
        summary.put("active_campaigns", activeCampaigns);
        summary.put("completed_campaigns", completedCampaigns);
        summary.put("total_raised", totalRaised);
        summary.put("total_goal", totalGoal);
        summary.put("overall_progress", totalGoal > 0
                ? Math.round(totalRaised * 1000.0 / totalGoal) / 10.0 : 0);
        summary.put("unique_backers", uniqueBackers.size());
        summary.put("followers", followersCount);
        summary.put("total_comments", totalComments);
        summary.put("total_pledges", pledges.size());

        Map<String, Object> response = new LinkedHashMap<>();
        response.put("summary", summary);
        response.put("campaigns", campaignDetails);
        response.put("monthly_revenue", monthlyRevenue);
        return response;
    }
}
