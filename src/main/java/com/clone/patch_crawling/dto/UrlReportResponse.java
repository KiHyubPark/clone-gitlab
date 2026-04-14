package com.clone.patch_crawling.dto;

import java.time.LocalDateTime;

public record UrlReportResponse(
        Long id,
        String gameSlug,
        String url,
        boolean processed,
        LocalDateTime createdAt
) {}
