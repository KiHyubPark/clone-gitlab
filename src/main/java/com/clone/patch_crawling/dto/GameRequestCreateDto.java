package com.clone.patch_crawling.dto;

public record GameRequestCreateDto(
        String gameName,
        String siteUrl,
        String memo
) {}
