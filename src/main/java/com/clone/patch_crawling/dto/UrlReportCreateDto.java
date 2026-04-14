package com.clone.patch_crawling.dto;

import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Pattern;
import jakarta.validation.constraints.Size;

public record UrlReportCreateDto(
        @NotBlank(message = "게임 슬러그는 필수입니다.")
        String gameSlug,

        @NotBlank(message = "URL은 필수입니다.")
        @Size(max = 500, message = "URL은 500자 이하여야 합니다.")
        @Pattern(regexp = "^https?://.+", message = "URL은 http:// 또는 https://로 시작해야 합니다.")
        String url
) {}
