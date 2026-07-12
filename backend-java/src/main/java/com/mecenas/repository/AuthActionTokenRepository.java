package com.mecenas.repository;

import com.mecenas.domain.AuthActionToken;
import java.time.Instant;
import java.util.Optional;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Modifying;
import org.springframework.data.jpa.repository.Query;

public interface AuthActionTokenRepository extends JpaRepository<AuthActionToken, String> {

    Optional<AuthActionToken> findByTokenHashAndType(String tokenHash, String type);

    /** Queima o token atomicamente: sob concorrência, só um request vence (uso único). */
    @Modifying
    @Query("update AuthActionToken t set t.usedAt = :now where t.tokenHash = :tokenHash "
            + "and t.type = :type and t.usedAt is null and t.expiresAt > :now")
    int consumeIfValid(String tokenHash, String type, Instant now);

    /** Invalida os tokens anteriores do usuário (só o link mais novo funciona). */
    @Modifying
    @Query("update AuthActionToken t set t.usedAt = :now where t.userId = :userId "
            + "and t.type = :type and t.usedAt is null")
    void invalidateAllForUser(String userId, String type, Instant now);
}
