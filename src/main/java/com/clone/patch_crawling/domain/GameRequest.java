package com.clone.patch_crawling.domain;

import jakarta.persistence.*;
import lombok.Getter;
import lombok.NoArgsConstructor;

import java.time.LocalDateTime;

@Entity
@Table(name = "game_requests")
@Getter
@NoArgsConstructor
public class GameRequest {

    @Id
    @GeneratedValue(strategy = GenerationType.SEQUENCE, generator = "game_request_seq")
    @SequenceGenerator(name = "game_request_seq", sequenceName = "game_request_seq", allocationSize = 1)
    private Long id;

    @Column(nullable = false)
    private String gameName;

    @Column
    private String siteUrl;

    private String memo;

    @Enumerated(EnumType.STRING)
    @Column(nullable = false)
    private RequestStatus status;

    @Enumerated(EnumType.STRING)
    private FailReason failReason;

    @Column(columnDefinition = "TEXT")
    private String errorMsg;

    @Column
    private String clientIp;

    @Column(nullable = false, updatable = false)
    private LocalDateTime createdAt;

    private LocalDateTime updatedAt;

    public static GameRequest create(String gameName, String siteUrl, String memo, String clientIp) {
        GameRequest req = new GameRequest();
        req.gameName = gameName;
        req.siteUrl = siteUrl;
        req.memo = memo;
        req.clientIp = clientIp;
        req.status = RequestStatus.PENDING;
        req.createdAt = LocalDateTime.now();
        req.updatedAt = LocalDateTime.now();
        return req;
    }

    public void markProcessing() {
        this.status = RequestStatus.PROCESSING;
        this.updatedAt = LocalDateTime.now();
    }

    public void markDone() {
        this.status = RequestStatus.DONE;
        this.failReason = null;
        this.errorMsg = null;
        this.updatedAt = LocalDateTime.now();
    }

    public void markFailed(FailReason failReason, String errorMsg) {
        this.status = RequestStatus.FAILED;
        this.failReason = failReason;
        this.errorMsg = errorMsg;
        this.updatedAt = LocalDateTime.now();
    }
}
