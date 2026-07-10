package com.mecenas.config;

import com.mecenas.service.CampaignService;
import java.util.List;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.scheduling.annotation.Scheduled;
import org.springframework.stereotype.Component;

/**
 * Fecha campanhas vencidas periodicamente (modelo tudo-ou-nada): no prazo, cada
 * campanha ACTIVE vira FUNDED (bateu a meta) ou FAILED + estorno (não bateu).
 *
 * Roda no proxy do CampaignService, então CADA campanha é fechada na sua própria
 * transação: a falha de uma não afeta as outras. Cron configurável em
 * mecenas.campaign-closing.cron (padrão: no início de cada hora).
 */
@Component
public class CampaignClosingScheduler {

    private static final Logger log = LoggerFactory.getLogger(CampaignClosingScheduler.class);

    private final CampaignService campaignService;

    public CampaignClosingScheduler(CampaignService campaignService) {
        this.campaignService = campaignService;
    }

    @Scheduled(cron = "${mecenas.campaign-closing.cron:0 0 * * * *}")
    public void closeExpiredCampaigns() {
        List<String> expired = campaignService.findExpiredActiveCampaignIds();
        if (expired.isEmpty()) {
            return;
        }
        log.info("Fechamento agendado: {} campanha(s) vencida(s) para processar", expired.size());
        for (String campaignId : expired) {
            try {
                campaignService.closeCampaign(campaignId);
            } catch (Exception e) {
                // Isola a falha para não interromper o lote; o próximo ciclo
                // do scheduler tenta de novo (a campanha segue ACTIVE).
                log.error("Falha ao fechar campanha {}: {}", campaignId, e.getMessage());
            }
        }
    }
}
