package com.clone.gitlab.queue.controller;

import com.clone.gitlab.queue.dto.QueueEntryInfo;
import com.clone.gitlab.queue.dto.QueueJoinResponse;
import com.clone.gitlab.queue.dto.QueueStatusResponse;
import com.clone.gitlab.queue.service.QueueService;
import lombok.RequiredArgsConstructor;
import org.springframework.beans.factory.annotation.Qualifier;
import org.springframework.http.MediaType;
import org.springframework.http.ResponseEntity;
import org.springframework.scheduling.concurrent.ThreadPoolTaskScheduler;
import org.springframework.web.bind.annotation.*;
import org.springframework.web.servlet.mvc.method.annotation.SseEmitter;

import java.time.Duration;
import java.util.List;
import java.util.Map;
import java.util.UUID;
import java.util.concurrent.ScheduledFuture;

@RestController
@RequestMapping("/queue")
@RequiredArgsConstructor
public class QueueController {

    private final QueueService queueService;

    @Qualifier("queueTaskScheduler")
    private final ThreadPoolTaskScheduler scheduler;

    // 대기열 등록 (인증된 사용자)
    @PostMapping("/{serviceKey}/join")
    public QueueJoinResponse join(@PathVariable String serviceKey,
                                  @RequestParam(required = false) String userId) {
        String user = (userId != null && !userId.isBlank()) ? userId : "user-" + UUID.randomUUID().toString().substring(0, 6);
        return queueService.join(serviceKey, user);
    }

    // 현재 순번/상태 조회
    @GetMapping("/{serviceKey}/status/{token}")
    public QueueStatusResponse status(@PathVariable String serviceKey, @PathVariable String token) {
        return queueService.getStatus(serviceKey, token);
    }

    // 처리 완료
    @PostMapping("/{serviceKey}/complete/{token}")
    public ResponseEntity<Void> complete(@PathVariable String serviceKey, @PathVariable String token) {
        queueService.complete(token);
        return ResponseEntity.ok().build();
    }

    // 전체 대기열 크기
    @GetMapping("/{serviceKey}/admin/size")
    public Map<String, Long> size(@PathVariable String serviceKey) {
        return Map.of("size", queueService.getQueueSize(serviceKey));
    }

    // 전체 대기열 항목 조회
    @GetMapping("/{serviceKey}/admin/entries")
    public List<QueueEntryInfo> entries(@PathVariable String serviceKey) {
        return queueService.getEntries(serviceKey);
    }

    // 현재 처리 중인 토큰 완료 처리 (데모: 시작 버튼용)
    @PostMapping("/{serviceKey}/admin/complete-active")
    public ResponseEntity<Void> completeActive(@PathVariable String serviceKey) {
        String activeToken = queueService.getActiveToken(serviceKey);
        if (activeToken != null) {
            queueService.complete(activeToken);
        }
        return ResponseEntity.ok().build();
    }

    // admin SSE — 전체 대기열 실시간 스트리밍
    @GetMapping(value = "/{serviceKey}/admin/stream", produces = MediaType.TEXT_EVENT_STREAM_VALUE)
    public SseEmitter adminStream(@PathVariable String serviceKey) {
        SseEmitter emitter = new SseEmitter(Long.MAX_VALUE);

        ScheduledFuture<?> task = scheduler.scheduleAtFixedRate(() -> {
            try {
                List<QueueEntryInfo> entries = queueService.getEntries(serviceKey);
                emitter.send(SseEmitter.event()
                    .name("queue-update")
                    .data(entries));
            } catch (Exception e) {
                emitter.completeWithError(e);
            }
        }, Duration.ofSeconds(1));

        emitter.onCompletion(() -> task.cancel(true));
        emitter.onTimeout(() -> task.cancel(true));
        emitter.onError(ex -> task.cancel(true));

        return emitter;
    }
}
