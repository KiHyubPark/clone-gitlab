package com.clone.patch_crawling.dto;

public record PatchNoteResponse(
        String title,
        String date,
        String game,
        String gameImage,
        String slug,
        String url,
        String category
) {}
