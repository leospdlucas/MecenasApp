package com.mecenas.domain;

import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.Index;
import jakarta.persistence.Table;
import java.time.Instant;

/**
 * Token de ação de conta enviado por e-mail (verificação de e-mail ou
 * redefinição de senha). O banco guarda só o SHA-256 do token — quem vazar a
 * tabela não consegue usar os links. Uso único (usedAt) e com validade.
 */
@Entity
@Table(name = "auth_action_tokens",
        indexes = @Index(name = "ix_auth_token_hash", columnList = "token_hash"))
public class AuthActionToken extends BaseEntity {

    public static final String EMAIL_VERIFY = "EMAIL_VERIFY";
    public static final String PASSWORD_RESET = "PASSWORD_RESET";

    public String userId;

    @Column(name = "token_hash")
    public String tokenHash;

    public String type;
    public Instant expiresAt;
    public Instant usedAt;
    public Instant createdAt = Instant.now();
}
