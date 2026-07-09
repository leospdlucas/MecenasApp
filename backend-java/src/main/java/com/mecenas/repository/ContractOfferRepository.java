package com.mecenas.repository;

import com.mecenas.domain.ContractOffer;
import java.util.List;
import org.springframework.data.jpa.repository.JpaRepository;

public interface ContractOfferRepository extends JpaRepository<ContractOffer, String> {

    List<ContractOffer> findByWorkId(String workId);

    List<ContractOffer> findByAuthorId(String authorId);

    List<ContractOffer> findByPartnerId(String partnerId);
}
