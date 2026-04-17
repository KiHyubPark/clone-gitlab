package com.clone.patch_crawling.mapper;

import com.clone.patch_crawling.domain.GameRequest;
import com.clone.patch_crawling.dto.GameRequestResponse;
import org.mapstruct.Mapper;

@Mapper(componentModel = "spring")
public interface GameRequestMapper {

    GameRequestResponse toResponse(GameRequest entity);
}
