package com.clone.patch_crawling.service;

import com.clone.patch_crawling.domain.GameRequest;
import com.clone.patch_crawling.domain.RequestStatus;
import com.clone.patch_crawling.dto.GameRequestCreateDto;
import com.clone.patch_crawling.dto.GameRequestResponse;
import com.clone.patch_crawling.dto.GameRequestStatusUpdateDto;
import com.clone.patch_crawling.mapper.GameRequestMapper;
import com.clone.patch_crawling.repository.GameRequestRepository;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.util.List;

@Service
@RequiredArgsConstructor
public class GameRequestService {

    private final GameRequestRepository gameRequestRepository;
    private final GameRequestMapper gameRequestMapper;

    @Transactional
    public GameRequestResponse create(GameRequestCreateDto dto, String clientIp) {
        GameRequest entity = GameRequest.create(
                dto.gameName(),
                dto.siteUrl(),
                dto.memo(),
                clientIp);

        return gameRequestMapper.toResponse(gameRequestRepository.save(entity));
    }

    @Transactional(readOnly = true)
    public GameRequestResponse findById(Long id) {
        return gameRequestRepository.findById(id)
                .map(gameRequestMapper::toResponse)
                .orElseThrow(() -> new IllegalArgumentException("GameRequest not found: id=" + id));
    }

    @Transactional(readOnly = true)
    public List<GameRequestResponse> findAll() {
        return gameRequestRepository.findAll().stream()
                .map(gameRequestMapper::toResponse)
                .toList();
    }

    @Transactional(readOnly = true)
    public List<GameRequestResponse> findPending() {
        return gameRequestRepository
                .findByStatusOrderByCreatedAtAsc(RequestStatus.PENDING)
                .stream()
                .map(gameRequestMapper::toResponse)
                .toList();
    }

    @Transactional
    public GameRequestResponse updateStatus(Long id, GameRequestStatusUpdateDto dto) {
        GameRequest entity = gameRequestRepository.findById(id)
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
