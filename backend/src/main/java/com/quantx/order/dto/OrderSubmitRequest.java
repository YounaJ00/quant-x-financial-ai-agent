package com.quantx.order.dto;

import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.NotNull;
import jakarta.validation.constraints.Pattern;
import jakarta.validation.constraints.Positive;
import jakarta.validation.constraints.Size;

public record OrderSubmitRequest(
        Long researchReportId,
        @NotBlank @Size(max = 32) String accountId,
        @NotBlank @Size(max = 16) String ticker,
        @NotNull @Pattern(regexp = "BUY|SELL") String side,
        @NotNull @Positive Integer quantity,
        @NotNull @Positive Integer price) {}
