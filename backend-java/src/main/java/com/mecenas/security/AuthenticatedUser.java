package com.mecenas.security;

import java.util.List;

/** Dados extraidos do JWT (equivalente ao TokenData do backend Python). */
public record AuthenticatedUser(String email, List<String> roles) {
}
