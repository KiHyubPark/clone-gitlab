package com.clone.patch_crawling.dto;

import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Size;

public record GameRequestCreateDto(
        @NotBlank(message = "게임명은 필수입니다.")
        @Size(max = 100, message = "게임명은 100자 이하여야 합니다.")
        String gameName,

        @Size(max = 500, message = "사이트 URL은 500자 이하여야 합니다.")
        String siteUrl,

        @Size(max = 500, message = "메모는 500자 이하여야 합니다.")
        String memo
) {}
