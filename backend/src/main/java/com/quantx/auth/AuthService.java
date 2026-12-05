package com.quantx.auth;

import com.quantx.auth.dto.LoginRequest;
import com.quantx.auth.dto.LoginResponse;
import com.quantx.common.ApiException;
import com.quantx.common.ErrorCode;
import com.quantx.user.User;
import com.quantx.user.UserRepository;
import com.quantx.user.UserScope;
import com.quantx.user.UserScopeRepository;
import java.time.LocalDateTime;
import java.util.List;
import java.util.Optional;
import java.util.UUID;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

@Service
public class AuthService {

    private static final String LOGIN_FAILED_MESSAGE = "아이디 또는 비밀번호가 올바르지 않습니다";

    private final UserRepository userRepository;
    private final UserScopeRepository userScopeRepository;
    private final PasswordEncoder passwordEncoder;
    private final JwtProvider jwtProvider;
    private final String unknownUserPasswordHash;

    public AuthService(
            UserRepository userRepository,
            UserScopeRepository userScopeRepository,
            PasswordEncoder passwordEncoder,
            JwtProvider jwtProvider) {
        this.userRepository = userRepository;
        this.userScopeRepository = userScopeRepository;
        this.passwordEncoder = passwordEncoder;
        this.jwtProvider = jwtProvider;
        this.unknownUserPasswordHash = passwordEncoder.encode(UUID.randomUUID().toString());
    }

    @Transactional(readOnly = true)
    public LoginResponse login(LoginRequest request) {
        User user = authenticate(request);
        List<String> scopes = findActiveScopes(user);
        String accessToken =
                jwtProvider.createAccessToken(user.getUserId(), user.getName(), user.getRole().name(), scopes);

        var profile = new LoginResponse.UserProfile(user.getUserId(), user.getName(), user.getRole().name(), scopes);
        return new LoginResponse(accessToken, profile);
    }

    // 없는 아이디, 비활성 계정, 틀린 비밀번호를 같은 메시지로 거절해 계정 존재 여부를 숨긴다.
    // 없는 아이디도 BCrypt 비교를 한 번 돌려 응답 시간으로 존재 여부가 드러나지 않게 한다.
    private User authenticate(LoginRequest request) {
        Optional<User> foundUser = userRepository.findByUserId(request.userId());
        String passwordHash = foundUser.map(User::getPasswordHash).orElse(unknownUserPasswordHash);
        boolean isPasswordMatched = passwordEncoder.matches(request.password(), passwordHash);

        return foundUser
                .filter(user -> isPasswordMatched && user.isActive())
                .orElseThrow(() -> new ApiException(ErrorCode.UNAUTHORIZED, LOGIN_FAILED_MESSAGE));
    }

    private List<String> findActiveScopes(User user) {
        LocalDateTime now = LocalDateTime.now();
        return userScopeRepository.findByUserId(user.getId()).stream()
                .filter(userScope -> userScope.isActiveAt(now))
                .map(UserScope::getScope)
                .toList();
    }
}
