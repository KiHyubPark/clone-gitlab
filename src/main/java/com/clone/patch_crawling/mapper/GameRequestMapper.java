package com.clone.patch_crawling.mapper;

import com.clone.patch_crawling.domain.PendingGameRequest;
import com.clone.patch_crawling.dto.GameRequestResponse;
import org.mapstruct.Mapper;

@Mapper(componentModel = "spring")
public interface GameRequestMapper {

    GameRequestResponse toResponse(PendingGameRequest entity);
}
