package com.mecenas.web;

import com.mecenas.domain.Demo;
import com.mecenas.security.CurrentUserService;
import com.mecenas.service.WorkService;
import java.time.Instant;
import java.util.List;
import java.util.Map;
import org.springframework.core.io.FileSystemResource;
import org.springframework.core.io.Resource;
import org.springframework.http.ContentDisposition;
import org.springframework.http.HttpHeaders;
import org.springframework.http.MediaType;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;
import org.springframework.web.multipart.MultipartFile;

@RestController
public class DemoController {

    private final WorkService workService;
    private final CurrentUserService currentUser;

    public DemoController(WorkService workService, CurrentUserService currentUser) {
        this.workService = workService;
        this.currentUser = currentUser;
    }

    /** Upload multipart; work_id e is_public vem como query params (como no Python). */
    @PostMapping("/demos/upload")
    public Map<String, Object> uploadDemo(
            @RequestParam("work_id") String workId,
            @RequestParam("file") MultipartFile file,
            @RequestParam(value = "is_public", defaultValue = "true") boolean isPublic) {
        return workService.uploadDemo(currentUser.required(), workId, file, isPublic);
    }

    @GetMapping("/works/{workId}/demos")
    public List<Demo> listWorkDemos(@PathVariable String workId) {
        return workService.listWorkDemos(currentUser.optional().orElse(null), workId);
    }

    @GetMapping("/demos/{demoId}/access")
    public ResponseEntity<Resource> accessDemo(@PathVariable String demoId) {
        WorkService.DemoFile demo = workService.accessDemo(currentUser.optional().orElse(null), demoId);
        HttpHeaders headers = new HttpHeaders();
        headers.setContentDisposition(ContentDisposition.attachment()
                .filename(demo.fileName()).build());
        headers.add("X-User-ID", demo.userId());
        headers.add("X-Timestamp", Instant.now().toString());
        return ResponseEntity.ok()
                .headers(headers)
                .contentType(MediaType.parseMediaType(demo.mimeType()))
                .body(new FileSystemResource(demo.path()));
    }

    @PostMapping("/demos/{demoId}/grant-access")
    public Map<String, Object> grantAccess(
            @PathVariable String demoId,
            @RequestParam("user_email") String userEmail,
            @RequestParam(value = "expires_in_days", required = false) Integer expiresInDays) {
        return workService.grantDemoAccess(currentUser.required(), demoId, userEmail, expiresInDays);
    }
}
