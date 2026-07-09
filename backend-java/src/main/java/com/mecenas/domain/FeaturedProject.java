package com.mecenas.domain;

import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.Index;
import jakarta.persistence.Table;
import java.time.Instant;

/** Projeto destacado pela curadoria (admins). */
@Entity
@Table(name = "featured_projects", indexes = @Index(name = "ix_featured_work", columnList = "work_id"))
public class FeaturedProject extends BaseEntity {

    public String workId;
    public String reason = "";

    /** "order" e palavra reservada em SQL; coluna renomeada, JSON continua "order". */
    @Column(name = "sort_order")
    public int order = 0;

    public boolean active = true;
    public String featuredBy;
    public Instant createdAt = Instant.now();
}
