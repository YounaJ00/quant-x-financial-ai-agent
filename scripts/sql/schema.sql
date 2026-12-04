-- ============================================================
-- 인증·리서치 요청 스키마: users / user_scopes / research_request / research_report
-- 적용 대상: MariaDB 11+
-- CREATE TABLE IF NOT EXISTS라 여러 번 실행해도 안전하다.
-- ============================================================

USE quantx;

-- 로그인 사용자. role은 JUNIOR_ANALYST, SENIOR_MANAGER, ADMIN 중 하나다.
CREATE TABLE IF NOT EXISTS users (
  id              BIGINT PRIMARY KEY AUTO_INCREMENT,
  user_id         VARCHAR(64)  NOT NULL UNIQUE,
  password_hash   VARCHAR(255) NOT NULL,
  name            VARCHAR(100) NOT NULL,
  email           VARCHAR(255),
  role            VARCHAR(32)  NOT NULL,          -- JUNIOR_ANALYST, SENIOR_MANAGER, ADMIN
  active          BOOLEAN      NOT NULL DEFAULT TRUE,
  created_at      DATETIME(6)  NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
  updated_at      DATETIME(6)  NOT NULL DEFAULT CURRENT_TIMESTAMP(6) ON UPDATE CURRENT_TIMESTAMP(6),
  INDEX idx_users_role (role)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 사용자별 권한 범위. JWT의 scopes claim은 이 테이블에서 만든다.
CREATE TABLE IF NOT EXISTS user_scopes (
  id          BIGINT PRIMARY KEY AUTO_INCREMENT,
  user_id     BIGINT NOT NULL,
  scope       VARCHAR(64) NOT NULL,               -- RAG_READ, MARKET_DATA_READ, ...
  granted_at  DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
  expires_at  DATETIME(6),
  CONSTRAINT fk_user_scopes_user FOREIGN KEY (user_id) REFERENCES users(id),
  UNIQUE KEY uk_user_scopes (user_id, scope)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 리서치 요청. job_id는 AI 서버가 돌려준 비동기 Job 식별자다.
CREATE TABLE IF NOT EXISTS research_request (
  id              BIGINT PRIMARY KEY AUTO_INCREMENT,
  user_id         VARCHAR(64) NOT NULL,
  query           TEXT        NOT NULL,
  scope_json      JSON,                            -- ["RAG_READ", "MARKET_DATA_READ"]
  priority        VARCHAR(16) NOT NULL DEFAULT 'NORMAL',
  status          VARCHAR(32) NOT NULL DEFAULT 'CREATED',
                                                   -- CREATED, RUNNING, COMPLETED, FAILED, BLOCKED
  job_id          VARCHAR(64),                     -- FastAPI Job UUID
  created_at      DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
  updated_at      DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6) ON UPDATE CURRENT_TIMESTAMP(6),
  started_at      DATETIME(6),
  finished_at     DATETIME(6),
  INDEX idx_rr_user (user_id),
  INDEX idx_rr_status (status),
  INDEX idx_rr_created (created_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- AI가 만든 보고서 초안. Senior 승인 전까지 approval_status는 PENDING이다.
CREATE TABLE IF NOT EXISTS research_report (
  id              BIGINT PRIMARY KEY AUTO_INCREMENT,
  request_id      BIGINT NOT NULL,
  title           VARCHAR(500) NOT NULL,
  summary         TEXT,
  body_json       JSON         NOT NULL,           -- sections, citations, ...
  disclaimer      TEXT,
  approval_status VARCHAR(32)  NOT NULL DEFAULT 'PENDING',
                                                   -- PENDING, APPROVED, REJECTED
  created_at      DATETIME(6)  NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
  updated_at      DATETIME(6)  NOT NULL DEFAULT CURRENT_TIMESTAMP(6) ON UPDATE CURRENT_TIMESTAMP(6),
  CONSTRAINT fk_report_request FOREIGN KEY (request_id) REFERENCES research_request(id),
  INDEX idx_report_approval (approval_status)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
