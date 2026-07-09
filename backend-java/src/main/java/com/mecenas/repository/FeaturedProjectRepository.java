package com.mecenas.repository;

import com.mecenas.domain.FeaturedProject;
import java.util.List;
import java.util.Optional;
import org.springframework.data.jpa.repository.JpaRepository;

public interface FeaturedProjectRepository extends JpaRepository<FeaturedProject, String> {

    List<FeaturedProject> findByActiveIsTrueOrderByOrderAsc();

    Optional<FeaturedProject> findByWorkIdAndActiveIsTrue(String workId);
}
