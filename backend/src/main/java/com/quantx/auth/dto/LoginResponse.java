package com.quantx.auth.dto;

import java.util.List;

public record LoginResponse(String accessToken, UserProfile user) {

    public record UserProfile(String userId, String name, String role, List<String> scopes) {}
}
