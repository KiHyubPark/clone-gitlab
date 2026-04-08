package com.clone.patch_crawling.service;

import com.clone.patch_crawling.domain.Game;
import com.clone.patch_crawling.domain.PatchNote;
import com.clone.patch_crawling.dto.PageResponse;
import com.clone.patch_crawling.dto.PatchNoteResponse;
import com.clone.patch_crawling.repository.GameRepository;
import com.clone.patch_crawling.repository.PatchNoteRepository;
import jakarta.persistence.criteria.Join;
import lombok.RequiredArgsConstructor;
import org.springframework.data.domain.PageRequest;
import org.springframework.data.domain.Sort;
import org.springframework.data.jpa.domain.Specification;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.time.LocalDate;
import java.util.List;

@Service
@RequiredArgsConstructor
@Transactional(readOnly = true)
public class PatchNoteService {

    private final PatchNoteRepository patchNoteRepository;
    private final GameRepository gameRepository;

    public PageResponse<PatchNoteResponse> getPatchNotes(
            String gameSlug,
            String category,
            LocalDate from,
            LocalDate to,
            int page,
            int size
    ) {
        Specification<PatchNote> spec = Specification.where(byGameSlug(gameSlug))
                .and(byCategory(category))
                .and(fromDate(from))
                .and(toDate(to));

        PageRequest pageable = PageRequest.of(page, size, Sort.by(Sort.Direction.DESC, "publishedAt"));

        return PageResponse.from(
                patchNoteRepository.findAll(spec, pageable)
                        .map(PatchNoteResponse::from)
        );
    }

    public List<Game> getGames() {
        return gameRepository.findAll(Sort.by("name"));
    }

    private Specification<PatchNote> byGameSlug(String gameSlug) {
        return (root, query, cb) ->
                gameSlug == null ? null : cb.equal(root.get("game").get("slug"), gameSlug);
    }

    private Specification<PatchNote> byCategory(String category) {
        return (root, query, cb) -> {
            if (category == null) return null;
            Join<PatchNote, Game> game = root.join("game");
            return cb.equal(game.get("category"), category);
        };
    }

    private Specification<PatchNote> fromDate(LocalDate from) {
        return (root, query, cb) ->
                from == null ? null : cb.greaterThanOrEqualTo(root.get("publishedAt"), from);
    }

    private Specification<PatchNote> toDate(LocalDate to) {
        return (root, query, cb) ->
                to == null ? null : cb.lessThanOrEqualTo(root.get("publishedAt"), to);
    }
}
