package com.quantx.order;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;

import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Test;
import org.springframework.test.util.ReflectionTestUtils;

class OrderStatusTest {

    @Test
    @DisplayName("Mock Core가 주는 알려진 상태 코드는 같은 이름의 상태로 읽는다")
    void 알려진_상태_코드를_읽는다() {
        // Given
        String code = "EXECUTED";

        // When
        OrderStatus status = OrderStatus.fromCode(code);

        // Then
        assertThat(status).isEqualTo(OrderStatus.EXECUTED);
    }

    @Test
    @DisplayName("모르는 상태 코드나 null은 UNKNOWN으로 읽는다")
    void 모르는_상태_코드는_UNKNOWN이다() {
        // Given
        String newCode = "PARTIALLY_EXECUTED";

        // When
        OrderStatus unknownStatus = OrderStatus.fromCode(newCode);
        OrderStatus nullStatus = OrderStatus.fromCode(null);

        // Then
        assertThat(unknownStatus).isEqualTo(OrderStatus.UNKNOWN);
        assertThat(nullStatus).isEqualTo(OrderStatus.UNKNOWN);
    }

    @Test
    @DisplayName("UNKNOWN 상태는 결재 기록에 새로 저장할 수 없다")
    void UNKNOWN_상태는_저장할_수_없다() {
        // Given
        OrderApproval approval = new OrderApproval(
                "ord-1", null, "acc-001", "005930", "BUY", 1, 70_000, 70_000L, "senior_001", OrderStatus.PENDING);

        // When, Then
        assertThatThrownBy(() -> approval.recordDecision(OrderStatus.UNKNOWN, "senior_001", null))
                .isInstanceOf(IllegalArgumentException.class);
    }

    @Test
    @DisplayName("모르는 상태 코드로 저장된 기록을 읽어도 원래 코드는 바뀌지 않는다")
    void 모르는_코드를_읽어도_원래_코드를_보존한다() {
        // Given
        OrderApproval approval = new OrderApproval(
                "ord-2", null, "acc-001", "005930", "BUY", 1, 70_000, 70_000L, "senior_001", OrderStatus.PENDING);
        ReflectionTestUtils.setField(approval, "statusCode", "PARTIALLY_EXECUTED");

        // When
        OrderStatus status = approval.getStatus();

        // Then
        assertThat(status).isEqualTo(OrderStatus.UNKNOWN);
        assertThat(approval.getStatusCode()).isEqualTo("PARTIALLY_EXECUTED");
    }
}
