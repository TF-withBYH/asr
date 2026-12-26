# 02 — Network shutdown (FULL → SILENT → NO)

> 근거: SWS ComM 7.2.3~7.2.4 (p47~52), 7.5 (p57~58), Ch9.3 (p106~110)

```mermaid
sequenceDiagram
    autonumber
    participant SWC as "SWC / User"
    participant COMM as ComM
    participant BSWM as BswM
    participant NM as Nm Interface
    participant BUSSM as CanSM
    participant CAN as CAN Driver

    SWC->>COMM: ComM_RequestComMode(user, COMM_NO_COMMUNICATION)
    COMM->>COMM: user request 해제
    Note over COMM: 마지막 request면<br/>FULL_COM_READY_SLEEP

    COMM->>NM: Nm_NetworkRelease(channel)
    Note over NM: NM는 다른 node와<br/>shutdown 동기화

    NM-->>COMM: ComM_Nm_PrepareBusSleepMode(channel)
    COMM->>BUSSM: XXSM_RequestComMode(channel, SILENT)
    Note over COMM: SILENT_COMMUNICATION<br/>수신 ON / 송신 OFF
    COMM-->>BSWM: BswM_ComM_CurrentMode(channel, SILENT)

    NM-->>COMM: ComM_Nm_BusSleepMode(channel)
    COMM->>BUSSM: XXSM_RequestComMode(channel, NO)
    BUSSM->>CAN: controller/transceiver sleep
    Note over COMM: NO_COMMUNICATION<br/>수신 OFF / 송신 OFF
    COMM-->>BSWM: BswM_ComM_CurrentMode(channel, NO)
```

## 읽는 포인트

1. **SILENT는 user가 요청하는 상태가 아니다.** Nm의 `PrepareBusSleepMode` indication으로 진입한다.
2. SILENT에서는 **수신은 유지하고 송신만 끈다.** 다른 ECU가 종료되는 동안 application signal 오류를 줄이기 위해서다.
3. `Nm_BusSleepMode` indication이 오면 `NO_COMMUNICATION`으로 간다.
4. `ComMNmVariant`에 따라 shutdown 동기화 보장이 다르다.
   - `FULL` / `PASSIVE`: 동기화 보장
   - `LIGHT` / `NONE` / `LINSLAVE`: 동기화 보장 없음 (toggle 위험)
5. `ComMTMinFullComModeDuration`은 startup 직후 불필요한 FULL/NO toggle을 막는다.
6. `ComMNmLightTimeout`은 LIGHT variant에서 NM 없이 종료할 때 사용한다.
7. `ComMResetAfterForcingNoComm=TRUE`이면 limit to NO_COMM 후 `BswM_ComM_InitiateReset()`을 호출한다.
