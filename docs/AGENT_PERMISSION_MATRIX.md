# Quant-X Agent 권한 매트릭스

사용자 권한(JWT, Spring Boot가 검사)과 Agent 권한(Scope Token, Tool Gateway가 검사)은 따로 검사한다. 사용자가 계좌를 볼 수 있어도, 그 사용자가 시킨 Agent는 볼 수 없다.

## 1. Agent별 역할 정의

| Agent ID | Role | 책임 |
| --- | --- | --- |
| `research-agent` | RESEARCH | 사내·외부 문서 검색, 팩트 수집 |
| `market-analyst-agent` | MARKET_ANALYST | 시세·재무 데이터 분석, 차트 생성 |
| `risk-reviewer-agent` | RISK_REVIEWER | 규제·컴플라이언스 검토, 리스크 평가 |
| `report-writer-agent` | REPORT_WRITER | 최종 보고서 작성, 출력 필터 통과 |
| `manager-agent` | MANAGER | 위 4개 Worker 오케스트레이션 |

## 2. Scope 매트릭스

| Scope \ Agent | research | market | risk | writer | manager |
| --- | --- | --- | --- | --- | --- |
| `RAG_READ` | ✓ |  | ✓ | ✓ |  |
| `WEB_SEARCH` | ✓ |  |  |  |  |
| `MARKET_DATA_READ` |  | ✓ | ✓ |  |  |
| `STOCK_MASTER_READ` |  | ✓ |  |  |  |
| `REPORT_READ` | ✓ | ✓ | ✓ | ✓ | ✓ |
| `REPORT_WRITE` |  |  |  | ✓ |  |
| `ACCOUNT_READ` | ✗ | ✗ | ✗ | ✗ | ✗ |
| `ORDER_WRITE` | ✗ | ✗ | ✗ | ✗ | ✗ |

## 3. Tool 매트릭스

| Tool \ Agent | research | market | risk | writer | manager |
| --- | --- | --- | --- | --- | --- |
| `search_internal` (RAG) | ✓ |  | ✓ | ✓ |  |
| `search_web` | ✓ |  |  |  |  |
| `search_stock` |  | ✓ |  |  |  |
| `get_market_summary` |  | ✓ |  |  |  |
| `get_stock_price` |  | ✓ |  |  |  |
| `get_financial_metrics` |  | ✓ |  |  |  |
| `check_compliance_rules` |  |  | ✓ |  |  |
| `save_report` |  |  |  | ✓ (Senior 사용자 한정) |  |
| `dispatch_to_worker` |  |  |  |  | ✓ |

## 4. 사용자(Senior/Junior) × Agent 권한

| 권한 | Junior Analyst | Senior Manager |
| --- | --- | --- |
| 모든 Agent 호출 | ✓ | ✓ |
| 보고서 저장 | ✗ | ✓ |
| 보고서 승인/반려 | ✗ | ✓ |
| Kill Switch 토글 | ✗ | ✓ |
| 감사 로그 조회 | 본인 것만 | 전체 |
| LLM Provider 전환 | ✗ | ✓ |

## 5. 작업 통제 분류

| 통제 수준 | 예시 | 실행 주체 | 검증 절차 |
| --- | --- | --- | --- |
| Auto | search_internal, get_stock_price | Agent (Tool) | Scope 검사만 |
| Semi-Auto | save_report | Agent (Tool) | Scope + Senior 권한 검사 |
| Human-in-the-Loop | 주문 실행 | **Spring Boot** (Agent Tool 아님) | Senior 명시적 승인 후 시스템 Key로 Mock Core 호출 |

주문 실행은 Agent에게 Tool로 주지 않는다. Agent는 주문을 제안만 하고, 실행 경로는 Senior 승인 → Spring Boot → Mock Core 하나뿐이다.
