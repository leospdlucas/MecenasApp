package com.mecenas.service;

import com.fasterxml.jackson.databind.ObjectMapper;
import com.mecenas.common.ApiException;
import com.mecenas.domain.Campaign;
import com.mecenas.domain.Campaigns;
import com.mecenas.domain.CampaignStatus;
import com.mecenas.domain.Categories;
import com.mecenas.domain.Comment;
import com.mecenas.domain.CommentLike;
import com.mecenas.domain.Demo;
import com.mecenas.domain.DemoAccessLog;
import com.mecenas.domain.FeaturedProject;
import com.mecenas.domain.Role;
import com.mecenas.domain.User;
import com.mecenas.domain.Work;
import com.mecenas.domain.WorkStatus;
import com.mecenas.repository.CampaignRepository;
import com.mecenas.repository.CommentLikeRepository;
import com.mecenas.repository.CommentRepository;
import com.mecenas.repository.DemoAccessLogRepository;
import com.mecenas.repository.DemoRepository;
import com.mecenas.repository.FeaturedProjectRepository;
import com.mecenas.repository.UserRepository;
import com.mecenas.repository.WorkRepository;
import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.time.Duration;
import java.time.Instant;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.function.Function;
import java.util.stream.Collectors;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.beans.factory.annotation.Value;
import com.mecenas.common.OffsetPageRequest;
import org.springframework.data.domain.PageRequest;
import org.springframework.data.jpa.domain.Specification;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.multipart.MultipartFile;

/** Porte de routes/works.py: obras, demos, destaques (curadoria) e comentarios. */
@Service
@Transactional
public class WorkService {

    private static final Logger log = LoggerFactory.getLogger(WorkService.class);

    private static final long MAX_DEMO_SIZE = 50L * 1024 * 1024; // 50MB

    private static final Map<String, String> ALLOWED_DEMO_TYPES = Map.ofEntries(
            Map.entry("application/pdf", "pdf"),
            Map.entry("image/png", "image"),
            Map.entry("image/jpeg", "image"),
            Map.entry("image/jpg", "image"),
            Map.entry("image/gif", "image"),
            Map.entry("audio/mpeg", "audio"),
            Map.entry("audio/mp3", "audio"),
            Map.entry("audio/wav", "audio"),
            Map.entry("video/mp4", "video"),
            Map.entry("video/webm", "video"),
            Map.entry("text/plain", "text"));

    private final WorkRepository workRepository;
    private final CampaignRepository campaignRepository;
    private final UserRepository userRepository;
    private final DemoRepository demoRepository;
    private final DemoAccessLogRepository demoAccessLogRepository;
    private final FeaturedProjectRepository featuredProjectRepository;
    private final CommentRepository commentRepository;
    private final CommentLikeRepository commentLikeRepository;
    private final NotificationService notificationService;
    private final ObjectMapper objectMapper;
    private final Path uploadsDir;

    public WorkService(WorkRepository workRepository,
                       CampaignRepository campaignRepository,
                       UserRepository userRepository,
                       DemoRepository demoRepository,
                       DemoAccessLogRepository demoAccessLogRepository,
                       FeaturedProjectRepository featuredProjectRepository,
                       CommentRepository commentRepository,
                       CommentLikeRepository commentLikeRepository,
                       NotificationService notificationService,
                       ObjectMapper objectMapper,
                       @Value("${mecenas.uploads.dir}") String uploadsDir) {
        this.workRepository = workRepository;
        this.campaignRepository = campaignRepository;
        this.userRepository = userRepository;
        this.demoRepository = demoRepository;
        this.demoAccessLogRepository = demoAccessLogRepository;
        this.featuredProjectRepository = featuredProjectRepository;
        this.commentRepository = commentRepository;
        this.commentLikeRepository = commentLikeRepository;
        this.notificationService = notificationService;
        this.objectMapper = objectMapper;
        this.uploadsDir = Path.of(uploadsDir);
    }

    @SuppressWarnings("unchecked")
    private Map<String, Object> toMap(Object entity) {
        return objectMapper.convertValue(entity, Map.class);
    }

    // ===== Works =====

    public List<Work> listWorks(User userOrNull, boolean authorOnly, String status) {
        Specification<Work> spec = (root, q, cb) -> cb.conjunction();
        if (authorOnly && userOrNull != null) {
            spec = spec.and((root, q, cb) -> cb.equal(root.get("authorId"), userOrNull.id));
        }
        if (status != null && !status.isBlank()) {
            WorkStatus workStatus;
            try {
                workStatus = WorkStatus.valueOf(status.toUpperCase());
            } catch (IllegalArgumentException e) {
                return List.of(); // status desconhecido: sem resultados, como no Python
            }
            WorkStatus finalStatus = workStatus;
            spec = spec.and((root, q, cb) -> cb.equal(root.get("status"), finalStatus));
        }
        return workRepository.findAll(spec, OffsetPageRequest.of(0, 100)).getContent();
    }

