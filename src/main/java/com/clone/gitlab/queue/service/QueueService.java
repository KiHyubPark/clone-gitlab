package com.clone.gitlab.queue.service;

import com.clone.gitlab.queue.dto.QueueEntryInfo;
import com.clone.gitlab.queue.dto.QueueJoinResponse;
import com.clone.gitlab.queue.dto.QueueStatusResponse;

import java.util.List;
import java.util.Set;

public interface QueueService {

    QueueJoinResponse join(String serviceKey, String userId);

    QueueStatusResponse getStatus(String serviceKey, String token);

    void complete(String token);

    void activateNext(String serviceKey);

    Set<String> getRegisteredServices();

    long getQueueSize(String serviceKey);

    List<QueueEntryInfo> getEntries(String serviceKey);

    String getActiveToken(String serviceKey);
}
