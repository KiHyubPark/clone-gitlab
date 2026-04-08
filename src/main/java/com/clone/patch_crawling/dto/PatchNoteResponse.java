package com.clone.patch_crawling.dto;

import com.clone.patch_crawling.domain.PatchNote;

public record PatchNoteResponse(
        String title,
        String date,
        String game,
        String gameImage,
        String slug,
        String url,
        String category
) {
    public static PatchNoteResponse from(PatchNote patchNote) {
        return new PatchNoteResponse(
                patchNote.getTitle(),
                patchNote.getPublishedAt().toString(),
                patchNote.getGame().getName(),
                patchNote.getGame().getImage(),
                patchNote.getGame().getSlug() + "/" + patchNote.getSlug(),
                patchNote.getSource(),
                patchNote.getGame().getCategory()
        );
    }
}
