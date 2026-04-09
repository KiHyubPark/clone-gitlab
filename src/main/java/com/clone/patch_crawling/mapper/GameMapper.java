package com.clone.patch_crawling.mapper;

import com.clone.patch_crawling.domain.Game;
import com.clone.patch_crawling.dto.GameResponse;
import org.mapstruct.Mapper;

@Mapper(componentModel = "spring")
public interface GameMapper {

    GameResponse toResponse(Game entity);
}
