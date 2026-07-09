package com.mecenas.repository;

import com.mecenas.domain.GalleryExhibition;
import java.util.List;
import org.springframework.data.domain.Pageable;
import org.springframework.data.jpa.repository.JpaRepository;

public interface GalleryExhibitionRepository extends JpaRepository<GalleryExhibition, String> {

    List<GalleryExhibition> findByGalleryIdOrderByStartDateDesc(String galleryId, Pageable pageable);
}
