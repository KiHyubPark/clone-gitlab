package com.clone.patch_crawling.service;

import com.clone.patch_crawling.domain.UrlReport;
import com.clone.patch_crawling.dto.UrlReportCreateDto;
import com.clone.patch_crawling.dto.UrlReportResponse;
import com.clone.patch_crawling.repository.UrlReportRepository;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.util.List;

@Service
@RequiredArgsConstructor
public class UrlReportService {

    private final UrlReportRepository urlReportRepository;

    @Transactional
    public UrlReportResponse create(UrlReportCreateDto dto) {
        if (urlReportRepository.existsByGameSlugAndUrl(dto.gameSlug(), dto.url())) {
            throw new IllegalStateException("이미 제보된 URL입니다.");
        }
        UrlReport saved = urlReportRepository.save(UrlReport.create(dto.gameSlug(), dto.url()));
        return toResponse(saved);
    }

    @Transactional(readOnly = true)
    public List<UrlReportResponse> findAll() {
        return urlReportRepository.findAll().stream()
                .map(this::toResponse)
                .toList();
    }

    @Transactional(readOnly = true)
    public List<UrlReportResponse> findPending() {
        return urlReportRepository.findByProcessedFalseOrderByCreatedAtAsc().stream()
                .map(this::toResponse)
                .toList();
    }

    @Transactional
    public UrlReportResponse markProcessed(Long id) {
        UrlReport report = urlReportRepository.findById(id)
                .orElseThrow(() -> new IllegalArgumentException("UrlReport not found: id=" + id));
        report.markProcessed();
        return toResponse(report);
    }

    private UrlReportResponse toResponse(UrlReport r) {
        return new UrlReportResponse(r.getId(), r.getGameSlug(), r.getUrl(), r.isProcessed(), r.getCreatedAt());
    }
}
