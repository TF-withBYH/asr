# 03 — Failure → reset

> 근거: SWS WdgM 7.1.3~7.1.4 (p31~39), 7.2 (p52~53), 7.3 (p54~56)

```mermaid
sequenceDiagram
    autonumber
    participant SE as Supervised Entity
    participant WDGM as WdgM
    participant RTE as RTE
    participant DEM as DEM
    participant BSWM as BswM
    participant MCU as Mcu
    participant WDGM_IF as WdgIf
    participant HW as Hardware watchdog

    Note over SE: Checkpoint 누락 / 순서 위반
    SE--xWDGM: (기대한 CheckpointReached 없음)
    WDGM->>WDGM: Local Status = FAILED 또는 EXPIRED

    alt SE에 partition이 설정됨
        WDGM->>BSWM: BswM_WdgM_RequestPartitionReset()
        BSWM->>BSWM: partition restart/shutdown action
    end

    WDGM->>RTE: local mode port (FAILED/EXPIRED)
    WDGM->>RTE: global mode port (FAILED/EXPIRED)
    RTE-->>SE: mode switch notification

    alt expired tolerance 초과
        WDGM->>WDGM: Global Status = STOPPED
        WDGM->>DEM: Dem_SetEventStatus(WDGM_E_SUPERVISION)
        alt WdgMImmediateReset = TRUE
            WDGM->>MCU: Mcu_PerformReset()
        else
            WDGM->>WDGM_IF: WdgIf_SetTriggerCondition(device, 0)
            WDGM_IF-->>HW: trigger 중단
            HW->>HW: watchdog 만료 → ECU reset
        end
    else tolerance 남음
        Note over WDGM: FAILED/EXPIRED 유지<br/>software recovery 대기
    end
```

## 에러 반응 표

| 반응 | 상대 | API / 동작 | 조건 |
|---|---|---|---|
| SWC 통지 | RTE | local/global mode port | Local/Global status 변경 |
| 진단 이벤트 | DEM | `Dem_SetEventStatus(WDGM_E_SUPERVISION)` | global STOPPED + `WdgMDemStoppedSupervisionReport=TRUE` |
| partition reset | BswM | `BswM_WdgM_RequestPartitionReset()` | local FAILED + `WdgMEcucPartitionRef` 설정 |
| 즉시 MCU reset | Mcu | `Mcu_PerformReset()` | global STOPPED + `WdgMImmediateReset=TRUE` |
| watchdog reset | WdgIf/Wdg | trigger condition = 0 | global STOPPED |
| mode 전환 실패 | DEM | `Dem_SetEventStatus(WDGM_E_SET_MODE)` | `WdgIf_SetMode` 실패 |

## 읽는 포인트

1. **Local FAILED**는 아직 회복 가능한 상태다. partition reset/RTE 통지로 복구를 시도할 수 있다.
2. **Local EXPIRED**는 Deadline/Logical 실패 또는 Alive tolerance 초과다.
3. **Global STOPPED**가 되면 watchdog trigger를 멈춘다. 이것이 최종 reset 경로다.
4. `WdgMExpiredSupervisionCycleTol`은 `EXPIRED → STOPPED` 전환을 지연시킨다.
5. `WdgMImmediateReset=TRUE`이면 HW watchdog 만료를 기다리지 않고 `Mcu_PerformReset()`을 호출한다.
6. immediate reset이 켜지면 RTE mode notification은 제공되지 않는다 (SRS 09169).
7. partition reset은 **WdgM이 직접 하지 않고 BswM에 요청**한다.
8. `WdgM_PerformReset()`은 감시 상태와 무관하게 watchdog reset을 유발하는 서비스다.
