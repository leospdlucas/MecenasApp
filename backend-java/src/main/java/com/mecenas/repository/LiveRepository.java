package com.mecenas.repository;

import com.mecenas.domain.Live;
import java.time.Instant;
import java.util.List;
import org.springframework.data.domain.Pageable;
import org.springframework.data.jpa.repository.JpaRepository;

public interface LiveRepository extends JpaRepository<Live, String> {

    List<Live> findByAuthorId(String authorId);

    List<Live> findByScheduledAtGreaterThanEqual(Instant from, Pageable pageable);
}
