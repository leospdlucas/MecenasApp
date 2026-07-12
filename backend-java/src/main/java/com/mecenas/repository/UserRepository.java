package com.mecenas.repository;

import com.mecenas.domain.Role;
import com.mecenas.domain.User;
import java.util.List;
import java.util.Optional;
import org.springframework.data.domain.Pageable;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.JpaSpecificationExecutor;
import org.springframework.data.jpa.repository.Modifying;
import org.springframework.data.jpa.repository.Query;
import org.springframework.data.repository.query.Param;

public interface UserRepository extends JpaRepository<User, String>, JpaSpecificationExecutor<User> {

    Optional<User> findByEmail(String email);

    boolean existsByEmail(String email);

    Optional<User> findByHandle(String handle);

    boolean existsByHandle(String handle);

    Optional<User> findByReferralCode(String referralCode);

    List<User> findByRolesContaining(Role role, Pageable pageable);

    long countByRolesContaining(Role role);

    long countByKycStatus(String kycStatus);

    List<User> findByKycStatus(String kycStatus, Pageable pageable);

    @Modifying
    @Query("update User u set u.followersCount = u.followersCount + :delta where u.id = :id")
    int incrementFollowersCount(@Param("id") String id, @Param("delta") int delta);

    @Modifying
    @Query("update User u set u.followingCount = u.followingCount + :delta where u.id = :id")
    int incrementFollowingCount(@Param("id") String id, @Param("delta") int delta);

    /** Exclusão de conta: conserta os contadores dos outros em 1 UPDATE agregado cada. */
    @Modifying
    @Query("update User u set u.followersCount = case when u.followersCount > 0 then u.followersCount - 1 else 0 end "
            + "where u.id in (select f.followedId from Follow f where f.followerId = :userId)")
    int decrementFollowersCountOfFollowedBy(@Param("userId") String userId);

    @Modifying
    @Query("update User u set u.followingCount = case when u.followingCount > 0 then u.followingCount - 1 else 0 end "
            + "where u.id in (select f.followerId from Follow f where f.followedId = :userId)")
    int decrementFollowingCountOfFollowersOf(@Param("userId") String userId);
}
