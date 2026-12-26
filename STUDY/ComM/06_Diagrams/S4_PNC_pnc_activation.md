# 03 — PNC activation

> 근거: SWS ComM 7.1 (p28~39), 7.1.3 PNC state machine, 7.1.4 PNC Gateway

```mermaid
sequenceDiagram
    autonumber
    participant PNCU as "PNC User (SWC)"
    participant COMM as ComM
    participant CH as ComM Channel
    participant COM as COM
    participant NM as Nm
    participant BSWM as BswM
    participant REMOTE as Remote ECU

    PNCU->>COMM: ComM_RequestComMode(user, COMM_FULL_COMMUNICATION)
    Note over COMM: user→PNC 매핑 확인
    COMM->>COMM: PNC state = COMM_PNC_REQUESTED
    COMM->>CH: PNC가 참조하는 channel FULL 요청
    CH->>NM: Nm_NetworkRequest(channel)
    NM-->>REMOTE: NM user data (EIRA bit = 1)

    COMM->>COM: Com_SendSignal(EIRA/ERA bit vector)
    COM-->>REMOTE: PNC bit 전파

    COMM-->>BSWM: BswM_ComM_CurrentPNCMode(PNC, REQUESTED)
    BSWM->>BSWM: PDU group / action list 실행
    Note over BSWM: PNC 관련 I-PDU group 활성화

    REMOTE-->>NM: remote PNC bit = 1
    NM-->>COM: Rx EIRA/ERA 갱신
    COM-->>COMM: ComM_COMCbk_<sn>()
    COMM->>COMM: PNC state = COMM_PNC_READY_SLEEP
    COMM-->>BSWM: BswM_ComM_CurrentPNCMode(PNC, READY_SLEEP)
```

## PNC 상태

```mermaid
stateDiagram-v2
    [*] --> PNC_NO_COMMUNICATION
    PNC_NO_COMMUNICATION --> PNC_REQUESTED: local user request<br/>or EcuM PNC wakeup
    PNC_REQUESTED --> PNC_READY_SLEEP: remote request only
    PNC_READY_SLEEP --> PNC_REQUESTED: local user request
    PNC_READY_SLEEP --> PNC_PREPARE_SLEEP: ComMPncPrepareSleepTimer expired
    PNC_PREPARE_SLEEP --> PNC_NO_COMMUNICATION: sleep 완료
    PNC_REQUESTED --> PNC_NO_COMMUNICATION: request 해제 / sleep
```

## 읽는 포인트

1. **PNC = 기능 묶음 단위 partial network.** 버스 전체를 깨우지 않고 필요한 ECU만 깨운다.
2. `ComM_PncModeType` 값은 `REQUESTED`, `READY_SLEEP`, `PREPARE_SLEEP`, `NO_COMMUNICATION`이다.
3. PNC 상태는 **EIRA/ERA bit vector**로 교환된다.
   - EIRA: external/internal request aggregation
   - ERA: external request aggregation (gateway)
4. **active PNC gateway**는 ERA를 집계/전파하고, **passive**는 자기 요청만 전달한다.
5. PNC 상태 변경은 `BswM_ComM_CurrentPNCMode()`로 BswM에 통지된다.
6. **PDU group 제어는 ComM이 아니라 BswM action**이 한다.
7. `ComMPncPrepareSleepTimer` 만료 후 `PREPARE_SLEEP`을 거쳐 `NO_COMMUNICATION`으로 간다.
8. 최대 PNC 수는 56개다.
9. PNC wakeup은 `ComM_EcuM_PNCWakeUpIndication()`으로 알린다.
