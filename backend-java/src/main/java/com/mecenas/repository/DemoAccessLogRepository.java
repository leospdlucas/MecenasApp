package com.mecenas.repository;

import com.mecenas.domain.DemoAccessLog;
import org.springframework.data.jpa.repository.JpaRepository;

public interface DemoAccessLogRepository extends JpaRepository<DemoAccessLog, String> {
}
