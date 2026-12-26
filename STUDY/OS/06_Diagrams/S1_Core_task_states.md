# 01 — Task 상태와 스케줄링

> 근거: SWS OS 7.1 (p36~39), 7.6 (p57~60), 8.4 Task/Event/Resource API (p134~173)
> Resource 상세(PCP/ceiling/LIFO·오류): [`S1_Core_Resource_PriorityCeiling.md`](../05_Notes/S1_Core_Resource_PriorityCeiling.md)
> 스케줄링 시나리오 타임라인: [`S1_Core_Scheduling_Scenarios.md`](../05_Notes/S1_Core_Scheduling_Scenarios.md)

---

## 1. Task 상태 전이

```mermaid
stateDiagram-v2
    [*] --> SUSPENDED
    SUSPENDED --> READY: ActivateTask()
    READY --> RUNNING: scheduler dispatch
    RUNNING --> READY: preemption (higher priority)
    RUNNING --> SUSPENDED: TerminateTask()
    RUNNING --> WAITING: WaitEvent() (Extended only)
    WAITING --> READY: SetEvent()
    READY --> SUSPENDED: ChainTask() (self)
    RUNNING --> SUSPENDED: ChainTask() (self)
```

| 상태 | 설명 |
|---|---|
| `SUSPENDED` | activation되지 않음 |
| `READY` | 실행 가능, 우선순위 대기 |
| `RUNNING` | CPU 점유 |
| `WAITING` | event 대기 (Extended Task만) |

---

## 2. Basic vs Extended

| 항목 | Basic | Extended |
|---|---|---|
| `WaitEvent()` | 불가 | 가능 |
| `SetEvent()` 수신 | 불가 | 가능 |
| 상태 수 | 3 (SUSPENDED/READY/RUNNING) | 4 (+WAITING) |
| 전형적 매핑 | Cat1 runnable, BSW main function | Cat2 runnable, 긴 시퀀스 |

---

## 3. 우선순위 스케줄링

```mermaid
sequenceDiagram
    autonumber
    participant LOW as Task Low (prio 1)
    participant HIGH as Task High (prio 3)
    participant OS as Scheduler
    LOW->>OS: ActivateTask(High)
    OS->>HIGH: preempt Low
    HIGH->>OS: TerminateTask()
    OS->>LOW: resume Low
```

- 높은 우선순위 Task가 READY가 되면 즉시 선점한다.
- 같은 우선순위는 activation 순서(FIFO)로 스케줄된다.
- `Schedule()`은 cooperative reschedule point다.
- Non-preemptive task는 같은 코어에서 선점되지 않는다. (다른 코어는 병렬 실행)

---

## 4. Resource / Event

### Resource

- 같은 코어 내 task/ISR 간 mutual exclusion.
- OSEK priority ceiling protocol 사용.
- `GetResource()`, `ReleaseResource()`.
- 중첩 호출 가능하지만 LIFO로 release해야 한다.

### Event

- Extended Task만 사용.
- `SetEvent(TaskID, Mask)`, `WaitEvent(Mask)`, `ClearEvent(Mask)`, `GetEvent(TaskID, &Mask)`.
- Event는 task 소유이며 access right가 필요하다.

---

## 5. ISR 모델

```mermaid
flowchart LR
    IRQ["Interrupt request"] --> CAT{"Category?"}
    CAT -->|1| C1["Cat1 ISR<br/>OS bypass"]
    CAT -->|2| C2["Cat2 ISR<br/>OS wrapper"]
    C2 --> PROT["protection / timing"]
    C1 --> HW["direct HW handling"]
```

| 구분 | Category 1 | Category 2 |
|---|---|---|
| OS 개입 | 없음 | 있음 |
| 보호 | 불가 | memory/timing/service |
| API | 제한 | 일부 Task API |
| 사용 | 초고속/특수 | 일반 peripheral |

> 보호가 필요한 시스템에서는 Cat1 ISR을 피하거나 trusted OS-Application에만 둔다.
