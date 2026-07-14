package com.mecenas;

import static org.assertj.core.api.Assertions.assertThat;
import static org.mockito.Mockito.verify;

import com.mecenas.domain.Campaign;
import com.mecenas.domain.CampaignStatus;
import com.mecenas.domain.Pledge;
import com.mecenas.domain.Role;
import com.mecenas.domain.User;
import com.mecenas.domain.Work;
import com.mecenas.payments.PixGateway;
import com.mecenas.repository.CampaignRepository;
import com.mecenas.repository.PledgeRepository;
import com.mecenas.repository.WorkRepository;
import com.mecenas.service.CampaignService;
import com.mecenas.support.AbstractIntegrationTest;
import java.time.Instant;
import java.time.temporal.ChronoUnit;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.test.context.bean.override.mockito.MockitoBean;

/**
 * Coração do modelo tudo-ou-nada: uma campanha que bate a meta vira FUNDED e
 * o dinheiro fica retido para repasse; uma que não bate vira FAILED e cada
 * doação paga é estornada ao apoiador. O provedor de pagamento é mockado.
 */
class CampaignClosingTests extends AbstractIntegrationTest {

    @Autowired CampaignService campaignService;
    @Autowired WorkRepository workRepository;
    @Autowired CampaignRepository campaignRepository;
    @Autowired PledgeRepository pledgeRepository;

    @MockitoBean PixGateway pixGateway;

    private Campaign campanha(long metaBrl, long raisedBrl) {
        User autor = createUser("autor-" + System.nanoTime() + "@teste.dev", "senha123", Role.AUTHOR);
        Work w = new Work();
        w.authorId = autor.id;
        w.titulo = "Obra Teste";
        w.categoria = "LITERATURA";
        w.descricao = "desc";
        workRepository.save(w);

        Campaign c = new Campaign();
        c.workId = w.id;
        c.metaBrl = metaBrl;
        c.raisedBrl = raisedBrl;
        c.status = CampaignStatus.ACTIVE;
        c.deadlineAt = Instant.now().minus(1, ChronoUnit.DAYS);
        return campaignRepository.save(c);
    }

    private Pledge pledgePixPago(Campaign c, long valorBrl) {
        User apoiador = createUser("apoiador-" + System.nanoTime() + "@teste.dev", "senha123", Role.READER);
        Pledge p = new Pledge();
        p.campaignId = c.id;
        p.userId = apoiador.id;
        p.valorBrl = valorBrl;
        p.status = "PAID";
        p.paymentMethod = "PIX";
        p.asaasPaymentId = "pay_" + System.nanoTime();
        return pledgeRepository.save(p);
    }

    @Test
    void bateuAMetaViraFundedSemEstorno() {
        Campaign c = campanha(100_000L, 120_000L);
        pledgePixPago(c, 120_000L);

        campaignService.closeCampaign(c.id);

        assertThat(campaignRepository.findById(c.id)).get()
                .extracting(x -> x.status).isEqualTo(CampaignStatus.FUNDED);
        // Sucesso não estorna ninguém.
        assertThat(pledgeRepository.findByCampaignIdAndStatus(c.id, "PAID")).hasSize(1);
    }

    @Test
    void naoBateuAMetaViraFailedEEstornaOsApoiadores() {
        Campaign c = campanha(100_000L, 40_000L);
        Pledge p = pledgePixPago(c, 40_000L);

        campaignService.closeCampaign(c.id);

        assertThat(campaignRepository.findById(c.id)).get()
                .extracting(x -> x.status).isEqualTo(CampaignStatus.FAILED);
        assertThat(pledgeRepository.findById(p.id)).get()
                .extracting(x -> x.status).isEqualTo("REFUNDED");
        // O estorno foi disparado no provedor com o id da cobrança.
        verify(pixGateway).refund(p.asaasPaymentId);
    }

    @Test
    void fechamentoEhIdempotente() {
        Campaign c = campanha(100_000L, 120_000L);
        campaignService.closeCampaign(c.id);
        // Segunda chamada não deve mexer numa campanha que já saiu de ACTIVE.
        campaignService.closeCampaign(c.id);
        assertThat(campaignRepository.findById(c.id)).get()
                .extracting(x -> x.status).isEqualTo(CampaignStatus.FUNDED);
    }

    @Test
    void autorProlongaOPrazoDaCampanhaAtiva() {
        Campaign c = campanha(100_000L, 10_000L); // deadline no passado por padrão do helper
        User autor = userRepository.findById(
                workRepository.findById(c.workId).orElseThrow().authorId).orElseThrow();
        // Truncado a segundos: o round-trip no banco perde a precisão de nanossegundos.
        Instant novo = Instant.now().plus(30, ChronoUnit.DAYS).truncatedTo(ChronoUnit.SECONDS);

        campaignService.extendDeadline(autor, c.id, novo);

        assertThat(campaignRepository.findById(c.id)).get()
                .extracting(x -> x.deadlineAt).isEqualTo(novo);
    }

    @Test
    void campanhaEncerradaNaoPodeSerProlongada() {
        Campaign c = campanha(100_000L, 120_000L);
        User autor = userRepository.findById(
                workRepository.findById(c.workId).orElseThrow().authorId).orElseThrow();
        campaignService.closeCampaign(c.id); // vira FUNDED

        // "Encerrada não reabre": prolongar uma campanha fora de ACTIVE é rejeitado.
        org.assertj.core.api.Assertions.assertThatThrownBy(
                        () -> campaignService.extendDeadline(autor, c.id, Instant.now().plus(30, ChronoUnit.DAYS)))
                .isInstanceOf(com.mecenas.common.ApiException.class);
    }

    @Test
    void naoAutorNaoProlonga() {
        Campaign c = campanha(100_000L, 10_000L);
        User outro = createUser("intruso-" + System.nanoTime() + "@teste.dev", "senha123", Role.AUTHOR);
        org.assertj.core.api.Assertions.assertThatThrownBy(
                        () -> campaignService.extendDeadline(outro, c.id, Instant.now().plus(30, ChronoUnit.DAYS)))
                .isInstanceOf(com.mecenas.common.ApiException.class);
    }
}
