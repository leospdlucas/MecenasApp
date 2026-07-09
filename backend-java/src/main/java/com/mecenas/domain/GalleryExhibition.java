package com.mecenas.domain;

import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.Index;
import jakarta.persistence.Table;
import java.time.Instant;

/** Exposicao de uma obra em uma galeria fisica. */
@Entity
@Table(name = "gallery_exhibitions", indexes = @Index(name = "ix_exhibitions_gallery", columnList = "gallery_id"))
public class GalleryExhibition extends BaseEntity {

    public String galleryId;
    public String workId;
    public String title;

    @Column(length = 2000)
    public String description = "";

    /** Datas em texto livre, como no Python. */
    public String startDate;
    public String endDate = "";

    public String authorId;
    public Instant createdAt = Instant.now();
}
