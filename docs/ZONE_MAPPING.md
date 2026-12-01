# Quant-X 3-Zone 매핑

```mermaid
graph TB
    USER[👤 사용자]

    subgraph DMZ["DMZ / 외부 Zone"]
        REACT[React Frontend<br/>:3000]
    end

    subgraph MIDDLE["Middle Zone"]
        BE[Spring Boot<br/>:8080]
        DB[(MariaDB<br/>:3306)]
        AI[FastAPI<br/>:8000]
        CHROMA[(Chroma<br/>임베디드 · 로컬 파일)]
        BE --- DB
        AI --- CHROMA
    end

    subgraph CORE["Core Zone (Mock Core Service :9000)"]
        ORDER[주문/체결 시스템]
        ACCT[원장 시스템]
    end

    EXT[🌍 외부 LLM<br/>api.openai.com]

    USER --> REACT
    REACT -->|HTTPS + JWT| BE
    BE -->|HTTP + Internal Key| AI
    AI -.->|중계 + Allow-list| EXT
    AI -.->|조회 전용 · Tool Gateway| CORE
    BE ==>|HITL 승인 후 주문 · 시스템 Key| ORDER

    style CORE fill:#fde2e2
    style MIDDLE fill:#fef0c8
    style DMZ fill:#e2f0fd
```

AI 서버에서 Core Zone으로 가는 선은 조회 전용 하나뿐이다. 주문은 사람이 승인한 뒤 Spring Boot가 시스템 Key로만 실행한다.

## 통신 통제 정책

| 출발 | 목적지 | 프로토콜 | 인증 | 비고 |
| --- | --- | --- | --- | --- |
| Browser | React | HTTPS | - | 정적 자산 |
| React | Spring Boot | HTTPS | JWT | 사용자 토큰 |
| Spring Boot | FastAPI | HTTP | Internal API Key | 로컬: 동일 호스트(localhost:8000) / 운영: 내부망 |
| FastAPI | Chroma | (프로세스 내) | - | 임베디드 — 네트워크 호출이 아니라 로컬 파일 접근 |
| Spring Boot | MariaDB | TCP | DB credential | 로컬: localhost:3306 (컨테이너 포트 매핑) / 운영: 내부망 |
| FastAPI | OpenAI | HTTPS | API Key | Allow-list: api.openai.com |
| FastAPI | Ollama | HTTP | - | 동일 host (localhost:11434) |
| FastAPI (Tool Gateway) | Mock Core Service | HTTP | Internal Key | Read 전용 |
| Spring Boot | Mock Core Service | HTTP | 시스템 Key | HITL 승인 후 Write |

## 폐쇄망 모드 (`ALLOW_EXTERNAL_LLM=false`)

- FastAPI는 OpenAI provider가 선택돼 있으면 요청을 내보내지 않고 오류로 멈춘다 (설정 실수로 provider가 openai로 남아 있어도 데이터가 외부로 나가지 않게)
- 방화벽: `api.openai.com` 차단 (운영 환경에서)
- LLM Provider는 자동으로 바뀌지 않는다. `LLM_PROVIDER=ollama`로 직접 지정한다 (자세한 내용은 `CLOSED_NETWORK_POLICY.md`)

## 보안 원칙 적용

1. **상위 → 하위 직접 호출 금지**: React가 FastAPI를 직접 호출하지 않는다 (Spring Boot 경유)
2. **외부 호출은 Allow-list**: 로컬 환경에서는 `ALLOW_EXTERNAL_LLM=false`로 애플리케이션이 스스로 막는다. 운영에서는 방화벽에서 나가는 트래픽 자체를 막는다 — 코드를 믿는 통제는 통제가 아니다
3. **내부 통신 인증**: Spring Boot ↔ FastAPI는 `X-Internal-API-Key` 검사
4. **DB 직접 노출 금지**: React·외부에서 MariaDB에 직접 붙지 않는다. 로컬 환경에서는 포트 매핑뿐이고, 운영에서는 내부망에만 노출한다. Chroma는 AI 서버 프로세스 안에 임베디드라 애초에 외부 접점이 없다
