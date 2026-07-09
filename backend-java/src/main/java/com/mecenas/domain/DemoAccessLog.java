package com.mecenas.domain;

import jakarta.persistence.Entity;
import jakarta.persistence.Index;
import jakarta.persistence.Table;
import java.time.Instant;

/** Log de acesso a demos (analytics). */
@Entity
@Table(name = "demo_access_logs", indexes = @Index(name = "ix_demo_logs_demo", columnList = "demo_id"))
public class DemoAccessLog extends BaseEntity {

    public String demoId;
    public String userId;
    public Instant accessedAt = Instant.now();
    public String ipAddress = "unknown";
}
