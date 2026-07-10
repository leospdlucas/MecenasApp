package com.mecenas.payments;

import java.util.Optional;

/**
 * Port de pagamento PIX (independente de provedor). Trocar de PSP mexe apenas
 * na implementacao (adapter), nunca no dominio/servico que usa esta interface.
 * Implementacao atual: {@link AsaasPixGateway}.
 */
public interface PixGateway {

    /** Cria uma cobranca PIX e devolve o QR code + copia-e-cola. */
    PixCharge createPixCharge(PixChargeRequest request);

    /**
     * Normaliza o corpo do webhook do provedor num evento neutro. Vazio quando
     * o evento nao interessa (nao e pagamento) ou nao tem referencia.
     */
    Optional<PixWebhookEvent> parseWebhook(String payload);

    /**
     * Estorna uma cobranca PIX (usado quando a campanha nao bate a meta e o
     * dinheiro volta ao apoiador). Lanca ApiException se o provedor recusar.
     */
    void refund(String providerPaymentId);
}
