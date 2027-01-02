package com.quantx.order;

import static org.assertj.core.api.Assertions.assertThat;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.anyString;
import static org.mockito.ArgumentMatchers.eq;
import static org.mockito.BDDMockito.given;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.verify;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

import com.quantx.auth.JwtProvider;
import com.quantx.common.ApiException;
import com.quantx.common.ErrorCode;
import com.quantx.core.CoreOrderExpiredException;
import com.quantx.core.MockCoreOrderClient;
import com.quantx.core.dto.CoreOrderResponse;
import com.quantx.core.dto.CoreOrderSubmitRequest;
import jakarta.persistence.EntityManager;
import java.util.List;
import java.util.UUID;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.boot.webmvc.test.autoconfigure.AutoConfigureMockMvc;
import org.springframework.http.MediaType;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.test.context.bean.override.mockito.MockitoBean;
import org.springframework.test.web.servlet.MockMvc;
import org.springframework.test.web.servlet.ResultActions;
import org.springframework.transaction.annotation.Propagation;
import org.springframework.transaction.annotation.Transactional;

// seed.sql의 senior_001(SENIOR_MANAGER)과 analyst_001(JUNIOR_ANALYST)을 쓴다.
@SpringBootTest
@AutoConfigureMockMvc
@Transactional
class OrderControllerTest {

    private static final String SUBMIT_BODY = """
            {"accountId":"acc-001","ticker":"005930","side":"BUY","quantity":10,"price":70000}
            """;

    @Autowired
    MockMvc mockMvc;

    @Autowired
    JwtProvider jwtProvider;

    @Autowired
    OrderApprovalRepository orderApprovalRepository;

    @Autowired
    JdbcTemplate jdbcTemplate;

    @Autowired
    EntityManager entityManager;

    @MockitoBean
    MockCoreOrderClient mockCoreOrderClient;

    @Test
    @DisplayName("주니어 애널리스트는 주문을 낼 수 없다")
    void 주니어는_주문을_낼_수_없다() throws Exception {
        // Given
        String juniorToken = tokenOf("analyst_001", "JUNIOR_ANALYST");

        // When
        ResultActions result = submitOrder(juniorToken);

        // Then
        result.andExpect(status().isForbidden());
        verify(mockCoreOrderClient, never()).submitOrder(any(), anyString());
    }

    @Test
    @DisplayName("토큰 없이 주문을 내면 401이다")
    void 토큰_없이_주문하면_401이다() throws Exception {
        // When
        ResultActions result = mockMvc.perform(
                post("/api/orders").contentType(MediaType.APPLICATION_JSON).content(SUBMIT_BODY));

        // Then
        result.andExpect(status().isUnauthorized());
    }

    @Test
    @DisplayName("시니어 매니저가 주문을 내면 서버가 만든 멱등성 키로 Core에 접수하고 결재 대기로 기록한다")
    void 시니어가_주문을_내면_결재_대기로_기록한다() throws Exception {
        // Given
        String orderId = newOrderId();
        given(mockCoreOrderClient.submitOrder(any(CoreOrderSubmitRequest.class), anyString()))
                .willReturn(coreOrder(orderId, "PENDING"));

        // When
        ResultActions result = submitOrder(seniorToken());

        // Then
        result.andExpect(status().isCreated()).andExpect(jsonPath("$.data.status").value("PENDING"));
        verify(mockCoreOrderClient).submitOrder(
                eq(new CoreOrderSubmitRequest("acc-001", "005930", "BUY", 10, 70_000, "senior_001", null)),
                anyString());
        assertThat(findSavedApproval(orderId).getStatus()).isEqualTo(OrderStatus.PENDING);
    }

    @Test
    @DisplayName("시니어 매니저가 승인하면 Core 체결 결과와 결재자·의견을 기록한다")
    void 승인하면_결재자와_의견을_기록한다() throws Exception {
        // Given
        String orderId = savePendingOrder();
        given(mockCoreOrderClient.approveOrder(orderId, "senior_001")).willReturn(coreOrder(orderId, "EXECUTED"));

        // When
        ResultActions result = decide(orderId, "approve", "{\"comment\":\"근거 확인\"}");

        // Then
        result.andExpect(status().isOk())
                .andExpect(jsonPath("$.data.status").value("EXECUTED"))
                .andExpect(jsonPath("$.data.decidedBy").value("senior_001"))
                .andExpect(jsonPath("$.data.decisionComment").value("근거 확인"));
        OrderApproval savedApproval = findSavedApproval(orderId);
        assertThat(savedApproval.getStatus()).isEqualTo(OrderStatus.EXECUTED);
        assertThat(savedApproval.getDecidedBy()).isEqualTo("senior_001");
        assertThat(savedApproval.getDecisionComment()).isEqualTo("근거 확인");
    }

