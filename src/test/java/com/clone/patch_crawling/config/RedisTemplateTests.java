package com.clone.patch_crawling.config;

import com.clone.patch_crawling.common.Constants;
import org.junit.jupiter.api.Assertions;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.data.redis.core.RedisTemplate;
import org.springframework.data.redis.core.ValueOperations;

@SpringBootTest
class RedisTemplateTests {

    @Autowired
    private RedisTemplate<String, Object> redisTemplate;

    @Test
    void redisTemplate() {
        ValueOperations<String, Object> valueOperations = redisTemplate.opsForValue();

        String key = Constants.REQUEST_QUEUE;

        System.out.println("--------------------------------------");
        System.out.println(key);

        valueOperations.set(key, "test1");

        String value = (String) valueOperations.get(key);
        Assertions.assertEquals("test1", value);
    }

}
