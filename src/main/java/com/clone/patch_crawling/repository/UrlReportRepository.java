package com.clone.patch_crawling.repository;

import com.clone.patch_crawling.domain.UrlReport;
import org.springframework.data.jpa.repository.JpaRepository;

import java.util.List;

public interface UrlReportRepository extends JpaRepository<UrlReport, Long> {
    List<UrlReport> findByProcessedFalseOrderByCreatedAtAsc();
    boolean existsByGameSlugAndUrl(String gameSlug, String url);
}
