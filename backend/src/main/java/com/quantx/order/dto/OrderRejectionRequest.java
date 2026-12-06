package com.quantx.order.dto;

import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Size;

public record OrderRejectionRequest(@NotBlank @Size(max = 500) String reason) {}
