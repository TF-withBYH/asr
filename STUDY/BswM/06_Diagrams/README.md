# Mode Management 다이어그램

Mermaid 문법이라 VS Code에 설치된 *Mermaid Chart* 확장이나 [mermaid.live](https://mermaid.live)에서 바로 렌더링됩니다.
**읽기만 하지 말고, 빈 종이에 직접 다시 그려보는 것을 권장합니다.**

---

## 상세 흐름 (end-to-end)

| 파일 (원본) | 흐름 | 한 줄 요약 | PNG | SVG |
|---|---|---|---|---|
| [`S2_Arbitration_swec_request_fullcom.md`](S2_Arbitration_swec_request_fullcom.md) | SWC → BswM → ComM → CAN | Full Communication 진입 전체 경로 | [PNG](png/01_swec_request_fullcom.png) | [SVG](svg/01_swec_request_fullcom.svg) |
| [`S3_EcuM_ecu_startup_to_fullcom.md`](S3_EcuM_ecu_startup_to_fullcom.md) | 전원 인가 → EcuM → RTE → 통신 허용 | 기동 후 통신 가능 상태까지 | [1](png/02_ecu_startup_to_fullcom_1.png) · [2](png/02_ecu_startup_to_fullcom_2.png) | [1](svg/02_ecu_startup_to_fullcom_1.svg) · [2](svg/02_ecu_startup_to_fullcom_2.svg) |
| [`S4_ComM_comm_shutdown_to_sleep.md`](S4_ComM_comm_shutdown_to_sleep.md) | 요청 해제 → ComM SILENT/NO → EcuM SLEEP | 네트워크 종료와 슬립 | [1](png/03_comm_shutdown_to_sleep_1.png) · [2](png/03_comm_shutdown_to_sleep_2.png) | [1](svg/03_comm_shutdown_to_sleep_1.svg) · [2](svg/03_comm_shutdown_to_sleep_2.svg) |
| [`S5_Integration_bswm_mode_switch_to_swc.md`](S5_Integration_bswm_mode_switch_to_swc.md) | BswM → RTE → SWC | 모드 전환 통지 (on-entry/exit, ack) | [1](png/04_bswm_mode_switch_to_swc_1.png) · [2](png/04_bswm_mode_switch_to_swc_2.png) | [1](svg/04_bswm_mode_switch_to_swc_1.svg) · [2](svg/04_bswm_mode_switch_to_swc_2.svg) |
| [`S5_Integration_diag_session_and_pdu.md`](S5_Integration_diag_session_and_pdu.md) | Tester → Dcm → BswM → PDU/ComM | 진단 세션·CommunicationControl | [1](png/05_diag_session_and_pdu_1.png) · [2](png/05_diag_session_and_pdu_2.png) | [1](svg/05_diag_session_and_pdu_1.svg) · [2](svg/05_diag_session_and_pdu_2.svg) |
| [`S4_ComM_pnc_activation.md`](S4_ComM_pnc_activation.md) | PNC User → ComM → Nm → BswM | PNC 활성화/원격 전파 | [1](png/06_pnc_activation_1.png) · [2](png/06_pnc_activation_2.png) | [1](svg/06_pnc_activation_1.svg) · [2](svg/06_pnc_activation_2.svg) |

> `README.md`와 각 `.md`가 원본입니다. `png/`, `svg/`는 렌더링 스냅샷이므로, 내용을 수정하면 다시 내보내세요.

### 개요도 파일

| 개요도 | PNG | SVG |
|---|---|---|
| 전체 구조 | [PNG](png/00_overview_1_architecture.png) | [SVG](svg/00_overview_1_architecture.svg) |
| BswM 처리 사이클 | [PNG](png/00_overview_2_bswm_cycle.png) | [SVG](svg/00_overview_2_bswm_cycle.svg) |
| EcuM 상태 | [PNG](png/00_overview_3_ecum_states.png) | [SVG](svg/00_overview_3_ecum_states.svg) |
| ComM 채널 상태 | [PNG](png/00_overview_4_comm_states.png) | [SVG](svg/00_overview_4_comm_states.svg) |

> 아래는 위 흐름을 이해하기 위한 **개요도**입니다.

---

## 1. 전체 구조 (누가 누구에게 모드를 전달하나)

```mermaid
flowchart TB
    subgraph APP["Application (SWC)"]
        REQ["Mode Requester SWC"]
        USE["Mode User SWC"]
    end

    subgraph RTE["RTE / BSW Scheduler"]
        RP["Mode request port"]
        SP["Mode switch port"]
    end

    subgraph BSWM["BswM (partition마다 1개)"]
        ARB["Mode Arbitration<br/>rule 평가"]
        CTL["Mode Control<br/>action list 실행"]
    end

    subgraph SVC["Other BSW"]
        ECUM["EcuM"]
        COMM["ComM"]
        WDGM["WdgM"]
        DCM["Dcm"]
        NVM["NvM"]
    end

    subgraph BUS["Bus State Managers"]
        CANSM["CanSM"]
        LINSM["LinSM"]
        FRSM["FrSM"]
        ETHSM["EthSM"]
    end

    REQ -->|request| RP --> ARB
    ECUM -->|state indication| ARB
    COMM -->|comm mode / PNC| ARB
    DCM -->|session / comm control| ARB
    WDGM -->|partition reset| ARB
    ARB --> CTL
    CTL -->|Rte_Switch| SP --> USE
    CTL -->|request mode| COMM
    CTL -->|shutdown target| ECUM
    CTL -->|PDU group / NvM| NVM
    COMM --> CANSM
    COMM --> LINSM
    COMM --> FRSM
    COMM --> ETHSM
```

> 핵심: **입력은 여러 곳에서, 중재는 BswM 한 곳에서, 출력은 action list로.**

---

## 2. BswM 처리 사이클 (Immediate vs Deferred)

```mermaid
sequenceDiagram
    autonumber
    participant SWC as Mode Requester SWC
    participant RTE
    participant BswM
    participant BSW as Other BSW (ComM/EcuM/...)

    SWC->>RTE: Rte_RequestMode / Rte_Switch
    RTE->>BswM: BswM_RequestMode / indication
    alt Immediate (BSWM_IMMEDIATE)
        BswM->>BswM: 이 port를 쓰는 rule만 즉시 평가
        BswM->>BSW: action list 실행 (호출자 컨텍스트)
        BswM->>RTE: Rte_Switch (mode user 통지)
    else Deferred (BSWM_DEFERRED)
        Note over BswM: 요청을 pending으로 표시
        BswM->>BswM: BswM_MainFunction에서 매 주기 rule 평가
        BswM->>BSW: action list 실행
        BswM->>RTE: Rte_Switch
    end
```

**비교표**

| 항목 | Immediate | Deferred |
|---|---|---|
| 평가 시점 | request/indication 들어온 즉시 | `BswM_MainFunction` 주기 |
| 실행 컨텍스트 | 호출자 (ISR일 수 있음 → 주의) | BswM main function |
| 대상 rule | 해당 port를 포함한 rule만 | 해당 port를 포함한 모든 rule (매 주기) |
| 지연 | 최소 | main function 주기만큼 |

---

## 3. EcuM 상태 (단순화)

```mermaid
stateDiagram-v2
    [*] --> STARTUP
    STARTUP --> RUN: EcuM_StartupTwo / RTE start
    RUN --> POST_RUN: EcuM_GoDown
    POST_RUN --> SLEEP: shutdown target = SLEEP
    POST_RUN --> OFF: shutdown target = OFF
    POST_RUN --> RESET: shutdown target = RESET
    SLEEP --> WAKEUP: wakeup event
    WAKEUP --> STARTUP
    RESET --> STARTUP
    OFF --> [*]
```

> 실제 EcuM은 Fixed/Flex, multi-core, alarm clock, wakeup validation까지 포함하면 훨씬 복잡합니다.
> 위 그림은 **"BswM이 어느 시점에 무엇을 지시하는가"** 를 보기 위한 개념도입니다.

---

## 4. ComM 채널 상태

```mermaid
stateDiagram-v2
    [*] --> NO_COMMUNICATION
    NO_COMMUNICATION --> SILENT_COMMUNICATION: bus wakeup / NM start
    SILENT_COMMUNICATION --> FULL_COMMUNICATION: user request (FULL)
    FULL_COMMUNICATION --> SILENT_COMMUNICATION: request released
    SILENT_COMMUNICATION --> NO_COMMUNICATION: bus sleep
```

- `SILENT_COMMUNICATION`은 사용자가 직접 요청할 수 없음 (shutdown 동기화용 중간 상태)
- `ComM_RequestComMode()`로 요청 가능한 값: `COMM_NO_COMMUNICATION`, `COMM_FULL_COMMUNICATION`

---

## 5. 직접 그려볼 것 (연습)

1. SWC A가 `ECUMODE=RUN`을 요청해서 SWC B의 runnable이 활성화되는 경로
2. Dcm이 진단 세션을 Extended로 바꿨을 때 통신 PDU group이 바뀌는 경로
3. Sleep 요청 → ComM NO_COMMUNICATION → NvM write → EcuM SLEEP 경로
