package com.mecenas.domain;

import java.time.Instant;
import java.util.Collection;
import java.util.Comparator;
import java.util.Map;
import java.util.Optional;
import java.util.function.Function;
import java.util.stream.Collectors;

/**
 * Uma obra pode ter várias campanhas ao longo do tempo (a encerrada não reabre;
 * o artista abre outra). A campanha "atual" é a ACTIVE, se houver; senão a mais
 * recente — é ela que aparece na página da obra, na busca e nas métricas.
 */
public final class Campaigns {

    private Campaigns() {
    }

    private static final Comparator<Campaign> MAIS_RELEVANTE_PRIMEIRO =
            Comparator.comparing((Campaign c) -> c.status != CampaignStatus.ACTIVE)
                    .thenComparing(c -> c.createdAt == null ? Instant.EPOCH : c.createdAt,
                            Comparator.reverseOrder());

    public static Optional<Campaign> current(Collection<Campaign> campaigns) {
        return campaigns.stream().min(MAIS_RELEVANTE_PRIMEIRO);
    }

    /** obraId -> campanha atual. */
    public static Map<String, Campaign> currentByWork(Collection<Campaign> campaigns) {
        return campaigns.stream().collect(Collectors.groupingBy(c -> c.workId)).values().stream()
                .map(list -> list.stream().min(MAIS_RELEVANTE_PRIMEIRO).orElseThrow())
                .collect(Collectors.toMap(c -> c.workId, Function.identity()));
    }
}
