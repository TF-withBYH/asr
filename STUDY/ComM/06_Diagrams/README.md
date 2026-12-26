# 06_Diagrams — ComM 다이어그램

Mermaid 문법이라 VS Code의 *Mermaid Chart* 확장이나 [mermaid.live](https://mermaid.live)에서 바로 렌더링됩니다.
**읽기만 하지 말고, 빈 종이에 직접 다시 그려보세요.**

---

## 1. 전체 구조 (User → ComM → BusSM → Nm)

```mermaid
flowchart TB
    subgraph APP["Application / BSW"]
        SWC["SWC"]
        DCM["Dcm"]
        ECUM["EcuM"]
    end

    subgraph BSWM["BswM (Mode Arbitration)"]
        BSWM_NODE["BswM"]
    end

    subgraph COMM["ComM"]
        USER["User request arbitration<br/>(highest wins)"]
        CH["Channel state machine"]
        PNC["PNC state machine"]
    end

    subgraph BUS["Bus State Managers"]
        CANSM["CanSM"]
        LINSM["LinSM"]
        FRSM["FrSM"]
        ETHSM["EthSM"]
    end

    subgraph NM["Network Management"]
        NMIF["Nm Interface"]
        CANNM["CanNm / LinNm / FrNm"]
    end

    SWC -->|ComM_RequestComMode| USER
    DCM -->|ComM_DCM_ActiveDiagnostic| USER
    ECUM -->|ComM_EcuM_WakeUpIndication| USER
    BSWM_NODE -->|ComM_CommunicationAllowed| USER
    USER --> CH
    CH --> PNC
    CH -->|XXSM_RequestComMode| BUS
    BUS -->|ComM_BusSM_ModeIndication| CH
    CH <-->|NetworkRequest / Release| NMIF
    NMIF --> CANNM
    CH -->|BswM_ComM_CurrentMode| BSWM_NODE
    PNC -->|BswM_ComM_CurrentPNCMode| BSWM_NODE
    CH -->|Rte_Switch / user mode port| SWC
```

---

## 2. Channel 상태 머신

```mermaid
stateDiagram-v2
    [*] --> NO_COMMUNICATION

    state NO_COMMUNICATION {
        [*] --> NO_PENDING
        NO_PENDING --> REQUEST_PENDING: user request FULL<br/>or Dcm active
        REQUEST_PENDING --> NO_PENDING: request NO<br/>or Dcm inactive
    }

    NO_COMMUNICATION --> FULL_COMMUNICATION: communication allowed<br/>+ network request
    FULL_COMMUNICATION --> SILENT_COMMUNICATION: Nm_PrepareBusSleepMode
    SILENT_COMMUNICATION --> FULL_COMMUNICATION: user request FULL<br/>or Dcm active<br/>or Nm_NetworkMode
    SILENT_COMMUNICATION --> NO_COMMUNICATION: Nm_BusSleepMode
    FULL_COMMUNICATION --> NO_COMMUNICATION: BusSM BusSleepMode<br/>(LINSLAVE)

    state FULL_COMMUNICATION {
        [*] --> NETWORK_REQUESTED
        NETWORK_REQUESTED --> READY_SLEEP: 모든 user request release
        READY_SLEEP --> NETWORK_REQUESTED: user request FULL
    }
```

> **주의:** R4.4 SWS의 전이표에는 `NO_COMMUNICATION → SILENT_COMMUNICATION` 직접 전이가 없습니다.
> 일반적인 경로는 `NO → FULL → (Nm PrepareBusSleep) → SILENT → NO`입니다.

| 상태 | 송신 | 수신 | 진입 트리거 |
|---|---|---|---|
| `NO_COMMUNICATION` | OFF | OFF | 초기화 / Nm BusSleep |
| `SILENT_COMMUNICATION` | OFF | ON | Nm PrepareBusSleep |
| `FULL_COMMUNICATION` | ON | ON | user/Dcm 요청 + 통신 허가 |

---

## 3. 상세 시퀀스

| 파일 | 흐름 | 한 줄 요약 |
|---|---|---|
| [`S2_Channel_user_request_to_fullcom.md`](S2_Channel_user_request_to_fullcom.md) | SWC → ComM → BusSM → Nm → CAN | FULL 통신 진입 |
| [`S3_NetworkMgmt_network_shutdown.md`](S3_NetworkMgmt_network_shutdown.md) | request release → READY_SLEEP → SILENT → NO | 네트워크 종료 |
| [`S4_PNC_pnc_activation.md`](S4_PNC_pnc_activation.md) | PNC user → PNC state → channel → EIRA/ERA → BswM | PNC 활성화 |

---

## 4. 직접 그려볼 것 (연습)

1. SWC 2개가 같은 channel에 FULL을 요청할 때 중재 결과
2. FULL → SILENT → NO로 가는 Nm 이벤트 순서
3. Dcm active diagnostic이 inhibition을 무시하고 FULL을 유지하는 경로
4. PNC 1개가 local request로 활성화되어 remote ECU까지 전파되는 경로
5. `ComM_CommunicationAllowed(FALSE)`일 때 REQUEST_PENDING에 머무는 상태
