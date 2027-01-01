package com.quantx.core;

import java.time.Duration;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.http.client.SimpleClientHttpRequestFactory;
import org.springframework.web.client.RestClient;

// 시스템 키는 이 서버에만 둔다. AI 서버에는 조회 키만 있어서 같은 주문 API를 불러도 403이 난다.
@Configuration
public class MockCoreClientConfig {

    @Bean
    public RestClient mockCoreRestClient(
            @Value("${quantx.mock-core.base-url}") String baseUrl,
            @Value("${quantx.mock-core.system-key}") String systemKey,
            @Value("${quantx.mock-core.timeout-seconds}") long timeoutSeconds) {
        SimpleClientHttpRequestFactory requestFactory = new SimpleClientHttpRequestFactory();
        requestFactory.setConnectTimeout(Duration.ofSeconds(timeoutSeconds));
        requestFactory.setReadTimeout(Duration.ofSeconds(timeoutSeconds));
        return RestClient.builder()
                .baseUrl(baseUrl)
                .requestFactory(requestFactory)
                .defaultHeader("X-System-Key", systemKey)
                .build();
    }
}
