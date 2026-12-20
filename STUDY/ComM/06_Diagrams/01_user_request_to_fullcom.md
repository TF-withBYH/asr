# 01 — User request → FULL COMMUNICATION

> 근거: SWS ComM 7.2.4 (p48~52), 9.1/9.4 (p104~110), SRS 4.3.2.1

```mermaid
sequenceDiagram
    autonumber
    participant SWC as "SWC / User"
    participant RTE as RTE
    participant COMM as ComM
    participant BSWM as BswM
    participant BUSSM as "CanSM (BusSM)"
    participant NM as Nm Interface
    participant CAN as CAN Driver

    SWC->>RTE: request FULL communication
    RTE->>COMM: ComM_RequestComMode(user, COMM_FULL_COMMUNICATION)
    COMM->>COMM: user request 저장
    Note over COMM: channel = NO_COM_REQUEST_PENDING

    alt communication not allowed
        BSWM-->>COMM: ComM_CommunicationAllowed(channel, TRUE)
        Note over COMM: 대기 후 진행
    end

    COMM->>BUSSM: XXSM_RequestComMode(channel, COMM_FULL_COMMUNICATION)
    BUSSM->>CAN: controller/transceiver 시작
    CAN-->>BUSSM: bus ready
    BUSSM-->>COMM: ComM_BusSM_ModeIndication(channel, FULL)

    COMM->>NM: Nm_NetworkRequest(channel)
    NM->>CAN: NM 메시지 송신
    Note over COMM: FULL_COM_NETWORK_REQUESTED

    COMM-->>BSWM: BswM_ComM_CurrentMode(channel, FULL)
    COMM-->>RTE: Rte_Switch(ComM_CurrentMode, FULL)
    RTE-->>SWC: mode switch 통지
```

## 읽는 포인트

1. **User는 `FULL`/`NO`만 요청**한다. `SILENT`는 내부 상태다.
2. `ComM_CommunicationAllowed()`는 **EcuM/Flex에서 BswM이** 호출하는 gate다.
3. 통신 허가가 없으면 채널은 `REQUEST_PENDING`에 머문다. 요청을 버리지 않는다.
4. BusSM이 실제 버스 상태를 책임지고, ComM은 **모드만 요청**한다.
5. FULL 진입 후 `FULL_COM_NETWORK_REQUESTED` sub-state가 된다.
6. 모든 user request가 release되면 `FULL_COM_READY_SLEEP`으로 간다.
7. ComM은 상태 변화를 **BswM과 RTE user mode port 양쪽**에 알린다.
8. Dcm이 `ComM_DCM_ActiveDiagnostic()`을 호출하면 user request와 유사하게 FULL을 유지한다.
