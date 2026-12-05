package com.mecenas.domain;

import jakarta.persistence.CollectionTable;
import jakarta.persistence.Column;
import jakarta.persistence.ElementCollection;
import jakarta.persistence.Entity;
import jakarta.persistence.EnumType;
import jakarta.persistence.Enumerated;
import jakarta.persistence.FetchType;
import jakarta.persistence.Index;
import jakarta.persistence.JoinColumn;
import jakarta.persistence.Table;
import java.time.Instant;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import org.hibernate.annotations.JdbcTypeCode;
import org.hibernate.type.SqlTypes;

@Entity
@Table(name = "works", indexes = @Index(name = "ix_works_author", columnList = "author_id"))
public class Work extends BaseEntity {

    public String authorId;

    public String titulo;
    public String categoria;
    public String subcategoria;
    public String tipoProjeto;

    @Column(length = 10000)
    public String descricao;

    /** Imagem de capa da obra (URL; upload direto vem no roadmap 1.3). */
    public String coverUrl;

    /** Crédito da capa (ex.: "Foto: Fulano · CC BY 4.0 · Wikimedia Commons"). */
    @Column(length = 500)
    public String coverCredit;

    /** Página de origem da foto (autor e licença completos). */
    @Column(length = 1000)
    public String coverCreditUrl;

    /** Vídeo-pitch da campanha (URL do YouTube; embed na página da obra). */
    public String videoUrl;

    @Enumerated(EnumType.STRING)
    public WorkStatus status = WorkStatus.ACTIVE;

    public Instant createdAt = Instant.now();

    @ElementCollection(fetch = FetchType.EAGER)
    @CollectionTable(name = "work_tags", joinColumns = @JoinColumn(name = "work_id"))
    @Column(name = "tag")
    public List<String> tags = new ArrayList<>();

    public String classificacaoCultural;

    @JdbcTypeCode(SqlTypes.JSON)
    public Map<String, Object> authorPreferences = new HashMap<>();

    // Moderacao (admin)
    public String moderationAction;
    public String moderationReason;
    public String moderatedBy;
    public Instant moderatedAt;
}
