package com.quantx.core;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.springframework.test.web.client.match.MockRestRequestMatchers.content;
import static org.springframework.test.web.client.match.MockRestRequestMatchers.header;
import static org.springframework.test.web.client.match.MockRestRequestMatchers.method;
import static org.springframework.test.web.client.match.MockRestRequestMatchers.requestTo;
import static org.springframework.test.web.client.response.MockRestResponseCreators.withStatus;
import static org.springframework.test.web.client.response.MockRestResponseCreators.withSuccess;

import com.quantx.common.ApiException;
import com.quantx.common.ErrorCode;
import com.quantx.core.dto.CoreOrderResponse;
import com.quantx.core.dto.CoreOrderSubmitRequest;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Test;
import org.springframework.http.HttpMethod;
import org.springframework.http.HttpStatus;
import org.springframework.http.MediaType;
import org.springframework.test.web.client.MockRestServiceServer;
import org.springframework.web.client.RestClient;

class MockCoreOrderClientTest {

    private static final String PENDING_ORDER_JSON = """
            {"orderId":"ord-1","accountId":"acc-001","ticker":"005930","side":"BUY",
             "quantity":10,"price":70000,"estimatedAmountKrw":700000,"status":"PENDING","isDuplicate":false}
            """;

    private MockRestServiceServer mockCoreServer;
    private MockCoreOrderClient client;

    @BeforeEach
    void setUp() {
        RestClient.Builder builder = RestClient.builder().baseUrl("http://mock-core");
        mockCoreServer = MockRestServiceServer.bindTo(builder).build();
        client = new MockCoreOrderClient(builder.build());
    }

    @Test
    @DisplayName("주문 접수는 멱등성 키를 붙여 보내고 Mock Core의 주문을 돌려준다")
    void 주문_접수는_멱등성_키를_붙여_보낸다() {
        // Given
        mockCoreServer.expect(requestTo("http://mock-core/core/orders"))
                .andExpect(method(HttpMethod.POST))
                .andExpect(header("X-Idempotency-Key", "idem-1"))
                .andExpect(content().json("{\"accountId\":\"acc-001\",\"submittedBy\":\"senior_001\"}"))
                .andRespond(withSuccess(PENDING_ORDER_JSON, MediaType.APPLICATION_JSON));
        CoreOrderSubmitRequest request =
                new CoreOrderSubmitRequest("acc-001", "005930", "BUY", 10, 70_000, "senior_001", null);

        // When
        CoreOrderResponse order = client.submitOrder(request, "idem-1");

        // Then
        assertThat(order.orderId()).isEqualTo("ord-1");
        assertThat(order.status()).isEqualTo("PENDING");
        mockCoreServer.verify();
    }

    @Test
    @DisplayName("Mock Core가 409로 거절하면 거절 사유 코드를 담아 CORE_ORDER_REJECTED로 바꾼다")
    void 거절_사유를_그대로_전달한다() {
        // Given
        mockCoreServer.expect(requestTo("http://mock-core/core/orders/ord-1/approve"))
                .andRespond(withStatus(HttpStatus.CONFLICT)
                        .contentType(MediaType.APPLICATION_JSON)
                        .body("{\"detail\":{\"error\":\"INVALID_TRANSITION\",\"fromStatus\":\"EXECUTED\"}}"));

        // When, Then
        assertThatThrownBy(() -> client.approveOrder("ord-1", "senior_001"))
                .isInstanceOf(ApiException.class)
                .hasMessageContaining("INVALID_TRANSITION")
                .extracting(e -> ((ApiException) e).getErrorCode())
                .isEqualTo(ErrorCode.CORE_ORDER_REJECTED);
    }

