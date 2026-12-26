# 04 — 테스트 실패 → Error Hook → Safe State

> 근거: SWS HTMSS 8.8 (p24~25), SRS 4.1.4 (p10), TR Ch5 (p6~7)

---

## 1. 실패 반응 흐름

```mermaid
flowchart TB
    START["Startup 결과 수집"] --> CHK{"HTMSS_GetTestStatus<br/>결과?"}
    CHK -->|OK| NORMAL["정상 기동"]
    CHK -->|NOK| HOOK1["HTMSS_StartupTestErrorHook()"]
    CHK -->|INVALID / UNINIT| DECIDE1["Integrator 판단"]

    HOOK1 --> REACT1{"시스템 요구"}
    REACT1 -->|reset| RESET1["ECU reset"]
    REACT1 -->|halt| HALT1["CPU halt"]
    REACT1 -->|safe state| SAFE1["degradation / limp-home"]

    SHUT["Shutdown 결과 수집"] --> CHK2{"HTMSS_GetTestStatus<br/>결과?"}
    CHK2 -->|OK| NORMAL2["정상 종료/기동"]
    CHK2 -->|NOK| HOOK2["HTMSS_ShutdownTestErrorHook()"]
    CHK2 -->|INVALID / UNINIT| DECIDE2["Integrator 판단"]

    HOOK2 --> REACT2{"시스템 요구"}
    REACT2 -->|reset| RESET2["ECU reset"]
    REACT2 -->|halt| HALT2["CPU halt"]
    REACT2 -->|safe state| SAFE2["degradation / limp-home"]
```

---

## 2. 책임 구분

| 질문 | 답 |
|---|---|
| 실패를 **탐지**하는 주체 | MSTP (테스트), HTMSS (상태 전달) |
| Hook을 **호출**하는 주체 | EcuM |
| Hook을 **구현**하는 주체 | Integrator |
| Reset/halt/safe state를 **결정**하는 주체 | Integrator / system safety concept |
| 결과를 **저장/보고**하는 주체 | Application SWC / integrator (NVM/DEM) |

---

## 3. Startup vs Shutdown

| 구분 | Startup 실패 | Shutdown 실패 |
|---|---|---|
| Hook | `HTMSS_StartupTestErrorHook` | `HTMSS_ShutdownTestErrorHook` |
| 시점 | 기동 중 | 다음 기동 시 (reset 후) |
| 전형적 반응 | 기동 중단, safe state, reset | 다음 기동 중단, reset loop 방지 판단 |
| 결과 저장 | 선택 | reset 전 저장 필요 |

> Shutdown 실패는 **이미 시스템이 종료된 뒤** 발견되는 경우가 많다.
> 그래서 "reset loop에 빠지지 않도록" integrator가 신중하게 반응을 설계해야 한다.
