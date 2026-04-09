package com.clone.patch_crawling.repository;

import com.clone.patch_crawling.domain.PatchNote;
import org.springframework.data.domain.Page;
import org.springframework.data.domain.Pageable;
import org.springframework.data.jpa.domain.Specification;
import org.springframework.data.jpa.repository.EntityGraph;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.JpaSpecificationExecutor;

public interface PatchNoteRepository extends JpaRepository<PatchNote, Long>, JpaSpecificationExecutor<PatchNote> {

    @EntityGraph(attributePaths = "game")
    Page<PatchNote> findAll(Specification<PatchNote> spec, Pageable pageable);
}