    public Map<String, Object> createWork(User user, String titulo, String categoria,
                                          String subcategoria, String descricao) {
        if (!user.hasRole(Role.AUTHOR)) {
            throw ApiException.forbidden("Apenas autores podem criar obras");
        }
        com.mecenas.common.Guards.requireVerifiedEmail(user, "criar obras");
        String categoriaUpper = categoria.toUpperCase();
        Categories.CategoryInfo categoryInfo = Categories.CATEGORIES.get(categoriaUpper);
        if (categoryInfo == null) {
            throw ApiException.badRequest("Invalid category. Must be one of: "
                    + new ArrayList<>(Categories.CATEGORIES.keySet()));
        }
        if (subcategoria != null && !subcategoria.isBlank()
                && !categoryInfo.subcategories().containsKey(subcategoria)) {
            throw ApiException.badRequest("Invalid subcategory for " + categoriaUpper
                    + ". Must be one of: " + categoryInfo.subcategories());
        }

        Work work = new Work();
        work.authorId = user.id;
        work.titulo = titulo;
        work.categoria = categoriaUpper;
        work.subcategoria = subcategoria;
        work.descricao = descricao;
        workRepository.save(work);
        log.info("Obra criada id={} autor={} categoria={} subcategoria={}",
                work.id, user.id, categoriaUpper, subcategoria);

        notificationService.notifyFollowersNewWork(user.id, work.id, work.titulo);

        return Map.of("id", work.id, "message", "Work created successfully");
    }

    public Map<String, Object> getWork(String workId) {
        Work work = workRepository.findById(workId)
                .orElseThrow(() -> ApiException.notFound("Obra não encontrada"));
        Map<String, Object> doc = toMap(work);

        userRepository.findById(work.authorId).ifPresent(author -> {
            Map<String, Object> authorMap = new HashMap<>();
            authorMap.put("id", author.id);
            authorMap.put("email", author.email);
            authorMap.put("name", author.name);
            // Selo de criador verificado: KYC aprovado (mesma fonte do perfil público).
            authorMap.put("kyc_verified", "approved".equals(author.kycStatus));
            doc.put("author", authorMap);
        });
        Campaigns.current(campaignRepository.findByWorkId(workId))
                .ifPresent(campaign -> doc.put("campaign_id", campaign.id));
        return doc;
    }

    // ===== Demos =====

    public Map<String, Object> uploadDemo(User user, String workId, MultipartFile file,
                                          boolean isPublic) {
        Work work = workRepository.findById(workId)
                .orElseThrow(() -> ApiException.notFound("Obra não encontrada"));
        if (!work.authorId.equals(user.id)) {
            throw ApiException.forbidden("Esta não é a sua obra");
        }
        String contentType = file.getContentType();
        String fileType = contentType == null ? null : ALLOWED_DEMO_TYPES.get(contentType);
        if (fileType == null) {
            throw ApiException.badRequest("Unsupported file type: " + contentType);
        }
        if (file.getSize() > MAX_DEMO_SIZE) {
            throw ApiException.badRequest("Arquivo muito grande (máximo 50MB)");
        }

        Demo demo = new Demo();
        String originalName = file.getOriginalFilename() == null ? "demo" : file.getOriginalFilename();
        // Extensão sanitizada para [a-z0-9], sem separadores nem ".". Isso barra
        // path traversal via nome de arquivo (ex.: "a../../../evil"). O nome em
        // disco é sempre <uuid>.<ext-limpa>.
        String rawExt = originalName.contains(".")
                ? originalName.substring(originalName.lastIndexOf('.') + 1)
                : "";
        String ext = rawExt.replaceAll("[^a-zA-Z0-9]", "").toLowerCase();
        if (ext.isEmpty() || ext.length() > 10) {
            ext = "bin";
        }
        Path demosDir = uploadsDir.resolve("demos").toAbsolutePath().normalize();
        Path target = demosDir.resolve(demo.id + "." + ext).normalize();
        // Defesa em profundidade: o destino tem de permanecer dentro de demos/.
        if (!target.startsWith(demosDir)) {
            throw ApiException.badRequest("Nome de arquivo inválido");
        }
        try {
            Files.createDirectories(demosDir);
            file.transferTo(target);
        } catch (IOException e) {
            throw new ApiException(org.springframework.http.HttpStatus.INTERNAL_SERVER_ERROR,
                    "Erro ao salvar arquivo");
        }

        demo.workId = workId;
        demo.fileName = originalName;
        demo.filePath = target.toAbsolutePath().toString();
        demo.fileType = fileType;
        demo.mimeType = contentType;
        demo.fileSize = file.getSize();
        demo.isPublic = isPublic;
        demoRepository.save(demo);
        log.info("Demo enviado id={} obra={} tipo={} tamanho={}B público={}",
                demo.id, workId, fileType, file.getSize(), isPublic);

        Map<String, Object> response = new LinkedHashMap<>();
        response.put("id", demo.id);
        response.put("message", "Demo uploaded successfully");
        response.put("file_type", demo.fileType);
        response.put("file_size", demo.fileSize);
        return response;
    }

