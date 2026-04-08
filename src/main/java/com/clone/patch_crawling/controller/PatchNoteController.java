package com.clone.patch_crawling.controller;

import com.clone.patch_crawling.domain.Game;
import com.clone.patch_crawling.dto.PageResponse;
import com.clone.patch_crawling.dto.PatchNoteResponse;
import com.clone.patch_crawling.service.PatchNoteService;
import lombok.RequiredArgsConstructor;
import org.springframework.format.annotation.DateTimeFormat;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

import java.time.LocalDate;
import java.util.List;

@RestController
@RequestMapping("/api")
@RequiredArgsConstructor
public class PatchNoteController {

    private final PatchNoteService patchNoteService;

    @GetMapping("/patch-notes")
    public PageResponse<PatchNoteResponse> getPatchNotes(
            @RequestParam(required = false) String game,
            @RequestParam(required = false) String category,
            @RequestParam(required = false) @DateTimeFormat(iso = DateTimeFormat.ISO.DATE) LocalDate from,
            @RequestParam(required = false) @DateTimeFormat(iso = DateTimeFormat.ISO.DATE) LocalDate to,
            @RequestParam(defaultValue = "0") int page,
            @RequestParam(defaultValue = "30") int size
    ) {
        return patchNoteService.getPatchNotes(game, category, from, to, page, size);
    }

    @GetMapping("/games")
    public List<Game> getGames() {
        return patchNoteService.getGames();
    }
}
