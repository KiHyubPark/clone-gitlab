package com.clone.patch_crawling.controller;

import com.clone.patch_crawling.dto.GameRequestCreateDto;
import com.clone.patch_crawling.dto.GameRequestResponse;
import com.clone.patch_crawling.dto.GameRequestStatusUpdateDto;
import com.clone.patch_crawling.service.GameRequestService;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.validation.Valid;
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
    public GameRequestResponse create(
            @RequestBody @Valid GameRequestCreateDto gameRequestCreateDto,
            HttpServletRequest request) {

        String clientIp = extractClientIp(request);
        return gameRequestService.create(gameRequestCreateDto, clientIp);
    }

    private String extractClientIp(HttpServletRequest request) {
        String forwarded = request.getHeader("X-Forwarded-For");
        if (forwarded != null && !forwarded.isBlank()) {
            return forwarded.split(",")[0].trim();
        }
        return request.getRemoteAddr();
    }

    @GetMapping("/{id}")
    public GameRequestResponse findById(@PathVariable Long id) {
        return gameRequestService.findById(id);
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
