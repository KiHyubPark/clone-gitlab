package com.clone.patch_crawling.repository;

import com.clone.patch_crawling.domain.Game;
import org.springframework.data.jpa.repository.JpaRepository;

public interface GameRepository extends JpaRepository<Game, String> {
}
