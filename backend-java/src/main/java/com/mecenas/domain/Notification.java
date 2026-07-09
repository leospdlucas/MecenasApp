package com.mecenas.domain;

import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.Index;
import jakarta.persistence.Table;
import java.time.Instant;
import java.util.HashMap;
import java.util.Map;
import org.hibernate.annotations.JdbcTypeCode;
import org.hibernate.type.SqlTypes;

@Entity
@Table(name = "notifications", indexes = @Index(name = "ix_notifications_user", columnList = "user_id"))
public class Notification extends BaseEntity {

    public String userId;

    /** Valor lowercase de NotificationType (ex.: "new_message"). */
    public String type;

    public String title;

    @Column(length = 2000)
    public String message;

    public String link;

    @JdbcTypeCode(SqlTypes.JSON)
    public Map<String, Object> data = new HashMap<>();

    public boolean read = false;
    public Instant createdAt = Instant.now();
}
