package com.clone.patch_crawling.repository;

import com.clone.patch_crawling.domain.PatchNote;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.JpaSpecificationExecutor;

public interface PatchNoteRepository extends JpaRepository<PatchNote, Long>, JpaSpecificationExecutor<PatchNote> {
}
