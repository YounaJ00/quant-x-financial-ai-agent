package com.quantx.order;

import com.quantx.common.ApiException;
import com.quantx.core.MockCoreOrderClient;
import com.quantx.core.dto.CoreOrderResponse;
import java.util.List;
import java.util.Optional;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.scheduling.annotation.Scheduled;
import org.springframework.stereotype.Service;
import org.springframework.transaction.support.TransactionTemplate;

/**
 * 결재 대기로 남은 사내 기록을 원본인 Core의 상태에 맞춘다.
 * 결재 시한이 지나 Core가 만료시킨 주문, Core는 체결했는데 사내 저장이 실패한 주문이 대상이다.
 */
@Slf4j
@Service
@RequiredArgsConstructor
public class OrderReconciliationService {

    private final MockCoreOrderClient mockCoreOrderClient;
    private final OrderApprovalRepository orderApprovalRepository;
    private final TransactionTemplate transactionTemplate;

    // Core를 부르는 동안 DB 연결을 붙잡지 않도록 메서드 전체를 트랜잭션으로 묶지 않는다.
    // 트랜잭션은 Core 상태를 받은 뒤 한 건을 고칠 때만 짧게 연다.
    @Scheduled(initialDelayString = "PT1M", fixedDelayString = "PT5M")
    public void reconcilePendingApprovals() {
        List<OrderApproval> pendingApprovals =
                orderApprovalRepository.findByStatusCode(OrderStatus.PENDING.name());
        for (OrderApproval pendingApproval : pendingApprovals) {
            reconcileApproval(pendingApproval.getOrderId());
        }
    }

    private void reconcileApproval(String orderId) {
        findCoreStatusForReconcile(orderId)
                .filter(coreStatus -> coreStatus != OrderStatus.PENDING)
                .ifPresent(coreStatus -> applyCoreStatus(orderId, coreStatus));
    }

    // Core 상태를 확인할 수 없으면 사내 기록을 그대로 두고 다음 주문을 처리한다.
    private Optional<OrderStatus> findCoreStatusForReconcile(String orderId) {
        CoreOrderResponse coreOrder;
        try {
            coreOrder = mockCoreOrderClient.readOrder(orderId);
        } catch (ApiException e) {
            log.warn("order_reconcile_read_failed order={} error={}", orderId, e.getErrorCode());
            return Optional.empty();
        }
        OrderStatus coreStatus = OrderStatus.fromCode(coreOrder.status());
        if (coreStatus == OrderStatus.UNKNOWN) {
            log.error("order_reconcile_unknown_status order={} code={}", orderId, coreOrder.status());
            return Optional.empty();
        }
        return Optional.of(coreStatus);
    }

    // 사람이 먼저 저장한 결재를 보호하려면 DB가 상태를 바꾸는 순간에도 결재 대기여야 한다.
    private void applyCoreStatus(String orderId, OrderStatus coreStatus) {
        Integer updatedCount = transactionTemplate.execute(
                transaction -> orderApprovalRepository.updatePendingStatus(orderId, coreStatus.name()));
        if (Integer.valueOf(1).equals(updatedCount)) {
            log.info("order_reconciled order={} status={}", orderId, coreStatus);
        }
    }
}
