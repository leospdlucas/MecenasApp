package com.mecenas.security;

import com.mecenas.common.ApiException;
import com.mecenas.domain.Role;
import com.mecenas.domain.User;
import com.mecenas.repository.UserRepository;
import java.util.Arrays;
import java.util.Optional;
import org.springframework.security.core.Authentication;
import org.springframework.security.core.context.SecurityContextHolder;
import org.springframework.stereotype.Service;

/**
 * Resolve o usuario autenticado a partir do SecurityContext (equivalente aos
 * helpers get_current_user / get_current_user_oauth2 do Python).
 */
@Service
public class CurrentUserService {

    private final UserRepository userRepository;

    public CurrentUserService(UserRepository userRepository) {
        this.userRepository = userRepository;
    }

    /** Dados do token JWT; 401 se nao autenticado. */
    public AuthenticatedUser tokenData() {
        Authentication auth = SecurityContextHolder.getContext().getAuthentication();
        if (auth != null && auth.getPrincipal() instanceof AuthenticatedUser user) {
            return user;
        }
        throw ApiException.unauthorized("Not authenticated");
    }

    /** Usuario autenticado, se houver token valido (rotas com auth opcional). */
    public Optional<User> optional() {
        Authentication auth = SecurityContextHolder.getContext().getAuthentication();
        if (auth != null && auth.getPrincipal() instanceof AuthenticatedUser tokenUser) {
            return userRepository.findByEmail(tokenUser.email());
        }
        return Optional.empty();
    }

    /** Usuario autenticado; 401 se nao houver. */
    public User required() {
        return optional().orElseThrow(() -> ApiException.unauthorized("Not authenticated"));
    }

    /** Usuario autenticado com pelo menos um dos papeis; 403 caso contrario. */
    public User requireRole(Role... roles) {
        User user = required();
        boolean allowed = Arrays.stream(roles).anyMatch(user::hasRole);
        if (!allowed) {
            throw ApiException.forbidden("Acesso negado");
        }
        return user;
    }
}