    public List<Demo> listWorkDemos(User userOrNull, String workId) {
        Work work = workRepository.findById(workId)
                .orElseThrow(() -> ApiException.notFound("Obra não encontrada"));
        List<Demo> demos = demoRepository.findByWorkId(workId);
        List<Demo> accessible = new ArrayList<>();
        for (Demo demo : demos) {
            if (demo.isPublic) {
                accessible.add(demo);
            } else if (userOrNull != null
                    && (demo.allowedUsers.contains(userOrNull.id) || work.authorId.equals(userOrNull.id))) {
                if (demo.accessExpiresAt == null || demo.accessExpiresAt.isAfter(Instant.now())) {
                    accessible.add(demo);
                }
            }
        }
        return accessible;
    }

    /** Dados para servir o arquivo do demo (o controller monta a resposta HTTP). */
    public record DemoFile(Path path, String mimeType, String fileName, String userId) {
    }

    public DemoFile accessDemo(User userOrNull, String demoId) {
        Demo demo = demoRepository.findById(demoId)
                .orElseThrow(() -> ApiException.notFound("Demo não encontrado"));

        if (!demo.isPublic) {
            if (userOrNull == null) {
                throw ApiException.unauthorized("Autenticação obrigatória");
            }
            Work work = workRepository.findById(demo.workId).orElse(null);
            boolean isAuthor = work != null && work.authorId.equals(userOrNull.id);
            boolean hasAccess = demo.allowedUsers.contains(userOrNull.id);
            if (!isAuthor && !hasAccess) {
                throw ApiException.forbidden("Acesso negado");
            }
            if (demo.accessExpiresAt != null && demo.accessExpiresAt.isBefore(Instant.now())) {
                throw ApiException.forbidden("Acesso expirado");
            }
        }

        DemoAccessLog log = new DemoAccessLog();
        log.demoId = demoId;
        log.userId = userOrNull != null ? userOrNull.id : "anonymous";
        demoAccessLogRepository.save(log);

        Path path = Path.of(demo.filePath);
        if (!Files.exists(path)) {
            throw ApiException.notFound("Arquivo não encontrado");
        }
        return new DemoFile(path, demo.mimeType, demo.fileName,
                userOrNull != null ? userOrNull.id : "anonymous");
    }

    public Map<String, Object> grantDemoAccess(User user, String demoId, String userEmail,
                                               Integer expiresInDays) {
        Demo demo = demoRepository.findById(demoId)
                .orElseThrow(() -> ApiException.notFound("Demo não encontrado"));
        Work work = workRepository.findById(demo.workId).orElse(null);
        if (work == null || !work.authorId.equals(user.id)) {
            throw ApiException.forbidden("Apenas o autor pode conceder acesso");
        }
        User target = userRepository.findByEmail(userEmail)
                .orElseThrow(() -> ApiException.notFound("Usuário não encontrado"));

        Instant expiresAt = expiresInDays != null
                ? Instant.now().plus(Duration.ofDays(expiresInDays))
                : null;

        if (!demo.allowedUsers.contains(target.id)) {
            demo.allowedUsers.add(target.id);
        }
        if (expiresAt != null) {
            demo.accessExpiresAt = expiresAt;
        }
        demoRepository.save(demo);
        log.info("Autor {} concedeu acesso ao demo {} para usuário {} (expira={})",
                user.id, demoId, target.id, expiresAt);

        Map<String, Object> response = new LinkedHashMap<>();
        response.put("ok", true);
        response.put("message", "Access granted to " + userEmail);
        response.put("expires_at", expiresAt == null ? null : expiresAt.toString());
        return response;
    }

    // ===== Featured (curadoria) =====

