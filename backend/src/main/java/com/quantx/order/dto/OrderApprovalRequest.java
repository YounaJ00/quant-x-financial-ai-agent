package com.quantx.order.dto;

import jakarta.validation.constraints.Size;

public record OrderApprovalRequest(@Size(max = 500) String comment) {}
