package com.mecenas.domain;

import jakarta.persistence.CollectionTable;
import jakarta.persistence.Column;
import jakarta.persistence.ElementCollection;
import jakarta.persistence.Entity;
import jakarta.persistence.FetchType;
import jakarta.persistence.JoinColumn;
import jakarta.persistence.Table;
import java.time.Instant;
import java.util.ArrayList;
import java.util.List;

/** Galeria fisica parceira (diretorio de galerias). */
@Entity
@Table(name = "galleries")
public class Gallery extends BaseEntity {

    public String name;

    @Column(length = 2000)
    public String description = "";

    public String address = "";
    public String city = "";
    public String state = "";
    public String phone = "";
    public String website = "";

    @ElementCollection(fetch = FetchType.EAGER)
    @CollectionTable(name = "gallery_categories", joinColumns = @JoinColumn(name = "gallery_id"))
    @Column(name = "category")
    public List<String> categories = new ArrayList<>();

    public String ownerId;
    public boolean active = true;
    public Instant createdAt = Instant.now();
}
