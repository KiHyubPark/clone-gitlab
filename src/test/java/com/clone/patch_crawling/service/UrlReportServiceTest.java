package com.clone.patch_crawling.service;

import com.clone.patch_crawling.domain.UrlReport;
import com.clone.patch_crawling.dto.UrlReportCreateDto;
import com.clone.patch_crawling.dto.UrlReportResponse;
import com.clone.patch_crawling.repository.UrlReportRepository;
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
class UrlReportServiceTest {

    @Mock
    private UrlReportRepository urlReportRepository;

    private UrlReportService service;

    @BeforeEach
    void setUp() {
        service = new UrlReportService(urlReportRepository);
    }

    @Test
    @DisplayName("새 URL 제보 생성 시 저장 후 응답을 반환한다")
    void create_newUrl_savesAndReturnsResponse() {
        var dto = new UrlReportCreateDto("lol", "https://example.com/patch");
        var saved = UrlReport.create("lol", "https://example.com/patch");

        when(urlReportRepository.existsByGameSlugAndUrl("lol", "https://example.com/patch")).thenReturn(false);
        when(urlReportRepository.save(any(UrlReport.class))).thenReturn(saved);

        var result = service.create(dto);

        assertThat(result.gameSlug()).isEqualTo("lol");
        assertThat(result.url()).isEqualTo("https://example.com/patch");
        assertThat(result.processed()).isFalse();
        verify(urlReportRepository).save(any(UrlReport.class));
    }

    @Test
    @DisplayName("중복 URL 제보 시 IllegalStateException을 던진다")
    void create_duplicateUrl_throwsIllegalStateException() {
        var dto = new UrlReportCreateDto("lol", "https://example.com/patch");

        when(urlReportRepository.existsByGameSlugAndUrl("lol", "https://example.com/patch")).thenReturn(true);

        assertThatThrownBy(() -> service.create(dto))
                .isInstanceOf(IllegalStateException.class)
                .hasMessage("이미 제보된 URL입니다.");

        verify(urlReportRepository, never()).save(any());
    }

    @Test
    @DisplayName("findAll은 전체 제보 목록을 반환한다")
    void findAll_returnsList() {
        var report = UrlReport.create("valorant", "https://example.com/valo");

        when(urlReportRepository.findAll()).thenReturn(List.of(report));

        var result = service.findAll();

        assertThat(result).hasSize(1);
        assertThat(result.get(0).gameSlug()).isEqualTo("valorant");
    }

    @Test
    @DisplayName("findAll은 제보가 없으면 빈 목록을 반환한다")
    void findAll_noReports_returnsEmptyList() {
        when(urlReportRepository.findAll()).thenReturn(List.of());

        var result = service.findAll();

        assertThat(result).isEmpty();
    }

    @Test
    @DisplayName("findPending은 미처리 제보만 반환한다")
    void findPending_returnsPendingList() {
        var report = UrlReport.create("lol", "https://example.com/patch");

        when(urlReportRepository.findByProcessedFalseOrderByCreatedAtAsc()).thenReturn(List.of(report));

        var result = service.findPending();

        assertThat(result).hasSize(1);
        assertThat(result.get(0).processed()).isFalse();
    }

    @Test
    @DisplayName("존재하는 ID로 markProcessed 호출 시 processed가 true가 된다")
    void markProcessed_existingId_setsProcessedTrue() {
        var report = UrlReport.create("lol", "https://example.com/patch");

        when(urlReportRepository.findById(1L)).thenReturn(Optional.of(report));

        var result = service.markProcessed(1L);

        assertThat(result.processed()).isTrue();
        verify(urlReportRepository).findById(1L);
    }

    @Test
    @DisplayName("존재하지 않는 ID로 markProcessed 호출 시 IllegalArgumentException을 던진다")
    void markProcessed_missingId_throwsIllegalArgumentException() {
        when(urlReportRepository.findById(99L)).thenReturn(Optional.empty());

        assertThatThrownBy(() -> service.markProcessed(99L))
                .isInstanceOf(IllegalArgumentException.class)
                .hasMessageContaining("99");
    }
}
