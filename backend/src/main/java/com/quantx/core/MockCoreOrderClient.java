package com.quantx.core;

import com.quantx.common.ApiException;
import com.quantx.common.ErrorCode;
import com.quantx.core.dto.CoreConflictResponse;
import com.quantx.core.dto.CoreOrderResponse;
import com.quantx.core.dto.CoreOrderSubmitRequest;
import java.util.Map;
import java.util.function.Supplier;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.http.HttpStatus;
import org.springframework.stereotype.Component;
import org.springframework.web.client.RestClient;
import org.springframework.web.client.RestClientException;
import org.springframework.web.client.RestClientResponseException;

/**
 * 결재를 마친 주문만 Mock Core에 반영하는 클라이언트다.
 * 접수·승인·반려와 대사용 주문 조회만 열어 두고, 사용자 요청을 그대로 넘기는 통로로 쓰지 않는다.
 */
@Slf4j
@Component
@RequiredArgsConstructor
public class MockCoreOrderClient {

    private static final String ORDER_NOT_FOUND_MESSAGE = "주문을 찾지 못했습니다";
    private static final String EXPIRED_STATUS = "EXPIRED";

    private final RestClient mockCoreRestClient;

    public CoreOrderResponse submitOrder(CoreOrderSubmitRequest request, String idempotencyKey) {
        // 접수 때 Core가 404를 주는 경우는 없는 계좌뿐이다.
        return callMockCore("계좌를 찾지 못했습니다", () -> mockCoreRestClient.post()
                .uri("/core/orders")
                .header("X-Idempotency-Key", idempotencyKey)
                .body(request)
                .retrieve()
                .body(CoreOrderResponse.class));
    }

    public CoreOrderResponse approveOrder(String orderId, String decidedBy) {
        return callMockCore(ORDER_NOT_FOUND_MESSAGE, () -> mockCoreRestClient.post()
                .uri("/core/orders/{orderId}/approve", orderId)
                .body(Map.of("decidedBy", decidedBy))
                .retrieve()
                .body(CoreOrderResponse.class));
    }

    public CoreOrderResponse rejectOrder(String orderId, String decidedBy, String reason) {
        return callMockCore(ORDER_NOT_FOUND_MESSAGE, () -> mockCoreRestClient.post()
                .uri("/core/orders/{orderId}/reject", orderId)
                .body(Map.of("decidedBy", decidedBy, "reason", reason))
                .retrieve()
                .body(CoreOrderResponse.class));
    }

    public CoreOrderResponse readOrder(String orderId) {
        return callMockCore(ORDER_NOT_FOUND_MESSAGE, () -> mockCoreRestClient.get()
                .uri("/core/orders/{orderId}", orderId)
                .retrieve()
                .body(CoreOrderResponse.class));
    }

    private CoreOrderResponse callMockCore(String notFoundMessage, Supplier<CoreOrderResponse> call) {
        try {
            return call.get();
        } catch (RestClientResponseException e) {
            throw toApiException(e, notFoundMessage);
        } catch (RestClientException e) {
            log.error("Mock Core 호출 실패", e);
            throw new ApiException(ErrorCode.CORE_UNAVAILABLE, "주문 시스템에 연결하지 못했습니다");
        }
    }

    private ApiException toApiException(RestClientResponseException e, String notFoundMessage) {
        HttpStatus status = HttpStatus.resolve(e.getStatusCode().value());
        if (status == HttpStatus.CONFLICT) {
            // 한도 초과, 잔고 부족, 끝난 주문 재결재 같은 거절 사유 코드를 그대로 보여 준다.
            CoreConflictResponse conflict = e.getResponseBodyAs(CoreConflictResponse.class);
            if (isExpiredOrder(conflict)) {
                return new CoreOrderExpiredException();
            }
            String reason = conflict == null || conflict.detail() == null ? "UNKNOWN" : conflict.detail().error();
            return new ApiException(ErrorCode.CORE_ORDER_REJECTED, "주문 시스템이 거절했습니다: " + reason);
        }
        if (status == HttpStatus.NOT_FOUND) {
            return new ApiException(ErrorCode.NOT_FOUND, notFoundMessage);
        }
        if (status == HttpStatus.UNAUTHORIZED || status == HttpStatus.FORBIDDEN) {
            log.error("Mock Core 인증 실패. MOCK_CORE_SYSTEM_KEY 설정을 확인해야 합니다");
        } else {
            log.error("Mock Core 오류 응답 status={}", e.getStatusCode().value());
        }
        return new ApiException(ErrorCode.CORE_UNAVAILABLE, "주문 시스템 오류");
    }

    private static boolean isExpiredOrder(CoreConflictResponse conflict) {
        return conflict != null
                && conflict.detail() != null
                && EXPIRED_STATUS.equals(conflict.detail().fromStatus());
    }
}
