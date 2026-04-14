package com.clone.patch_crawling.controller;

import com.clone.patch_crawling.dto.UrlReportCreateDto;
import com.clone.patch_crawling.dto.UrlReportResponse;
import com.clone.patch_crawling.service.UrlReportService;
import jakarta.validation.Valid;
import lombok.RequiredArgsConstructor;
import org.springframework.http.HttpStatus;
import org.springframework.web.bind.annotation.*;

import java.util.List;

@RestController
@RequestMapping("/api/url-reports")
@RequiredArgsConstructor
public class UrlReportController {

    private final UrlReportService urlReportService;

    @PostMapping
    @ResponseStatus(HttpStatus.CREATED)
    public UrlReportResponse create(@RequestBody @Valid UrlReportCreateDto dto) {
        return urlReportService.create(dto);
    }

    @GetMapping
    public List<UrlReportResponse> findAll() {
        return urlReportService.findAll();
    }

    @GetMapping("/pending")
    public List<UrlReportResponse> findPending() {
        return urlReportService.findPending();
    }

    @PatchMapping("/{id}/processed")
    public UrlReportResponse markProcessed(@PathVariable Long id) {
        return urlReportService.markProcessed(id);
    }
}
