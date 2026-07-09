package com.mecenas.domain;

import jakarta.persistence.Entity;
import jakarta.persistence.EnumType;
import jakarta.persistence.Enumerated;
import jakarta.persistence.Index;
import jakarta.persistence.Table;
import java.time.Instant;
import java.util.HashMap;
import java.util.Map;
import org.hibernate.annotations.JdbcTypeCode;
import org.hibernate.type.SqlTypes;

@Entity
@Table(name = "offers", indexes = @Index(name = "ix_offers_work", columnList = "work_id"))
public class ContractOffer extends BaseEntity {

    public String workId;
    public String partnerId;
    public String authorId;

    @JdbcTypeCode(SqlTypes.JSON)
    public Map<String, Object> termos = new HashMap<>();

    @Enumerated(EnumType.STRING)
    public OfferStatus status = OfferStatus.DRAFT;

    public Instant expiraEm;
    public Instant createdAt = Instant.now();
}
