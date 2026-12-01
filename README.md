# Quant-X — 금융 리서치 멀티 에이전트 시스템

증권사 애널리스트의 리서치 요청을 여러 AI 에이전트가 나눠 분석하고, 근거 문서를 인용한 보고서 초안을 만드는 시스템입니다.

금융 서비스에 AI를 붙일 때 가장 위험한 것은 AI가 잘못된 답을 내는 것보다 **AI가 직접 돈을 움직이는 것**입니다. Quant-X는 이 위험을 프롬프트가 아니라 시스템 구조로 막는 데 초점을 둡니다.

## 설계 원칙

- **AI는 읽기만 한다.** 에이전트는 원장·주문 시스템(Core Zone)을 조회만 할 수 있고, 주문 같은 쓰기 작업은 사람이 승인한 뒤 백엔드가 시스템 권한으로 실행합니다.
- **모든 도구 호출은 한 관문을 지난다.** 에이전트별 권한 범위(scope)를 Tool Gateway가 매 호출마다 검사하고, 그 결과를 감사 로그에 남깁니다.
- **외부 LLM 없이도 돈다.** LLM Adapter로 OpenAI와 사내 로컬 LLM을 설정만 바꿔 전환해, 폐쇄망에서도 운영할 수 있게 합니다.

## 시스템 구성

| 구성 | 기술 | 역할 |
| --- | --- | --- |
| Frontend | React 19 + TypeScript | 리서치 요청, 실행 현황, 승인 화면 |
| Backend | Spring Boot 3 + Spring Security + JPA + MariaDB | 인증, 권한, 승인(HITL), 감사 |
| AI Server | FastAPI + LangChain + LangGraph + Chroma | 멀티 에이전트 실행, RAG |
| Mock Core Service | FastAPI + SQLite | 원장·주문 시스템 시뮬레이션 |
| LLM | OpenAI GPT-4o-mini / Qwen 2.5 (폐쇄망) | |

## 로드맵

- [x] 프로젝트 골격과 요구사항 정의
- [x] 데이터 분류와 에이전트 권한 설계
- [ ] Spring Boot ↔ FastAPI 비동기 리서치 API
- [ ] 근거를 인용하는 RAG 파이프라인
- [ ] scope 검사 Tool Gateway
- [ ] 단일 에이전트와 LLM Adapter
- [ ] Manager-Worker 멀티 에이전트
- [ ] Mock Core Service와 사람 승인 주문
- [ ] 가드레일, 감사 로그, Kill Switch
- [ ] 폐쇄망 LLM 모드
- [ ] React 대시보드

설계하면서 고민한 내용과 결정 이유는 [docs/DESIGN-LOG.md](docs/DESIGN-LOG.md)에 기록합니다.

## 실행

DB만 컨테이너로 띄우고, 나머지 서버는 각자 터미널에서 실행합니다. 호출을 받는 쪽부터 올립니다.

1. MariaDB: `docker start quantx-mariadb`
2. Mock Core: `mock-core-service/` → `uvicorn app.main:app --port 9000`
3. AI Server: `ai-server/` → `uvicorn app.main:app --port 8000`
4. Backend: `backend/` → `./gradlew bootRun`
5. Frontend: `frontend/` → `npm run dev`

## 주의

- 실제 투자 결정에 사용하지 않습니다.
- 모든 사용자 활동은 감사 로그에 기록됩니다.
- 주민번호, 계좌번호 같은 민감 정보는 입력 단계에서 마스킹됩니다.
