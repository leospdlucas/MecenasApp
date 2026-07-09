package com.mecenas.payments;

import java.time.Instant;

/**
 * Resultado da criacao de uma cobranca PIX.
 * @param providerPaymentId id da cobranca no PSP
 * @param qrCodeBase64      imagem PNG do QR code em base64 (pode ser nula)
 * @param copiaECola        payload "copia e cola" do PIX
 * @param expiresAt         expiracao do QR (pode ser nula)
 */
public record PixCharge(
        String providerPaymentId,
        String qrCodeBase64,
        String copiaECola,
        Instant expiresAt) {
}
