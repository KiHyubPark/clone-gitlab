package com.clone.patch_crawling.service;

import com.clone.patch_crawling.domain.PatchNote;
import com.clone.patch_crawling.dto.GameResponse;
import com.clone.patch_crawling.dto.PatchNoteResponse;
import com.clone.patch_crawling.mapper.GameMapper;
import com.clone.patch_crawling.mapper.PatchNoteMapper;
import com.clone.patch_crawling.repository.GameRepository;
import com.clone.patch_crawling.repository.PatchNoteRepository;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;
import org.springframework.data.domain.Page;
import org.springframework.data.domain.PageImpl;
import org.springframework.data.domain.PageRequest;
import org.springframework.data.domain.Sort;
import org.springframework.data.jpa.domain.Specification;

import java.time.LocalDate;
import java.util.List;

import static org.assertj.core.api.Assertions.assertThat;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;

@ExtendWith(MockitoExtension.class)
class PatchNoteServiceTest {

    @Mock
    private PatchNoteRepository patchNoteRepository;

    @Mock
    private GameRepository gameRepository;

    @Mock
    private PatchNoteMapper patchNoteMapper;

    @Mock
    private GameMapper gameMapper;

    private PatchNoteService service;

    @BeforeEach
    void setUp() {
        service = new PatchNoteService(patchNoteRepository, gameRepository, patchNoteMapper, gameMapper);
    }

    @Test
    @DisplayName("필터 없이 조회 시 빈 페이지를 반환한다")
    void getPatchNotes_noFilters_returnsEmptyPage() {
        when(patchNoteRepository.findAll(any(Specification.class), any(PageRequest.class)))
                .thenReturn(Page.empty());

        var result = service.getPatchNotes(null, null, null, null, 0, 20);

        assertThat(result.content()).isEmpty();
        assertThat(result.page()).isEqualTo(0);
        assertThat(result.totalElements()).isEqualTo(0);
        verify(patchNoteRepository).findAll(any(Specification.class), any(PageRequest.class));
    }

    @Test
    @DisplayName("gameSlug 필터로 조회 시 매핑된 결과를 반환한다")
    void getPatchNotes_withGameSlug_returnsMappedResults() {
        var note = new PatchNote();
        var response = new PatchNoteResponse("패치 1.0", "2025-01-01", "lol", "/games/lol.png", "patch-1-0", "https://example.com", "pc");
        when(patchNoteRepository.findAll(any(Specification.class), any(PageRequest.class)))
                .thenReturn(new PageImpl<>(List.of(note)));
        when(patchNoteMapper.toResponse(note)).thenReturn(response);

        var result = service.getPatchNotes("lol", null, null, null, 0, 20);

        assertThat(result.content()).hasSize(1);
        assertThat(result.content().get(0).game()).isEqualTo("lol");
        assertThat(result.totalElements()).isEqualTo(1);
    }

    @Test
    @DisplayName("날짜 범위 필터로 조회 시 repository가 호출된다")
    void getPatchNotes_withDateRange_callsRepository() {
        when(patchNoteRepository.findAll(any(Specification.class), any(PageRequest.class)))
                .thenReturn(Page.empty());

        service.getPatchNotes(null, null, LocalDate.of(2025, 1, 1), LocalDate.of(2025, 12, 31), 0, 20);

        verify(patchNoteRepository).findAll(any(Specification.class), any(PageRequest.class));
    }

    @Test
    @DisplayName("모든 필터를 적용해도 repository가 정상 호출된다")
    void getPatchNotes_withAllFilters_callsRepository() {
        when(patchNoteRepository.findAll(any(Specification.class), any(PageRequest.class)))
                .thenReturn(Page.empty());

        service.getPatchNotes("lol", "pc", LocalDate.of(2025, 1, 1), LocalDate.of(2025, 12, 31), 1, 10);

        verify(patchNoteRepository).findAll(any(Specification.class), any(PageRequest.class));
    }

    @Test
    @DisplayName("page/size 파라미터가 PageRequest에 반영된다")
    void getPatchNotes_pageSizeParams_reflectedInPageable() {
        var note = new PatchNote();
        var response = new PatchNoteResponse("title", "2025-01-01", "game", "img", "slug", "url", "pc");
        when(patchNoteRepository.findAll(any(Specification.class), any(PageRequest.class)))
                .thenReturn(new PageImpl<>(List.of(note), PageRequest.of(2, 5), 11));
        when(patchNoteMapper.toResponse(note)).thenReturn(response);

        var result = service.getPatchNotes(null, null, null, null, 2, 5);

        assertThat(result.page()).isEqualTo(2);
        assertThat(result.size()).isEqualTo(5);
        assertThat(result.totalPages()).isEqualTo(3);
        assertThat(result.hasNext()).isFalse();
    }

    @Test
    @DisplayName("getGames는 이름 오름차순으로 정렬된 게임 목록을 반환한다")
    void getGames_returnsSortedByNameAscending() {
        var gameA = new com.clone.patch_crawling.domain.Game();
        var gameB = new com.clone.patch_crawling.domain.Game();
        var responseA = new GameResponse("lol", "리그 오브 레전드", "/games/lol.png", "pc");
        var responseB = new GameResponse("valorant", "발로란트", "/games/valorant.png", "pc");
        when(gameRepository.findAll(Sort.by("name"))).thenReturn(List.of(gameA, gameB));
        when(gameMapper.toResponse(gameA)).thenReturn(responseA);
        when(gameMapper.toResponse(gameB)).thenReturn(responseB);

        var result = service.getGames();

        assertThat(result).hasSize(2);
        assertThat(result.get(0).slug()).isEqualTo("lol");
        assertThat(result.get(1).slug()).isEqualTo("valorant");
        verify(gameRepository).findAll(Sort.by("name"));
    }

    @Test
    @DisplayName("게임이 없으면 빈 목록을 반환한다")
    void getGames_noGames_returnsEmptyList() {
        when(gameRepository.findAll(Sort.by("name"))).thenReturn(List.of());

        var result = service.getGames();

        assertThat(result).isEmpty();
    }
}
