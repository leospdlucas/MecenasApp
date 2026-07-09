package com.mecenas.config;

import jakarta.servlet.FilterChain;
import jakarta.servlet.ServletException;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import java.io.IOException;
import java.util.UUID;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.slf4j.MDC;
import org.springframework.core.Ordered;
import org.springframework.core.annotation.Order;
import org.springframework.stereotype.Component;
import org.springframework.web.filter.OncePerRequestFilter;

/**
 * Log de ponta a ponta de TODA requisição HTTP — uma linha por request com
 * método, rota, status, duração e usuário. Para sustentação: gera um
 * {@code requestId} curto e o coloca no MDC, de modo que TODOS os logs de
 * serviço disparados durante a requisição saem correlacionados pelo mesmo id
 * (ver padrão de log em application.properties). O e-mail do usuário é
 * preenchido no MDC pelo JwtAuthenticationFilter quando o token é válido.
 *
 * Roda antes da cadeia de segurança para envolver o request inteiro.
 */
@Component
@Order(Ordered.HIGHEST_PRECEDENCE)
public class RequestLoggingFilter extends OncePerRequestFilter {

    private static final Logger log = LoggerFactory.getLogger("com.mecenas.request");

    @Override
    protected void doFilterInternal(HttpServletRequest request, HttpServletResponse response,
                                    FilterChain filterChain) throws ServletException, IOException {
        long startedAt = System.currentTimeMillis();
        MDC.put("requestId", UUID.randomUUID().toString().substring(0, 8));
        try {
            filterChain.doFilter(request, response);
        } finally {
            long durationMs = System.currentTimeMillis() - startedAt;
            String method = request.getMethod();
            String uri = request.getRequestURI();
            int status = response.getStatus();
            String user = MDC.get("user");
            if (user == null) {
                user = "anon";
            }
            // Health check é ruidoso (polling de liveness) -> DEBUG; o resto INFO.
            if (uri != null && uri.endsWith("/health")) {
                log.debug("{} {} -> {} ({}ms) user={}", method, uri, status, durationMs, user);
            } else {
                log.info("{} {} -> {} ({}ms) user={}", method, uri, status, durationMs, user);
            }
            MDC.clear();
        }
    }
}
