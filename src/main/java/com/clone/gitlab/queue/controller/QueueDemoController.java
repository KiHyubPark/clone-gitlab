package com.clone.gitlab.queue.controller;

import org.springframework.stereotype.Controller;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestMapping;

@Controller
@RequestMapping("/queue")
public class QueueDemoController {

    @GetMapping("/demo")
    public String demo() {
        return "queue-demo";
    }
}
