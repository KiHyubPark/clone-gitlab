package com.clone.gitlab.controller;

import org.springframework.security.core.annotation.AuthenticationPrincipal;
import org.springframework.security.oauth2.core.user.OAuth2User;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RestController;

import java.util.Map;

@RestController
public class AuthController {

    @GetMapping("/me")
    public Map<String, Object> me(@AuthenticationPrincipal OAuth2User oAuth2User) {
        return Map.of(
            "email", oAuth2User.getAttribute("email"),
            "name", oAuth2User.getAttribute("name")
        );
    }
}
