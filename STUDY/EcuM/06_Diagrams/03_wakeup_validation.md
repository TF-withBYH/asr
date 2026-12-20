# 03 — Wakeup validation sequence

> 근거: SWS EcuM 7.6 (p54~63), 9.2 Wakeup Sequences (p152~173)

---

## 1. 상태 전이

```mermaid
stateDiagram-v2
    [*] --> NONE
    NONE --> PENDING: EcuM_SetWakeupEvent(source)
    PENDING --> VALIDATED: EcuM_ValidateWakeupEvent(source)
    PENDING --> EXPIRED: validation timeout
    PENDING --> NONE: EcuM_ClearWakeupEvent(source)
    VALIDATED --> NONE: wakeup 처리 완료 / clear
    EXPIRED --> NONE: 재시도 또는 clear
```

| 상태 | 의미 | 확인 API |
|---|---|---|
| 없음 | wakeup event 없음 | - |
| `PENDING` | wakeup 후보가 감지됨. 아직 진짜 wakeup 아님 | `EcuM_GetPendingWakeupEvents()` |
| `VALIDATED` | validation 통과. 진짜 wakeup | `EcuM_GetValidatedWakeupEvents()` |
| `EXPIRED` | validation timeout. 가짜/불량 wakeup | `EcuM_GetExpiredWakeupEvents()` |

---

## 2. 시퀀스

```mermaid
sequenceDiagram
    autonumber
    participant DRV as Wakeup Source Driver
    participant ECUM as EcuM
    participant BSWM as BswM
    participant COM as ComM

    DRV->>ECUM: EcuM_CheckWakeup(source)
    ECUM->>DRV: <Module>_CheckWakeup()
    DRV-->>ECUM: EcuM_SetWakeupEvent(source)
    ECUM->>ECUM: source = PENDING
    ECUM->>BSWM: BswM_EcuM_CurrentWakeup(PENDING)

    Note over ECUM: UP phase / WakeupValidation
    ECUM->>ECUM: EcuM_MainFunction()
    ECUM->>DRV: EcuM_CheckValidation / validation callout
    alt validation 성공
        DRV-->>ECUM: EcuM_ValidateWakeupEvent(source)
        ECUM->>ECUM: source = VALIDATED
        ECUM->>BSWM: BswM_EcuM_CurrentWakeup(VALIDATED)
        opt communication channel
            ECUM->>COM: ComM_EcuM_WakeUpIndication(channel)
        end
    else timeout
        ECUM->>ECUM: source = EXPIRED
        ECUM->>BSWM: BswM_EcuM_CurrentWakeup(EXPIRED)
    end
```

## 읽는 포인트

1. **wakeup event를 기록하는 것과 validation하는 것은 별개**다.
2. `EcuM_SetWakeupEvent()`는 driver/complex driver가 호출하는 **callback**이다.
3. `EcuM_ValidateWakeupEvent()`는 validation을 통과했음을 알리는 callback이다.
4. validation timeout 안에 validate되지 않으면 **EXPIRED**가 된다.
5. 통신 채널 wakeup이면 ComM에 `ComM_EcuM_WakeUpIndication()`으로 알린다.
6. PNC wakeup이면 `ComM_EcuM_PNCWakeUpIndication()`을 사용한다.
7. alarm clock도 wakeup source처럼 pending이 되지만, 시간 기반으로 별도 처리된다.
