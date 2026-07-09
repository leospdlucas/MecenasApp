package com.mecenas.security;

import com.mecenas.common.ApiException;
import jakarta.servlet.FilterChain;
import jakarta.servlet.ServletException;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import java.io.IOException;
import java.util.List;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.slf4j.MDC;
import org.springframework.security.authentication.UsernamePasswordAuthenticationToken;
import org.springframework.security.core.authority.SimpleGrantedAuthority;
import org.springframework.security.core.context.SecurityContextHolder;
import org.springframework.stereotype.Component;
import org.springframework.web.filter.OncePerRequestFilter;

/**
 * Popula o SecurityContext a partir do header "Authorization: Bearer <jwt>".
 * Token ausente ou invalido segue anonimo — endpoints protegidos exigem o
 * usuario via CurrentUserService (mesma semantica do backend Python, que
 * tinha autenticacao opcional em varias rotas).
 *
 * OBS: o backdoor "X-Dev-Email" do backend Python foi removido de proposito.
 */
@Component
public class JwtAuthenticationFilter extends OncePerRequestFilter {

    private static final Logger log = LoggerFactory.getLogger(JwtAuthenticationFilter.class);

    private final JwtService jwtService;

    public JwtAuthenticationFilter(JwtService jwtService) {
        this.jwtService = jwtService;
    }

    @Override
    protected void doFilterInternal(HttpServletRequest request, HttpServletResponse response,
                                    FilterChain filterChain) throws ServletException, IOException {
        String authorization = request.getHeader("Authorization");
        if (authorization != null && authorization.startsWith("Bearer ")) {
            String token = authorization.substring("Bearer ".length());
            try {
                AuthenticatedUser user = jwtService.decodeToken(token, "access");
                List<SimpleGrantedAuthority> authorities = user.roles().stream()
                        .map(role -> new SimpleGrantedAuthority("ROLE_" + role))
                        .toList();
                SecurityContextHolder.getContext().setAuthentication(
                        new UsernamePasswordAuthenticationToken(user, null, authorities));
                // Correlaciona os logs desta requisição ao usuário (ver padrão
                // de log / RequestLoggingFilter). MDC é limpo ao fim do request.
                MDC.put("user", user.email());
            } catch (ApiException ignored) {
                // Token inválido/expirado -> segue anônimo (rotas protegidas
                // barram depois via CurrentUserService). Logamos em DEBUG para
                // sustentação investigar 401 sem poluir o log em nível INFO.
                log.debug("Token Bearer inválido/expirado; requisição segue anônima");
            }
        }
        filterChain.doFilter(request, response);
    }
}