    @Test
    @DisplayName("시한이 지나 만료된 주문을 결재하면 다른 거절과 구분해 만료로 알린다")
    void 만료된_주문의_결재는_만료로_알린다() {
        // Given
        mockCoreServer.expect(requestTo("http://mock-core/core/orders/ord-1/approve"))
                .andRespond(withStatus(HttpStatus.CONFLICT)
                        .contentType(MediaType.APPLICATION_JSON)
                        .body("{\"detail\":{\"error\":\"INVALID_TRANSITION\",\"fromStatus\":\"EXPIRED\"}}"));

        // When, Then
        assertThatThrownBy(() -> client.approveOrder("ord-1", "senior_001"))
                .isInstanceOf(CoreOrderExpiredException.class)
                .extracting(e -> ((ApiException) e).getErrorCode())
                .isEqualTo(ErrorCode.ORDER_EXPIRED);
    }

    @Test
    @DisplayName("Mock Core에 없는 주문이면 NOT_FOUND로 바꾼다")
    void 없는_주문은_NOT_FOUND다() {
        // Given
        mockCoreServer.expect(requestTo("http://mock-core/core/orders/ord-x/reject"))
                .andRespond(withStatus(HttpStatus.NOT_FOUND));

        // When, Then
        assertThatThrownBy(() -> client.rejectOrder("ord-x", "senior_001", "근거 부족"))
                .extracting(e -> ((ApiException) e).getErrorCode())
                .isEqualTo(ErrorCode.NOT_FOUND);
    }

    @Test
    @DisplayName("접수 때 Core가 404를 주면 주문이 아니라 계좌를 찾지 못했다고 알린다")
    void 접수_때_404는_계좌_문구다() {
        // Given
        mockCoreServer.expect(requestTo("http://mock-core/core/orders"))
                .andRespond(withStatus(HttpStatus.NOT_FOUND));
        CoreOrderSubmitRequest request =
                new CoreOrderSubmitRequest("acc-x", "005930", "BUY", 10, 70_000, "senior_001", null);

        // When, Then
        assertThatThrownBy(() -> client.submitOrder(request, "idem-1"))
                .hasMessage("계좌를 찾지 못했습니다")
                .extracting(e -> ((ApiException) e).getErrorCode())
                .isEqualTo(ErrorCode.NOT_FOUND);
    }

    @Test
    @DisplayName("시스템 키가 틀려 403이 오면 사용자에게는 주문 시스템 오류로 알린다")
    void 키_설정이_틀리면_CORE_UNAVAILABLE이다() {
        // Given
        mockCoreServer.expect(requestTo("http://mock-core/core/orders/ord-1/approve"))
                .andRespond(withStatus(HttpStatus.FORBIDDEN));

        // When, Then
        assertThatThrownBy(() -> client.approveOrder("ord-1", "senior_001"))
                .extracting(e -> ((ApiException) e).getErrorCode())
                .isEqualTo(ErrorCode.CORE_UNAVAILABLE);
    }

    @Test
    @DisplayName("주문 조회는 GET으로 Core의 현재 상태를 읽어 온다")
    void 주문_조회는_Core의_현재_상태를_읽는다() {
        // Given
        mockCoreServer.expect(requestTo("http://mock-core/core/orders/ord-1"))
                .andExpect(method(HttpMethod.GET))
                .andRespond(withSuccess(PENDING_ORDER_JSON, MediaType.APPLICATION_JSON));

        // When
        CoreOrderResponse order = client.readOrder("ord-1");

        // Then
        assertThat(order.status()).isEqualTo("PENDING");
        mockCoreServer.verify();
    }

    @Test
    @DisplayName("조회할 주문이 Core에 없으면 NOT_FOUND로 알린다")
    void 조회할_주문이_없으면_NOT_FOUND다() {
        // Given
        mockCoreServer.expect(requestTo("http://mock-core/core/orders/ord-x"))
                .andRespond(withStatus(HttpStatus.NOT_FOUND));

        // When, Then
        assertThatThrownBy(() -> client.readOrder("ord-x"))
                .hasMessage("주문을 찾지 못했습니다")
                .extracting(e -> ((ApiException) e).getErrorCode())
                .isEqualTo(ErrorCode.NOT_FOUND);
    }
}
