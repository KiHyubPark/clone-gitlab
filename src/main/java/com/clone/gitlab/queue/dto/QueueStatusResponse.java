package com.clone.gitlab.queue.dto;

import com.clone.gitlab.queue.domain.QueueStatus;

public record QueueStatusResponse(String token, long position, QueueStatus status) {
}
