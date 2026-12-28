package com.quantx.common;

import lombok.Getter;
import lombok.RequiredArgsConstructor;
import org.springframework.http.HttpStatus;

@Getter
@RequiredArgsConstructor
public enum ErrorCode {
    UNAUTHORIZED(HttpStatus.UNAUTHORIZED, "UNAUTHORIZED"),
    FORBIDDEN(HttpStatus.FORBIDDEN, "FORBIDDEN"),
    VALIDATION_ERROR(HttpStatus.BAD_REQUEST, "VALIDATION_ERROR"),
    NOT_FOUND(HttpStatus.NOT_FOUND, "NOT_FOUND"),
    CORE_ORDER_REJECTED(HttpStatus.CONFLICT, "CORE_ORDER_REJECTED"),
    ORDER_EXPIRED(HttpStatus.CONFLICT, "ORDER_EXPIRED"),
    CORE_UNAVAILABLE(HttpStatus.SERVICE_UNAVAILABLE, "CORE_UNAVAILABLE"),
    CORE_UNKNOWN_STATUS(HttpStatus.BAD_GATEWAY, "CORE_UNKNOWN_STATUS"),
    INTERNAL_ERROR(HttpStatus.INTERNAL_SERVER_ERROR, "INTERNAL_ERROR");

    private final HttpStatus status;
    private final String code;
}
