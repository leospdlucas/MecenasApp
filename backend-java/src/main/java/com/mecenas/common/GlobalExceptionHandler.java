package com.mecenas.common;

import java.util.List;
import java.util.Map;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.http.HttpStatus;
import org.springframework.http.HttpStatusCode;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.MethodArgumentNotValidException;
import org.springframework.web.bind.annotation.ExceptionHandler;
import org.springframework.web.bind.annotation.RestControllerAdvice;

/**
 * Traduz exceções para o corpo {"detail": ...} (mesmo contrato do FastAPI) e
 * centraliza o log de erros para sustentação:
 *  - 4xx de negócio (ApiException/validação) -> WARN (rejeição esperada, ex.:
 *    saldo insuficiente, sem permissão) — visível sem poluir como erro.
 *  - 5xx de ApiException (ex.: falha em PSP) -> ERROR.
 *  - Exceções não tratadas -> ERROR com stack trace.
 * Todos saem correlacionados pelo requestId/user do MDC (ver RequestLoggingFilter).
 */
@RestControllerAdvice
public class GlobalExceptionHandler {

    private static final Logger log = LoggerFactory.getLogger(GlobalExceptionHandler.class);

    @ExceptionHandler(ApiException.class)
    public ResponseEntity<Map<String, Object>> handleApiException(ApiException ex) {
        HttpStatusCode status = ex.getStatus();
        if (status.is5xxServerError()) {
            log.error("Falha de negócio {} -> {}", status.value(), ex.getMessage());
        } else {
            log.warn("Requisição rejeitada {} -> {}", status.value(), ex.getMessage());
        }
        return ResponseEntity.status(status).body(Map.of("detail", ex.getMessage()));
    }

    @ExceptionHandler(MethodArgumentNotValidException.class)
    public ResponseEntity<Map<String, Object>> handleValidation(MethodArgumentNotValidException ex) {
        List<String> errors = ex.getBindingResult().getFieldErrors().stream()
                .map(fe -> fe.getField() + ": " + fe.getDefaultMessage())
                .toList();
        log.warn("Validação de payload falhou: {}", errors);
        return ResponseEntity.status(HttpStatus.UNPROCESSABLE_ENTITY).body(Map.of("detail", errors));
    }

    @ExceptionHandler(Exception.class)
    public ResponseEntity<Map<String, Object>> handleUnexpected(Exception ex) {
        // Erro inesperado (bug/indisponibilidade): stack trace completo para a
        // sustentação diagnosticar; o cliente recebe mensagem genérica.
        log.error("Erro não tratado", ex);
        return ResponseEntity.status(HttpStatus.INTERNAL_SERVER_ERROR)
                .body(Map.of("detail", "Erro interno do servidor"));
    }
}
