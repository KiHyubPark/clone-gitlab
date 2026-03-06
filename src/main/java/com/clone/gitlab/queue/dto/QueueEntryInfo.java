package com.clone.gitlab.queue.dto;

import com.clone.gitlab.queue.domain.QueueStatus;

public record QueueEntryInfo(String token, String userId, QueueStatus status, long position) {
}
