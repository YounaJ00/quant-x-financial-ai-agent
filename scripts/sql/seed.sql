-- ============================================================
-- 로컬 개발용 시드 데이터: 사용자 2명과 권한(Scope) 4종
-- 비밀번호는 두 계정 모두 "password"이고 BCrypt 해시로 저장한다.
-- ON DUPLICATE KEY UPDATE와 INSERT IGNORE라 여러 번 실행해도 안전하다.
-- ============================================================

USE quantx;

-- analyst_001은 주니어 애널리스트, senior_001은 승인 권한을 가진 시니어 매니저다.
INSERT INTO users (user_id, password_hash, name, email, role, active)
VALUES
  ('analyst_001',
   '$2a$10$ScFGZ9H9R8ZIf9C10khMs.oKGihNwNxtiRN.X.5hkDF/Gr6ZTVJh6',
   '주니어 김', 'jr@example.com', 'JUNIOR_ANALYST', TRUE),
  ('senior_001',
   '$2a$10$ScFGZ9H9R8ZIf9C10khMs.oKGihNwNxtiRN.X.5hkDF/Gr6ZTVJh6',
   '시니어 이', 'sr@example.com', 'SENIOR_MANAGER', TRUE)
ON DUPLICATE KEY UPDATE
  password_hash = VALUES(password_hash),
  name = VALUES(name),
  email = VALUES(email),
  role = VALUES(role),
  active = VALUES(active);

-- 두 사용자 모두 RAG_READ, MARKET_DATA_READ, REPORT_READ를 받고,
-- 보고서를 저장하는 REPORT_WRITE는 senior_001만 받는다.
INSERT IGNORE INTO user_scopes (user_id, scope, granted_at)
SELECT id, 'RAG_READ', NOW(6)
FROM users
WHERE user_id IN ('analyst_001', 'senior_001');

INSERT IGNORE INTO user_scopes (user_id, scope, granted_at)
SELECT id, 'MARKET_DATA_READ', NOW(6)
FROM users
WHERE user_id IN ('analyst_001', 'senior_001');

INSERT IGNORE INTO user_scopes (user_id, scope, granted_at)
SELECT id, 'REPORT_READ', NOW(6)
FROM users
WHERE user_id IN ('analyst_001', 'senior_001');

INSERT IGNORE INTO user_scopes (user_id, scope, granted_at)
SELECT id, 'REPORT_WRITE', NOW(6)
FROM users
WHERE user_id = 'senior_001';