    @Test
    @DisplayName("반려 사유 없이 반려하면 Core를 부르지 않고 400이다")
    void 사유_없는_반려는_400이다() throws Exception {
        // Given
        String orderId = savePendingOrder();

        // When
        ResultActions result = decide(orderId, "reject", "{\"reason\":\"\"}");

        // Then
        result.andExpect(status().isBadRequest());
        verify(mockCoreOrderClient, never()).rejectOrder(anyString(), anyString(), anyString());
    }

    @Test
    @DisplayName("Core가 주문을 거절하면 거절 사유를 담아 409로 돌려준다")
    void Core가_거절하면_409다() throws Exception {
        // Given
        String orderId = savePendingOrder();
        given(mockCoreOrderClient.approveOrder(orderId, "senior_001"))
                .willThrow(new ApiException(ErrorCode.CORE_ORDER_REJECTED, "주문 시스템이 거절했습니다: INVALID_TRANSITION"));

        // When
        ResultActions result = decide(orderId, "approve", "{}");

        // Then
        result.andExpect(status().isConflict())
                .andExpect(jsonPath("$.error.code").value("CORE_ORDER_REJECTED"))
                .andExpect(jsonPath("$.error.message").value("주문 시스템이 거절했습니다: INVALID_TRANSITION"));
    }

    @Test
    @Transactional(propagation = Propagation.NOT_SUPPORTED)
    @DisplayName("만료된 주문을 승인하면 409를 응답해도 만료 상태는 커밋한다")
    void 만료_응답_뒤에도_만료_상태가_저장된다() throws Exception {
        // Given
        String orderId = savePendingOrder();
        try {
            given(mockCoreOrderClient.approveOrder(orderId, "senior_001"))
                    .willThrow(new CoreOrderExpiredException());

            // When
            ResultActions result = decide(orderId, "approve", "{}");

            // Then
            result.andExpect(status().isConflict()).andExpect(jsonPath("$.error.code").value("ORDER_EXPIRED"));
            assertThat(orderApprovalRepository.findByOrderId(orderId).orElseThrow().getStatus())
                    .isEqualTo(OrderStatus.EXPIRED);
        } finally {
            jdbcTemplate.update("DELETE FROM order_approval WHERE order_id = ?", orderId);
        }
    }

    @Test
    @DisplayName("토큰을 받은 뒤 역할이 바뀌면 남은 토큰으로도 승인할 수 없다")
    void 역할이_바뀌면_기존_토큰으로_승인할_수_없다() throws Exception {
        // Given
        String orderId = savePendingOrder();
        String issuedToken = seniorToken();
        jdbcTemplate.update("UPDATE users SET role = 'JUNIOR_ANALYST' WHERE user_id = 'senior_001'");

        // When
        ResultActions result = mockMvc.perform(post("/api/orders/{orderId}/approve", orderId)
                .header("Authorization", "Bearer " + issuedToken)
                .contentType(MediaType.APPLICATION_JSON)
                .content("{}"));

        // Then
        result.andExpect(status().isForbidden());
        verify(mockCoreOrderClient, never()).approveOrder(anyString(), anyString());
    }

    @Test
    @DisplayName("결재 기록에 없는 주문은 승인할 수 없다")
    void 없는_주문은_404다() throws Exception {
        // When
        ResultActions result = decide("ord-unknown", "approve", "{}");

        // Then
        result.andExpect(status().isNotFound());
    }

    private ResultActions submitOrder(String token) throws Exception {
        return mockMvc.perform(post("/api/orders")
                .header("Authorization", "Bearer " + token)
                .contentType(MediaType.APPLICATION_JSON)
                .content(SUBMIT_BODY));
    }

    private ResultActions decide(String orderId, String decision, String body) throws Exception {
        return mockMvc.perform(post("/api/orders/{orderId}/{decision}", orderId, decision)
                .header("Authorization", "Bearer " + seniorToken())
                .contentType(MediaType.APPLICATION_JSON)
                .content(body));
    }

    private String savePendingOrder() {
        String orderId = newOrderId();
        orderApprovalRepository.save(new OrderApproval(
                orderId, null, "acc-001", "005930", "BUY", 10, 70_000, 700_000L, "senior_001", OrderStatus.PENDING));
        return orderId;
    }

    // 응답만 보면 영속성 컨텍스트에 남은 엔티티를 읽을 수 있어 DB에 실제로 반영됐는지 알 수 없다.
    // 반영한 뒤 컨텍스트를 비우고 다시 읽는다.
    private OrderApproval findSavedApproval(String orderId) {
        entityManager.flush();
        entityManager.clear();
        return orderApprovalRepository.findByOrderId(orderId).orElseThrow();
    }

    private String seniorToken() {
        return tokenOf("senior_001", "SENIOR_MANAGER");
    }

    private String tokenOf(String userId, String role) {
        return jwtProvider.createAccessToken(userId, userId, role, List.of());
    }

    private static String newOrderId() {
        return "ord-" + UUID.randomUUID();
    }

    private static CoreOrderResponse coreOrder(String orderId, String status) {
        return new CoreOrderResponse(orderId, "acc-001", "005930", "BUY", 10, 70_000, 700_000L, status);
    }
}
