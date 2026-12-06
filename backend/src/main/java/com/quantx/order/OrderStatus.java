package com.quantx.order;

import java.util.Arrays;

// Mock Core의 주문 상태 코드다. 모르는 코드는 UNKNOWN으로 읽고, 원래 코드는 엔티티에 그대로 남긴다.
public enum OrderStatus {
    PENDING,
    EXECUTED,
    REJECTED,
    EXPIRED,
    FAILED,
    UNKNOWN;

    public static OrderStatus fromCode(String code) {
        return Arrays.stream(values())
                .filter(status -> status != UNKNOWN && status.name().equals(code))
                .findFirst()
                .orElse(UNKNOWN);
    }
}
