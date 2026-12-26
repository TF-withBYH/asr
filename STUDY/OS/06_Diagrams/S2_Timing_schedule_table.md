# 02 — Schedule Table와 동기화

> 근거: SWS OS 7.3~7.4 (p40~56), 8.4 ScheduleTable API (p134~173)
> 주기 Task 활성화를 Alarm과 ScheduleTable 중 무엇으로 선택할지: [`../05_Notes/S2_Timing_Alarm_vs_ScheduleTable.md`](../05_Notes/S2_Timing_Alarm_vs_ScheduleTable.md)

---

## 1. Schedule Table 구조

```mermaid
flowchart LR
    subgraph T["Schedule Table T (Duration 50)"]
        direction LR
        EP1["EP1<br/>offset 4<br/>TaskA"] --> EP2["EP2<br/>offset 12<br/>EventP:TaskC"]
        EP2 --> EP3["EP3<br/>offset 20<br/>TaskA, TaskE"]
        EP3 --> EP4["EP4<br/>offset 32<br/>EventQ:TaskC, TaskE"]
        EP4 --> EP5["EP5<br/>offset 40<br/>TaskB, TaskF"]
    end
    EP5 -->|"Final Delay 10"| END["logical end = 50"]
    END -.->|repeating| EP1
```

| 용어 | 의미 |
|---|---|
| Expiry Point | task activation / event setting을 수행하는 시점 |
| Offset | schedule table 시작 기준 tick |
| Duration | table modulus (tick) |
| Delay | 인접 expiry point 사이 tick |
| Initial Offset | 첫 expiry point offset |
| Final Delay | 마지막 EP ~ logical end |

---

## 2. 상태

```mermaid
stateDiagram-v2
    [*] --> STOPPED
    STOPPED --> RUNNING: StartScheduleTableAbs/Rel
    RUNNING --> STOPPED: StopScheduleTable / single-shot 끝
    RUNNING --> NEXT: NextScheduleTable
    NEXT --> RUNNING: current table 종료
```

Explicit synchronization이 추가되면:

```mermaid
stateDiagram-v2
    [*] --> STOPPED
    STOPPED --> WAITING: StartScheduleTableSynchron
    WAITING --> RUNNING: SyncScheduleTable (deviation > precision)
    WAITING --> RUNNING_AND_SYNCHRONOUS: SyncScheduleTable (deviation ≤ precision)
    RUNNING --> RUNNING_AND_SYNCHRONOUS: deviation ≤ precision
    RUNNING_AND_SYNCHRONOUS --> RUNNING: deviation > precision
    RUNNING --> STOPPED: StopScheduleTable
```

---

## 3. 시작/전환 API

```mermaid
sequenceDiagram
    autonumber
    participant APP as Task
    participant OS as OS
    APP->>OS: StartScheduleTableAbs(Tbl, 0)
    OS->>OS: initial expiry point at 0 + InitialOffset
    OS-->>APP: E_OK
    APP->>OS: NextScheduleTable(Tbl, Tbl2)
    OS->>OS: current table final expiry point까지 처리
    OS->>OS: Final Delay 후 Tbl2 시작
    OS-->>APP: E_OK
```

| API | 의미 |
|---|---|
| `StartScheduleTableAbs(Tbl, Start)` | absolute counter value에서 시작 |
| `StartScheduleTableRel(Tbl, Offset)` | now + Offset에서 시작 |
| `StopScheduleTable(Tbl)` | 즉시 중지 |
| `NextScheduleTable(Cur, Next)` | 현재 table 종료 후 전환 |
| `GetScheduleTableStatus(Tbl, &Status)` | 상태 조회 |
| `StartScheduleTableSynchron(Tbl)` | explicit sync, WAITING |
| `SyncScheduleTable(Tbl, Value)` | sync counter 제공 |
| `SetScheduleTableAsync(Tbl)` | explicit sync 중단 |

---

## 4. Implicit vs Explicit Sync

| 구분 | Implicit | Explicit |
|---|---|---|
| Sync source | drive counter 자체 | 별도 synchronization counter |
| Duration | `OsCounterMaxAllowedValue + 1` | sync counter modulus |
| 시작 | absolute만 | synchronous 또는 asynchronous |
| API | `StartScheduleTableAbs` | `StartScheduleTableSynchron` + `SyncScheduleTable` |
| 사용 예 | FlexRay/TTP time base | 주기적 global time broadcast |
| Drift 보정 | counter가 맞춰줌 | `MaxShorten` / `MaxLengthen` / precision |

> Explicit sync에서 `duration == sync counter modulus`이고 tick resolution이 같아야 한다.
> `StartScheduleTableSynchron()`은 sync count가 제공될 때까지 `WAITING` 상태다.

---

## 5. 직접 계산 예제

- Duration = 50, InitialOffset = 4, FinalDelay = 10
- `StartScheduleTableAbs(Tbl, 0)` → EP1은 counter 4에서 처리
- `StartScheduleTableRel(Tbl, 6)` at now=100 → EP1은 counter 110에서 처리
- Repeating이면 EP5 후 10 tick 뒤 EP1이 다시 처리된다.
