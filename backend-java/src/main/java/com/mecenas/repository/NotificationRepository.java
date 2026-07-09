package com.mecenas.repository;

import com.mecenas.domain.Notification;
import java.util.List;
import org.springframework.data.domain.Pageable;
import org.springframework.data.jpa.repository.JpaRepository;

public interface NotificationRepository extends JpaRepository<Notification, String> {

    List<Notification> findByUserIdOrderByCreatedAtDesc(String userId);

    List<Notification> findByUserId(String userId, Pageable pageable);

    long countByUserIdAndReadIsFalse(String userId);
}
