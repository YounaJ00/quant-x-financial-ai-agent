-- ============================================================
-- 주문 결재 기록: order_approval
-- 적용 대상: MariaDB 11+, schema.sql 다음에 실행한다.
-- 체결 사실의 원본은 Mock Core에 있고, 이 테이블은 누가 언제 왜 결재했는지를 남긴다.
-- ============================================================

USE quantx;

CREATE TABLE IF NOT EXISTS order_approval (
  id                   BIGINT PRIMARY KEY AUTO_INCREMENT,
  order_id             VARCHAR(64)  NOT NULL UNIQUE,        -- Mock Core의 order_id
  research_report_id   BIGINT,                              -- 보고서 없는 주문도 있어 FK 없음
  account_id           VARCHAR(32)  NOT NULL,
  ticker               VARCHAR(16)  NOT NULL,
  side                 VARCHAR(8)   NOT NULL,
  quantity             INT          NOT NULL,
  price                INT          NOT NULL,
  estimated_amount_krw BIGINT       NOT NULL,
  submitted_by         VARCHAR(64)  NOT NULL,
  status               VARCHAR(16)  NOT NULL,
  decided_by           VARCHAR(64),
  decided_at           DATETIME(6),
  decision_comment     VARCHAR(500),
  created_at           DATETIME(6)  NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
  updated_at           DATETIME(6)  NOT NULL DEFAULT CURRENT_TIMESTAMP(6) ON UPDATE CURRENT_TIMESTAMP(6),
  INDEX idx_order_approval_status (status)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
