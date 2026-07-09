package com.mecenas.repository;

import com.mecenas.domain.Work;
import com.mecenas.domain.WorkStatus;
import java.util.Collection;
import java.util.List;
import org.springframework.data.domain.Pageable;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.JpaSpecificationExecutor;
import org.springframework.data.jpa.repository.Query;
import org.springframework.data.repository.query.Param;

public interface WorkRepository extends JpaRepository<Work, String>, JpaSpecificationExecutor<Work> {

    List<Work> findByAuthorId(String authorId);

    long countByAuthorId(String authorId);

    /** Contagem de obras por autor, em lote (evita N+1 nas listas de follows). */
    @Query("select w.authorId, count(w) from Work w where w.authorId in :ids group by w.authorId")
    List<Object[]> countWorksByAuthorIds(@Param("ids") Collection<String> ids);

    List<Work> findByAuthorIdAndStatusOrderByCreatedAtDesc(String authorId, WorkStatus status,
                                                           Pageable pageable);

    List<Work> findByCategoriaInAndStatus(Collection<String> categorias, WorkStatus status,
                                          Pageable pageable);

    List<Work> findByAuthorIdInAndStatusOrderByCreatedAtDesc(Collection<String> authorIds,
                                                             WorkStatus status, Pageable pageable);

    long countByCategoriaAndStatus(String categoria, WorkStatus status);

    long countByCategoriaAndSubcategoriaAndStatus(String categoria, String subcategoria,
                                                  WorkStatus status);

    long countByCategoriaAndTipoProjetoAndStatus(String categoria, String tipoProjeto,
                                                 WorkStatus status);

    long countByClassificacaoCulturalAndStatus(String classificacaoCultural, WorkStatus status);

    /** Faceta de tags: top 30 tags mais usadas em obras ativas. */
    @Query(value = """
            select wt.tag, count(*) as cnt
            from work_tags wt
            join works w on w.id = wt.work_id
            where w.status = 'ACTIVE'
            group by wt.tag
            order by cnt desc
            limit 30
            """, nativeQuery = true)
    List<Object[]> topActiveTags();
}
