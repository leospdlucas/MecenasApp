package com.mecenas.domain;

import jakarta.persistence.Entity;
import jakarta.persistence.Index;
import jakarta.persistence.Table;
import java.time.Instant;

@Entity
@Table(name = "follows", indexes = {
        @Index(name = "ix_follows_follower", columnList = "follower_id"),
        @Index(name = "ix_follows_followed", columnList = "followed_id")
})
public class Follow extends BaseEntity {

    public String followerId;
    public String followedId;
    public Instant createdAt = Instant.now();
}
