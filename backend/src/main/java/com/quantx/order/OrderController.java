package com.quantx.order;

import com.quantx.common.ApiResponse;
import com.quantx.order.dto.OrderApprovalRequest;
import com.quantx.order.dto.OrderApprovalResponse;
import com.quantx.order.dto.OrderRejectionRequest;
import com.quantx.order.dto.OrderSubmitRequest;
import jakarta.validation.Valid;
import lombok.RequiredArgsConstructor;
import org.springframework.http.HttpStatus;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.security.core.annotation.AuthenticationPrincipal;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.ResponseStatus;
import org.springframework.web.bind.annotation.RestController;

@RestController
@RequestMapping("/api/orders")
@RequiredArgsConstructor
@PreAuthorize("hasRole('SENIOR_MANAGER')")
public class OrderController {

    private final OrderApprovalService orderApprovalService;

    @PostMapping
    @ResponseStatus(HttpStatus.CREATED)
    public ApiResponse<OrderApprovalResponse> submitOrder(
            @AuthenticationPrincipal String userId, @Valid @RequestBody OrderSubmitRequest request) {
        return ApiResponse.success(orderApprovalService.submitOrder(userId, request));
    }

    @PostMapping("/{orderId}/approve")
    public ApiResponse<OrderApprovalResponse> approveOrder(
            @AuthenticationPrincipal String userId,
            @PathVariable String orderId,
            @Valid @RequestBody OrderApprovalRequest request) {
        return ApiResponse.success(orderApprovalService.approveOrder(userId, orderId, request.comment()));
    }

    @PostMapping("/{orderId}/reject")
    public ApiResponse<OrderApprovalResponse> rejectOrder(
            @AuthenticationPrincipal String userId,
            @PathVariable String orderId,
            @Valid @RequestBody OrderRejectionRequest request) {
        return ApiResponse.success(orderApprovalService.rejectOrder(userId, orderId, request.reason()));
    }
}
