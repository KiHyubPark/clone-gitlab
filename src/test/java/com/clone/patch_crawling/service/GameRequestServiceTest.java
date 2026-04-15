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
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;
import org.springframework.data.redis.core.RedisTemplate;
import org.springframework.data.redis.core.ValueOperations;
import org.springframework.test.util.ReflectionTestUtils;

import java.time.LocalDateTime;
import java.util.List;
import java.util.Optional;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.anyString;
import static org.mockito.Mockito.*;

@ExtendWith(MockitoExtension.class)
class GameRequestServiceTest {

    @Mock
    private PendingGameRequestRepository pendingGameRequestRepository;

    @Mock
    private GameRequestMapper gameRequestMapper;

    @Mock
    private RedisTemplate<String, String> stringRedisTemplate;

    @Mock
    private ValueOperations<String, String> valueOperations;

    private GameRequestService service;

    @BeforeEach
    void setUp() {
        service = new GameRequestService(pendingGameRequestRepository, gameRequestMapper, stringRedisTemplate);
        ReflectionTestUtils.setField(service, "maxPerHour", 100);
        ReflectionTestUtils.setField(service, "maxPerIpPerHour", 10);
    }

    @Test
    @DisplayName("유효한 입력으로 요청 생성 시 저장 후 응답을 반환한다")
    void create_withValidInput_savesAndReturnsResponse() {
        var dto = new GameRequestCreateDto("디아블로", "https://example.com", "메모");
        var entity = PendingGameRequest.create("디아블로", "https://example.com", "메모", "127.0.0.1");
        var response = new GameRequestResponse(1L, "디아블로", "https://example.com", "메모",
                RequestStatus.PENDING, null, null, LocalDateTime.now(), LocalDateTime.now());

        when(stringRedisTemplate.opsForValue()).thenReturn(valueOperations);
        when(valueOperations.increment(anyString())).thenReturn(1L);
        when(pendingGameRequestRepository.save(any(PendingGameRequest.class))).thenReturn(entity);
        when(gameRequestMapper.toResponse(entity)).thenReturn(response);

        var result = service.create(dto, "127.0.0.1");

        assertThat(result.gameName()).isEqualTo("디아블로");
        verify(pendingGameRequestRepository).save(any(PendingGameRequest.class));
    }

    @Test
    @DisplayName("전체 레이트 리밋 초과 시 TooManyRequestsException을 던진다")
    void create_whenGlobalRateLimitExceeded_throwsTooManyRequestsException() {
        when(stringRedisTemplate.opsForValue()).thenReturn(valueOperations);
        when(valueOperations.increment("rate:game-request:global")).thenReturn(101L);

        var dto = new GameRequestCreateDto("게임", null, null);

        assertThatThrownBy(() -> service.create(dto, "127.0.0.1"))
                .isInstanceOf(TooManyRequestsException.class);

        verify(pendingGameRequestRepository, never()).save(any());
    }

    @Test
    @DisplayName("IP당 레이트 리밋 초과 시 TooManyRequestsException을 던진다")
    void create_whenIpRateLimitExceeded_throwsTooManyRequestsException() {
        when(stringRedisTemplate.opsForValue()).thenReturn(valueOperations);
        when(valueOperations.increment("rate:game-request:global")).thenReturn(1L);
        when(valueOperations.increment("rate:game-request:ip:127.0.0.1")).thenReturn(11L);

        var dto = new GameRequestCreateDto("게임", null, null);

        assertThatThrownBy(() -> service.create(dto, "127.0.0.1"))
                .isInstanceOf(TooManyRequestsException.class);

        verify(pendingGameRequestRepository, never()).save(any());
    }

    @Test
    @DisplayName("Redis 오류 발생 시 요청을 허용한다 (graceful fallback)")
    void create_whenRedisThrows_allowsRequest() {
        var dto = new GameRequestCreateDto("게임", null, null);
        var entity = PendingGameRequest.create("게임", null, null, "127.0.0.1");
        var response = new GameRequestResponse(1L, "게임", null, null,
                RequestStatus.PENDING, null, null, LocalDateTime.now(), LocalDateTime.now());

        when(stringRedisTemplate.opsForValue()).thenThrow(new RuntimeException("Redis 연결 실패"));
        when(pendingGameRequestRepository.save(any(PendingGameRequest.class))).thenReturn(entity);
        when(gameRequestMapper.toResponse(entity)).thenReturn(response);

        var result = service.create(dto, "127.0.0.1");

        assertThat(result).isNotNull();
        verify(pendingGameRequestRepository).save(any(PendingGameRequest.class));
    }

    @Test
    @DisplayName("존재하는 ID로 조회 시 응답을 반환한다")
    void findById_existingId_returnsResponse() {
        var entity = PendingGameRequest.create("게임", null, null, null);
        var response = new GameRequestResponse(1L, "게임", null, null,
                RequestStatus.PENDING, null, null, LocalDateTime.now(), LocalDateTime.now());

        when(pendingGameRequestRepository.findById(1L)).thenReturn(Optional.of(entity));
        when(gameRequestMapper.toResponse(entity)).thenReturn(response);

        var result = service.findById(1L);

        assertThat(result.gameName()).isEqualTo("게임");
    }

