package com.mecenas;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;

import com.mecenas.common.ApiException;
import com.mecenas.domain.Campaign;
import com.mecenas.domain.CampaignStatus;
import com.mecenas.domain.Pledge;
import com.mecenas.domain.Role;
import com.mecenas.domain.User;
import com.mecenas.domain.Work;
import com.mecenas.repository.CampaignRepository;
import com.mecenas.repository.PledgeRepository;
import com.mecenas.repository.WorkRepository;
import com.mecenas.service.CampaignService;
import com.mecenas.support.AbstractIntegrationTest;
import java.time.Instant;
import java.time.temporal.ChronoUnit;
import java.util.List;
import java.util.Map;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;

/** Vitrine da home: ordenações, categoria, busca e nova campanha após encerramento. */
class CampaignDiscoveryTests extends AbstractIntegrationTest {

    @Autowired CampaignService campaignService;
    @Autowired WorkRepository workRepository;
    @Autowired CampaignRepository campaignRepository;
    @Autowired PledgeRepository pledgeRepository;

    private User autora;

    @BeforeEach
    void limpa() {
        // O contexto Spring é compartilhado entre classes: zera a vitrine deste caso.
        pledgeRepository.deleteAll();
        campaignRepository.deleteAll();
        autora = createUser("ana-" + System.nanoTime() + "@teste.dev", "senha123", Role.AUTHOR);
        autora.name = "Ana Ribeiro";
        userRepository.save(autora);
    }

    private Campaign campanha(String titulo, String categoria, long meta, long arrecadado,
                              int diasParaFim, int diasDesdeCriacao, int apoiadores) {
        Work w = new Work();
        w.authorId = autora.id;
        w.titulo = titulo;
        w.categoria = categoria;
        w.descricao = "Descrição de " + titulo;
        workRepository.save(w);
        Campaign c = new Campaign();
        c.workId = w.id;
        c.metaBrl = meta;
        c.raisedBrl = arrecadado;
        c.status = CampaignStatus.ACTIVE;
        c.deadlineAt = Instant.now().plus(diasParaFim, ChronoUnit.DAYS);
        c.createdAt = Instant.now().minus(diasDesdeCriacao, ChronoUnit.DAYS);
        campaignRepository.save(c);
        for (int i = 0; i < apoiadores; i++) {
            User u = createUser("ap-" + System.nanoTime() + "@teste.dev", "senha123", Role.READER);
            Pledge p = new Pledge();
            p.campaignId = c.id;
            p.userId = u.id;
            p.valorBrl = 1000;
            p.status = "PAID";
            pledgeRepository.save(p);
        }
        return c;
    }

    private List<String> titulos(String q, String categoria, String sort) {
        return campaignService.listCampaigns("ACTIVE", q, categoria, sort).stream()
                .map(d -> (String) ((Map<?, ?>) d.get("work")).get("titulo")).toList();
    }

    @Test
    void ordenacoes() {
        campanha("Longa", "MUSICA", 100_000, 10_000, 90, 1, 1);
        campanha("Quase", "MUSICA", 100_000, 95_000, 30, 20, 2);
        campanha("Popular", "LITERATURA", 100_000, 50_000, 60, 40, 5);
        campanha("Batida", "MUSICA", 100_000, 120_000, 3, 30, 3);

        assertThat(titulos(null, null, "ending_soon")).containsExactly("Batida", "Quase", "Popular", "Longa");
        assertThat(titulos(null, null, "almost_funded")).containsExactly("Quase", "Popular", "Longa", "Batida");
        assertThat(titulos(null, null, "newest")).containsExactly("Longa", "Quase", "Batida", "Popular");
        assertThat(titulos(null, null, null)).first().isEqualTo("Popular"); // padrão: mais apoiadas
    }

    @Test
    void filtraPorCategoriaEBuscaSemAcento() {
        campanha("Sertão Pixelado", "ARTE_DIGITAL", 100_000, 0, 30, 1, 0);
        campanha("Vozes do Sertão", "AUDIOVISUAL", 100_000, 0, 30, 1, 0);
        campanha("Sarau na Praça", "LITERATURA", 100_000, 0, 30, 1, 0);

        assertThat(titulos("sertao", null, null)).containsExactlyInAnyOrder("Sertão Pixelado", "Vozes do Sertão");
        assertThat(titulos("sertao", "audiovisual", null)).containsExactly("Vozes do Sertão");
        assertThat(titulos("praca", null, null)).containsExactly("Sarau na Praça");
        assertThat(titulos("inexistente", null, null)).isEmpty();
    }

    @Test
    void buscaPeloNomeDoAutorENomeDaCategoria() {
        campanha("Sarau na Praça", "LITERATURA", 100_000, 0, 30, 1, 0);
        assertThat(titulos("ana ribeiro", null, null)).containsExactly("Sarau na Praça");
        assertThat(titulos("literatura", null, null)).containsExactly("Sarau na Praça");
    }

    @Test
    void artistaAbreNovaCampanhaSoDepoisQueAAnteriorEncerra() {
        Campaign antiga = campanha("Obra", "MUSICA", 100_000, 10_000, 30, 1, 0);
        String workId = antiga.workId;

        assertThatThrownBy(() -> campaignService.createCampaign(autora, workId, 50_000, 2_000, 30))
                .isInstanceOf(ApiException.class);

        antiga.status = CampaignStatus.FAILED;
        campaignRepository.save(antiga);
        Map<String, Object> nova = campaignService.createCampaign(autora, workId, 50_000, 2_000, 30);

        assertThat(campaignRepository.findByWorkId(workId)).hasSize(2);
        assertThat(campaignRepository.findById((String) nova.get("id"))).get()
                .extracting(c -> c.status).isEqualTo(CampaignStatus.ACTIVE);
    }

    @Test
    void buscaPeloRotuloDaSubcategoriaSemIndexarNull() {
        Campaign mpb = campanha("Disco Novo", "MUSICA", 100_000, 0, 30, 1, 0);
        Work w = workRepository.findById(mpb.workId).orElseThrow();
        w.subcategoria = "mpb";
        workRepository.save(w);
        campanha("Sem Subcategoria", "LITERATURA", 100_000, 0, 30, 1, 0);

        assertThat(titulos("popular brasileira", null, null)).containsExactly("Disco Novo");
        assertThat(titulos("null", null, null)).isEmpty();
    }
}
