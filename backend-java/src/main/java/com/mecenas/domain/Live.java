package com.mecenas.domain;

import jakarta.persistence.CollectionTable;
import jakarta.persistence.Column;
import jakarta.persistence.ElementCollection;
import jakarta.persistence.Entity;
import jakarta.persistence.FetchType;
import jakarta.persistence.Index;
import jakarta.persistence.JoinColumn;
import jakarta.persistence.Table;
import java.time.Instant;
import java.util.ArrayList;
import java.util.List;

@Entity
@Table(name = "lives", indexes = @Index(name = "ix_lives_author", columnList = "author_id"))
public class Live extends BaseEntity {

    public String authorId;
    public String workId;
    public String title;

    @Column(length = 5000)
    public String description;

    public String platform;
    public String link;
    public Instant scheduledAt;
    public Instant endedAt;

    @ElementCollection(fetch = FetchType.EAGER)
    @CollectionTable(name = "live_attendees", joinColumns = @JoinColumn(name = "live_id"))
    @Column(name = "user_id")
    public List<String> attendees = new ArrayList<>();

    public Instant createdAt = Instant.now();
}
