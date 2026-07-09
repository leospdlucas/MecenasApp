package com.mecenas.repository;

import com.mecenas.domain.Demo;
import java.util.List;
import org.springframework.data.jpa.repository.JpaRepository;

public interface DemoRepository extends JpaRepository<Demo, String> {

    List<Demo> findByWorkId(String workId);

    long countByWorkId(String workId);
}
