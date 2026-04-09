package com.clone.patch_crawling.dto;

public record GameResponse(
        String slug,
        String name,
        String image,
        String category
) {}
