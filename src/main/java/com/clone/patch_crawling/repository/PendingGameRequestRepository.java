package com.clone.patch_crawling.repository;

import com.clone.patch_crawling.domain.PendingGameRequest;
import com.clone.patch_crawling.domain.RequestStatus;
import org.springframework.data.jpa.repository.JpaRepository;

import java.time.LocalDateTime;
import java.util.List;

public interface PendingGameRequestRepository extends JpaRepository<PendingGameRequest, Long> {

    List<PendingGameRequest> findByStatusOrderByCreatedAtAsc(RequestStatus status);

    List<PendingGameRequest> findByStatus(RequestStatus status);

    long countByStatus(RequestStatus status);

    long countByCreatedAtAfter(LocalDateTime since);

    long countByClientIpAndCreatedAtAfter(String clientIp, LocalDateTime since);

    List<PendingGameRequest> findByStatusAndUpdatedAtBefore(RequestStatus status, LocalDateTime before);
}
