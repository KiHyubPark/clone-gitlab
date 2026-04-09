package com.clone.patch_crawling.dto;

import com.clone.patch_crawling.domain.FailReason;
import com.clone.patch_crawling.domain.RequestStatus;

public record GameRequestStatusUpdateDto(
        RequestStatus status,
        FailReason failReason,
        String errorMsg
) {}
