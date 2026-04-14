package com.clone.patch_crawling.service;

import com.clone.patch_crawling.domain.PendingGameRequest;
import com.clone.patch_crawling.domain.RequestStatus;
import com.clone.patch_crawling.dto.GameRequestCreateDto;
import com.clone.patch_crawling.dto.GameRequestResponse;
import com.clone.patch_crawling.dto.GameRequestStatusUpdateDto;
import com.clone.patch_crawling.exception.TooManyRequestsException;
import com.clone.patch_crawling.mapper.GameRequestMapper;
import com.clone.patch_crawling.repository.PendingGameRequestRepository;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.data.redis.core.RedisTemplate;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.time.Duration;
import java.util.List;

@Slf4j
@Service
@RequiredArgsConstructor
public class GameRequestService {

    private final PendingGameRequestRepository pendingGameRequestRepository;
    private final GameRequestMapper gameRequestMapper;
    private final RedisTemplate<String, String> stringRedisTemplate;

    @Value("${game-request.rate-limit.max-per-hour:100}")
    private int maxPerHour;

    @Value("${game-request.rate-limit.max-per-ip-per-hour:10}")
    private int maxPerIpPerHour;

    @Transactional
    public GameRequestResponse create(GameRequestCreateDto dto, String clientIp) {
        checkRateLimit(clientIp);

        PendingGameRequest entity = PendingGameRequest.create(
                dto.gameName(),
                dto.siteUrl(),
                dto.memo(),
                clientIp);

        return gameRequestMapper.toResponse(pendingGameRequestRepository.save(entity));
    }

    private void checkRateLimit(String clientIp) {
        try {
            String globalKey = "rate:game-request:global";
            Long globalCount = stringRedisTemplate.opsForValue().increment(globalKey);
            if (globalCount == 1) {
                stringRedisTemplate.expire(globalKey, Duration.ofHours(1));
            }
            if (globalCount > maxPerHour) {
                throw new TooManyRequestsException(
                        "1시간 내 전체 요청 한도(" + maxPerHour + "개)에 도달했습니다. 잠시 후 다시 시도하세요.");
            }

            if (clientIp != null && !clientIp.isBlank()) {
                String ipKey = "rate:game-request:ip:" + clientIp;
                Long ipCount = stringRedisTemplate.opsForValue().increment(ipKey);
                if (ipCount == 1) {
                    stringRedisTemplate.expire(ipKey, Duration.ofHours(1));
                }
                if (ipCount > maxPerIpPerHour) {
                    throw new TooManyRequestsException(
                            "1시간 내 IP당 요청 한도(" + maxPerIpPerHour + "개)에 도달했습니다. 잠시 후 다시 시도하세요.");
                }
            }
        } catch (TooManyRequestsException e) {
            throw e;
        } catch (Exception e) {
            log.warn("Redis 레이트 리밋 체크 실패 — 요청 허용 처리: {}", e.getMessage());
        }
    }

    @Transactional(readOnly = true)
    public GameRequestResponse findById(Long id) {
        return pendingGameRequestRepository.findById(id)
                .map(gameRequestMapper::toResponse)
                .orElseThrow(() -> new IllegalArgumentException("GameRequest not found: id=" + id));
    }

    @Transactional(readOnly = true)
    public List<GameRequestResponse> findAll() {
        return pendingGameRequestRepository.findAll().stream()
                .map(gameRequestMapper::toResponse)
                .toList();
    }

    @Transactional(readOnly = true)
    public List<GameRequestResponse> findPending() {
        return pendingGameRequestRepository
                .findByStatusOrderByCreatedAtAsc(RequestStatus.PENDING)
                .stream()
                .map(gameRequestMapper::toResponse)
                .toList();
    }

    @Transactional
    public GameRequestResponse updateStatus(Long id, GameRequestStatusUpdateDto dto) {
        PendingGameRequest entity = pendingGameRequestRepository.findById(id)
                .orElseThrow(() -> new IllegalArgumentException("GameRequest not found: id=" + id));

        switch (dto.status()) {
            case PROCESSING -> entity.markProcessing();
            case DONE -> entity.markDone();
            case FAILED -> entity.markFailed(dto.failReason(), dto.errorMsg());
            default -> throw new IllegalArgumentException("Cannot set status to: " + dto.status());
        }

        return gameRequestMapper.toResponse(entity);
    }
}
