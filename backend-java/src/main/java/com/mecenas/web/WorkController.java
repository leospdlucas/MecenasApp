package com.mecenas.web;

import com.mecenas.domain.Work;
import com.mecenas.security.CurrentUserService;
import com.mecenas.service.WorkService;
import jakarta.validation.Valid;
import jakarta.validation.constraints.NotBlank;
import java.util.List;
import java.util.Map;
import org.springframework.web.bind.annotation.DeleteMapping;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

@RestController
public class WorkController {

    private final WorkService workService;
    private final CurrentUserService currentUser;

    public WorkController(WorkService workService, CurrentUserService currentUser) {
        this.workService = workService;
        this.currentUser = currentUser;
    }

    /** Corpo do POST /works. */
    public record WorkCreateRequest(@NotBlank String titulo,
                                    @NotBlank String categoria,
                                    String subcategoria,
                                    @NotBlank String descricao) {
    }

    @GetMapping("/works")
    public List<Work> listWorks(
            @RequestParam(value = "author_only", defaultValue = "false") boolean authorOnly,
            @RequestParam(value = "status", required = false) String status) {
        return workService.listWorks(currentUser.optional().orElse(null), authorOnly, status);
    }

    @PostMapping("/works")
    public Map<String, Object> createWork(@Valid @RequestBody WorkCreateRequest request) {
        return workService.createWork(currentUser.required(), request.titulo(),
                request.categoria(), request.subcategoria(), request.descricao());
    }

    @GetMapping("/works/{workId}")
    public Map<String, Object> getWork(@PathVariable String workId) {
        return workService.getWork(workId);
    }

    // ===== Comentarios =====

    @GetMapping("/works/{workId}/comments")
    public List<Map<String, Object>> getComments(@PathVariable String workId,
                                                 @RequestParam(value = "limit", defaultValue = "50") int limit) {
        return workService.getComments(workId, limit);
    }

    /** O frontend envia o conteudo como query param (?content=...), como no Python. */
    @PostMapping("/works/{workId}/comments")
    public Map<String, Object> createComment(@PathVariable String workId,
                                             @RequestParam("content") String content) {
        return workService.createComment(currentUser.required(), workId, content);
    }

    @DeleteMapping("/comments/{commentId}")
    public Map<String, Object> deleteComment(@PathVariable String commentId) {
        return workService.deleteComment(currentUser.required(), commentId);
    }

    @PostMapping("/comments/{commentId}/like")
    public Map<String, Object> likeComment(@PathVariable String commentId) {
        return workService.likeComment(currentUser.required(), commentId);
    }

    // ===== Destaques (curadoria) =====

    @GetMapping("/featured")
    public List<Map<String, Object>> getFeatured() {
        return workService.getFeaturedProjects();
    }

    @PostMapping("/featured")
    public Map<String, Object> featureProject(
            @RequestParam("work_id") String workId,
            @RequestParam(value = "reason", defaultValue = "") String reason,
            @RequestParam(value = "order", defaultValue = "0") int order) {
        return workService.featureProject(currentUser.required(), workId, reason, order);
    }

    @DeleteMapping("/featured/{featuredId}")
    public Map<String, Object> unfeatureProject(@PathVariable String featuredId) {
        return workService.unfeatureProject(currentUser.required(), featuredId);
    }
}
