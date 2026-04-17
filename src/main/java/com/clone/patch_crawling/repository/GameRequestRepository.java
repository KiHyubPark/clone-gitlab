package com.clone.patch_crawling.repository;

import com.clone.patch_crawling.domain.GameRequest;
import com.clone.patch_crawling.domain.RequestStatus;
import org.springframework.data.jpa.repository.JpaRepository;

import java.util.List;

public interface GameRequestRepository extends JpaRepository<GameRequest, Long> {

    List<GameRequest> findByStatusOrderByCreatedAtAsc(RequestStatus status);
}
