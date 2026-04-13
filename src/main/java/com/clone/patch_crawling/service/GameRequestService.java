package com.clone.patch_crawling.service;

import com.clone.patch_crawling.domain.FailReason;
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
import org.springframework.scheduling.annotation.Scheduled;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Isolation;
import org.springframework.transaction.annotation.Transactional;

import java.time.LocalDateTime;
import java.util.List;

@Slf4j
@Service
@RequiredArgsConstructor
public class GameRequestService {

    private final PendingGameRequestRepository pendingGameRequestRepository;
    private final GameRequestMapper gameRequestMapper;
    private final GameRequestScriptRunner scriptRunner;

    @Value("${game-request.rate-limit.max-per-hour:100}")
    private int maxPerHour;

    @Value("${game-request.rate-limit.max-per-ip-per-hour:10}")
    private int maxPerIpPerHour;

    @jakarta.annotation.PostConstruct
    void init() {
        scriptRunner.setPendingChecker(
                () -> pendingGameRequestRepository.countByStatus(RequestStatus.PENDING) > 0);
        scriptRunner.setProcessingRecovery(this::recoverProcessingRequests);
    }

    /** 스크립트 비정상 종료 시 PROCESSING 상태로 남은 요청을 FAILED로 복구한다. */
    @Transactional
    public void recoverProcessingRequests() {
        List<PendingGameRequest> stuck = pendingGameRequestRepository.findByStatus(RequestStatus.PROCESSING);
        if (stuck.isEmpty()) return;
        for (PendingGameRequest req : stuck) {
            req.markFailed(FailReason.SYSTEM_ERROR, "스크립트 실행 중 오류로 인해 자동 복구됨");
        }
        log.warn("[recover] PROCESSING 상태 {}개 → FAILED 자동 복구", stuck.size());
    }

    /**
     * 10분마다 실행 — PROCESSING 상태가 30분 이상 유지된 요청을 자동 복구한다.
     * 스크립트 타임아웃(5분) + 충분한 여유를 두어 정상 처리 중인 요청은 건드리지 않는다.
     */
    @Scheduled(fixedDelay = 10 * 60 * 1000)
    @Transactional
    public void detectAndRecoverStuckRequests() {
        LocalDateTime stuckThreshold = LocalDateTime.now().minusMinutes(30);
        List<PendingGameRequest> stuck = pendingGameRequestRepository
                .findByStatusAndUpdatedAtBefore(RequestStatus.PROCESSING, stuckThreshold);
        if (stuck.isEmpty()) return;

        for (PendingGameRequest req : stuck) {
            req.markFailed(FailReason.SYSTEM_ERROR, "30분 이상 PROCESSING 상태로 감지되어 자동 복구됨");
        }
        log.warn("[monitor] 30분 이상 stuck PROCESSING {}개 자동 복구", stuck.size());
    }

    @Transactional(isolation = Isolation.SERIALIZABLE)
    public GameRequestResponse create(GameRequestCreateDto gameRequestCreateDto, String clientIp) {
        LocalDateTime since = LocalDateTime.now().minusHours(1);

        long globalCount = pendingGameRequestRepository.countByCreatedAtAfter(since);
        if (globalCount >= maxPerHour) {
            throw new TooManyRequestsException(
                    "1시간 내 전체 요청 한도(" + maxPerHour + "개)에 도달했습니다. 잠시 후 다시 시도하세요.");
        }

        if (clientIp != null && !clientIp.isBlank()) {
            long ipCount = pendingGameRequestRepository.countByClientIpAndCreatedAtAfter(clientIp, since);
            if (ipCount >= maxPerIpPerHour) {
                throw new TooManyRequestsException(
                        "1시간 내 IP당 요청 한도(" + maxPerIpPerHour + "개)에 도달했습니다. 잠시 후 다시 시도하세요.");
            }
        }

        PendingGameRequest entity = PendingGameRequest.create(
                gameRequestCreateDto.gameName(),
                gameRequestCreateDto.siteUrl(),
                gameRequestCreateDto.memo(),
                clientIp);

        GameRequestResponse response = gameRequestMapper.toResponse(pendingGameRequestRepository.save(entity));

        scriptRunner.trigger();

        return response;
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
