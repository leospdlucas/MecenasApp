package com.mecenas.service;

import com.fasterxml.jackson.databind.ObjectMapper;
import com.mecenas.common.ApiException;
import com.mecenas.common.OffsetPageRequest;
import com.mecenas.domain.Gallery;
import com.mecenas.domain.GalleryExhibition;
import com.mecenas.domain.Role;
import com.mecenas.domain.User;
import com.mecenas.domain.Work;
import com.mecenas.repository.GalleryExhibitionRepository;
import com.mecenas.repository.GalleryRepository;
import com.mecenas.repository.WorkRepository;
import java.util.Arrays;
import java.util.List;
import java.util.Map;
import java.util.Objects;
import org.springframework.data.domain.PageRequest;
import org.springframework.data.domain.Sort;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.data.jpa.domain.Specification;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

/** Porte de routes/galleries.py: diretorio de galerias fisicas parceiras. */
@Service
@Transactional
public class GalleryService {

    private static final Logger log = LoggerFactory.getLogger(GalleryService.class);

    private final GalleryRepository galleryRepository;
    private final GalleryExhibitionRepository exhibitionRepository;
    private final WorkRepository workRepository;
    private final ObjectMapper objectMapper;

    public GalleryService(GalleryRepository galleryRepository,
                          GalleryExhibitionRepository exhibitionRepository,
                          WorkRepository workRepository,
                          ObjectMapper objectMapper) {
        this.galleryRepository = galleryRepository;
        this.exhibitionRepository = exhibitionRepository;
        this.workRepository = workRepository;
        this.objectMapper = objectMapper;
    }

    public List<Gallery> listGalleries(String city, String state, String category, int limit) {
        Specification<Gallery> spec = (root, q, cb) -> cb.isTrue(root.get("active"));
        if (city != null && !city.isBlank()) {
            spec = spec.and((root, q, cb) ->
                    cb.like(cb.lower(root.get("city")), "%" + city.toLowerCase() + "%"));
        }
        if (state != null && !state.isBlank()) {
            spec = spec.and((root, q, cb) -> cb.equal(root.get("state"), state.toUpperCase()));
        }
        if (category != null && !category.isBlank()) {
            spec = spec.and((root, q, cb) -> cb.isMember(category, root.get("categories")));
        }
        return galleryRepository
                .findAll(spec, OffsetPageRequest.of(0, limit, Sort.by(Sort.Direction.ASC, "name")))
                .getContent();
    }

    @SuppressWarnings("unchecked")
    public Map<String, Object> getGallery(String galleryId) {
        Gallery gallery = galleryRepository.findByIdAndActiveIsTrue(galleryId)
                .orElseThrow(() -> ApiException.notFound("Galeria não encontrada"));
        Map<String, Object> doc = objectMapper.convertValue(gallery, Map.class);
        doc.put("exhibitions", exhibitionRepository
                .findByGalleryIdOrderByStartDateDesc(galleryId, PageRequest.of(0, 10)));
        return doc;
    }

    public Map<String, Object> createGallery(User user, String name, String description,
                                             String address, String city, String state,
                                             String phone, String website, String categories) {
        if (!user.hasRole(Role.ADMIN) && !user.hasRole(Role.PARTNER)) {
            throw ApiException.forbidden("Apenas administradores ou parceiros");
        }
        Gallery gallery = new Gallery();
        gallery.name = name;
        gallery.description = description;
        gallery.address = address;
        gallery.city = city;
        gallery.state = state == null ? "" : state.toUpperCase();
        gallery.phone = phone;
        gallery.website = website;
        gallery.categories = categories == null || categories.isBlank()
                ? List.of()
                : Arrays.stream(categories.split(",")).map(String::strip)
                        .filter(s -> !s.isEmpty()).toList();
        gallery.ownerId = user.id;
        galleryRepository.save(gallery);
        log.info("Galeria cadastrada id={} nome='{}' cidade={}/{} por={}",
                gallery.id, name, gallery.city, gallery.state, user.id);
        return Map.of("ok", true, "id", gallery.id);
    }

    public Map<String, Object> createExhibition(User user, String galleryId, String workId,
                                                String title, String startDate,
                                                String endDate, String description) {
        galleryRepository.findByIdAndActiveIsTrue(galleryId)
                .orElseThrow(() -> ApiException.notFound("Galeria não encontrada"));
        Work work = workRepository.findById(workId)
                .orElseThrow(() -> ApiException.notFound("Obra não encontrada"));

        GalleryExhibition exhibition = new GalleryExhibition();
        exhibition.galleryId = galleryId;
        exhibition.workId = workId;
        exhibition.title = title;
        exhibition.description = description;
        exhibition.startDate = startDate;
        exhibition.endDate = endDate;
        exhibition.authorId = work.authorId;
        exhibitionRepository.save(exhibition);
        log.info("Exposição registrada id={} galeria={} obra={}", exhibition.id, galleryId, workId);
        return Map.of("ok", true, "id", exhibition.id);
    }

    public List<String> listStates() {
        return galleryRepository.findDistinctActiveStates().stream()
                .filter(Objects::nonNull).filter(s -> !s.isBlank()).sorted().toList();
    }
}
