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
@Table(name = "demos", indexes = @Index(name = "ix_demos_work", columnList = "work_id"))
public class Demo extends BaseEntity {

    public String workId;

    public String fileName;
    public String filePath;
    public String fileType;
    public String mimeType;
    public long fileSize;
    public boolean isPublic = true;

    @ElementCollection(fetch = FetchType.EAGER)
    @CollectionTable(name = "demo_allowed_users", joinColumns = @JoinColumn(name = "demo_id"))
    @Column(name = "user_id")
    public List<String> allowedUsers = new ArrayList<>();

    public Instant accessExpiresAt;
    public boolean watermarkEnabled = true;
    public Instant createdAt = Instant.now();
}
