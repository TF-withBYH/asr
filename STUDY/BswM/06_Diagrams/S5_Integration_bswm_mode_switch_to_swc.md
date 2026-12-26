# 04. BswM → SWC Mode Switch (통지) 흐름

> 시나리오: BswM의 rule이 TRUE가 되어 action list가 실행되고, `Rte_Switch`로 SWC에 새 모드를 통지한다.
> (01번이 "요청" 흐름이라면, 이 문서는 "결과 통지" 흐름이다.)

## 전체 시퀀스

```mermaid
sequenceDiagram
    autonumber
    participant REQ as Mode Requester SWC
    participant BswM as BswM
    participant RTE as RTE
    participant USER as Mode User SWC

    REQ->>BswM: mode request (SenderReceiver)
    Note over BswM: rule 평가 결과 TRUE<br/>-> action list 실행

    BswM->>RTE: BswMRteSwitch<br/>Rte_Switch_ECUMODE_P(RUN)

    Note over RTE: 모드 전환 시작
    RTE->>USER: on-exit runnable (이전 모드)
    RTE->>USER: on-transition runnable (해당 시)
    RTE->>USER: mode switched 통지
    RTE->>USER: on-entry runnable (새 모드)
    RTE->>USER: 새 모드의 trigger 활성화

    opt 비동기 전환 (supportsAsynchronousModeSwitch)
        USER-->>RTE: Rte_SwitchAck_ECUMODE_P()
        RTE-->>BswM: ModeSwitchedAckEvent
    end

    opt 전환 오류
        RTE-->>BswM: BswMModeSwitchErrorEvent
    end

    BswM-->>REQ: (requester도 user로 등록했다면) switch 통지
```

## 모드 전환 상태 (ModeDeclarationGroup 예)

```mermaid
stateDiagram-v2
    [*] --> STARTUP
    STARTUP --> RUN: Rte_Switch(RUN)
    RUN --> POST_RUN: Rte_Switch(POST_RUN)
    POST_RUN --> SLEEP: Rte_Switch(SLEEP)
    SLEEP --> STARTUP: wakeup

    note right of RUN
        on-entry: RUN 초기화 runnable
        on-exit: 정리 runnable
        이 모드에서만 활성화되는 trigger 존재
    end note
```

## 단계 설명

| # | 단계 | 핵심 |
|---|---|---|
| 1 | rule TRUE | BswM arbitration 결과가 바뀜 (triggered action list 조건) |
| 2 | `Rte_Switch` | BswM action `BswMRteSwitch`가 RTE switch API 호출 |
| 3 | on-exit | 이전 모드의 on-exit runnable 실행 (cleanup) |
| 4 | on-entry | 새 모드의 on-entry runnable 실행 (초기화) |
| 5 | trigger 제어 | 새 모드에서 허용된 runnable만 활성화 |
| 6 | ack (선택) | 비동기 전환이면 `Rte_SwitchAck`로 완료 통지 |
| 7 | 오류 (선택) | 전환 실패 시 BswM error event로 보고 |

## 중요한 성질

- **Mode switch는 ECU 로컬 통지**다. 원격 ECU는 mode request(통신) + proxy SWC를 통해 전달한다.
- **요청자와 사용자는 다를 수 있다.** requester가 자기 요청의 결과를 받으려면 user로도 등록해야 한다.
- BswM은 switch 결과를 기다리지 않고 다음 action을 진행할 수 있다 (async ack는 선택).
- 모드 전환은 **on-exit → on-transition → on-entry** 순서가 보장된다.
- 같은 모드로의 switch는 RTE 설정에 따라 무시될 수 있다 (conformance 규칙 참고).

**읽을 문서:** SWS RTE 4.4 Modes (p325~353) · SWS BswM 7.2, 10.2.73 `BswMRteSwitch` · EXP 2.3, 2.5.1, 2.5.3
