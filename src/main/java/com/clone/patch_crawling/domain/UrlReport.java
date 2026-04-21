package com.clone.patch_crawling.domain;

import jakarta.persistence.*;
import lombok.Getter;
import lombok.NoArgsConstructor;

import java.time.LocalDateTime;

@Entity
@Table(name = "url_reports", uniqueConstraints = {
        @UniqueConstraint(columnNames = {"game_slug", "url"})
})
@Getter
@NoArgsConstructor
public class UrlReport {

    @Id
    @GeneratedValue(strategy = GenerationType.SEQUENCE, generator = "url_report_seq")
    @SequenceGenerator(name = "url_report_seq", sequenceName = "url_report_seq", allocationSize = 1)
    private Long id;

    @Column(name = "game_slug", nullable = false)
    private String gameSlug;

    @Column(nullable = false, length = 500)
    private String url;

    @Column(nullable = false)
    private boolean processed = false;

    @Column(nullable = false, updatable = false)
    private LocalDateTime createdAt;

    public static UrlReport create(String gameSlug, String url) {
        UrlReport r = new UrlReport();
        r.gameSlug = gameSlug;
        r.url = url;
        r.processed = false;
        r.createdAt = LocalDateTime.now();
        return r;
    }

    public void markProcessed() {
        this.processed = true;
    }
}
