package com.clone.patch_crawling.service;

import com.clone.patch_crawling.domain.FailReason;
import com.clone.patch_crawling.domain.GameRequest;
import com.clone.patch_crawling.domain.RequestStatus;
import com.clone.patch_crawling.dto.GameRequestCreateDto;
import com.clone.patch_crawling.dto.GameRequestResponse;
import com.clone.patch_crawling.dto.GameRequestStatusUpdateDto;
import com.clone.patch_crawling.mapper.GameRequestMapper;
import com.clone.patch_crawling.repository.GameRequestRepository;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;

import java.time.LocalDateTime;
import java.util.List;
import java.util.Optional;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.Mockito.*;

@ExtendWith(MockitoExtension.class)
class GameRequestServiceTest {

    @Mock
    private GameRequestRepository gameRequestRepository;

    @Mock
    private GameRequestMapper gameRequestMapper;

    private GameRequestService service;

    @BeforeEach
    void setUp() {
        service = new GameRequestService(gameRequestRepository, gameRequestMapper);
    }

    @Test
    @DisplayName("유효한 입력으로 요청 생성 시 저장 후 응답을 반환한다")
    void create_withValidInput_savesAndReturnsResponse() {
        var dto = new GameRequestCreateDto("디아블로", "https://example.com", "메모");
        var entity = GameRequest.create("디아블로", "https://example.com", "메모", "127.0.0.1");
        var response = new GameRequestResponse(1L, "디아블로", "https://example.com", "메모",
                RequestStatus.PENDING, null, null, LocalDateTime.now(), LocalDateTime.now());

        when(gameRequestRepository.save(any(GameRequest.class))).thenReturn(entity);
        when(gameRequestMapper.toResponse(entity)).thenReturn(response);

        var result = service.create(dto, "127.0.0.1");

        assertThat(result.gameName()).isEqualTo("디아블로");
        verify(gameRequestRepository).save(any(GameRequest.class));
    }

    @Test
    @DisplayName("존재하는 ID로 조회 시 응답을 반환한다")
    void findById_existingId_returnsResponse() {
        var entity = GameRequest.create("게임", null, null, null);
        var response = new GameRequestResponse(1L, "게임", null, null,
                RequestStatus.PENDING, null, null, LocalDateTime.now(), LocalDateTime.now());

        when(gameRequestRepository.findById(1L)).thenReturn(Optional.of(entity));
        when(gameRequestMapper.toResponse(entity)).thenReturn(response);

        var result = service.findById(1L);

        assertThat(result.gameName()).isEqualTo("게임");
    }

    @Test
    @DisplayName("존재하지 않는 ID로 조회 시 IllegalArgumentException을 던진다")
    void findById_missingId_throwsIllegalArgumentException() {
        when(gameRequestRepository.findById(99L)).thenReturn(Optional.empty());

        assertThatThrownBy(() -> service.findById(99L))
                .isInstanceOf(IllegalArgumentException.class)
                .hasMessageContaining("99");
    }

    @Test
    @DisplayName("findAll은 전체 요청 목록을 반환한다")
    void findAll_returnsList() {
        var entity = GameRequest.create("게임", null, null, null);
        var response = new GameRequestResponse(1L, "게임", null, null,
                RequestStatus.PENDING, null, null, LocalDateTime.now(), LocalDateTime.now());

        when(gameRequestRepository.findAll()).thenReturn(List.of(entity));
        when(gameRequestMapper.toResponse(entity)).thenReturn(response);

        var result = service.findAll();

        assertThat(result).hasSize(1);
    }

    @Test
    @DisplayName("findPending은 PENDING 상태 요청만 반환한다")
    void findPending_returnsPendingList() {
        var entity = GameRequest.create("게임", null, null, null);
        var response = new GameRequestResponse(1L, "게임", null, null,
                RequestStatus.PENDING, null, null, LocalDateTime.now(), LocalDateTime.now());

        when(gameRequestRepository.findByStatusOrderByCreatedAtAsc(RequestStatus.PENDING))
                .thenReturn(List.of(entity));
        when(gameRequestMapper.toResponse(entity)).thenReturn(response);

        var result = service.findPending();

        assertThat(result).hasSize(1);
        assertThat(result.get(0).status()).isEqualTo(RequestStatus.PENDING);
    }

    @Test
    @DisplayName("PROCESSING 상태 업데이트 시 markProcessing을 호출한다")
    void updateStatus_toProcessing_callsMarkProcessing() {
        var entity = mock(GameRequest.class);
        var dto = new GameRequestStatusUpdateDto(RequestStatus.PROCESSING, null, null);

        when(gameRequestRepository.findById(1L)).thenReturn(Optional.of(entity));
        when(gameRequestMapper.toResponse(entity)).thenReturn(
                new GameRequestResponse(1L, "게임", null, null, RequestStatus.PROCESSING,
                        null, null, LocalDateTime.now(), LocalDateTime.now()));

        service.updateStatus(1L, dto);

        verify(entity).markProcessing();
    }

    @Test
    @DisplayName("DONE 상태 업데이트 시 markDone을 호출한다")
    void updateStatus_toDone_callsMarkDone() {
        var entity = mock(GameRequest.class);
        var dto = new GameRequestStatusUpdateDto(RequestStatus.DONE, null, null);

        when(gameRequestRepository.findById(1L)).thenReturn(Optional.of(entity));
        when(gameRequestMapper.toResponse(entity)).thenReturn(
                new GameRequestResponse(1L, "게임", null, null, RequestStatus.DONE,
                        null, null, LocalDateTime.now(), LocalDateTime.now()));

        service.updateStatus(1L, dto);

        verify(entity).markDone();
    }

    @Test
    @DisplayName("FAILED 상태 업데이트 시 markFailed를 호출한다")
    void updateStatus_toFailed_callsMarkFailed() {
        var entity = mock(GameRequest.class);
        var dto = new GameRequestStatusUpdateDto(RequestStatus.FAILED, FailReason.UNKNOWN, "오류");

        when(gameRequestRepository.findById(1L)).thenReturn(Optional.of(entity));
        when(gameRequestMapper.toResponse(entity)).thenReturn(
                new GameRequestResponse(1L, "게임", null, null, RequestStatus.FAILED,
                        FailReason.UNKNOWN, "오류", LocalDateTime.now(), LocalDateTime.now()));

        service.updateStatus(1L, dto);

        verify(entity).markFailed(FailReason.UNKNOWN, "오류");
    }

    @Test
    @DisplayName("PENDING 상태로 업데이트 시도 시 IllegalArgumentException을 던진다")
    void updateStatus_withPendingStatus_throwsIllegalArgumentException() {
        var entity = mock(GameRequest.class);
        var dto = new GameRequestStatusUpdateDto(RequestStatus.PENDING, null, null);

        when(gameRequestRepository.findById(1L)).thenReturn(Optional.of(entity));

        assertThatThrownBy(() -> service.updateStatus(1L, dto))
                .isInstanceOf(IllegalArgumentException.class);
    }

    @Test
    @DisplayName("존재하지 않는 ID로 상태 업데이트 시 IllegalArgumentException을 던진다")
    void updateStatus_missingId_throwsIllegalArgumentException() {
        var dto = new GameRequestStatusUpdateDto(RequestStatus.DONE, null, null);
        when(gameRequestRepository.findById(99L)).thenReturn(Optional.empty());

        assertThatThrownBy(() -> service.updateStatus(99L, dto))
                .isInstanceOf(IllegalArgumentException.class)
                .hasMessageContaining("99");
    }
}
