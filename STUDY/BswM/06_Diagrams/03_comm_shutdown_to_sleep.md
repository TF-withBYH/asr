# 03. 통신 종료 → Sleep까지 (Network Shutdown)

> 시나리오: 마지막 통신 요청이 해제됨 → ComM이 SILENT를 거쳐 NO_COMMUNICATION으로 전환 → BswM shutdown rule → EcuM이 SLEEP 진입.

## 전체 시퀀스

```mermaid
sequenceDiagram
    autonumber
    participant App as App SWC
    participant BswM as BswM
    participant ComM as ComM
    participant Nm as Nm
    participant CanSM as CanSM
    participant CanIf as CanIf / CAN Driver
    participant EcuM as EcuM
    participant NvM as NvM

    App->>BswM: 통신 요청 해제 (NO_COMMUNICATION)
    BswM->>ComM: ComM_RequestComMode(User, COMM_NO_COMMUNICATION)

    Note over ComM: 마지막 FULL 요청 해제<br/>FULL -> SILENT
    ComM->>CanSM: CanSM_RequestComMode(Channel, SILENT)
    ComM->>Nm: Nm_PrepareBusSleepMode(Channel)
    ComM-->>BswM: BswM_ComM_CurrentMode(Channel, SILENT)
    ComM-->>CanIf: (Rte_Switch) ComModes = SILENT

    Note over Nm: 네트워크 해제 대기
    Nm-->>ComM: ComM_Nm_BusSleepMode(Channel)
    ComM->>CanSM: CanSM_RequestComMode(Channel, NO_COMMUNICATION)
    CanSM-->>ComM: ComM_BusSM_ModeIndication(Channel, NO_COMMUNICATION)
    ComM-->>BswM: BswM_ComM_CurrentMode(Channel, NO_COMMUNICATION)

    Note over BswM: 모든 채널 NO_COMMUNICATION<br/>shutdown rule 평가
    opt 데이터 보존이 필요한 경우
        BswM->>NvM: NvM_WriteAll() (user callout / 통합 코드)
        NvM-->>BswM: job 완료 indication
    end

    BswM->>EcuM: BswMEcuMSelectShutdownTarget(SLEEP)
    BswM->>EcuM: BswMEcuMGoDownHaltPoll / EcuM_GoDown()
    Note over EcuM: RUN -> POST_RUN -> SLEEP
    EcuM->>EcuM: EcuM_Shutdown(), sleep mode 설정
```

## ComM 채널 상태 전이

```mermaid
stateDiagram-v2
    [*] --> NO_COMMUNICATION
    NO_COMMUNICATION --> SILENT_COMMUNICATION: 마지막 요청 해제 또는 Limit
    SILENT_COMMUNICATION --> NO_COMMUNICATION: Nm BusSleep 확인
    SILENT_COMMUNICATION --> FULL_COMMUNICATION: 다시 요청
    FULL_COMMUNICATION --> SILENT_COMMUNICATION: 요청 해제
```

## 단계 설명

| # | 단계 | 핵심 |
|---|---|---|
| 1 | 요청 해제 | 사용자가 `COMM_NO_COMMUNICATION` 요청 (또는 마지막 요청 release) |
| 2 | FULL → SILENT | ComM이 **SILENT**(전환/shutdown 동기화 상태)로 이동 |
| 3 | Nm 준비 | `Nm_PrepareBusSleepMode()`로 네트워크 해제 준비 |
| 4 | SILENT → NO | Nm이 `ComM_Nm_BusSleepMode()`를 주면 버스 슬립 확정 |
| 5 | BswM 통지 | 각 전이마다 `BswM_ComM_CurrentMode()` indication |
| 6 | shutdown rule | 모든 채널이 NO이면 BswM이 shutdown action 실행 |
| 7 | NvM (선택) | 데이터 보존은 표준 BswM action이 아니라 **callout/통합 코드**로 처리 |
| 8 | EcuM | shutdown target 선택 후 `EcuM_GoDown()` → POST_RUN → SLEEP |

## 주의

- **SILENT_COMMUNICATION은 사용자가 요청할 수 없다.** shutdown 동기화용 중간 상태다.
- `ComM_LimitChannelToNoComMode(TRUE)`로 강제 종료하는 경로도 있다 (진단/오류 처리 등).
- Dcm이 활성 진단 중이면 ComM이 종료를 미룰 수 있다 (`ComM_DCM_ActiveDiagnostic`).
- `NvM_WriteAll()`은 BswM 표준 action 목록에 없다. `BswMUserCallout` 또는 EcuM/NvM 통합 코드로 호출한다.

**읽을 문서:** SWS ComM 9.3 Network shutdown (p107~109) · SWS ComM 7.2 (p39) · SWS EcuM 7.4 SHUTDOWN (p43), 7.5 SLEEP (p46) · EXP 3.3.4~3.3.5 (p38)
