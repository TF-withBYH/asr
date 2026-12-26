# 06_Diagrams — HTMSS 다이어그램

Mermaid 문법이라 VS Code의 *Mermaid Chart* 확장이나 [mermaid.live](https://mermaid.live)에서 바로 렌더링됩니다.
**읽기만 하지 말고, 빈 종이에 직접 다시 그려보세요.**

---

## 1. 전체 구조

```mermaid
flowchart TB
    subgraph APP["Application Layer"]
        SWC["Safety / Application SWC"]
    end

    subgraph BSW["BSW Service Layer"]
        HTMSS["HTMSS<br/>Hardware Test Management<br/>startup / shutdown"]
    end

    subgraph ECU["ECU Management"]
        ECUM["EcuM"]
        BSWM["BswM"]
    end

    subgraph MCAL["MCAL / Vendor"]
        MCU["Mcu driver"]
        MSTP["MSTP wrapper"]
        MSTP_LIB["MSTP<br/>(non-AUTOSAR)"]
    end

    SWC -->|GetTestStatus service| HTMSS
    ECUM -->|Init / StartTest / GetTestStatus| HTMSS
    ECUM -->|ErrorHook| SWC
    BSWM -->|HWTEST_OFF / HWTEST_RESET<br/>shutdown target| ECUM
    HTMSS -->|Mcu_GetResetReason| MCU
    HTMSS -->|configure / start / read| MSTP
    MSTP --> MSTP_LIB
    MSTP_LIB -->|BIST / HW test| HW["MCU hardware"]
    ECUM -->|BswM shutdown target| BSWM
```

> HTMSS는 **테스트 실행기**가 아니라 **중계자**다. 실제 테스트는 MSTP가 수행한다.

---

## 2. HTMSS 상태

```mermaid
stateDiagram-v2
    [*] --> HTMSS_UNINIT
    HTMSS_UNINIT --> HTMSS_INIT: HTMSS_Init() 성공
    HTMSS_UNINIT --> HTMSS_UNINIT: MSTP 설정 실패
    HTMSS_INIT --> HTMSS_BUSY: HTMSS_StartTest() 성공
    HTMSS_BUSY --> HTMSS_IDLE: HTMSS_GetTestStatus() 완료 확인
    HTMSS_IDLE --> HTMSS_BUSY: HTMSS_StartTest() 성공
    HTMSS_BUSY --> HTMSS_BUSY: 진행 중
```

| 상태 | 의미 |
|---|---|
| `HTMSS_UNINIT` | 초기화 전 |
| `HTMSS_INIT` | 초기화 완료, 테스트 대기 |
| `HTMSS_BUSY` | 테스트가 진행 중이거나 시작되지 않음 |
| `HTMSS_IDLE` | 테스트 완료, 대기 중인 테스트 없음 |

---

## 3. Startup / Shutdown 대칭

```mermaid
flowchart LR
    subgraph STARTUP["EcuM STARTUP"]
        S1["HTMSS_Init()"] --> S2["HTMSS_StartTest(STARTUP)"]
        S2 --> S3["HTMSS_GetTestStatus(STARTUP)"]
        S3 -->|OK| S4["정상 기동"]
        S3 -->|NOK| S5["HTMSS_StartupTestErrorHook()"]
    end

    subgraph SHUTDOWN["EcuM SHUTDOWN"]
        D1["HTMSS_StartTest(SHUTDOWN)"] --> D2["MSTP shutdown test"]
        D2 --> D3["reset<br/>(MCU_HWTEST_RESET)"]
        D3 --> D4["다음 startup에서<br/>HTMSS_GetTestStatus(SHUTDOWN)"]
        D4 -->|NOK| D5["HTMSS_ShutdownTestErrorHook()"]
    end
```

---

## 4. 상세 시퀀스

| 파일 | 흐름 | 한 줄 요약 |
|---|---|---|
| [`S2_Architecture_architecture.md`](S2_Architecture_architecture.md) | SWC/EcuM/BswM/Mcu/MSTP | 계층과 인터페이스 |
| [`S4_StartupShutdown_startup_sequence.md`](S4_StartupShutdown_startup_sequence.md) | Init → StartTest → GetStatus → hook | Startup |
| [`S4_StartupShutdown_shutdown_sequence.md`](S4_StartupShutdown_shutdown_sequence.md) | StartTest → reset → 다음 startup 결과 수집 | Shutdown |
| [`S5_API_error_hook.md`](S5_API_error_hook.md) | 실패 → hook → safe state | 오류 반응 |

---

## 5. 직접 그려볼 것 (연습)

1. ADC 2개와 RAM 테스트를 startup/shutdown에 나누어 설정한 경우의 시퀀스
2. Shutdown test가 reset을 유발한 뒤 다음 startup에서 결과를 읽는 흐름
3. `HTMSS_STATUS_NOK`가 startup과 shutdown에서 각각 어떤 hook으로 이어지는지
4. BswM `HWTEST_OFF`와 `HWTEST_RESET`의 분기
5. HTMSS 상태 4개의 전이와 각 전이를 유발하는 API
