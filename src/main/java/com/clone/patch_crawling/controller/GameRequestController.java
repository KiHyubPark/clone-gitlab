package com.clone.patch_crawling.controller;

import com.clone.patch_crawling.dto.GameRequestCreateDto;
import com.clone.patch_crawling.dto.GameRequestResponse;
import com.clone.patch_crawling.dto.GameRequestStatusUpdateDto;
import com.clone.patch_crawling.service.GameRequestService;
import lombok.RequiredArgsConstructor;
import org.springframework.http.HttpStatus;
import org.springframework.web.bind.annotation.*;

import java.util.List;

@RestController
@RequestMapping("/api/game-requests")
@RequiredArgsConstructor
public class GameRequestController {

    private final GameRequestService gameRequestService;

    @PostMapping
    @ResponseStatus(HttpStatus.CREATED)
    public GameRequestResponse create(@RequestBody GameRequestCreateDto dto) {
        return gameRequestService.create(dto);
    }

    @GetMapping
    public List<GameRequestResponse> findAll() {
        return gameRequestService.findAll();
    }

    @GetMapping("/pending")
    public List<GameRequestResponse> findPending() {
        return gameRequestService.findPending();
    }

    @PatchMapping("/{id}/status")
    public GameRequestResponse updateStatus(
            @PathVariable Long id,
            @RequestBody GameRequestStatusUpdateDto dto
    ) {
        return gameRequestService.updateStatus(id, dto);
    }
}
