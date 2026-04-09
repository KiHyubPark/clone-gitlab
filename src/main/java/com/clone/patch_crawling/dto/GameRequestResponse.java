package com.clone.patch_crawling.dto;

import com.clone.patch_crawling.domain.FailReason;
import com.clone.patch_crawling.domain.RequestStatus;

import java.time.LocalDateTime;

public record GameRequestResponse(
        Long id,
        String gameName,
        String siteUrl,
        String memo,
        RequestStatus status,
        FailReason failReason,
        String errorMsg,
        LocalDateTime createdAt,
        LocalDateTime updatedAt
) {}
