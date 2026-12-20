# 01. SWC가 BswM을 통해 FullCom을 요청하는 흐름

> 시나리오: 애플리케이션 SWC가 "통신을 시작해 달라"고 요청 → BswM이 rule로 중재 → ComM이 CAN 채널을 Full Communication으로 전환.

## 전체 시퀀스

```mermaid
sequenceDiagram
    autonumber
    participant SWC as App SWC<br/>(mode requester)
    participant RTE as RTE
    participant BswM as BswM
    participant ComM as ComM
    participant Nm as Nm
    participant CanSM as CanSM
    participant CanIf as CanIf / CAN Driver
    participant Bus as CAN Bus

    SWC->>RTE: Rte_Write_ModeRequest(COMM_FULL_COMMUNICATION)
    RTE->>BswM: mode request indication<br/>(BswMModeRequestPort)

    Note over BswM: rule 평가<br/>예: SwcReqFullCom == TRUE

    opt 통신 허용이 아직 FALSE인 경우
        BswM->>ComM: ComM_CommunicationAllowed(Channel, TRUE)
    end

    BswM->>ComM: BswMComMModeSwitch<br/>ComM_RequestComMode(User, COMM_FULL_COMMUNICATION)
    Note over ComM: NO_COMMUNICATION -> REQUEST_PENDING

    ComM->>Nm: Nm_NetworkRequest(Channel)
    ComM->>CanSM: CanSM_RequestComMode(Channel, COMM_FULL_COMMUNICATION)
    CanSM->>CanIf: 컨트롤러 STARTED, PDU 모드 설정
    CanIf->>Bus: CAN frame 송수신 시작

    CanSM-->>ComM: ComM_BusSM_ModeIndication(Channel, FULL)
    Nm-->>ComM: ComM_Nm_NetworkMode(Channel)

    ComM-->>BswM: BswM_ComM_CurrentMode(Channel, FULL)
    ComM-->>RTE: Rte_Switch(ComModes = FULL)
    RTE-->>SWC: (선택) mode switch 통지
```

## 단계 설명

| # | 단계 | 핵심 |
|---|---|---|
| 1 | SWC → BswM | mode request는 **SenderReceiver(enum)** 통신. `Rte_Switch`가 아니다. |
| 2 | BswM rule 평가 | 예: `SwcReqFullCom == TRUE` (BswMModeCondition) |
| 3 | 통신 허용 | EcuM Flex에서는 BswM이 `ComM_CommunicationAllowed()`로 채널을 열어준다. |
| 4 | BswM → ComM | action `BswMComMModeSwitch`가 `ComM_RequestComMode(User, FULL)` 호출 |
| 5 | ComM → Nm/CanSM | Nm에 네트워크 요청, CanSM에 FULL 모드 요청 |
| 6 | 상태 통지 | CanSM/Nm이 ComM에 indication, ComM이 BswM/RTE에 현재 모드 통지 |
| 7 | SWC 통지 | ComM 모드를 SWC가 구독 중이면 `Rte_Switch`로 통지 |

## 관련 설정 (SWS BswM Ch10)

| 설정 | 역할 |
|---|---|
| `BswMModeRequestPort` | SWC의 요청을 BswM 입력으로 연결 (+ `BswMRequestProcessing`) |
| `BswMModeCondition` / `BswMLogicalExpression` | "FullCom 요청이 TRUE" 조건식 |
| `BswMRule` | 조건 → action list 연결 |
| `BswMComMModeSwitch` | `ComM_RequestComMode()` 호출 action |
| `BswMComMAllowCom` | `ComM_CommunicationAllowed()` 호출 action |

## 참고

- `ComM_RequestComMode()`의 첫 인자는 **User handle**이다 (Channel이 아님).
- ComM이 실제 Full로 가려면 **CommunicationAllowed = TRUE** 조건이 필요하다.
- 채널/버스별 차이는 CanSM → LinSM/FrSM/EthSM으로만 바뀌고 흐름은 동일하다.

**읽을 문서:** EXP 2.5.2 · SWS BswM 7.2, 10.2.53~10.2.55 · SWS ComM 9.4 (p110)
