package com.quantx.core.dto;

import com.fasterxml.jackson.annotation.JsonIgnoreProperties;

// 결재 기록에 필요한 필드만 받는다. 체결 상세의 원본은 Mock Core에 있다.
@JsonIgnoreProperties(ignoreUnknown = true)
public record CoreOrderResponse(
        String orderId,
        String accountId,
        String ticker,
        String side,
        Integer quantity,
        Integer price,
        Long estimatedAmountKrw,
        String status) {}
