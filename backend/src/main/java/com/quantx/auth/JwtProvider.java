package com.quantx.auth;

import io.jsonwebtoken.Claims;
import io.jsonwebtoken.Jwts;
import io.jsonwebtoken.security.Keys;
import java.nio.charset.StandardCharsets;
import java.util.Date;
import java.util.List;
import javax.crypto.SecretKey;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Component;

@Component
public class JwtProvider {

    private final SecretKey signingKey;
    private final long expireMinutes;

    public JwtProvider(
            @Value("${quantx.jwt.secret}") String secret, @Value("${quantx.jwt.expire-minutes}") long expireMinutes) {
        this.signingKey = Keys.hmacShaKeyFor(secret.getBytes(StandardCharsets.UTF_8));
        this.expireMinutes = expireMinutes;
    }

    public String createAccessToken(String userId, String name, String role, List<String> scopes) {
        Date issuedAt = new Date();
        Date expiresAt = new Date(issuedAt.getTime() + expireMinutes * 60 * 1000L);

        return Jwts.builder()
                .subject(userId)
                .claim("name", name)
                .claim("role", role)
                .claim("scopes", scopes)
                .issuedAt(issuedAt)
                .expiration(expiresAt)
                .signWith(signingKey)
                .compact();
    }

    public Claims parse(String token) {
        return Jwts.parser().verifyWith(signingKey).build().parseSignedClaims(token).getPayload();
    }
}