    @Test
    @DisplayName("존재하지 않는 ID로 조회 시 IllegalArgumentException을 던진다")
    void findById_missingId_throwsIllegalArgumentException() {
        when(pendingGameRequestRepository.findById(99L)).thenReturn(Optional.empty());

        assertThatThrownBy(() -> service.findById(99L))
                .isInstanceOf(IllegalArgumentException.class)
                .hasMessageContaining("99");
    }

    @Test
    @DisplayName("findAll은 전체 요청 목록을 반환한다")
    void findAll_returnsList() {
        var entity = PendingGameRequest.create("게임", null, null, null);
        var response = new GameRequestResponse(1L, "게임", null, null,
                RequestStatus.PENDING, null, null, LocalDateTime.now(), LocalDateTime.now());

        when(pendingGameRequestRepository.findAll()).thenReturn(List.of(entity));
        when(gameRequestMapper.toResponse(entity)).thenReturn(response);

        var result = service.findAll();

        assertThat(result).hasSize(1);
    }

    @Test
    @DisplayName("findPending은 PENDING 상태 요청만 반환한다")
    void findPending_returnsPendingList() {
        var entity = PendingGameRequest.create("게임", null, null, null);
        var response = new GameRequestResponse(1L, "게임", null, null,
                RequestStatus.PENDING, null, null, LocalDateTime.now(), LocalDateTime.now());

        when(pendingGameRequestRepository.findByStatusOrderByCreatedAtAsc(RequestStatus.PENDING))
                .thenReturn(List.of(entity));
        when(gameRequestMapper.toResponse(entity)).thenReturn(response);

        var result = service.findPending();

        assertThat(result).hasSize(1);
        assertThat(result.get(0).status()).isEqualTo(RequestStatus.PENDING);
    }

    @Test
    @DisplayName("PROCESSING 상태 업데이트 시 markProcessing을 호출한다")
    void updateStatus_toProcessing_callsMarkProcessing() {
        var entity = mock(PendingGameRequest.class);
        var dto = new GameRequestStatusUpdateDto(RequestStatus.PROCESSING, null, null);

        when(pendingGameRequestRepository.findById(1L)).thenReturn(Optional.of(entity));
        when(gameRequestMapper.toResponse(entity)).thenReturn(
                new GameRequestResponse(1L, "게임", null, null, RequestStatus.PROCESSING,
                        null, null, LocalDateTime.now(), LocalDateTime.now()));

        service.updateStatus(1L, dto);

        verify(entity).markProcessing();
    }

    @Test
    @DisplayName("DONE 상태 업데이트 시 markDone을 호출한다")
    void updateStatus_toDone_callsMarkDone() {
        var entity = mock(PendingGameRequest.class);
        var dto = new GameRequestStatusUpdateDto(RequestStatus.DONE, null, null);

        when(pendingGameRequestRepository.findById(1L)).thenReturn(Optional.of(entity));
        when(gameRequestMapper.toResponse(entity)).thenReturn(
                new GameRequestResponse(1L, "게임", null, null, RequestStatus.DONE,
                        null, null, LocalDateTime.now(), LocalDateTime.now()));

        service.updateStatus(1L, dto);

        verify(entity).markDone();
    }

    @Test
    @DisplayName("FAILED 상태 업데이트 시 markFailed를 호출한다")
    void updateStatus_toFailed_callsMarkFailed() {
        var entity = mock(PendingGameRequest.class);
        var dto = new GameRequestStatusUpdateDto(RequestStatus.FAILED, FailReason.UNKNOWN, "오류");

        when(pendingGameRequestRepository.findById(1L)).thenReturn(Optional.of(entity));
        when(gameRequestMapper.toResponse(entity)).thenReturn(
                new GameRequestResponse(1L, "게임", null, null, RequestStatus.FAILED,
                        FailReason.UNKNOWN, "오류", LocalDateTime.now(), LocalDateTime.now()));

        service.updateStatus(1L, dto);

        verify(entity).markFailed(FailReason.UNKNOWN, "오류");
    }

    @Test
    @DisplayName("PENDING 상태로 업데이트 시도 시 IllegalArgumentException을 던진다")
    void updateStatus_withPendingStatus_throwsIllegalArgumentException() {
        var entity = mock(PendingGameRequest.class);
        var dto = new GameRequestStatusUpdateDto(RequestStatus.PENDING, null, null);

        when(pendingGameRequestRepository.findById(1L)).thenReturn(Optional.of(entity));

        assertThatThrownBy(() -> service.updateStatus(1L, dto))
                .isInstanceOf(IllegalArgumentException.class);
    }

    @Test
    @DisplayName("존재하지 않는 ID로 상태 업데이트 시 IllegalArgumentException을 던진다")
    void updateStatus_missingId_throwsIllegalArgumentException() {
        var dto = new GameRequestStatusUpdateDto(RequestStatus.DONE, null, null);
        when(pendingGameRequestRepository.findById(99L)).thenReturn(Optional.empty());

        assertThatThrownBy(() -> service.updateStatus(99L, dto))
                .isInstanceOf(IllegalArgumentException.class)
                .hasMessageContaining("99");
    }
}
