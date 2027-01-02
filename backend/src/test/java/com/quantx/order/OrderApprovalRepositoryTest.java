package com.quantx.order;

import static org.assertj.core.api.Assertions.assertThat;

import jakarta.persistence.EntityManager;
import java.util.UUID;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.transaction.annotation.Transactional;

@SpringBootTest
@Transactional
class OrderApprovalRepositoryTest {

    @Autowired
    OrderApprovalRepository orderApprovalRepository;

    @Autowired
    EntityManager entityManager;

    @Test
    @DisplayName("저장할 때도 결재 대기인 주문은 Core 상태로 맞춘다")
    void 결재_대기인_주문은_Core_상태를_저장한다() {
        // Given
        OrderApproval approval = savePendingApproval();

        // When
        int updatedCount = orderApprovalRepository.updatePendingStatus(approval.getOrderId(), "EXPIRED");

        // Then
        entityManager.clear();
        assertThat(updatedCount).isEqualTo(1);
        assertThat(orderApprovalRepository.findByOrderId(approval.getOrderId()).orElseThrow().getStatus())
                .isEqualTo(OrderStatus.EXPIRED);
    }

    @Test
    @DisplayName("대사가 저장하기 전에 사람이 결재하면 결재 결과와 의견을 보존한다")
    void 먼저_저장된_결재는_덮어쓰지_않는다() {
        // Given
        OrderApproval approval = savePendingApproval();
        String orderId = approval.getOrderId();
        approval.recordDecision(OrderStatus.REJECTED, "senior_002", "근거 부족");
        entityManager.flush();
        entityManager.clear();

        // When
        int updatedCount = orderApprovalRepository.updatePendingStatus(orderId, "EXPIRED");

        // Then
        assertThat(updatedCount).isZero();
        OrderApproval savedApproval = orderApprovalRepository.findByOrderId(orderId).orElseThrow();
        assertThat(savedApproval.getStatus()).isEqualTo(OrderStatus.REJECTED);
        assertThat(savedApproval.getDecidedBy()).isEqualTo("senior_002");
        assertThat(savedApproval.getDecisionComment()).isEqualTo("근거 부족");
    }

    private OrderApproval savePendingApproval() {
        return orderApprovalRepository.saveAndFlush(new OrderApproval(
                "ord-" + UUID.randomUUID(), null, "acc-001", "005930", "BUY", 1, 70_000, 70_000L,
                "senior_001", OrderStatus.PENDING));
    }
}
