package com.quantx.core;

import com.quantx.common.ApiException;
import com.quantx.common.ErrorCode;

/**
 * 결재 시한이 지나 Core가 이미 만료시킨 주문을 결재하려 할 때 던진다.
 * 다른 거절과 달리 사내 기록을 만료로 맞춰야 해서 따로 구분한다.
 */
public class CoreOrderExpiredException extends ApiException {

    public CoreOrderExpiredException() {
        super(ErrorCode.ORDER_EXPIRED, "결재 시한이 지나 만료된 주문입니다");
    }
}
