package com.mecenas.repository;

import com.mecenas.domain.Gallery;
import java.util.List;
import java.util.Optional;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.JpaSpecificationExecutor;
import org.springframework.data.jpa.repository.Query;

public interface GalleryRepository extends JpaRepository<Gallery, String>,
        JpaSpecificationExecutor<Gallery> {

    Optional<Gallery> findByIdAndActiveIsTrue(String id);

    @Query("select distinct g.state from Gallery g where g.active = true")
    List<String> findDistinctActiveStates();
}
