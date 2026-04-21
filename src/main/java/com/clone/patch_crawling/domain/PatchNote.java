package com.clone.patch_crawling.domain;

import jakarta.persistence.*;
import lombok.Getter;
import lombok.NoArgsConstructor;

import java.time.LocalDate;
import java.time.LocalDateTime;

@Entity
@Table(name = "patch_notes")
@Getter
@NoArgsConstructor
public class PatchNote {

    @Id
    @GeneratedValue(strategy = GenerationType.SEQUENCE, generator = "patch_note_seq")
    @SequenceGenerator(name = "patch_note_seq", sequenceName = "patch_note_seq", allocationSize = 1)
    private Long id;

    private String title;

    private LocalDate publishedAt;

    private String source;

    private String slug;

    private LocalDateTime createdAt;

    @ManyToOne(fetch = FetchType.LAZY)
    @JoinColumn(name = "game_slug")
    private Game game;
}
