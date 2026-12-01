# 폐쇄망 운영 정책

## 환경변수

| 변수 | 외부망 모드 | 폐쇄망 모드 |
| --- | --- | --- |
| `ALLOW_EXTERNAL_LLM` | `true` | `false` |
| `LLM_PROVIDER` | `openai` | `ollama` |
| `EMBEDDING_PROVIDER` | `openai` | `bge-m3` (로컬) |

`ALLOW_EXTERNAL_LLM`은 차단 스위치이고, `LLM_PROVIDER`·`EMBEDDING_PROVIDER`는 무엇을 쓸지 고르는 값이다. 폐쇄망으로 갈 때는 셋을 함께 바꾼다.

## 폐쇄망 모드 동작

`ALLOW_EXTERNAL_LLM=false`이면 외부로 나가는 세 경로를 막는다.

| 경로 | 무엇이 실려 나가는가 | 막는 자리 |
| --- | --- | --- |
| LLM 호출 | 질의 + 검색된 문서 조각 + 시스템 프롬프트 | LLM factory (provider를 고르는 한 곳) |
| 임베딩 호출 | 색인 대상 문서 **전문** | 임베딩 provider 생성 지점 |
| Moderation | 사용자 입력 | `ENABLE_MODERATION=true`여도 자동으로 꺼진다 |

- 외부 provider(`openai`)가 선택돼 있으면 **다른 provider로 조용히 바꾸지 않고 오류로 멈춘다.** "막힌 줄 알았는데 나가고 있었다"와 "내가 고른 게 아닌 모델이 답했다"는 둘 다 감사에서 설명할 수 없기 때문이다.
- `OPENAI_API_KEY`가 남아 있어도 쓰이지 않는다.
- `/ai/health`는 설정값이 아니라 실제로 동작 중인 상태를 돌려준다.
- 애플리케이션 차단은 1차 방어다. 운영에서는 방화벽에서 나가는 트래픽 자체를 막는다.

## 검증 방법

**외부 provider가 막히는가**

```txt
# .env
ALLOW_EXTERNAL_LLM=false
LLM_PROVIDER=openai
```

AI 서버를 다시 띄운 뒤 Agent를 실행하면 요청이 실패하고, 서버 로그에 다음이 남아야 한다.

```txt
RuntimeError: ALLOW_EXTERNAL_LLM=false 인데 LLM_PROVIDER=openai 다. 폐쇄망 모드에서는 ollama 또는 mock 을 쓴다.
```

**키 없이 끝까지 도는가**

```txt
# .env
OPENAI_API_KEY=
ALLOW_EXTERNAL_LLM=false
LLM_PROVIDER=ollama
EMBEDDING_PROVIDER=bge-m3
```

리서치 한 건이 완료되고, `llm_invocation_log`의 provider가 전부 `ollama`이면 외부로 나간 호출이 없다는 뜻이다.
