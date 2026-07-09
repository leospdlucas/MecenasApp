package com.mecenas.domain;

import com.fasterxml.jackson.annotation.JsonIgnore;
import jakarta.persistence.Id;
import jakarta.persistence.MappedSuperclass;
import jakarta.persistence.PostLoad;
import jakarta.persistence.PostPersist;
import jakarta.persistence.Transient;
import java.util.UUID;
import org.springframework.data.domain.Persistable;

/**
 * Base das entidades JPA: id String (UUID) gerado na aplicacao, como no
 * modelo original. Implementa Persistable para o Spring Data saber que um id
 * pre-preenchido ainda e um INSERT (evita um SELECT extra a cada save).
 */
@MappedSuperclass
public abstract class BaseEntity implements Persistable<String> {

    @Id
    public String id = UUID.randomUUID().toString();

    @Transient
    @JsonIgnore
    private boolean isNew = true;

    @Override
    public String getId() {
        return id;
    }

    @Override
    @JsonIgnore
    public boolean isNew() {
        return isNew;
    }

    @PostLoad
    @PostPersist
    void markNotNew() {
        this.isNew = false;
    }
}
