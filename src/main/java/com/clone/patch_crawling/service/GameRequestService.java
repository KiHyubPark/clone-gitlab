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
import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.time.LocalDateTime;
import java.util.List;

@Service
@RequiredArgsConstructor
public class GameRequestService {

    private final PendingGameRequestRepository pendingGameRequestRepository;
    private final GameRequestMapper gameRequestMapper;
    private final GameRequestScriptRunner scriptRunner;

    @Value("${game-request.rate-limit.max-per-hour:100}")
    private int maxPerHour;

    @jakarta.annotation.PostConstruct
    void init() {
        scriptRunner.setPendingChecker(
                () -> pendingGameRequestRepository.countByStatus(RequestStatus.PENDING) > 0);
    }

    @Transactional
    public GameRequestResponse create(GameRequestCreateDto dto) {
        long recentCount = pendingGameRequestRepository.countByCreatedAtAfter(
                LocalDateTime.now().minusHours(1));
        if (recentCount >= maxPerHour) {
            throw new TooManyRequestsException(
                    "1시간 내 요청 한도(" + maxPerHour + "개)에 도달했습니다. 잠시 후 다시 시도하세요.");
        }

        PendingGameRequest entity = PendingGameRequest.create(dto.gameName(), dto.siteUrl(), dto.memo());
        GameRequestResponse response = gameRequestMapper.toResponse(pendingGameRequestRepository.save(entity));

        scriptRunner.trigger();

        return response;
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
