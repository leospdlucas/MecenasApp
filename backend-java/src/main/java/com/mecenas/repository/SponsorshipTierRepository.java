package com.mecenas.repository;

import com.mecenas.domain.SponsorshipTier;
import java.util.List;
import java.util.Optional;
import org.springframework.data.jpa.repository.JpaRepository;

public interface SponsorshipTierRepository extends JpaRepository<SponsorshipTier, String> {

    List<SponsorshipTier> findByAuthorIdOrderBySortOrderAsc(String authorId);

    List<SponsorshipTier> findByAuthorIdAndIsActiveOrderBySortOrderAsc(String authorId, boolean isActive);

    List<SponsorshipTier> findByAuthorIdAndIsActiveIsTrueOrderBySortOrderAscPriceBrlMonthlyAsc(String authorId);

    Optional<SponsorshipTier> findByIdAndIsActiveIsTrue(String id);
}
