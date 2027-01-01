package com.quantx.order.dto;

import com.quantx.order.OrderApproval;
import java.time.LocalDateTime;

public record OrderApprovalResponse(
        String orderId,
        Long researchReportId,
        String accountId,
        String ticker,
        String side,
        Integer quantity,
        Integer price,
        Long estimatedAmountKrw,
        String status,
        String submittedBy,
        String decidedBy,
        LocalDateTime decidedAt,
        String decisionComment,
        LocalDateTime createdAt) {

    public static OrderApprovalResponse from(OrderApproval approval) {
        return new OrderApprovalResponse(
                approval.getOrderId(),
                approval.getResearchReportId(),
                approval.getAccountId(),
                approval.getTicker(),
                approval.getSide(),
                approval.getQuantity(),
                approval.getPrice(),
                approval.getEstimatedAmountKrw(),
                approval.getStatusCode(),
                approval.getSubmittedBy(),
                approval.getDecidedBy(),
                approval.getDecidedAt(),
                approval.getDecisionComment(),
                approval.getCreatedAt());
    }
}
