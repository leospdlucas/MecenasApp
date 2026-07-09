package com.mecenas.repository;

import com.mecenas.domain.Comment;
import java.util.List;
import org.springframework.data.domain.Pageable;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Modifying;
import org.springframework.data.jpa.repository.Query;
import org.springframework.data.repository.query.Param;

public interface CommentRepository extends JpaRepository<Comment, String> {

    List<Comment> findByWorkIdAndDeletedIsFalseOrderByCreatedAtDesc(String workId, Pageable pageable);

    long countByWorkIdInAndDeletedIsFalse(List<String> workIds);

    @Modifying
    @Query("update Comment c set c.likes = c.likes + :delta where c.id = :id")
    int incrementLikes(@Param("id") String id, @Param("delta") int delta);
}
