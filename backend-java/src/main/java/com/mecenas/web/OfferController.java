package com.mecenas.web;

import com.mecenas.security.CurrentUserService;
import com.mecenas.service.OfferService;
import com.mecenas.web.dto.OfferCreateRequest;
import jakarta.validation.Valid;
import java.util.Map;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RestController;

@RestController
public class OfferController {

    private final OfferService offerService;
    private final CurrentUserService currentUser;

    public OfferController(OfferService offerService, CurrentUserService currentUser) {
        this.offerService = offerService;
        this.currentUser = currentUser;
    }

    @PostMapping("/offers")
    public Map<String, Object> createOffer(@Valid @RequestBody OfferCreateRequest request) {
        return offerService.createOffer(currentUser.required(), request.workId(),
                request.termosOrEmpty(), request.expiraEm());
    }

    @PostMapping("/offers/{offerId}/accept")
    public Map<String, Object> accept(@PathVariable String offerId) {
        return offerService.acceptOffer(currentUser.required(), offerId);
    }

    @PostMapping("/offers/{offerId}/reject")
    public Map<String, Object> reject(@PathVariable String offerId) {
        return offerService.rejectOffer(currentUser.required(), offerId);
    }
}
