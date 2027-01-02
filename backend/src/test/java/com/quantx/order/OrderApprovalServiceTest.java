package com.quantx.order;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.mockito.BDDMockito.given;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.anyString;
import static org.mockito.Mockito.inOrder;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.verify;

import com.quantx.core.CoreOrderExpiredException;
import com.quantx.common.ApiException;
import com.quantx.common.ErrorCode;
import com.quantx.core.MockCoreOrderClient;
import com.quantx.core.dto.CoreOrderResponse;
import com.quantx.user.UserRepository;
import com.quantx.user.UserRole;
import java.util.Optional;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Test;
import org.mockito.InOrder;
import org.springframework.transaction.PlatformTransactionManager;
import org.springframework.transaction.support.TransactionTemplate;

class OrderApprovalServiceTest {

    private final MockCoreOrderClient mockCoreOrderClient = mock(MockCoreOrderClient.class);
    private final OrderApprovalRepository orderApprovalRepository = mock(OrderApprovalRepository.class);
    private final UserRepository userRepository = mock(UserRepository.class);
    private final PlatformTransactionManager transactionManager = mock(PlatformTransactionManager.class);
    private final OrderApprovalService service = new OrderApprovalService(
            mockCoreOrderClient, orderApprovalRepository, userRepository, new TransactionTemplate(transactionManager));

    private OrderApproval pendingApproval;

    @BeforeEach
    void setUp() {
        pendingApproval = new OrderApproval(
                "ord-1", null, "acc-001", "005930", "BUY", 1, 70_000, 70_000L, "senior_001", OrderStatus.PENDING);
        given(userRepository.existsByUserIdAndActiveTrueAndRole("senior_002", UserRole.SENIOR_MANAGER))
                .willReturn(true);
        given(orderApprovalRepository.existsByOrderId("ord-1")).willReturn(true);
        given(orderApprovalRepository.findByOrderId("ord-1")).willReturn(Optional.of(pendingApproval));
    }

    @Test
    @DisplayName("시한이 지나 Core가 만료시킨 주문을 승인하면 사내 기록도 만료로 맞추고 만료를 알린다")
    void 만료된_주문을_승인하면_사내_기록도_만료다() {
        // Given
        given(mockCoreOrderClient.approveOrder("ord-1", "senior_002")).willThrow(new CoreOrderExpiredException());

        // When, Then
        assertThatThrownBy(() -> service.approveOrder("senior_002", "ord-1", "승인"))
                .isInstanceOf(CoreOrderExpiredException.class);
        assertThat(pendingApproval.getStatus()).isEqualTo(OrderStatus.EXPIRED);
        assertThat(pendingApproval.getDecidedBy()).isNull();
    }

    @Test
    @DisplayName("시한이 지나 Core가 만료시킨 주문을 반려해도 사내 기록을 만료로 맞춘다")
    void 만료된_주문을_반려해도_사내_기록은_만료다() {
        // Given
        given(mockCoreOrderClient.rejectOrder("ord-1", "senior_002", "근거 부족"))
                .willThrow(new CoreOrderExpiredException());

        // When, Then
        assertThatThrownBy(() -> service.rejectOrder("senior_002", "ord-1", "근거 부족"))
                .isInstanceOf(CoreOrderExpiredException.class);
        assertThat(pendingApproval.getStatus()).isEqualTo(OrderStatus.EXPIRED);
    }

    @Test
    @DisplayName("Core가 모르는 상태 코드를 주면 서버 오류가 아니라 Core 상태를 알 수 없다고 알리고 기록은 그대로 둔다")
    void 모르는_상태_코드는_CORE_UNKNOWN_STATUS다() {
        // Given
        CoreOrderResponse partiallyExecuted = new CoreOrderResponse(
                "ord-1", "acc-001", "005930", "BUY", 1, 70_000, 70_000L, "PARTIALLY_EXECUTED");
        given(mockCoreOrderClient.approveOrder("ord-1", "senior_002")).willReturn(partiallyExecuted);

        // When, Then
        assertThatThrownBy(() -> service.approveOrder("senior_002", "ord-1", "승인"))
                .extracting(e -> ((ApiException) e).getErrorCode())
                .isEqualTo(ErrorCode.CORE_UNKNOWN_STATUS);
        assertThat(pendingApproval.getStatus()).isEqualTo(OrderStatus.PENDING);
    }

    @Test
    @DisplayName("Core 승인이 끝난 뒤에만 사내 기록을 고칠 트랜잭션을 연다")
    void Core_호출이_끝난_뒤에_트랜잭션을_연다() {
        // Given
        CoreOrderResponse executed = new CoreOrderResponse(
                "ord-1", "acc-001", "005930", "BUY", 1, 70_000, 70_000L, "EXECUTED");
        given(mockCoreOrderClient.approveOrder("ord-1", "senior_002")).willReturn(executed);

        // When
        service.approveOrder("senior_002", "ord-1", "승인");

        // Then
        InOrder callOrder = inOrder(mockCoreOrderClient, transactionManager);
        callOrder.verify(mockCoreOrderClient).approveOrder("ord-1", "senior_002");
        callOrder.verify(transactionManager).getTransaction(any());
        assertThat(pendingApproval.getStatus()).isEqualTo(OrderStatus.EXECUTED);
        assertThat(pendingApproval.getDecidedBy()).isEqualTo("senior_002");
    }

    @Test
    @DisplayName("사내 결재 건이 없으면 Core에 승인을 보내지 않는다")
    void 사내_결재_건이_없으면_Core를_부르지_않는다() {
        // Given
        given(orderApprovalRepository.existsByOrderId("ord-x")).willReturn(false);

        // When, Then
        assertThatThrownBy(() -> service.approveOrder("senior_002", "ord-x", "승인"))
                .extracting(e -> ((ApiException) e).getErrorCode())
                .isEqualTo(ErrorCode.NOT_FOUND);
        verify(mockCoreOrderClient, never()).approveOrder(anyString(), anyString());
    }

    @Test
    @DisplayName("사내 결재 건이 없으면 Core에 반려를 보내지 않는다")
    void 사내_결재_건이_없으면_Core에_반려를_보내지_않는다() {
        // Given
        given(orderApprovalRepository.existsByOrderId("ord-x")).willReturn(false);

        // When, Then
        assertThatThrownBy(() -> service.rejectOrder("senior_002", "ord-x", "근거 부족"))
                .extracting(e -> ((ApiException) e).getErrorCode())
                .isEqualTo(ErrorCode.NOT_FOUND);
        verify(mockCoreOrderClient, never()).rejectOrder(anyString(), anyString(), anyString());
    }
}
