package com.clone.gitlab.queue.scheduler;

import com.clone.gitlab.queue.service.QueueService;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.scheduling.annotation.Scheduled;
import org.springframework.stereotype.Component;

@Slf4j
@Component
@RequiredArgsConstructor
public class QueueScheduler {

    private final QueueService queueService;

    @Scheduled(fixedDelay = 1000)
    public void processQueue() {
        for (String serviceKey : queueService.getRegisteredServices()) {
            queueService.activateNext(serviceKey);
        }
    }
}
