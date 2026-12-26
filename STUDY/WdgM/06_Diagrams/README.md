# 06_Diagrams — WdgM 다이어그램

Mermaid 문법이라 VS Code의 *Mermaid Chart* 확장이나 [mermaid.live](https://mermaid.live)에서 바로 렌더링됩니다.
**읽기만 하지 말고, 빈 종이에 직접 다시 그려보세요.**

---

## 1. 전체 구조

```mermaid
flowchart TB
    subgraph SE["Supervised Entities"]
        SWC["SWC / BSW / CDD"]
        SWC2["MainFunction"]
    end

    subgraph WDGM["WdgM"]
        CHECK["Checkpoint / Alive<br/>Deadline / Logical"]
        STATUS["Local / Global<br/>Supervision Status"]
        TRIG["Watchdog trigger<br/>condition"]
    end

    subgraph LOWER["Watchdog chain"]
        WDGM_IF["WdgIf"]
        WDGM_DRV["Wdg driver"]
        HW["Hardware watchdog"]
    end

    subgraph OUT["Error / status consumers"]
        RTE["RTE mode port"]
        DEM["DEM"]
        BSWM["BswM"]
        MCU["Mcu"]
    end

    SWC -->|WdgM_CheckpointReached| CHECK
    SWC2 -->|WdgM_CheckpointReached| CHECK
    CHECK --> STATUS
    STATUS --> TRIG
    TRIG -->|WdgIf_SetTriggerCondition| WDGM_IF
    WDGM_IF --> WDGM_DRV
    WDGM_DRV --> HW
    STATUS -->|mode port| RTE
    STATUS -->|Dem_SetEventStatus| DEM
    STATUS -->|BswM_WdgM_RequestPartitionReset| BSWM
    STATUS -->|Mcu_PerformReset| MCU
    ECUM["EcuM"] -->|WdgM_Init / WdgM_DeInit| WDGM
```

---

## 2. Local Supervision Status

```mermaid
stateDiagram-v2
    [*] --> DEACTIVATED
    DEACTIVATED --> OK: mode에서 SE 활성화
    OK --> FAILED: Alive 실패<br/>(tolerance > 0)
    OK --> EXPIRED: Alive 실패(tolerance=0)<br/>or Deadline/Logical 실패
    FAILED --> OK: Alive 회복<br/>(tolerance counter = 1)
    FAILED --> EXPIRED: tolerance 초과<br/>or Deadline/Logical 실패
    OK --> DEACTIVATED: mode에서 SE 비활성화
    FAILED --> DEACTIVATED: mode에서 SE 비활성화
    EXPIRED --> EXPIRED: 유지 (DeInit 전까지)
```

| 상태 | 의미 |
|---|---|
| `OK` | 모든 감시 결과 correct |
| `FAILED` | Alive 실패했지만 tolerance 남음 |
| `EXPIRED` | Deadline/Logical 실패 또는 Alive tolerance 초과 |
| `DEACTIVATED` | 현재 mode에서 감시 비활성 |

---

## 3. Global Supervision Status

```mermaid
stateDiagram-v2
    [*] --> DEACTIVATED
    DEACTIVATED --> OK: WdgM_Init
    OK --> FAILED: local FAILED 존재<br/>(EXPIRED 없음)
    OK --> EXPIRED: local EXPIRED 존재<br/>(expired tolerance > 0)
    OK --> STOPPED: local EXPIRED 존재<br/>(expired tolerance = 0)
    FAILED --> OK: 모든 SE OK/DEACTIVATED
    FAILED --> EXPIRED: local EXPIRED 존재<br/>(tolerance > 0)
    FAILED --> STOPPED: local EXPIRED 존재<br/>(tolerance = 0)
    EXPIRED --> STOPPED: expired cycle > tolerance
    STOPPED --> STOPPED: 유지
    OK --> DEACTIVATED: WdgM_DeInit
    FAILED --> DEACTIVATED: WdgM_DeInit
```

> `STOPPED`가 되면 `WdgM_MainFunction`이 watchdog trigger condition을 **0**으로 설정한다.
> 이 상태에서는 hardware watchdog이 만료되어 reset이 발생한다.

---

## 4. 상세 시퀀스

| 파일 | 흐름 | 한 줄 요약 |
|---|---|---|
| [`S3_Alive_supervision_cycle.md`](S3_Alive_supervision_cycle.md) | Checkpoint → MainFunction → trigger | 감시 주기 |
| [`S4_DeadlineLogical_alive_deadline_logical.md`](S4_DeadlineLogical_alive_deadline_logical.md) | Alive / Deadline / Logical 비교 | 3종 감시 |
| [`S5_FailureAPI_failure_to_reset.md`](S5_FailureAPI_failure_to_reset.md) | local 실패 → global → reset | 실패 반응 |

---

## 5. 직접 그려볼 것 (연습)

1. SE 1개에 CP 3개를 두고 Alive만 설정한 경우의 supervision cycle
2. CP1 → CP2 Deadline(10~20ms) 설정과 위반 시나리오
3. Internal graph `CP0 → CP1 → CP2`, `CP2 → CP0` loop의 activity flag 변화
4. Local `OK → FAILED → EXPIRED`와 Global 상태 변화
5. `EXPIRED → STOPPED`까지 expired cycle counter 계산
