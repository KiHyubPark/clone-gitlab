package com.clone.gitlab.queue.config;

import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.scheduling.annotation.EnableScheduling;
import org.springframework.scheduling.concurrent.ThreadPoolTaskScheduler;

@Configuration
@EnableScheduling
public class QueueConfig {

    @Bean(name = "queueTaskScheduler")
    public ThreadPoolTaskScheduler queueTaskScheduler() {
        ThreadPoolTaskScheduler scheduler = new ThreadPoolTaskScheduler();
        scheduler.setPoolSize(10);
        scheduler.setThreadNamePrefix("queue-sse-");
        scheduler.initialize();
        return scheduler;
    }
}
