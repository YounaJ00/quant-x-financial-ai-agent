package com.quantx.core.dto;

public record CoreOrderSubmitRequest(
        String accountId,
        String ticker,
        String side,
        Integer quantity,
        Integer price,
        String submittedBy,
        Long researchReportId) {}
