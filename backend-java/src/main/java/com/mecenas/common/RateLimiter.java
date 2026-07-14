package com.mecenas.common;

import java.time.Duration;
import java.time.Instant;
import java.util.concurrent.ConcurrentHashMap;
import java.util.concurrent.atomic.AtomicInteger;
import org.springframework.stereotype.Component;

/**
 * Limitador de tentativas em memória (janela fixa por chave). Protege os
 * endpoints de auth contra força bruta e abuso de envio de e-mail.
 *
 * Vale por instância — suficiente enquanto o serviço roda em 1 réplica
 * (free tier). Ao escalar horizontalmente, trocar por um contador em
 * Redis/Postgres para o limite valer no agregado.
 */
@Component
public class RateLimiter {

    private record Window(long startEpochSec, AtomicInteger count) {}

    private final ConcurrentHashMap<String, Window> windows = new ConcurrentHashMap<>();

    /** Zera todos os contadores (usado no isolamento entre testes). */
    public void reset() {
        windows.clear();
    }

    /** Lança 429 se a chave estourar {@code limit} tentativas dentro da janela. */
    public void check(String key, int limit, Duration window) {
        long now = Instant.now().getEpochSecond();
        long windowSec = window.getSeconds();
        Window w = windows.compute(key, (k, cur) ->
                (cur == null || now - cur.startEpochSec() >= windowSec)
                        ? new Window(now, new AtomicInteger(0)) : cur);
        if (w.count().incrementAndGet() > limit) {
            throw ApiException.tooManyRequests(
                    "Muitas tentativas. Aguarde alguns minutos e tente novamente");
        }
        // Poda ocasional para o mapa não crescer sem limite.
        if (windows.size() > 50_000) {
            windows.entrySet().removeIf(e -> now - e.getValue().startEpochSec() >= windowSec);
        }
    }
}
