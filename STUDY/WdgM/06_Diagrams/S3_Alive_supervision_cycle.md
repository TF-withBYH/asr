# 01 — Supervision cycle

> 근거: SWS WdgM 7.1.5 (p39~42), 7.1.3~7.1.4 (p31~39), 7.3.2 (p54~55)

```mermaid
sequenceDiagram
    autonumber
    participant SE as Supervised Entity
    participant WDGM as WdgM
    participant WDGM_MAIN as WdgM_MainFunction
    participant WDGM_IF as WdgIf
    participant WDG as Wdg driver

    Note over WDGM_MAIN: supervision cycle 시작
    SE->>WDGM: WdgM_CheckpointReached(SEID, CPID)
    WDGM->>WDGM: Alive counter++
    WDGM->>WDGM: Deadline 검사 (start→end)
    WDGM->>WDGM: Logical 검사 (graph)
    Note over WDGM: local result 갱신

    WDGM_MAIN->>WDGM: Alive counter 검사 (reference cycle)
    WDGM->>WDGM: Local Status 계산
    WDGM->>WDGM: Global Status 계산
    alt global OK / FAILED / EXPIRED
        WDGM->>WDGM_IF: WdgIf_SetTriggerCondition(device, condition)
    else global STOPPED
        WDGM->>WDGM_IF: WdgIf_SetTriggerCondition(device, 0)
    end
    WDGM_IF->>WDG: trigger 조건 전달
    WDG->>WDG: hardware watchdog trigger
```

## 읽는 포인트

1. **Checkpoint 보고 시점** (`WdgM_CheckpointReached`)에 Deadline/Logical이 계산된다.
2. **Alive counter 검사와 상태 계산**은 `WdgM_MainFunction`에서 한다.
3. `WdgM_MainFunction`은 매 `WdgMSupervisionCycle`마다 실행되어야 한다.
4. `WdgM_MainFunction`은 Alive 검사 후 **Local → Global** 순서로 상태를 계산한다.
5. Global 상태가 `OK`/`FAILED`/`EXPIRED`이면 정상 trigger condition을 설정한다.
6. Global 상태가 `STOPPED`이면 trigger condition을 **0**으로 설정한다.
7. 감시 task는 SE task와 **분리**하는 것이 권장된다. (deadlock 시 MainFunction도 멈추면 감시 불가)