    public List<Map<String, Object>> getFeaturedProjects() {
        List<FeaturedProject> featured = featuredProjectRepository.findByActiveIsTrueOrderByOrderAsc();
        List<Map<String, Object>> result = new ArrayList<>();
        for (FeaturedProject f : featured) {
            Work work = workRepository.findById(f.workId).orElse(null);
            if (work == null) {
                continue;
            }
            Campaign campaign = campaignRepository.findByWorkId(f.workId).stream()
                    .filter(c -> c.status == CampaignStatus.ACTIVE)
                    .findFirst().orElse(null);
            User author = userRepository.findById(work.authorId).orElse(null);

            Map<String, Object> entry = new LinkedHashMap<>();
            entry.put("featured_id", f.id);
            entry.put("reason", f.reason);
            entry.put("order", f.order);
            entry.put("work", toMap(work));
            entry.put("campaign", campaign == null ? null : toMap(campaign));
            entry.put("author", author == null ? Map.of() : Map.of("name", author.displayName()));
            result.add(entry);
        }
        return result;
    }

    public Map<String, Object> featureProject(User user, String workId, String reason, int order) {
        if (!user.hasRole(Role.ADMIN)) {
            throw ApiException.forbidden("Apenas administradores");
        }
        workRepository.findById(workId)
                .orElseThrow(() -> ApiException.notFound("Obra não encontrada"));
        if (featuredProjectRepository.findByWorkIdAndActiveIsTrue(workId).isPresent()) {
            throw ApiException.badRequest("Projeto já está em destaque");
        }
        FeaturedProject featured = new FeaturedProject();
        featured.workId = workId;
        featured.reason = reason;
        featured.order = order;
        featured.featuredBy = user.id;
        featuredProjectRepository.save(featured);
        return Map.of("ok", true, "id", featured.id);
    }

    public Map<String, Object> unfeatureProject(User user, String featuredId) {
        if (!user.hasRole(Role.ADMIN)) {
            throw ApiException.forbidden("Apenas administradores");
        }
        FeaturedProject featured = featuredProjectRepository.findById(featuredId)
                .orElseThrow(() -> ApiException.notFound("Destaque não encontrado"));
        featured.active = false;
        featuredProjectRepository.save(featured);
        return Map.of("ok", true);
    }

    // ===== Comments =====

    public List<Map<String, Object>> getComments(String workId, int limit) {
        List<Comment> comments = commentRepository
                .findByWorkIdAndDeletedIsFalseOrderByCreatedAtDesc(workId, PageRequest.of(0, limit));
        Map<String, User> authors = userRepository.findAllById(
                        comments.stream().map(c -> c.userId).collect(Collectors.toSet()))
                .stream().collect(Collectors.toMap(u -> u.id, Function.identity()));

        List<Map<String, Object>> result = new ArrayList<>();
        for (Comment comment : comments) {
            Map<String, Object> doc = toMap(comment);
            User author = authors.get(comment.userId);
            doc.put("author_name", author != null ? author.displayName() : "Anônimo");
            doc.put("author_level", author != null ? author.reputationLevel : "standard");
            result.add(doc);
        }
        return result;
    }

    public Map<String, Object> createComment(User user, String workId, String content) {
        Work work = workRepository.findById(workId)
                .orElseThrow(() -> ApiException.notFound("Obra não encontrada"));
        if (content == null || content.strip().length() < 2) {
            throw ApiException.badRequest("Comentário muito curto");
        }
        Comment comment = new Comment();
        comment.workId = workId;
        comment.userId = user.id;
        comment.content = content.strip();
        commentRepository.save(comment);

        if (work.authorId != null && !work.authorId.equals(user.id)) {
            notificationService.createNotification(work.authorId, "new_comment",
                    "Novo comentário",
                    user.displayName() + " comentou em '" + work.titulo + "'",
                    "/works/" + workId, null);
        }
        return Map.of("ok", true, "id", comment.id);
    }

    public Map<String, Object> deleteComment(User user, String commentId) {
        Comment comment = commentRepository.findById(commentId)
                .orElseThrow(() -> ApiException.notFound("Comentário não encontrado"));
        if (!comment.userId.equals(user.id) && !user.hasRole(Role.ADMIN)) {
            throw ApiException.forbidden("Não autorizado");
        }
        comment.deleted = true;
        commentRepository.save(comment);
        return Map.of("ok", true);
    }

    public Map<String, Object> likeComment(User user, String commentId) {
        if (commentLikeRepository.findByCommentIdAndUserId(commentId, user.id).isPresent()) {
            commentLikeRepository.deleteByCommentIdAndUserId(commentId, user.id);
            incrementCommentLikes(commentId, -1);
            return Map.of("ok", true, "liked", false);
        }
        CommentLike like = new CommentLike();
        like.commentId = commentId;
        like.userId = user.id;
        commentLikeRepository.save(like);
        incrementCommentLikes(commentId, 1);
        return Map.of("ok", true, "liked", true);
    }

    private void incrementCommentLikes(String commentId, int delta) {
        commentRepository.incrementLikes(commentId, delta);
    }
}
