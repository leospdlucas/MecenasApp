package com.mecenas.domain;

import jakarta.persistence.Entity;
import jakarta.persistence.Index;
import jakarta.persistence.Table;
import java.time.Instant;

@Entity
@Table(name = "comment_likes", indexes = @Index(name = "ix_comment_likes_comment", columnList = "comment_id"))
public class CommentLike extends BaseEntity {

    public String commentId;
    public String userId;
    public Instant createdAt = Instant.now();
}
