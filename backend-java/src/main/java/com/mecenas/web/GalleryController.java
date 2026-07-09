package com.mecenas.web;

import com.mecenas.domain.Gallery;
import com.mecenas.security.CurrentUserService;
import com.mecenas.service.GalleryService;
import java.util.List;
import java.util.Map;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

@RestController
public class GalleryController {

    private final GalleryService galleryService;
    private final CurrentUserService currentUser;

    public GalleryController(GalleryService galleryService, CurrentUserService currentUser) {
        this.galleryService = galleryService;
        this.currentUser = currentUser;
    }

    @GetMapping("/galleries")
    public List<Gallery> listGalleries(
            @RequestParam(required = false) String city,
            @RequestParam(required = false) String state,
            @RequestParam(required = false) String category,
            @RequestParam(defaultValue = "20") int limit) {
        return galleryService.listGalleries(city, state, category, limit);
    }

    /** Deve vir antes de /galleries/{id} na resolucao — rota fixa tem prioridade no Spring. */
    @GetMapping("/galleries/states/list")
    public List<String> listStates() {
        return galleryService.listStates();
    }

    @GetMapping("/galleries/{galleryId}")
    public Map<String, Object> getGallery(@PathVariable String galleryId) {
        return galleryService.getGallery(galleryId);
    }

    @PostMapping("/galleries")
    public Map<String, Object> createGallery(
            @RequestParam String name,
            @RequestParam(defaultValue = "") String description,
            @RequestParam(defaultValue = "") String address,
            @RequestParam(defaultValue = "") String city,
            @RequestParam(defaultValue = "") String state,
            @RequestParam(defaultValue = "") String phone,
            @RequestParam(defaultValue = "") String website,
            @RequestParam(defaultValue = "") String categories) {
        return galleryService.createGallery(currentUser.required(), name, description,
                address, city, state, phone, website, categories);
    }

    @PostMapping("/galleries/{galleryId}/exhibition")
    public Map<String, Object> createExhibition(
            @PathVariable String galleryId,
            @RequestParam("work_id") String workId,
            @RequestParam String title,
            @RequestParam("start_date") String startDate,
            @RequestParam(name = "end_date", defaultValue = "") String endDate,
            @RequestParam(defaultValue = "") String description) {
        return galleryService.createExhibition(currentUser.required(), galleryId, workId,
                title, startDate, endDate, description);
    }
}
