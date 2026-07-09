package com.mecenas.domain;

import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.Index;
import jakarta.persistence.Table;
import java.time.Instant;

@Entity
@Table(name = "comments", indexes = @Index(name = "ix_comments_work", columnList = "work_id"))
public class Comment extends BaseEntity {

    public String workId;
    public String userId;

    @Column(length = 5000)
    public String content;

    public Instant createdAt = Instant.now();
    public int likes = 0;
    public boolean deleted = false;
}
