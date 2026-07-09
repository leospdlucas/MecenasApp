package com.mecenas.payments;

/**
 * Dados para criar uma cobranca PIX.
 * @param amountBrl        valor em centavos (o adapter converte para a unidade do PSP)
 * @param description      descricao exibida ao pagador
 * @param externalReference id interno para correlacionar o webhook (usamos o pledge.id)
 * @param payerName        nome do pagador
 * @param payerCpfCnpj     CPF/CNPJ do pagador (pode ser nulo em sandbox)
 * @param payerEmail       e-mail do pagador
 */
public record PixChargeRequest(
        long amountBrl,
        String description,
        String externalReference,
        String payerName,
        String payerCpfCnpj,
        String payerEmail) {
}
