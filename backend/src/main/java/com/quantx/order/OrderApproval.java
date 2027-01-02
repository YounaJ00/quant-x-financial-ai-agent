package com.quantx.order;

import com.quantx.common.BaseEntity;
import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.GeneratedValue;
import jakarta.persistence.GenerationType;
import jakarta.persistence.Id;
import jakarta.persistence.Table;
import java.time.LocalDateTime;
import lombok.AccessLevel;
import lombok.Getter;
import lombok.NoArgsConstructor;
import lombok.extern.slf4j.Slf4j;

@Slf4j
@Entity
@Table(name = "order_approval")
@Getter
@NoArgsConstructor(access = AccessLevel.PROTECTED)
public class OrderApproval extends BaseEntity {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    @Column(name = "order_id", nullable = false, unique = true, length = 64)
    private String orderId;

    @Column(name = "research_report_id")
    private Long researchReportId;

    @Column(name = "account_id", nullable = false, length = 32)
    private String accountId;

    @Column(nullable = false, length = 16)
    private String ticker;

    @Column(nullable = false, length = 8)
    private String side;

    @Column(nullable = false)
    private Integer quantity;

    @Column(nullable = false)
    private Integer price;

    @Column(name = "estimated_amount_krw", nullable = false)
    private Long estimatedAmountKrw;

    @Column(name = "submitted_by", nullable = false, length = 64)
    private String submittedBy;

    // 모르는 상태 코드가 와도 덮어쓰지 않도록 원래 문자열 그대로 저장한다.
    @Column(name = "status", nullable = false, length = 16)
    private String statusCode;

    @Column(name = "decided_by", length = 64)
    private String decidedBy;

    @Column(name = "decided_at")
    private LocalDateTime decidedAt;

    @Column(name = "decision_comment", length = 500)
    private String decisionComment;

    public OrderApproval(
            String orderId,
            Long researchReportId,
            String accountId,
            String ticker,
            String side,
            Integer quantity,
            Integer price,
            Long estimatedAmountKrw,
            String submittedBy,
            OrderStatus status) {
        this.orderId = orderId;
        this.researchReportId = researchReportId;
        this.accountId = accountId;
        this.ticker = ticker;
        this.side = side;
        this.quantity = quantity;
        this.price = price;
        this.estimatedAmountKrw = estimatedAmountKrw;
        this.submittedBy = submittedBy;
        this.statusCode = validateWritableStatus(status).name();
    }

    public OrderStatus getStatus() {
        OrderStatus status = OrderStatus.fromCode(statusCode);
        if (status == OrderStatus.UNKNOWN) {
            log.warn("알 수 없는 주문 상태 코드 column=order_approval.status code={} orderId={}", statusCode, orderId);
        }
        return status;
    }

    public void recordDecision(OrderStatus status, String decidedBy, String decisionComment) {
        this.statusCode = validateWritableStatus(status).name();
        this.decidedBy = decidedBy;
        this.decidedAt = LocalDateTime.now();
        this.decisionComment = decisionComment;
    }

    // 결재자가 정한 결과가 아니라 시한이 지나 끝난 것이므로 결재자와 의견은 비워 둔다.
    public void markExpired() {
        this.statusCode = OrderStatus.EXPIRED.name();
    }

    // 대사로 맞출 때는 Core의 결과만 옮긴다. 결재자와 결재 시각의 원본은 Core에 있다.
    public void syncStatusWithCore(OrderStatus coreStatus) {
        this.statusCode = validateWritableStatus(coreStatus).name();
    }

    private static OrderStatus validateWritableStatus(OrderStatus status) {
        if (status == OrderStatus.UNKNOWN) {
            throw new IllegalArgumentException("UNKNOWN 상태는 저장할 수 없습니다");
        }
        return status;
    }
}
