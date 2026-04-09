package com.clone.patch_crawling.mapper;

import com.clone.patch_crawling.domain.PatchNote;
import com.clone.patch_crawling.dto.PatchNoteResponse;
import org.mapstruct.Mapper;
import org.mapstruct.Mapping;

@Mapper(componentModel = "spring")
public interface PatchNoteMapper {

    @Mapping(target = "date", expression = "java(patchNote.getPublishedAt().toString())")
    @Mapping(source = "game.name", target = "game")
    @Mapping(source = "game.image", target = "gameImage")
    @Mapping(target = "slug", expression = "java(patchNote.getGame().getSlug() + \"/\" + patchNote.getSlug())")
    @Mapping(source = "source", target = "url")
    @Mapping(source = "game.category", target = "category")
    PatchNoteResponse toResponse(PatchNote patchNote);
}
