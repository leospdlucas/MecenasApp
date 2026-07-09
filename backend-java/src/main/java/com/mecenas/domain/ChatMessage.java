package com.mecenas.domain;

import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.Index;
import jakarta.persistence.Table;
import java.time.Instant;

@Entity
@Table(name = "chat_messages", indexes = {
        @Index(name = "ix_chat_from", columnList = "from_user_id"),
        @Index(name = "ix_chat_to", columnList = "to_user_id")
})
public class ChatMessage extends BaseEntity {

    public String fromUserId;
    public String toUserId;
    public String workId;

    @Column(length = 5000)
    public String message;

    public boolean read = false;
    public Instant createdAt = Instant.now();
}
