# 02. ECU 기동 → 통신 가능 상태까지

> 시나리오: 전원 인가/리셋 → EcuM STARTUP → BSW 초기화 → RTE 시작 → BswM이 통신을 허용 → 애플리케이션이 FullCom 요청.

## 전체 시퀀스

```mermaid
sequenceDiagram
    autonumber
    participant HW as MCU / Power
    participant EcuM as EcuM
    participant MCAL as MCAL Drivers
    participant OS as OS
    participant BSW as BSW Modules<br/>(BswM, ComM, NvM ...)
    participant RTE as RTE
    participant BswM as BswM
    participant ComM as ComM

    HW->>EcuM: reset release / power on
    EcuM->>EcuM: EcuM_Init()
    EcuM->>MCAL: DriverInitListZero / One
    EcuM->>OS: StartOS()
    Note over EcuM: STARTUP II

    EcuM->>EcuM: EcuM_StartupTwo()
    EcuM->>MCAL: DriverInitListTwo
    EcuM->>BSW: BswM_Init(), ComM_Init(), NvM_ReadAll() 등
    EcuM->>RTE: Rte_Start()

    Note over EcuM: RUN 진입
    EcuM-->>BswM: BswM_EcuM_CurrentState(RUN)

    Note over BswM: startup rule 평가<br/>EcuM == RUN 이면 통신 허용
    BswM->>ComM: ComM_CommunicationAllowed(Channel, TRUE)
    Note over ComM: 이제 사용자 요청을 받을 수 있음

    ComM-->>BswM: BswM_ComM_CurrentMode(NO_COMMUNICATION)
    Note over BswM: 앱이 요청하면 01번 흐름으로 Full 진입
```

## 상태 흐름 (단순화)

```mermaid
stateDiagram-v2
    [*] --> STARTUP_I
    STARTUP_I --> STARTUP_II: StartOS()
    STARTUP_II --> RUN: EcuM_StartupTwo + Rte_Start
    RUN --> POST_RUN: EcuM_GoDown()
    POST_RUN --> SLEEP: target = SLEEP
    POST_RUN --> OFF: target = OFF
    POST_RUN --> RESET: target = RESET
    SLEEP --> WAKEUP: wakeup event
    WAKEUP --> STARTUP_I
    RESET --> STARTUP_I
    OFF --> [*]
```

## 단계 설명

| # | 단계 | 핵심 |
|---|---|---|
| 1 | `EcuM_Init()` | STARTUP I 시작, 기초 드라이버(클럭/포트 등) 초기화 |
| 2 | `StartOS()` | OS 스케줄링 시작 |
| 3 | `EcuM_StartupTwo()` | 나머지 드라이버 + BSW 초기화 (BswM/ComM 포함) |
| 4 | `Rte_Start()` | RTE 및 SWC 시작, mode machine 초기값 적용 |
| 5 | RUN 진입 | EcuM이 `BswM_EcuM_CurrentState(RUN)` indication |
| 6 | 통신 허용 | BswM rule → `ComM_CommunicationAllowed(TRUE)` |
| 7 | 사용자 요청 | 이후 SWC 요청 시 Full Communication 진입 |

## 주의: 초기화 순서는 통합 의존

- `BswM_Init()`이 정확히 어느 init list에서 호출되는지는 **ECU 통합 설정**에 따라 다르다.
- BswM은 초기화 시점에 rule을 실행하지 않는다. **port 초기값(`BswMModeInitValue`)만 설정**하고,
  이후 MainFunction/request 시점에 rule을 평가한다.
- 초기값이 없는 mode condition은 `undefined`로 취급되어 해당 rule은 평가되지 않는다.
- `Rte_Start()` 전에는 `Rte_Switch`를 호출할 수 없으므로, BswM action 순서를 설계할 때 주의.

**읽을 문서:** SWS EcuM 7.3 STARTUP (p33), 7.6 UP (p54) · SWS BswM 7.1.4 (p29) · EXP 3.3.1~3.3.2 (p33~37)
