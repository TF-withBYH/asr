# 01 — HTMSS 아키텍처와 인터페이스

> 근거: SWS HTMSS Ch1 (p5~7), Ch5 (p11~12), Ch8.6~8.7 (p23~24), TR Ch9~11 (p8~10)

---

## 1. 계층 위치

```mermaid
flowchart TB
    subgraph APP["Application SWC"]
        SAFE["Safety SWC"]
        APP2["Application SWC"]
    end

    subgraph RTE["RTE"]
        PORT["GetTestStatus service port"]
    end

    subgraph SERVICE["BSW Service Layer"]
        HTMSS["HTMSS"]
    end

    subgraph SYSTEM["System Services"]
        ECUM["EcuM"]
        BSWM["BswM"]
        DET["Det"]
    end

    subgraph MCAL["MCAL"]
        MCU["Mcu"]
    end

    subgraph VENDOR["Vendor specific"]
        WRAP["MSTP wrapper"]
        MSTP["MSTP"]
    end

    SAFE --> PORT --> HTMSS
    APP2 --> PORT
    ECUM -->|Init / StartTest / GetTestStatus| HTMSS
    HTMSS -->|Mcu_GetResetReason| MCU
    HTMSS -->|Det_ReportError| DET
    HTMSS -->|configure / start / read| WRAP --> MSTP
    BSWM -->|shutdown target| ECUM
```

---

## 2. 인터페이스 표

| From | To | Interface | 목적 |
|---|---|---|---|
| EcuM | HTMSS | `HTMSS_Init` | 초기화 + MSTP 설정 |
| EcuM | HTMSS | `HTMSS_StartTest` | startup/shutdown 테스트 trigger |
| EcuM | HTMSS | `HTMSS_GetTestStatus` | 결과 수집 |
| EcuM | integrator | `HTMSS_StartupTestErrorHook` | startup 실패 반응 |
| EcuM | integrator | `HTMSS_ShutdownTestErrorHook` | shutdown 실패 반응 |
| SWC | RTE → HTMSS | `GetTestStatus` service | runtime 결과 조회 |
| HTMSS | Mcu | `Mcu_GetResetReason` | reset 원인 확인 |
| HTMSS | Det | `Det_ReportError` | development error |
| HTMSS | MSTP wrapper | vendor specific | 테스트 설정/실행/결과 |
| BswM | EcuM | shutdown target | `HWTEST_OFF` / `HWTEST_RESET` |

---

## 3. 책임 경계

| 주체 | 책임 |
|---|---|
| **MSTP** | 실제 MCU BIST/진단 테스트 구현 및 실행 |
| **MSTP wrapper** | MSTP를 AUTOSAR 모듈에서 호출 가능한 형태로 감쌈 |
| **HTMSS** | 테스트 설정, 실행 trigger, 결과 수집/중계, 상태 관리 |
| **EcuM** | HTMSS 호출 시점/순서 결정, error hook 호출 |
| **BswM** | shutdown target 선택 |
| **Mcu** | reset reason 제공 |
| **Application SWC** | 결과 평가, safe state/degradation 결정, 필요 시 NVM/DEM 처리 |
| **Integrator** | error hook 구현, 테스트 중요도/반응 결정 |

> **HTMSS는 reset/halt/safe state를 직접 결정하지 않는다.** Hook의 내용은 integrator가 작성한다.
