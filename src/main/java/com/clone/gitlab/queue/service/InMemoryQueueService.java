package com.clone.gitlab.queue.service;

import com.clone.gitlab.queue.domain.QueueEntry;
import com.clone.gitlab.queue.domain.QueueStatus;
import com.clone.gitlab.queue.dto.QueueEntryInfo;
import com.clone.gitlab.queue.dto.QueueJoinResponse;
import com.clone.gitlab.queue.dto.QueueStatusResponse;
import lombok.extern.slf4j.Slf4j;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.context.annotation.Profile;
import org.springframework.stereotype.Service;

import java.time.LocalDateTime;
import java.util.ArrayList;
import java.util.List;
import java.util.Set;
import java.util.UUID;
import java.util.concurrent.*;

@Slf4j
@Service
@Profile("!redis")
public class InMemoryQueueService implements QueueService {

    private final ConcurrentHashMap<String, ConcurrentLinkedDeque<QueueEntry>> queues = new ConcurrentHashMap<>();
    private final ConcurrentHashMap<String, QueueEntry> tokenMap = new ConcurrentHashMap<>();
    private final ScheduledExecutorService ttlExecutor = Executors.newScheduledThreadPool(4);

    @Value("${queue.max-active:1}")
    private int maxActive;

    @Value("${queue.active-ttl-seconds:300}")
    private long activeTtlSeconds;

    @Override
    public QueueJoinResponse join(String serviceKey, String userId) {
        String token = UUID.randomUUID().toString();
        QueueEntry entry = new QueueEntry(token, userId, serviceKey, LocalDateTime.now(), QueueStatus.WAITING);
        queues.computeIfAbsent(serviceKey, k -> new ConcurrentLinkedDeque<>()).addLast(entry);
        tokenMap.put(token, entry);
        long position = computePosition(serviceKey, token);
        log.info("[Queue] join: serviceKey={}, userId={}, token={}, position={}", serviceKey, userId, token, position);
        return new QueueJoinResponse(token, position);
    }

    @Override
    public QueueStatusResponse getStatus(String serviceKey, String token) {
        QueueEntry entry = tokenMap.get(token);
        if (entry == null) {
            return new QueueStatusResponse(token, -1, QueueStatus.DONE);
        }
        if (entry.getStatus() == QueueStatus.ACTIVE) {
            return new QueueStatusResponse(token, 0, QueueStatus.ACTIVE);
        }
        long position = computePosition(serviceKey, token);
        return new QueueStatusResponse(token, position, entry.getStatus());
    }

    @Override
    public void complete(String token) {
        QueueEntry entry = tokenMap.remove(token);
        if (entry != null) {
            entry.setStatus(QueueStatus.DONE);
            log.info("[Queue] complete: token={}, serviceKey={}", token, entry.getServiceKey());
        }
    }

    @Override
    public void activateNext(String serviceKey) {
        long activeCount = tokenMap.values().stream()
            .filter(e -> e.getServiceKey().equals(serviceKey) && e.getStatus() == QueueStatus.ACTIVE)
            .count();

        if (activeCount >= maxActive) return;

        ConcurrentLinkedDeque<QueueEntry> queue = queues.get(serviceKey);
        if (queue == null || queue.isEmpty()) return;

        QueueEntry next = queue.pollFirst();
        if (next == null) return;

        next.setStatus(QueueStatus.ACTIVE);
        log.info("[Queue] activated: token={}, serviceKey={}", next.getToken(), serviceKey);

        ttlExecutor.schedule(() -> {
            complete(next.getToken());
            log.info("[Queue] TTL expired: token={}", next.getToken());
        }, activeTtlSeconds, TimeUnit.SECONDS);
    }

    @Override
    public Set<String> getRegisteredServices() {
        return queues.keySet();
    }

    @Override
    public long getQueueSize(String serviceKey) {
        ConcurrentLinkedDeque<QueueEntry> queue = queues.get(serviceKey);
        return queue == null ? 0 : queue.size();
    }

    @Override
    public List<QueueEntryInfo> getEntries(String serviceKey) {
        List<QueueEntryInfo> result = new ArrayList<>();

        // ACTIVE 항목 먼저
        tokenMap.values().stream()
            .filter(e -> e.getServiceKey().equals(serviceKey) && e.getStatus() == QueueStatus.ACTIVE)
            .forEach(e -> result.add(new QueueEntryInfo(e.getToken(), e.getUserId(), QueueStatus.ACTIVE, 0)));

        // WAITING 항목 (순서 유지)
        ConcurrentLinkedDeque<QueueEntry> queue = queues.get(serviceKey);
        if (queue != null) {
            long pos = 1;
            for (QueueEntry e : queue) {
                result.add(new QueueEntryInfo(e.getToken(), e.getUserId(), QueueStatus.WAITING, pos++));
            }
        }
        return result;
    }

    @Override
    public String getActiveToken(String serviceKey) {
        return tokenMap.values().stream()
            .filter(e -> e.getServiceKey().equals(serviceKey) && e.getStatus() == QueueStatus.ACTIVE)
            .map(QueueEntry::getToken)
            .findFirst()
            .orElse(null);
    }

    private long computePosition(String serviceKey, String token) {
        ConcurrentLinkedDeque<QueueEntry> queue = queues.get(serviceKey);
        if (queue == null) return -1;
        long pos = 1;
        for (QueueEntry e : queue) {
            if (e.getToken().equals(token)) return pos;
            pos++;
        }
        return -1;
    }
}
