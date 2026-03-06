package com.clone.gitlab.queue.domain;

import lombok.AllArgsConstructor;
import lombok.Getter;
import lombok.Setter;

import java.time.LocalDateTime;

@Getter
@Setter
@AllArgsConstructor
public class QueueEntry {

    private String token;
    private String userId;
    private String serviceKey;
    private LocalDateTime joinedAt;
    private volatile QueueStatus status;
}
