package com.mecenas.payments;

/**
 * Evento de webhook normalizado.
 * @param externalReference id interno correlacionado (o pledge.id)
 * @param paid              true quando o pagamento foi confirmado/recebido
 */
public record PixWebhookEvent(String externalReference, boolean paid) {
}
