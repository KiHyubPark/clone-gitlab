package com.clone.gitlab.queue.service;

import com.clone.gitlab.queue.domain.QueueStatus;
import com.clone.gitlab.queue.dto.QueueEntryInfo;
import com.clone.gitlab.queue.dto.QueueJoinResponse;
import com.clone.gitlab.queue.dto.QueueStatusResponse;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.context.annotation.Profile;
import org.springframework.data.redis.core.StringRedisTemplate;
import org.springframework.stereotype.Service;

import java.time.Duration;
import java.time.LocalDateTime;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.UUID;

@Slf4j
@Service
@Profile("redis")
@RequiredArgsConstructor
public class RedisQueueService implements QueueService {

    private static final String QUEUE_KEY = "queue:";
    private static final String TOKEN_KEY = "token:";
    private static final String ACTIVE_KEY = "active:";
    private static final String ACTIVE_TOKEN_KEY = "active:token:";
    private static final String SERVICES_KEY = "queue:services";

    private final StringRedisTemplate redisTemplate;

    @Value("${queue.max-active:1}")
    private int maxActive;

    @Value("${queue.active-ttl-seconds:300}")
    private long activeTtlSeconds;

    @Override
    public QueueJoinResponse join(String serviceKey, String userId) {
        String token = UUID.randomUUID().toString();
        double score = System.currentTimeMillis();

        redisTemplate.opsForZSet().add(QUEUE_KEY + serviceKey, token, score);
        redisTemplate.opsForHash().putAll(TOKEN_KEY + token, Map.of(
            "userId", userId,
            "serviceKey", serviceKey,
            "status", QueueStatus.WAITING.name(),
            "joinedAt", LocalDateTime.now().toString()
        ));
        redisTemplate.opsForSet().add(SERVICES_KEY, serviceKey);

        long position = getPosition(serviceKey, token);
        log.info("[Queue] join: serviceKey={}, userId={}, token={}, position={}", serviceKey, userId, token, position);
        return new QueueJoinResponse(token, position);
    }

    @Override
    public QueueStatusResponse getStatus(String serviceKey, String token) {
        String statusStr = (String) redisTemplate.opsForHash().get(TOKEN_KEY + token, "status");
        if (statusStr == null) {
            return new QueueStatusResponse(token, -1, QueueStatus.DONE);
        }
        QueueStatus status = QueueStatus.valueOf(statusStr);
        if (status == QueueStatus.ACTIVE) {
            return new QueueStatusResponse(token, 0, QueueStatus.ACTIVE);
        }
        long position = getPosition(serviceKey, token);
        return new QueueStatusResponse(token, position, status);
    }

    @Override
    public void complete(String token) {
        String serviceKey = (String) redisTemplate.opsForValue().get(ACTIVE_TOKEN_KEY + token);
        redisTemplate.delete(ACTIVE_TOKEN_KEY + token);
        if (serviceKey != null) {
            redisTemplate.opsForSet().remove(ACTIVE_KEY + serviceKey, token);
        }
        redisTemplate.opsForHash().put(TOKEN_KEY + token, "status", QueueStatus.DONE.name());
        log.info("[Queue] complete: token={}, serviceKey={}", token, serviceKey);
    }

    @Override
    public void activateNext(String serviceKey) {
        long activeCount = getActiveCount(serviceKey);
        if (activeCount >= maxActive) return;

        Set<String> next = redisTemplate.opsForZSet().range(QUEUE_KEY + serviceKey, 0, 0);
        if (next == null || next.isEmpty()) return;

        String token = next.iterator().next();
        redisTemplate.opsForZSet().remove(QUEUE_KEY + serviceKey, token);
        redisTemplate.opsForSet().add(ACTIVE_KEY + serviceKey, token);
        redisTemplate.opsForValue().set(ACTIVE_TOKEN_KEY + token, serviceKey, Duration.ofSeconds(activeTtlSeconds));
        redisTemplate.opsForHash().put(TOKEN_KEY + token, "status", QueueStatus.ACTIVE.name());

        log.info("[Queue] activated: token={}, serviceKey={}", token, serviceKey);
    }

    @Override
    public Set<String> getRegisteredServices() {
        Set<String> services = redisTemplate.opsForSet().members(SERVICES_KEY);
        return services != null ? services : Set.of();
    }

    @Override
    public long getQueueSize(String serviceKey) {
        Long size = redisTemplate.opsForZSet().size(QUEUE_KEY + serviceKey);
        return size != null ? size : 0;
    }

    @Override
    public List<QueueEntryInfo> getEntries(String serviceKey) {
        List<QueueEntryInfo> result = new ArrayList<>();

        // ACTIVE 항목
        Set<String> activeTokens = redisTemplate.opsForSet().members(ACTIVE_KEY + serviceKey);
        if (activeTokens != null) {
            for (String token : activeTokens) {
                if (Boolean.TRUE.equals(redisTemplate.hasKey(ACTIVE_TOKEN_KEY + token))) {
                    String userId = (String) redisTemplate.opsForHash().get(TOKEN_KEY + token, "userId");
                    result.add(new QueueEntryInfo(token, userId != null ? userId : "", QueueStatus.ACTIVE, 0));
                }
            }
        }

        // WAITING 항목 (score 순)
        Set<String> waitingTokens = redisTemplate.opsForZSet().range(QUEUE_KEY + serviceKey, 0, -1);
        if (waitingTokens != null) {
            long pos = 1;
            for (String token : waitingTokens) {
                String userId = (String) redisTemplate.opsForHash().get(TOKEN_KEY + token, "userId");
                result.add(new QueueEntryInfo(token, userId != null ? userId : "", QueueStatus.WAITING, pos++));
            }
        }
        return result;
    }

    @Override
    public String getActiveToken(String serviceKey) {
        Set<String> activeTokens = redisTemplate.opsForSet().members(ACTIVE_KEY + serviceKey);
        if (activeTokens == null || activeTokens.isEmpty()) return null;
        return activeTokens.stream()
            .filter(t -> Boolean.TRUE.equals(redisTemplate.hasKey(ACTIVE_TOKEN_KEY + t)))
            .findFirst()
            .orElse(null);
    }

    private long getPosition(String serviceKey, String token) {
        Long rank = redisTemplate.opsForZSet().rank(QUEUE_KEY + serviceKey, token);
        return rank == null ? -1 : rank + 1;
    }

    private long getActiveCount(String serviceKey) {
        Set<String> activeTokens = redisTemplate.opsForSet().members(ACTIVE_KEY + serviceKey);
        if (activeTokens == null || activeTokens.isEmpty()) return 0;

        long count = 0;
        for (String token : activeTokens) {
            Boolean exists = redisTemplate.hasKey(ACTIVE_TOKEN_KEY + token);
            if (Boolean.TRUE.equals(exists)) {
                count++;
            } else {
                // TTL 만료된 토큰 자동 정리
                redisTemplate.opsForSet().remove(ACTIVE_KEY + serviceKey, token);
                log.info("[Queue] TTL expired (auto-cleanup): token={}", token);
            }
        }
        return count;
    }
}
