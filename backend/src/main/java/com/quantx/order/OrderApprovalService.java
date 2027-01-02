package com.quantx.order;

import com.quantx.common.ApiException;
import com.quantx.common.ErrorCode;
import com.quantx.core.CoreOrderExpiredException;
import com.quantx.core.MockCoreOrderClient;
import com.quantx.core.dto.CoreOrderResponse;
import com.quantx.core.dto.CoreOrderSubmitRequest;
import com.quantx.order.dto.OrderApprovalResponse;
import com.quantx.order.dto.OrderSubmitRequest;
import com.quantx.user.UserRepository;
import com.quantx.user.UserRole;
import java.util.UUID;
import java.util.function.Supplier;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.stereotype.Service;
import org.springframework.transaction.support.TransactionTemplate;

/**
 * 사람이 결재하는 주문 흐름이다. 주문은 낼 때와 승인할 때 두 번 사람 손을 거친다.
 * AI 에이전트는 사용자 JWT가 없어 이 서비스에 닿을 수 없다.
 *
 * <p>Core를 부르는 동안 DB 연결을 붙잡지 않도록 메서드 전체를 트랜잭션으로 묶지 않는다.
 * Core가 처리한 뒤 사내 기록을 고칠 때만 짧게 열고, 그 저장이 실패해 어긋난 기록은 정기 대사가 맞춘다.
 */
@Slf4j
@Service
@RequiredArgsConstructor
public class OrderApprovalService {

    private final MockCoreOrderClient mockCoreOrderClient;
    private final OrderApprovalRepository orderApprovalRepository;
    private final UserRepository userRepository;
    private final TransactionTemplate transactionTemplate;

    public OrderApprovalResponse submitOrder(String userId, OrderSubmitRequest request) {
        validateActiveSeniorManager(userId);
        // 멱등성 키는 서버가 만든다. 화면이 만들면 재전송할 때 새 키가 붙기 쉽다.
        String idempotencyKey = UUID.randomUUID().toString();
        CoreOrderSubmitRequest coreRequest = new CoreOrderSubmitRequest(
                request.accountId(),
                request.ticker(),
                request.side().name(),
                request.quantity(),
                request.price(),
                userId,
                request.researchReportId());
        CoreOrderResponse coreOrder = mockCoreOrderClient.submitOrder(coreRequest, idempotencyKey);

        OrderApproval approval = orderApprovalRepository.save(new OrderApproval(
                coreOrder.orderId(),
                request.researchReportId(),
                coreOrder.accountId(),
                coreOrder.ticker(),
                coreOrder.side(),
                coreOrder.quantity(),
                coreOrder.price(),
                coreOrder.estimatedAmountKrw(),
                userId,
                readCoreStatus(coreOrder)));
        log.info("order_submitted user={} order={} amount={}",
                userId, coreOrder.orderId(), coreOrder.estimatedAmountKrw());
        return OrderApprovalResponse.from(approval);
    }

    public OrderApprovalResponse approveOrder(String userId, String orderId, String comment) {
        validateActiveSeniorManager(userId);
        validateApprovalExists(orderId);
        // 원본인 Core가 체결된 뒤에 사내 기록을 고친다. 순서가 반대면 체결 안 된 주문이 화면에 체결로 보일 수 있다.
        CoreOrderResponse coreOrder =
                decideOnCore(orderId, () -> mockCoreOrderClient.approveOrder(orderId, userId));
        OrderApproval approval = recordDecision(orderId, readCoreStatus(coreOrder), userId, comment);
        log.info("order_approved user={} order={} status={}", userId, orderId, coreOrder.status());
        return OrderApprovalResponse.from(approval);
    }

    public OrderApprovalResponse rejectOrder(String userId, String orderId, String reason) {
        validateActiveSeniorManager(userId);
        validateApprovalExists(orderId);
        CoreOrderResponse coreOrder =
                decideOnCore(orderId, () -> mockCoreOrderClient.rejectOrder(orderId, userId, reason));
        OrderApproval approval = recordDecision(orderId, readCoreStatus(coreOrder), userId, reason);
        log.info("order_rejected user={} order={}", userId, orderId);
        return OrderApprovalResponse.from(approval);
    }

    // 시한이 지나면 Core는 이미 만료로 끝냈다. 사내 기록도 맞춰 두지 않으면 결재 대기로 계속 남는다.
    private CoreOrderResponse decideOnCore(String orderId, Supplier<CoreOrderResponse> decision) {
        try {
            return decision.get();
        } catch (CoreOrderExpiredException e) {
            transactionTemplate.executeWithoutResult(transaction -> findApproval(orderId).markExpired());
            log.info("order_expired order={}", orderId);
            throw e;
        }
    }

    // 트랜잭션 밖에서 읽은 엔티티는 고쳐도 저장되지 않으므로 트랜잭션 안에서 다시 읽어 고친다.
    private OrderApproval recordDecision(String orderId, OrderStatus status, String decidedBy, String comment) {
        return transactionTemplate.execute(transaction -> {
            OrderApproval approval = findApproval(orderId);
            approval.recordDecision(status, decidedBy, comment);
            return approval;
        });
    }

    // Core는 이미 요청을 처리했을 수 있다. 연결 실패처럼 보이면 재시도로 이어지므로 따로 알리고,
    // 대사할 수 있게 Core가 준 원래 코드를 로그에 남긴다.
    private OrderStatus readCoreStatus(CoreOrderResponse coreOrder) {
        OrderStatus status = OrderStatus.fromCode(coreOrder.status());
        if (status == OrderStatus.UNKNOWN) {
            log.error("알 수 없는 Core 주문 상태 order={} code={}", coreOrder.orderId(), coreOrder.status());
            throw new ApiException(
                    ErrorCode.CORE_UNKNOWN_STATUS, "주문 시스템이 알 수 없는 상태를 돌려줬습니다. 처리 결과를 확인해야 합니다");
        }
        return status;
    }

    // 토큰은 발급 뒤 최대 60분 유효하다. 그사이 역할이 바뀌거나 계정이 막혔을 수 있어 결재 시점의 DB 값을 다시 본다.
    private void validateActiveSeniorManager(String userId) {
        if (!userRepository.existsByUserIdAndActiveTrueAndRole(userId, UserRole.SENIOR_MANAGER)) {
            throw new ApiException(ErrorCode.FORBIDDEN, "결재 권한이 없습니다");
        }
    }

    // 사내 결재 건이 없는 주문을 Core에서 먼저 체결하면 사내에는 기록이 남지 않는다.
    private void validateApprovalExists(String orderId) {
        if (!orderApprovalRepository.existsByOrderId(orderId)) {
            throw new ApiException(ErrorCode.NOT_FOUND, "결재 건을 찾지 못했습니다");
        }
    }

    private OrderApproval findApproval(String orderId) {
        return orderApprovalRepository.findByOrderId(orderId)
                .orElseThrow(() -> new ApiException(ErrorCode.NOT_FOUND, "결재 건을 찾지 못했습니다"));
    }
}
