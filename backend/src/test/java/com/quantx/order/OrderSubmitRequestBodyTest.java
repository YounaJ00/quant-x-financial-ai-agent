package com.quantx.order;

import static org.mockito.ArgumentMatchers.any;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.verify;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

import com.quantx.common.GlobalExceptionHandler;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Test;
import org.springframework.http.MediaType;
import org.springframework.test.web.servlet.MockMvc;
import org.springframework.test.web.servlet.setup.MockMvcBuilders;

// 본문을 읽는 단계만 보므로 DB와 인증 없이 컨트롤러와 예외 처리기만 붙인다.
class OrderSubmitRequestBodyTest {

    private final OrderApprovalService orderApprovalService = mock(OrderApprovalService.class);
    private final MockMvc mockMvc = MockMvcBuilders.standaloneSetup(new OrderController(orderApprovalService))
            .setControllerAdvice(new GlobalExceptionHandler())
            .build();

    @Test
    @DisplayName("side가 BUY·SELL이 아니면 500이 아니라 400으로 거절하고 서비스까지 가지 않는다")
    void 모르는_side는_400이다() throws Exception {
        // Given
        String body = """
                {"accountId":"acc-001","ticker":"005930","side":"HOLD","quantity":10,"price":70000}
                """;

        // When, Then
        mockMvc.perform(post("/api/orders").contentType(MediaType.APPLICATION_JSON).content(body))
                .andExpect(status().isBadRequest())
                .andExpect(jsonPath("$.error.code").value("VALIDATION_ERROR"));
        verify(orderApprovalService, never()).submitOrder(any(), any());
    }

    @Test
    @DisplayName("JSON이 깨져 있어도 400으로 거절한다")
    void 깨진_JSON은_400이다() throws Exception {
        // When, Then
        mockMvc.perform(post("/api/orders").contentType(MediaType.APPLICATION_JSON).content("{\"side\":"))
                .andExpect(status().isBadRequest());
    }
}
