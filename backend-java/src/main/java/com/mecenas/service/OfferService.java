package com.mecenas.service;

import com.mecenas.common.ApiException;
import com.mecenas.domain.ContractOffer;
import com.mecenas.domain.OfferStatus;
import com.mecenas.domain.Role;
import com.mecenas.domain.User;
import com.mecenas.domain.Work;
import com.mecenas.repository.ContractOfferRepository;
import com.mecenas.repository.WorkRepository;
import java.time.Duration;
import java.time.Instant;
import java.time.LocalDateTime;
import java.time.OffsetDateTime;
import java.time.ZoneOffset;
import java.util.Map;

import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

/** Porte das rotas de ofertas de contrato (editoras/parceiros) de campaigns.py. */
@Service
@Transactional
public class OfferService {

    private static final Logger log = LoggerFactory.getLogger(OfferService.class);

    private final ContractOfferRepository offerRepository;
    private final WorkRepository workRepository;

    public OfferService(ContractOfferRepository offerRepository, WorkRepository workRepository) {
        this.offerRepository = offerRepository;
        this.workRepository = workRepository;
    }

    public Map<String, Object> createOffer(User user, String workId,
                                           Map<String, Object> termos, String expiraEm) {
        if (!user.hasRole(Role.PARTNER)) {
            throw ApiException.forbidden("Apenas parceiros podem criar ofertas");
        }
        Work work = workRepository.findById(workId)
                .orElseThrow(() -> ApiException.notFound("Obra não encontrada"));

        Instant expiration = parseIsoOrDefault(expiraEm, Instant.now().plus(Duration.ofDays(14)));

        ContractOffer offer = new ContractOffer();
        offer.workId = workId;
        offer.partnerId = user.id;
        offer.authorId = work.authorId;
        offer.termos = termos;
        offer.status = OfferStatus.SENT;
        offer.expiraEm = expiration;
        offerRepository.save(offer);
        // Regra: só PARTNER (editora/produtor) cria oferta; segue como SENT ao autor.
        log.info("Oferta de contrato criada id={} obra={} parceiro={} autor={} expira={}",
                offer.id, workId, user.id, work.authorId, expiration);
        return Map.of("id", offer.id, "status", offer.status);
    }

    public Map<String, Object> acceptOffer(User user, String offerId) {
        return updateOfferStatus(user, offerId, OfferStatus.ACCEPTED, "Offer accepted");
    }

    public Map<String, Object> rejectOffer(User user, String offerId) {
        return updateOfferStatus(user, offerId, OfferStatus.REJECTED, "Offer rejected");
    }

    private Map<String, Object> updateOfferStatus(User user, String offerId,
                                                  OfferStatus status, String message) {
        ContractOffer offer = offerRepository.findById(offerId)
                .orElseThrow(() -> ApiException.notFound("Oferta não encontrada"));
        if (!offer.authorId.equals(user.id)) {
            throw ApiException.forbidden("Esta não é a sua oferta");
        }
        offer.status = status;
        offerRepository.save(offer);
        // Regra: só o autor da obra pode aceitar/recusar a oferta recebida.
        log.info("Oferta {} {} pelo autor {}", offerId, status, user.id);
        return Map.of("ok", true, "message", message);
    }

    private static Instant parseIsoOrDefault(String iso, Instant fallback) {
        if (iso == null || iso.isBlank()) {
            return fallback;
        }
        try {
            return OffsetDateTime.parse(iso).toInstant();
        } catch (Exception ignored) {
        }
        try {
            return LocalDateTime.parse(iso).toInstant(ZoneOffset.UTC);
        } catch (Exception ignored) {
        }
        return fallback;
    }
}
