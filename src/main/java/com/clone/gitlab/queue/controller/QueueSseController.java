package com.clone.gitlab.queue.controller;

import com.clone.gitlab.queue.domain.QueueStatus;
import com.clone.gitlab.queue.dto.QueueStatusResponse;
import com.clone.gitlab.queue.service.QueueService;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.beans.factory.annotation.Qualifier;
import org.springframework.http.MediaType;
import org.springframework.scheduling.concurrent.ThreadPoolTaskScheduler;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;
import org.springframework.web.servlet.mvc.method.annotation.SseEmitter;

import java.time.Duration;
import java.util.Map;
import java.util.concurrent.ScheduledFuture;

@Slf4j
@RestController
@RequestMapping("/queue")
@RequiredArgsConstructor
public class QueueSseController {

    private final QueueService queueService;

    @Qualifier("queueTaskScheduler")
    private final ThreadPoolTaskScheduler scheduler;

    @GetMapping(value = "/{serviceKey}/stream/{token}", produces = MediaType.TEXT_EVENT_STREAM_VALUE)
    public SseEmitter streamPosition(@PathVariable String serviceKey, @PathVariable String token) {
        SseEmitter emitter = new SseEmitter(Long.MAX_VALUE);

        ScheduledFuture<?> task = scheduler.scheduleAtFixedRate(() -> {
            try {
                QueueStatusResponse status = queueService.getStatus(serviceKey, token);
                emitter.send(SseEmitter.event()
                    .name("queue-status")
                    .data(Map.of(
                        "position", status.position(),
                        "status", status.status().name()
                    )));

                if (status.status() == QueueStatus.ACTIVE || status.status() == QueueStatus.DONE) {
                    emitter.complete();
                }
            } catch (Exception e) {
                log.debug("[SSE] stream ended: token={}", token);
                emitter.completeWithError(e);
            }
        }, Duration.ofSeconds(3));

        emitter.onCompletion(() -> task.cancel(true));
        emitter.onTimeout(() -> task.cancel(true));
        emitter.onError(ex -> task.cancel(true));

        return emitter;
    }
}
