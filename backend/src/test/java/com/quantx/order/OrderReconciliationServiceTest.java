package com.quantx.order;

import static org.mockito.ArgumentMatchers.anyString;
import static org.mockito.ArgumentMatchers.eq;
import static org.mockito.BDDMockito.given;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.verify;

import com.quantx.common.ApiException;
import com.quantx.common.ErrorCode;
import com.quantx.core.MockCoreOrderClient;
import com.quantx.core.dto.CoreOrderResponse;
import java.util.List;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Test;
import org.springframework.transaction.PlatformTransactionManager;
import org.springframework.transaction.support.TransactionTemplate;

class OrderReconciliationServiceTest {

    private final MockCoreOrderClient mockCoreOrderClient = mock(MockCoreOrderClient.class);
    private final OrderApprovalRepository orderApprovalRepository = mock(OrderApprovalRepository.class);
    private final OrderReconciliationService service = new OrderReconciliationService(
            mockCoreOrderClient,
            orderApprovalRepository,
            new TransactionTemplate(mock(PlatformTransactionManager.class)));

    @Test
    @DisplayName("Core는 만료인데 사내 기록이 결재 대기면 사내 기록을 만료로 맞춘다")
    void Core가_만료면_사내_기록도_만료다() {
        // Given
        givenPendingApproval("ord-1");
        givenCoreStatus("ord-1", "EXPIRED");

        // When
        service.reconcilePendingApprovals();

        // Then
        verify(orderApprovalRepository).updatePendingStatus("ord-1", "EXPIRED");
    }

    @Test
    @DisplayName("Core에서 체결됐는데 사내 기록 저장이 빠졌으면 사내 기록을 체결로 맞춘다")
    void Core가_체결이면_사내_기록도_체결이다() {
        // Given
        givenPendingApproval("ord-1");
        givenCoreStatus("ord-1", "EXECUTED");

        // When
        service.reconcilePendingApprovals();

        // Then
        verify(orderApprovalRepository).updatePendingStatus("ord-1", "EXECUTED");
    }

    @Test
    @DisplayName("Core도 아직 결재 대기면 사내 기록을 바꾸지 않는다")
    void Core도_대기면_그대로다() {
        // Given
        givenPendingApproval("ord-1");
        givenCoreStatus("ord-1", "PENDING");

        // When
        service.reconcilePendingApprovals();

        // Then
        verify(orderApprovalRepository, never()).updatePendingStatus(anyString(), anyString());
    }

    @Test
    @DisplayName("Core가 모르는 상태 코드를 주면 추측해서 고치지 않고 결재 대기로 둔다")
    void 모르는_상태_코드면_그대로다() {
        // Given
        givenPendingApproval("ord-1");
        givenCoreStatus("ord-1", "PARTIALLY_EXECUTED");

        // When
        service.reconcilePendingApprovals();

        // Then
        verify(orderApprovalRepository, never()).updatePendingStatus(anyString(), anyString());
    }

    @Test
    @DisplayName("한 건의 Core 조회가 실패해도 나머지 주문은 계속 맞춘다")
    void 한_건이_실패해도_나머지는_맞춘다() {
        // Given
        OrderApproval missingOnCore = pendingApproval("ord-x");
        OrderApproval expiredOnCore = pendingApproval("ord-2");
        given(orderApprovalRepository.findByStatusCode("PENDING")).willReturn(List.of(missingOnCore, expiredOnCore));
        given(mockCoreOrderClient.readOrder("ord-x"))
                .willThrow(new ApiException(ErrorCode.NOT_FOUND, "주문을 찾지 못했습니다"));
        givenCoreStatus("ord-2", "EXPIRED");

        // When
        service.reconcilePendingApprovals();

        // Then
        verify(orderApprovalRepository, never()).updatePendingStatus(eq("ord-x"), anyString());
        verify(orderApprovalRepository).updatePendingStatus("ord-2", "EXPIRED");
    }

    private void givenPendingApproval(String orderId) {
        given(orderApprovalRepository.findByStatusCode("PENDING")).willReturn(List.of(pendingApproval(orderId)));
    }

    private void givenCoreStatus(String orderId, String coreStatusCode) {
        given(mockCoreOrderClient.readOrder(orderId)).willReturn(new CoreOrderResponse(
                orderId, "acc-001", "005930", "BUY", 1, 70_000, 70_000L, coreStatusCode));
    }

    private static OrderApproval pendingApproval(String orderId) {
        return new OrderApproval(
                orderId, null, "acc-001", "005930", "BUY", 1, 70_000, 70_000L, "senior_001", OrderStatus.PENDING);
    }
}
