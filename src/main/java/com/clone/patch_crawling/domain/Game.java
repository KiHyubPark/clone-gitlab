package com.clone.patch_crawling.domain;

import jakarta.persistence.*;
import lombok.Getter;
import lombok.NoArgsConstructor;

import java.time.LocalDateTime;

@Entity
@Table(name = "games")
@Getter
@NoArgsConstructor
public class Game {

    @Id
    private String slug;

    private String name;

    private String image;

    private String category;

    private LocalDateTime createdAt;
}
