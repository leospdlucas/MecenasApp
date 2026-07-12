package com.mecenas.repository;

import com.mecenas.domain.Follow;
import java.util.List;
import java.util.Optional;
import org.springframework.data.jpa.repository.JpaRepository;

public interface FollowRepository extends JpaRepository<Follow, String> {

    Optional<Follow> findByFollowerIdAndFollowedId(String followerId, String followedId);

    List<Follow> findByFollowedId(String followedId);

    List<Follow> findByFollowerId(String followerId);

    List<Follow> findByFollowedId(String followedId, org.springframework.data.domain.Pageable pageable);

    List<Follow> findByFollowerId(String followerId, org.springframework.data.domain.Pageable pageable);

    long countByFollowerId(String followerId);

    long countByFollowedId(String followedId);

    long deleteByFollowerIdAndFollowedId(String followerId, String followedId);

    @org.springframework.data.jpa.repository.Modifying
    @org.springframework.data.jpa.repository.Query(
            "delete from Follow f where f.followerId = :userId or f.followedId = :userId")
    int deleteAllOfUser(String userId);
}
