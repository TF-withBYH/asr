# S5 — Mode / Trigger / Lifecycle

> 근거: SWS RTE 4.4~4.6 (p325~369), 5.6.6/5.6.9/5.6.30~5.6.33
> 관련 노트: [`../05_Notes/S5_ModeTrigger_Modes.md`](../05_Notes/S5_ModeTrigger_Modes.md) · [`../05_Notes/S5_ModeTrigger_Triggers.md`](../05_Notes/S5_ModeTrigger_Triggers.md) · [`../05_Notes/S5_ModeTrigger_Lifecycle.md`](../05_Notes/S5_ModeTrigger_Lifecycle.md)

---

## 1. Mode manager / user

```mermaid
flowchart LR
    MM["Mode Manager<br/>BswM / ComM / EcuM / SWC"] -->|Rte_Switch / SchM_Switch| MI["Mode Machine Instance"]
    MI -->|notification| MU1["Mode User SWC"]
    MI -->|notification| MU2["Mode User BSW"]
    MI -->|Rte_SwitchAck| MM
```

| 역할 | 설명 |
|---|---|
| Mode manager | mode 전환을 시작. master state machine 보유 |
| Mode user | mode에 따라 runnable activation/disabling |
| Mode machine instance | manager의 `ModeDeclarationGroupPrototype`마다 하나 |
| `Rte_Switch` | non-blocking mode switch notification |
| `Rte_SwitchAck` | switch 완료 ack |
| `Rte_Mode` | 현재 mode 조회 |

---

## 2. Mode switch 순서 (synchronous)

```mermaid
sequenceDiagram
    autonumber
    participant MM as Mode Manager
    participant RTE as RTE/SchM
    participant EX as on-exit
    participant TR as on-transition
    participant EN as on-entry
    participant ACK as ack

    MM->>RTE: Rte_Switch(ModeGroup, NewMode)
    RTE->>RTE: activate mode disabling of next mode
    RTE->>RTE: wait disabled runnables terminate
    RTE->>EX: execute on-exit
    RTE->>RTE: wait on-exit terminate
    RTE->>TR: execute on-transition
    RTE->>RTE: wait on-transition terminate
    RTE->>EN: execute on-entry
    RTE->>RTE: wait on-entry terminate
    RTE->>RTE: deactivate previous mode disabling
    RTE->>ACK: trigger ModeSwitchedAckEvent
```

| 단계 | 내용 |
|---|---|
| 1 | next mode의 mode disabling 활성화 |
| 2 | disabled runnable 종료 대기 (sync만) |
| 3 | on-exit 실행/대기 (sync만) |
| 4 | on-transition 실행/대기 (sync만) |
| 5 | on-entry 실행/대기 (sync만) |
| 6 | previous mode disabling 해제 |
| 7 | `ModeSwitchedAckEvent` |

> Asynchronous mode switch는 대기 조건을 생략한다.
> 모든 mode user가 asynchronous를 지원할 때만 사용한다.

---

## 3. Mode disabling

```mermaid
flowchart TB
    EV["RTEEvent"] --> CHK{"mode disabling active?"}
    CHK -->|yes| BLOCK["activation 차단"]
    CHK -->|no| RUN["runnable 실행"]
    BLOCK -.->|"running runnable은 kill하지 않음"| RUN
```

- mode disabling dependency는 **새 activation만** 막는다.
- 이미 실행 중인 runnable은 kill하지 않는다.
- mode 진입/이탈 transition 동안에도 active.
- `RteModeToScheduleTableRef`로 mode별 schedule table을 전환할 수 있다.

---

## 4. Trigger

| 종류 | Source API | Sink event | 대상 |
|---|---|---|---|
| External | `Rte_Trigger` | `ExternalTriggerOccurredEvent` | SWC |
| Inter-runnable | `Rte_IrTrigger` | `InternalTriggerOccurredEvent` | 같은 SWC |
| Inter-BSW | `SchM_Trigger`, `SchM_ActMainFunction` | `BswExternal/InternalTriggerOccurredEvent` | BSW |
| Inter-ECU | COM signal | `ExternalTriggerOccurredEvent` | 다른 ECU |

```mermaid
sequenceDiagram
    autonumber
    participant SRC as Trigger Source
    participant RTE as RTE
    participant SNK as Trigger Sink
    SRC->>RTE: Rte_Trigger(trigger)
    alt no queue or queue empty
        RTE->>SNK: activate runnable
    else queue configured
        RTE->>RTE: enqueue trigger
    end
    SNK-->>RTE: runnable 종료
    RTE->>RTE: dequeue (마지막이면 재activation 없음)
```

- queuing은 `RteTriggerSourceQueueLength`/`RteBswTriggerSourceQueueLength` > 0일 때.
- queue는 counter에 가깝다.
- direct function call 최적화 조건: same partition, no minimum start distance, no queue 등.
- n:1 trigger (여러 source → 하나의 sink trigger)는 지원하지 않는다.

---

## 5. Lifecycle

```mermaid
sequenceDiagram
    autonumber
    participant ECUM as EcuM
    participant SCHM as SchM
    participant RTE as RTE
    ECUM->>SCHM: SchM_Init()
    SCHM->>SCHM: BSW mode machine init
    ECUM->>RTE: Rte_Start()
    RTE->>RTE: RTE mode machine init
    RTE->>RTE: common mode on-entry / init batch
    Note over RTE: scheduling
    ECUM->>RTE: Rte_Stop()
    ECUM->>SCHM: SchM_Deinit()
```

| API | 역할 |
|---|---|
| `SchM_Init` | BSW Scheduler 초기화, BSW mode machine 초기화 |
| `SchM_Start` | BSW scheduling 시작 |
| `SchM_StartTiming` | BswTimingEvent activation 시작 |
| `Rte_Start` | RTE 초기화, mode machine/init runnable |
| `Rte_Stop` | RTE 종료 |
| `SchM_Deinit` | BSW Scheduler 종료 |
| `Rte_PartitionTerminated` | partition 종료 통지 |
| `Rte_PartitionRestarting` | partition restart 통지 |
| `Rte_RestartPartition` | partition restart 요청 |
