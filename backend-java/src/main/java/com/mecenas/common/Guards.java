package com.mecenas.common;

import com.mecenas.domain.User;

/** Checagens de autorização compartilhadas pelos services. */
public final class Guards {

    private Guards() {
    }

    /** Operações sensíveis (criar obra/campanha etc.) exigem e-mail confirmado. */
    public static void requireVerifiedEmail(User user, String acao) {
        if (!user.emailVerified) {
            throw ApiException.forbidden("Confirme seu e-mail para " + acao);
        }
    }
}
