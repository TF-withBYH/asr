# S1_Core — OS 스케줄링 시나리오 모음 (43)

> 근거: SWS OS **7.1** (Core OS, p36~39), **7.2~7.4** (Counter/Alarm/ScheduleTable, p39~56), **7.7.2** (Timing Protection, p64~69), **7.9** (Multi-Core, p82~108), **7.12** (Hooks), **8.4** (API, p134~173), **10.2** (설정)
> 관련: [`S1_Core_task_states.md`](../06_Diagrams/S1_Core_task_states.md) · [`S1_Core_interrupt_flow.md`](../06_Diagrams/S1_Core_interrupt_flow.md) · [`S1_Core_Resource_PriorityCeiling.md`](S1_Core_Resource_PriorityCeiling.md) · [`S1_Core_OS_Entities.md`](../01_Concept/S1_Core_OS_Entities.md) · [`S2_Timing_Alarm_vs_ScheduleTable.md`](S2_Timing_Alarm_vs_ScheduleTable.md) · [`S3_Protection_TimingProtection.md`](S3_Protection_TimingProtection.md) · [`S3_Protection_ServiceProtection_ErrorHandling.md`](S3_Protection_ServiceProtection_ErrorHandling.md) · [`S4_MultiCore_Core_and_Partition.md`](../01_Concept/S4_MultiCore_Core_and_Partition.md) · [`S6_API_OS_API_Reference.md`](S6_API_OS_API_Reference.md) · [`Sx_연계_ExclusiveArea_SchM.md`](Sx_연계_ExclusiveArea_SchM.md) · [`00_ROADMAP.md`](../00_ROADMAP.md)

> 이 노트는 "**어떤 사건이 와도 스케줄러가 누구를 RUNNING으로 두는가**"를 케이스별 타임라인으로 정리한다.
> 모두 **단일 코어** 기준이며, 멀티코어/Spinlock은 마지막 §7에서 다룬다.
> ★ = 먼저 눈에 익혀야 하는 핵심 케이스.
>
> **시각화:** 각 시나리오는 **CPU 실행 타임라인(Gantt)** SVG로 삽입되어 있다. PNG는 `../06_Diagrams/scheduling/png/`, SVG는 `../06_Diagrams/scheduling/svg/`.
> 통합 HTML 뷰어: [`S1_Core_scheduling_scenarios.html`](../06_Diagrams/scheduling/S1_Core_scheduling_scenarios.html) (카테고리 필터·43개 타임라인)

---

## 0. 표기와 읽는 법

- **우선순위는 숫자가 클수록 높다.** (예: p4 > p2 > p1)
- Task 상태 약어: `RUN`(RUNNING) / `RDY`(READY) / `WAIT`(WAITING) / `SUSP`(SUSPENDED)
- Resource를 점유하면 Task의 **유효 우선순위**가 `max(기본 prio, 보유 Resource ceiling)`이 된다. 그림에서는 `p1→3`처럼 표기.
- `D` = dispatch(재스케줄링) 시점.
- §0.1 decision flow는 분기 논리를 설명하는 flowchart이고, §1~§7의 43개 시나리오는 모두 **CPU 실행 타임라인(Gantt)** 이다.
- 각 시나리오 공통 템플릿: **전제 → 타임라인 → 결과/규칙 → 관련 API·설정·함정**

### 0.1 한 장 decision flow

```mermaid
flowchart TB
    EV["스케줄링 계기<br/>Task API / Cat2 ISR 종료 / Alarm·ScheduleTable expiry"] --> BLK{"현재 CPU를 넘길 수 없는 조건?"}
    BLK -->|"Non-preemptive Task가 RUNNING"| NP["종료 또는 Schedule()까지<br/>현재 Task 계속"]
    BLK -->|"PCP Resource 보유"| EFF["현재 Task 유효 prio =<br/>max(기본 prio, ceiling)"]
    BLK -->|"해당 없음"| EFF
    EFF --> CMP{"READY 최고 prio ><br/>현재 유효 prio?"}
    CMP -->|"Yes"| SW["Dispatch<br/>High: RUN, 이전 RUN: RDY"]
    CMP -->|"No"| KEEP["현재 RUNNING 유지"]
```

> 이 flow 밖의 예외:
> - **Cat1 ISR**은 OS를 거치지 않으므로 이 flow 자체에 들어오지 않는다. (I-05)
> - **Interrupt disable/suspend**는 ISR 도착 자체를 pending으로 늦춘다. (I-06, I-07)
> - **Spinlock 보유 중**에는 `TerminateTask`/`ChainTask`/`WaitEvent`/`Schedule` 같은 전환 API가 `E_OS_SPINLOCK`으로 거부된다. (C-06)
> - **같은 우선순위**는 더 높지 않으므로 선점하지 않고 READY FIFO 순서를 탄다. (T-03)

### 0.2 dispatch가 일어나는 지점

| 계기 | dispatch 시점 |
|---|---|
| Task API | 서비스 처리 직후 OS가 재평가 (`ActivateTask`, `ChainTask`, `TerminateTask`, `WaitEvent`, `SetEvent`, `ReleaseResource`, `Schedule` 등) |
| Cat2 ISR | ISR user code가 끝나고 **OS 재진입**한 시점 (ISR 안에서 Task가 바로 실행되는 것은 아님) |
| Alarm / ScheduleTable | expiry action 처리 후 tick/OS context가 Task로 복귀하기 전 |
| Protection / OS-App 종료 | 강제 종료·누수 Resource 해제 처리 후 |
| 초기화 | `StartOS()` 후 첫 dispatch (autostart Task/Alarm/ScheduleTable 반영), READY가 없으면 Idle |

> **§1~§7 타임라인 읽는 법:** 각 행은 `CPU` / Task / ISR / 자원(Resource·Spinlock) / 보호 hook 이다.
> 진한 막대=`RUN`, 빗금=`READY`(또는 lock/hold), 점선=`WAIT`, 노란 점선=pending IRQ.
> 상단 번호(①②…)는 사건 순서이고, **청록색 점선과 ▽ dispatch**가 Task 전환 지점이다.
> `eff p1→3`은 PCP로 유효 우선순위가 승격됐다는 뜻이다.

---

## 1. Task 기본 (`T-01`~`T-08`)

### T-01. High가 READY가 되면 Low를 즉시 선점 ★

- **전제:** `L`(p1) RUNNING. `L`이 `ActivateTask(H)` 호출. `H`(p4) SUSPENDED→READY.

![T-01 스케줄링 타임라인](../06_Diagrams/scheduling/svg/T-01.svg)

> PNG: [`T-01.png`](../06_Diagrams/scheduling/png/T-01.png) · [통합 뷰어에서 보기](../06_Diagrams/scheduling/S1_Core_scheduling_scenarios.html#T-01)

- **결과:** `H`가 즉시 RUNNING, `L`은 READY. `H`가 종료/블록하면 `L`이 복귀.
- **규칙:** 우선순위가 더 높은 Task가 READY가 되는 모든 경로(Task API, Cat2 ISR exit, Alarm/ScheduleTable)에 적용.
- **함정:** ISR 안에서 activate한 경우 ISR 안에서 dispatch되지 않고 **ISR exit**에서 일어난다(I-02).

---

### T-02. High가 실행 중일 때 Low가 READY가 되면 대기

- **전제:** `H`(p4) RUNNING. `L`(p1)이 `ActivateTask` 또는 ISR 등으로 READY.

![T-02 스케줄링 타임라인](../06_Diagrams/scheduling/svg/T-02.svg)

> PNG: [`T-02.png`](../06_Diagrams/scheduling/png/T-02.png) · [통합 뷰어에서 보기](../06_Diagrams/scheduling/S1_Core_scheduling_scenarios.html#T-02)

- **결과:** `H`가 계속 RUNNING. `L`은 READY 큐에서 대기한다. `H`가 종료/블록해야 `L`이 실행.
- **규칙:** READY가 되었다고 무조건 선점하는 것이 아니라 **현재 유효 우선순위보다 높아야** 한다.
- **함정:** `L`이 활성화되어 있다고 해서 `H`가 도중에 멈추지 않는다. 자원 경합이 없으면 High는 끝까지 달린다.

---

### T-03. 같은 우선순위 Task가 READY가 되면 선점하지 않음

- **전제:** `A`(p2) RUNNING. `B`(p2)가 `ActivateTask(B)`로 READY.

![T-03 스케줄링 타임라인](../06_Diagrams/scheduling/svg/T-03.svg)

> PNG: [`T-03.png`](../06_Diagrams/scheduling/png/T-03.png) · [통합 뷰어에서 보기](../06_Diagrams/scheduling/S1_Core_scheduling_scenarios.html#T-03)

- **결과:** `B`는 READY 대기, `A`는 계속 실행. `A`가 종료/블록하면 READY 큐의 **activation 순서(FIFO)** 로 `B`가 실행.
- **규칙:** 동일 우선순위는 우선순위 비교로 이기지 못한다. activation 순서가 tie-breaker.
- **함정:** Multi-core에서는 같은 우선순위라도 **다른 코어면 병렬 실행**된다(C-01). FIFO 보장은 같은 코어 안에서만.

---

### T-04. Non-preemptive Task는 High가 READY여도 끝까지 실행

- **전제:** `N`(p3)은 non-preemptive 설정. `N` RUNNING 중 `H`(p4)가 READY.

![T-04 스케줄링 타임라인](../06_Diagrams/scheduling/svg/T-04.svg)

> PNG: [`T-04.png`](../06_Diagrams/scheduling/png/T-04.png) · [통합 뷰어에서 보기](../06_Diagrams/scheduling/S1_Core_scheduling_scenarios.html#T-04)

- **결과:** `N`이 `TerminateTask()`/`ChainTask()`/`WaitEvent()`/`Schedule()` 등으로 스스로 양보할 때까지 `H`는 READY로 대기.
- **규칙:** `OsTaskSchedule`이 non-preemptive인 Task는 **Task에 의한 선점만** 막는다. ISR은 인터럽트가 허용되어 있으면 여전히 진입한다.
- **함정:** `SuspendAllInterrupts`로 ISR까지 막으면 더 넓은 범위가 지연된다(I-06). non-preemptive와 interrupt disable을 혼동하지 말 것.
- **API/설정:** `OsTaskSchedule` (Task별 설정), `Schedule()`.

---

### T-05. `TerminateTask()` → READY 최고 우선순위로 dispatch

- **전제:** `H`(p4) RUNNING. READY에 `M`(p2), `L`(p1)가 있고 `M`이 더 높음. `H`가 `TerminateTask()` 호출.

![T-05 스케줄링 타임라인](../06_Diagrams/scheduling/svg/T-05.svg)

> PNG: [`T-05.png`](../06_Diagrams/scheduling/png/T-05.png) · [통합 뷰어에서 보기](../06_Diagrams/scheduling/S1_Core_scheduling_scenarios.html#T-05)

- **결과:** `H`는 SUSPENDED, `M`이 RUNNING, `L`은 READY. READY가 없으면 Idle Task가 실행된다.
- **규칙:** 종료 시점에 **READY 전체를 다시 평가**해 최고 우선순위 하나만 dispatch.
- **함정:** Task entry function에서 `TerminateTask()`/`ChainTask()` 없이 return하면 OS가 해당 Task를 자동 종료하고 보유 Resource를 해제하지만, ErrorHook에 `E_OS_MISSINGEND`가 통지된다(`SWS_Os_00069`, `SWS_Os_00070`).

---

### T-06. `ChainTask(B)` → 종료와 B activation을 원자적으로

- **전제:** `A`(p2) RUNNING, `C`(p1) READY, `B`(p3) SUSPENDED. `A`가 `ChainTask(B)` 호출.

![T-06 스케줄링 타임라인](../06_Diagrams/scheduling/svg/T-06.svg)

> PNG: [`T-06.png`](../06_Diagrams/scheduling/png/T-06.png) · [통합 뷰어에서 보기](../06_Diagrams/scheduling/S1_Core_scheduling_scenarios.html#T-06)

- **결과:** `A`는 종료, `B`가 READY. `B`(p3)가 `C`(p1)보다 높으므로 즉시 `B`가 실행된다. 더 높은 Task가 있으면 그 Task가 먼저 실행.
- **규칙:** `ChainTask`는 "현재 Task 종료 + 대상 Task activation"을 **분리된 두 동작이 아닌 하나의 서비스**로 처리해 중간에 다른 스케줄링이 끼지 않는다.
- **함정:** `ChainTask` 대상이 `A` 자신이면 재활성화되지만, 일반적인 후속 Task 연결은 `B`가 SUSPENDED/READY 상태인지 확인. activation 한도 초과는 `E_OS_LIMIT`.
- **API:** `ChainTask(TaskID)`.

---

### T-07. `Schedule()` → cooperative reschedule point

- **전제:** `A`(p3, non-preemptive/cooperative 설정) RUNNING, `H`(p4) READY. `A`가 `Schedule()` 호출.

![T-07 스케줄링 타임라인](../06_Diagrams/scheduling/svg/T-07.svg)

> PNG: [`T-07.png`](../06_Diagrams/scheduling/png/T-07.png) · [통합 뷰어에서 보기](../06_Diagrams/scheduling/S1_Core_scheduling_scenarios.html#T-07)

- **결과:** 더 높은 READY가 있으면 전환된다. 없으면 `A`가 계속 RUNNING.
- **규칙:** `Schedule()`은 **호출 시점에 재평가**를 요청하는 cooperative scheduling point. non-preemptive Task도 이 시점에는 양보 가능.
- **함정:** `Schedule()`만으로 같은 우선순위 Task에게 CPU를 넘기지 않는다(우선순위 비교가 우선). Spinlock 보유 중 호출하면 `E_OS_SPINLOCK`(C-06).
- **API:** `Schedule()` (void, Task context only).

---

### T-08. 실행 중 같은 Task를 다시 activate (activation queue / overrun)

- **전제:** `A`(p2) RUNNING. `A`가 다시 `ActivateTask(A)` 호출(또는 다른 주체가 호출). `OsTaskActivation` 한도가 2 이상.

![T-08 스케줄링 타임라인](../06_Diagrams/scheduling/svg/T-08.svg)

> PNG: [`T-08.png`](../06_Diagrams/scheduling/png/T-08.png) · [통합 뷰어에서 보기](../06_Diagrams/scheduling/S1_Core_scheduling_scenarios.html#T-08)

- **결과:** 새 activation은 실행 중인 인스턴스를 중단시키지 않고 **activation queue**에 쌓인다. 현재 인스턴스가 종료되면 다음 activation이 READY가 되어 다시 실행.
- **규칙:** 한 Task의 동시 activation 수는 `OsTaskActivation`까지. 초과 시 직접 `ActivateTask()`는 `E_OS_LIMIT`을 반환하고, **Alarm/ScheduleTable expiry action**에서 초과하면 해당 action은 수행되지 않고 ErrorHook에 `E_OS_LIMIT`이 통지된다.
- **함정:** overrun을 "Task가 아직 RUNNING일 때 deadline miss"와 혼동하지 말 것. Time Frame 위반은 `P-02`의 별도 보호 오류다.
- **API/설정:** `OsTaskActivation`, `ActivateTask`, `ChainTask`.

---

## 2. Resource / PCP (`R-01`~`R-07`)

> 상세 규칙·중첩/LIFO/오류 코드는 [`S1_Core_Resource_PriorityCeiling.md`](S1_Core_Resource_PriorityCeiling.md) 참고.

### R-01. Low가 R을 점유 중, Medium이 READY → ceiling 때문에 선점 불가 ★

- **전제:** `L`(p1)가 Resource `R`(ceiling 3)을 `GetResource(R)`로 점유. `M`(p2)가 READY.

![R-01 스케줄링 타임라인](../06_Diagrams/scheduling/svg/R-01.svg)

> PNG: [`R-01.png`](../06_Diagrams/scheduling/png/R-01.png) · [통합 뷰어에서 보기](../06_Diagrams/scheduling/S1_Core_scheduling_scenarios.html#R-01)

- **결과:** `M`은 READY지만 `L`을 선점하지 못한다. `L`이 R을 해제하면 그 순간 `M`이 실행.
- **규칙:** Task가 Resource를 점유하면 유효 우선순위가 `R.ceiling`으로 승격된다. **별도 BLOCKED/WAITING 상태가 아니라 READY인 채로 우선순위 비교에서 진다.**
- **함정:** ceiling을 실제 접근 가능한 최고 우선순위보다 낮게 설정하면 PCP 보호가 깨진다(설정은 OS generator가 검증).

---

### R-02. Low가 R 점유 중, R을 공유하는 High가 READY → High도 대기 ★

- **전제:** `L`(p1)와 `H`(p4)가 **같은 `R`에 접근 권한**이 있으므로 `R.ceiling = 4`. `L`이 `GetResource(R)` 후 RUNNING. `H`(p4)가 READY.

![R-02 스케줄링 타임라인](../06_Diagrams/scheduling/svg/R-02.svg)

> PNG: [`R-02.png`](../06_Diagrams/scheduling/png/R-02.png) · [통합 뷰어에서 보기](../06_Diagrams/scheduling/S1_Core_scheduling_scenarios.html#R-02)

- **결과:** `H`는 `L`이 R을 놓을 때까지 READY로 기다린다(선점 못 함). `ReleaseResource()` 직후 `H`가 실행.
- **규칙:** ceiling은 R에 접근 가능한 Task/Cat2 ISR 중 **최고 우선순위**다. 그래서 R을 공유하는 High는 ceiling에 포함되어 자신의 우선순위보다 높은 유효 우선순위를 가진 `L`을 이길 수 없다. → **bounded priority inversion**(고정 상한 내 대기, deadlock 회피).
- **함정:** `H`는 `GetResource()`를 시도조차 못 하는 게 아니라, **아예 RUNNING이 될 수 없다**. `H`가 RUNNING 상태여서 R을 잡고 있는 경우는 다른 시나리오(C-03 등)와 구분.

---

### R-03. Low가 R 점유 중, R을 안 쓰는 High → 정상 선점 ★

- **전제:** `R.ceiling = 3` (R 사용자는 `L`(p1), `M`(p2)뿐). `H`(p4)는 R에 접근 권한 없음. `L`이 R 점유 후 RUNNING. `H`가 READY.

![R-03 스케줄링 타임라인](../06_Diagrams/scheduling/svg/R-03.svg)

> PNG: [`R-03.png`](../06_Diagrams/scheduling/png/R-03.png) · [통합 뷰어에서 보기](../06_Diagrams/scheduling/S1_Core_scheduling_scenarios.html#R-03)

- **결과:** `H`는 `L`을 즉시 선점한다. `H`가 끝나면 `L`이 이어서 critical section을 마치고 R을 해제.
- **규칙:** ceiling은 "R에 접근 가능한 최고 우선순위"까지만 막는다. **무관한 더 높은 우선순위까지 막지 않는다.**
- **함정:** R-02와 R-03의 차이는 오직 **`H`가 R을 공유하는가(=ceiling에 포함되는가)**. 그림에서는 `R.ceiling` 값과 `H`의 접근 권한을 먼저 표시할 것.

---

### R-04. Resource 중첩 → ceiling 단계적 상승과 LIFO 복원

- **전제:** `L`(p1)가 `R1`(ceiling 3) → `R2`(ceiling 5) 순서로 점유. `H`(p4)가 READY. 이후 `L`이 `R2` → `R1` 순서로 해제.

![R-04 스케줄링 타임라인](../06_Diagrams/scheduling/svg/R-04.svg)

> PNG: [`R-04.png`](../06_Diagrams/scheduling/png/R-04.png) · [통합 뷰어에서 보기](../06_Diagrams/scheduling/S1_Core_scheduling_scenarios.html#R-04)

- **결과:** 해제할 때마다 이전 ceiling으로 복원되고, 그 시점에 READY 집합을 다시 평가한다. 마지막 `R1` 해제 후 `H`가 실행.
- **규칙:** Resource 중첩은 가능하지만 **LIFO**로 해제해야 한다. 보유 중인 ceiling 스택을 관리한다고 생각하면 쉽다.
- **함정:** LIFO 위반은 `ReleaseResource()`가 `E_OS_NOFUNC`를 반환하고 아무 동작도 하지 않는다. 같은 Resource 재진입도 허용되지 않는다. (권한 없음 `E_OS_ACCESS`, 미보유 해제 `E_OS_NOFUNC`)

---

### R-05. Task가 R 점유 중, R을 공유하는 Cat2 ISR과의 경합

- **전제:** `L`(p1)와 Cat2 ISR `I`(ISR prio 3)가 같은 `R`에 접근 → `R.ceiling = 3`. `L`이 R을 점유 중 `I`가 발생.

![R-05 스케줄링 타임라인](../06_Diagrams/scheduling/svg/R-05.svg)

> PNG: [`R-05.png`](../06_Diagrams/scheduling/png/R-05.png) · [통합 뷰어에서 보기](../06_Diagrams/scheduling/S1_Core_scheduling_scenarios.html#R-05)

- **결과:** Task↔Cat2, Cat2↔Cat2 경합을 Resource ceiling으로 보호할 수 있다. ISR은 OS 서비스를 호출할 수 있으므로 `GetResource`/`ReleaseResource` 사용 가능.
- **규칙:** Cat2 ISR의 우선순위도 Resource ceiling 계산에 포함된다. ISR이 R을 잡은 동안에도 같은 R을 쓰는 다른 Cat2 ISR/Task와 겹치지 않는다.
- **함정:** 타임라인은 ceiling 보호 효과를 보이기 위해 ISR이 R 해제 후 서비스되는 것을 단순화해 표현했다(세부 진입/마스킹은 구현·우선순위 모델 확인). **ISR은 Task처럼 WAIT 상태로 대기할 수 없다.** ISR에서 R을 잡은 뒤 `ReleaseResource()`를 빠뜨리고 종료하면 OS가 대신 해제하고 ErrorHook에 `E_OS_RESOURCE`를 통지한다(`SWS_Os_00369`). Cat1 ISR은 Resource를 사용할 수 없다(R-06).

---

### R-06. Resource 점유 중 Cat1 / 무관한 ISR 발생 → 그대로 선점 ★

- **전제:** `L`(p1)가 `R`(ceiling 3)을 점유 중. `R`과 무관한 Cat1 ISR(또는 우선순위 5의 무관한 Cat2 ISR)이 발생.

![R-06 스케줄링 타임라인](../06_Diagrams/scheduling/svg/R-06.svg)

> PNG: [`R-06.png`](../06_Diagrams/scheduling/png/R-06.png) · [통합 뷰어에서 보기](../06_Diagrams/scheduling/S1_Core_scheduling_scenarios.html#R-06)

- **결과:** Resource는 **Task switching용 우선순위만 올린다.** 인터럽트 자체를 막지 않으므로 R과 무관한 ISR은 정상적으로 선점한다.
- **규칙:** Cat1 ISR은 OS를 거치지 않아 Resource API를 사용할 수 없다. Task가 R을 점유하고 있어도 Cat1 ISR은 그대로 끼어든다.
- **함정:** **Cat1 ISR과 공유하는 데이터는 Resource로 보호할 수 없다.** Task 쪽에서 `SuspendAllInterrupts`/`ResumeAllInterrupts`로 감싸야 한다. Resource와 interrupt disable을 섞지 말 것. (I-05, I-06)
- **연계:** ExclusiveArea `ALL_INTERRUPT_BLOCKING`/`OS_INTERRUPT_BLOCKING` 구현 → [`Sx_연계_ExclusiveArea_SchM.md`](Sx_연계_ExclusiveArea_SchM.md).

---

### R-07. `RES_SCHEDULER` 점유 → Task switching 억제

- **전제:** `L`(p2)가 시스템 Resource `RES_SCHEDULER`를 점유. 그 사이 `H`(p4)가 READY.

![R-07 스케줄링 타임라인](../06_Diagrams/scheduling/svg/R-07.svg)

> PNG: [`R-07.png`](../06_Diagrams/scheduling/png/R-07.png) · [통합 뷰어에서 보기](../06_Diagrams/scheduling/S1_Core_scheduling_scenarios.html#R-07)

- **결과:** 보유 중에는 더 높은 우선순위 Task가 READY가 되어도 Task switching이 일어나지 않는다. 해제 후 `H`가 실행.
- **규칙:** OSEK의 시스템 Resource. 주로 BSW/SchM류의 scheduler lock 용도. Task 전환은 막지만 **인터럽트 처리 자체는 막지 않는다**(인터럽트 금지는 별도 API).
- **함정:** AUTOSAR OS에서는 `OsUseResScheduler` 설정과 마이그레이션 규칙(SWS OS 12.7)을 확인. 남용하면 긴 blocking time → Interrupt/Resource Lock Budget과 혼동하지 말 것.
- **API/설정:** `RES_SCHEDULER`, `OsUseResScheduler`(개념), `GetResource`/`ReleaseResource`.

---

## 3. Event (`E-01`~`E-05`)

> Event는 **Extended Task**만 사용한다. `WaitEvent`/`ClearEvent`는 Task context만, `SetEvent`는 Task/Cat2 ISR 모두 호출 가능(`SetEventAsyn`은 비동기 변형).

### E-01. `WaitEvent()` → WAITING, 다음 READY Task 실행 ★

- **전제:** Extended Task `A`(p3) RUNNING. `WaitEvent(Mask)` 호출 시 아직 기다리는 이벤트가 없음. `L`(p1) READY.

![E-01 스케줄링 타임라인](../06_Diagrams/scheduling/svg/E-01.svg)

> PNG: [`E-01.png`](../06_Diagrams/scheduling/png/E-01.png) · [통합 뷰어에서 보기](../06_Diagrams/scheduling/S1_Core_scheduling_scenarios.html#E-01)

- **결과:** `A`는 WAITING으로 빠지고, READY 중 최고 우선순위 Task `L`이 실행. 이벤트가 도착하면 E-02/E-04로 이어진다.
- **규칙:** Extended Task만 가능. Basic Task가 호출하면 문맥/서비스 오류. `WaitEvent`는 spinlock 보유 중 호출하면 `E_OS_SPINLOCK`(C-06).
- **API:** `WaitEvent(EventMaskType Mask)` — 반환 시 조건을 만족한 이벤트를 처리한다(상세 semantics은 OSEK/ISO 17356-3 및 SWS 8.4).

---

### E-02. Task가 `SetEvent()`로 더 높은 Task를 깨움 → 즉시 선점 ★

- **전제:** `L`(p1) RUNNING. Extended Task `H`(p3)는 `WaitEvent()`로 WAITING. `L`이 `SetEvent(H, Mask)` 호출.

![E-02 스케줄링 타임라인](../06_Diagrams/scheduling/svg/E-02.svg)

> PNG: [`E-02.png`](../06_Diagrams/scheduling/png/E-02.png) · [통합 뷰어에서 보기](../06_Diagrams/scheduling/S1_Core_scheduling_scenarios.html#E-02)

- **결과:** 깨어난 `H`가 더 높은 우선순위이므로 `SetEvent` 호출자 `L`을 즉시 선점한다. `H`가 다시 WAIT/종료하면 `L`이 복귀.
- **규칙:** Task context의 `SetEvent`도 스케줄링 포인트다. 깨운 Task가 더 낮거나 같으면 선점하지 않는다(E-03).
- **API:** `SetEvent(TaskID, Mask)` (StatusType 반환, cross-core 가능), `SetEventAsyn` (비동기, 반환값 없음·global ErrorHook만).

---

### E-03. Task가 `SetEvent()`로 더 낮은/같은 Task를 깨움 → 현재 Task 계속

- **전제:** `H`(p4) RUNNING. Extended Task `L`(p2) WAITING. `H`가 `SetEvent(L, Mask)` 호출.

![E-03 스케줄링 타임라인](../06_Diagrams/scheduling/svg/E-03.svg)

> PNG: [`E-03.png`](../06_Diagrams/scheduling/png/E-03.png) · [통합 뷰어에서 보기](../06_Diagrams/scheduling/S1_Core_scheduling_scenarios.html#E-03)

- **결과:** `L`은 READY가 되지만 현재 `H`가 계속 실행. `H`가 종료/블록하면 그때 `L`이 실행.
- **규칙:** 깨웠다는 사실만으로 선점하지 않는다. **깨운 결과 READY 최고 우선순위 > 현재 유효 우선순위**일 때만 dispatch.
- **함정:** 깨운 Task가 같은 우선순위일 때도 현재 Task가 유지된다(T-03).

---

### E-04. Cat2 ISR의 `SetEvent()` → ISR exit에서 dispatch ★

- **전제:** `L`(p1) RUNNING. Extended Task `H`(p3) WAITING. Cat2 ISR `I`(ISR prio 5)가 발생해 `SetEvent(H, Mask)` 호출.

![E-04 스케줄링 타임라인](../06_Diagrams/scheduling/svg/E-04.svg)

> PNG: [`E-04.png`](../06_Diagrams/scheduling/png/E-04.png) · [통합 뷰어에서 보기](../06_Diagrams/scheduling/S1_Core_scheduling_scenarios.html#E-04)

- **결과:** `H`는 **ISR 안에서 바로 실행되지 않고** ISR이 끝나 OS로 재진입한 뒤 dispatch된다. 원래 Task `L`(p1)보다 높으므로 `L` 대신 `H`가 먼저 실행.
- **규칙:** ISR exit는 Cat2 ISR의 스케줄링 포인트다. woken Task가 `L`보다 낮으면 `L`이 복귀(I-03과 동일 원리).
- **API:** `SetEvent(TaskID, Mask)`는 Cat2 ISR context에서 호출 가능. `WaitEvent`/`ClearEvent`/`TerminateTask`/`Schedule`은 Cat2 ISR에서 호출 불가(`E_OS_CALLEVEL`).

---

### E-05. 이미 set된 이벤트에 `WaitEvent()` 호출 (엣지)

- **전제:** Extended Task `H`(p3) RUNNING. `WaitEvent(Mask)` 호출 시점에 기다리던 이벤트가 이미 설정되어 있음.

![E-05 스케줄링 타임라인](../06_Diagrams/scheduling/svg/E-05.svg)

> PNG: [`E-05.png`](../06_Diagrams/scheduling/png/E-05.png) · [통합 뷰어에서 보기](../06_Diagrams/scheduling/S1_Core_scheduling_scenarios.html#E-05)

- **결과:** Task는 WAITING으로 가지 않고 `WaitEvent()`가 즉시 반환된다. 스케줄링 전환 없음.
- **규칙:** "대기 이벤트가 하나라도 이미 set이면 block하지 않는다"는 OSEK semantics. 이벤트 비트의 소비/유지 동작은 `WaitEvent`/`ClearEvent` semantics를 함께 확인.
- **함정:** `ClearEvent`는 Task context 전용이며, 이벤트가 이미 set인지 여부를 먼저 확인하지 않으면 놓친 이벤트를 기다리게 될 수 있다.

---

## 4. ISR (`I-01`~`I-07`)

> 상세 흐름/설정 책임은 [`S1_Core_interrupt_flow.md`](../06_Diagrams/S1_Core_interrupt_flow.md), [`01_Concept/README.md`](../01_Concept/README.md) §4 참고.
> Cat2 ISR은 OS wrapper를 거치고 **ISR exit에서 OS가 dispatch**한다. Cat1 ISR은 OS를 거치지 않는다.

### I-01. Cat2 ISR이 RUNNING Task를 선점 → 원래 Task 복귀 ★

- **전제:** `L`(p1) RUNNING, 인터럽트 enabled. Cat2 ISR `I`(prio 5) 발생. ISR은 Task activation/Event set을 하지 않음.

![I-01 스케줄링 타임라인](../06_Diagrams/scheduling/svg/I-01.svg)

> PNG: [`I-01.png`](../06_Diagrams/scheduling/png/I-01.png) · [통합 뷰어에서 보기](../06_Diagrams/scheduling/S1_Core_scheduling_scenarios.html#I-01)

- **결과:** ISR이 끝나면 원래 RUNNING이던 `L`이 그대로 복귀한다. Task 전환 없음.
- **규칙:** Cat2 ISR은 OS wrapper가 register 저장/복원, interrupt logic 제어, exit dispatch를 수행. ISR exit에서 더 높은 READY가 없을 때만 원래 Task 복귀.
- **함정:** ISR 도중 `TerminateTask`/`Schedule`/`WaitEvent` 같은 Task 전용 API는 호출 불가(`E_OS_CALLEVEL`).

---

### I-02. Cat2 ISR이 더 높은 Task를 activate/set event → ISR exit에서 High dispatch ★

- **전제:** `L`(p1) RUNNING. Cat2 ISR `I`(prio 5)가 `H`(p4)를 `ActivateTask` 또는 `SetEvent`로 READY로 만듦.

![I-02 스케줄링 타임라인](../06_Diagrams/scheduling/svg/I-02.svg)

> PNG: [`I-02.png`](../06_Diagrams/scheduling/png/I-02.png) · [통합 뷰어에서 보기](../06_Diagrams/scheduling/S1_Core_scheduling_scenarios.html#I-02)

- **결과:** ISR이 끝나고 OS로 재진입한 시점에 `H`(p4)가 `L`(p1)을 대신해 실행된다. `L`은 READY로 밀린다.
- **규칙:** **Task dispatch는 ISR user code 안이 아니라 ISR exit에서 일어난다.** Cat2 ISR은 `ActivateTask`/`SetEvent` 같은 OS 서비스를 호출할 수 있다.
- **함정:** ISR에서 `ActivateTask`한 결과가 ISR 도중에 실행된다고 생각하면 안 된다. ISR은 끝까지 실행된 뒤에야 Task로 내려간다.

---

### I-03. Cat2 ISR이 더 낮은 Task를 activate → 원래 Task 계속

- **전제:** `L`(p3) RUNNING. Cat2 ISR `I`(prio 5)가 `K`(p1)를 READY로 만듦.

![I-03 스케줄링 타임라인](../06_Diagrams/scheduling/svg/I-03.svg)

> PNG: [`I-03.png`](../06_Diagrams/scheduling/png/I-03.png) · [통합 뷰어에서 보기](../06_Diagrams/scheduling/S1_Core_scheduling_scenarios.html#I-03)

- **결과:** ISR exit 후 `L`이 계속 실행되고 `K`는 READY로 남는다. `L`이 종료/블록하면 그때 `K`가 실행.
- **규칙:** ISR이 실행 중이면 ISR이 최우선이지만, ISR이 끝난 뒤에는 READY 집합의 우선순위 비교가 적용된다.
- **함정:** `K`가 READY가 되었어도 `L`보다 높지 않으면 선점하지 않는다(E-03과 동일).

---

### I-04. 더 높은 Cat2 ISR이 현재 Cat2 ISR을 중첩 선점 (nested IRQ)

- **전제:** `L`(p1) RUNNING 중 Cat2 ISR `A`(prio 4)가 진입. 실행 중 더 높은 `B`(prio 6)가 발생(인터럽트 중첩 허용 설정).

![I-04 스케줄링 타임라인](../06_Diagrams/scheduling/svg/I-04.svg)

> PNG: [`I-04.png`](../06_Diagrams/scheduling/png/I-04.png) · [통합 뷰어에서 보기](../06_Diagrams/scheduling/S1_Core_scheduling_scenarios.html#I-04)

- **결과:** `B`가 `A`를 중첩 선점하고, `B` 종료 후 `A`가 이어서 끝난다. **Task 레벨 dispatch는 중첩 ISR이 모두 풀려 최종 ISR exit에서** 일어난다.
- **규칙:** Cat2 ISR도 ISR 우선순위/인터럽트 마스킹 설정에 따라 중첩될 수 있다. 각 ISR은 OS wrapper를 거친다.
- **함정:** 중첩 중 inner ISR에서 `ActivateTask`해도 outer ISR이 아직 task context가 아니므로 outer까지 끝난 뒤 dispatch된다. I-06/I-07의 interrupt disable/suspend는 중첩 자체를 막는다.

---

### I-05. Cat1 ISR → OS 우회, 직접 진입/복귀 ★

- **전제:** `L`(p3) RUNNING. Cat1 ISR `C1`에 해당하는 IRQ 발생.

![I-05 스케줄링 타임라인](../06_Diagrams/scheduling/svg/I-05.svg)

> PNG: [`I-05.png`](../06_Diagrams/scheduling/png/I-05.png) · [통합 뷰어에서 보기](../06_Diagrams/scheduling/S1_Core_scheduling_scenarios.html#I-05)

- **결과:** Cat1 handler가 직접 실행되고 끝나면 원래 Task/ISR로 곧바로 복귀한다. **OS는 이 과정을 모른다** → Task activation/Event set/dispatch 없음.
- **규칙:** Cat1 ISR은 Resource API를 포함한 대부분의 OS 서비스를 호출할 수 없다(허용된 interrupt enable/disable 계열 예외). OS 보호/timing protection 대상이 아니다. 모든 Cat1 handler는 **trusted**여야 한다.
- **함정:** Cat1에서 작업을 깨워야 하면 flag/buffer에 남기고, Cat2 ISR 또는 Task/main function이 나중에 처리해야 한다(decouple). Cat1과 공유하는 데이터는 Task 쪽에서 `SuspendAllInterrupts`/`ResumeAllInterrupts`로 보호(R-06, I-06).

---

### I-06. `SuspendAllInterrupts`/`DisableAllInterrupts` 중 ISR 도착 → pending 후 처리 ★

- **전제:** `L`(p1) RUNNING. `SuspendAllInterrupts()` 실행 중 Cat2 ISR `I`(prio 5)가 발생(필요 시 Cat1도 동일하게 지연). `I`는 `H`(p4)를 activate한다고 가정.

![I-06 스케줄링 타임라인](../06_Diagrams/scheduling/svg/I-06.svg)

> PNG: [`I-06.png`](../06_Diagrams/scheduling/png/I-06.png) · [통합 뷰어에서 보기](../06_Diagrams/scheduling/S1_Core_scheduling_scenarios.html#I-06)

- **결과:** 인터럽트가 차단된 동안 `I`는 pending으로 남고, 해제 후 서비스된다. 그 결과 `H`가 READY가 되면 ISR exit에서 `H`가 `L`을 선점한다.
- **규칙:** `SuspendAllInterrupts`/`DisableAllInterrupts`은 모든 인터럽트(Cat1/Cat2)를 차단한다. `SuspendAllInterrupts`/`ResumeAllInterrupts`는 중첩 대비 이전 상태를 저장하는 쌍으로 쓰인다(중첩/짝 규칙은 OSEK/API 문서 확인).
- **함정:** 너무 길게 차단하면 high-priority 지연 + **Interrupt Lock Budget** 위반(`E_OS_PROTECTION_LOCKED`, P-03). 인터럽트 차단 상태에서 다른 OS 서비스 호출은 서비스가 무시되고 `E_OS_DISABLEDINT`가 될 수 있다.
- **API:** `SuspendAllInterrupts`/`ResumeAllInterrupts`, `DisableAllInterrupts`/`EnableAllInterrupts`.

---

### I-07. `SuspendOSInterrupts` → Cat2는 지연, Cat1은 여전히 진입

- **전제:** `L`(p1) RUNNING. `SuspendOSInterrupts()` 실행 중 Cat2 ISR `I`(prio 5)와 Cat1 ISR `C1`이 연달아 발생. `I`는 `H`(p4)를 activate한다고 가정.

![I-07 스케줄링 타임라인](../06_Diagrams/scheduling/svg/I-07.svg)

> PNG: [`I-07.png`](../06_Diagrams/scheduling/png/I-07.png) · [통합 뷰어에서 보기](../06_Diagrams/scheduling/S1_Core_scheduling_scenarios.html#I-07)

- **결과:** Cat2 IRQ는 pending 후 해제 시 처리된다. Cat1 ISR은 `SuspendOSInterrupts`와 무관하게 직접 진입/복귀한다.
- **규칙:** `SuspendOSInterrupts`/`ResumeOSInterrupts`는 **OS가 관리하는 Cat2 인터럽트만** 차단한다. Cat1은 OS를 거치지 않으므로 이 API로 막히지 않는다.
- **함정:** Cat1과 공유하는 데이터 보호가 필요하면 `SuspendAllInterrupts`(또는 Cat1 쪽을 막는 하드웨어 설정)가 필요하다. Interrupt Lock Budget은 Cat1/Cat2 mask 시간에 따라 관리된다.

---

## 5. 시간 기반 — Alarm / ScheduleTable (`M-01`~`M-06`)

> Alarm/ScheduleTable 자체는 "시간이 되면 OS action을 실행"하는 장치다. 스케줄링 결과는 **그 action이 Task를 Ready로 만든 뒤**의 일반 규칙(§1, §3)을 따른다.
> 상세 비교: [`S2_Timing_Alarm_vs_ScheduleTable.md`](S2_Timing_Alarm_vs_ScheduleTable.md).

### M-01. Alarm expiry → 더 높은 Task를 activate → 선점 ★

- **전제:** `L`(p1) RUNNING. Counter에 연결된 Alarm이 expiry되어 `OsAlarmActivateTask(H)` action 실행. `H`(p4)는 SUSPENDED.

![M-01 스케줄링 타임라인](../06_Diagrams/scheduling/svg/M-01.svg)

> PNG: [`M-01.png`](../06_Diagrams/scheduling/png/M-01.png) · [통합 뷰어에서 보기](../06_Diagrams/scheduling/S1_Core_scheduling_scenarios.html#M-01)

- **결과:** Alarm expiry action으로 HIGH `H`가 READY가 되면 `L`을 선점한다.
- **규칙:** Alarm expiry는 Counter tick을 처리하는 OS context(대개 tick ISR/OS)에서 실행되고, 그 context가 Task로 복귀하기 전에 dispatch된다.
- **API/설정:** `OsAlarm`, `OsAlarmAction`, `OsAlarmActivateTask`, `SetRelAlarm`, `SetAbsAlarm`, `CancelAlarm`. `SetRelAlarm(increment=0)`은 `E_OS_VALUE`.

---

### M-02. Alarm expiry → 더 낮은 Task를 activate → READY 대기

- **전제:** `H`(p4) RUNNING. Alarm expiry action이 `L`(p1)를 activate.

![M-02 스케줄링 타임라인](../06_Diagrams/scheduling/svg/M-02.svg)

> PNG: [`M-02.png`](../06_Diagrams/scheduling/png/M-02.png) · [통합 뷰어에서 보기](../06_Diagrams/scheduling/S1_Core_scheduling_scenarios.html#M-02)

- **결과:** `L`은 READY에 머문다. `H`가 종료/블록해야 실행.
- **규칙:** Alarm이 Task를 깨웠다는 사실만으로 선점하지 않는다. Alarm expiry context의 dispatch 재평가에서 `p1 > 현재 유효 prio`가 아니므로 현재 Task 유지.
- **함정:** Alarm expiry 시점에 `H`가 선점 불가 상태(non-preemptive, interrupt suspend 등)면 그 제약이 풀린 뒤 dispatch된다.

---

### M-03. Alarm expiry → `SetEvent`로 Extended Task를 깨움

- **전제:** `L`(p1) RUNNING. Extended Task `P`(p3)는 `WaitEvent()`로 WAITING. Alarm expiry action이 `OsAlarmSetEvent(P, Mask)`.

![M-03 스케줄링 타임라인](../06_Diagrams/scheduling/svg/M-03.svg)

> PNG: [`M-03.png`](../06_Diagrams/scheduling/png/M-03.png) · [통합 뷰어에서 보기](../06_Diagrams/scheduling/S1_Core_scheduling_scenarios.html#M-03)

- **결과:** Alarm action도 `SetEvent`와 동일하게 동작한다. 깨운 Task가 현재보다 높으면 선점, 낮으면 READY 대기.
- **규칙:** `OsAlarmSetEvent`는 Task의 이벤트를 설정해 WAITING을 release한다. Task가 이미 WAITING이 아니면 이벤트 비트만 설정된다(나중에 `WaitEvent`가 즉시 반환되는 E-05 경로).
- **API/설정:** `OsAlarmSetEvent`, `SetEvent`와 동일한 release 규칙.

---

### M-04. ScheduleTable expiry point → 정해진 시각에 activate/set event (반복)

- **전제:** Repeating ScheduleTable `ST`(duration 20tick). `EP0`(offset 0)는 `A`(p1) activate, `EP1`(offset 10)는 `H`(p4) activate. 현재 `A`가 실행 중.

![M-04 스케줄링 타임라인](../06_Diagrams/scheduling/svg/M-04.svg)

> PNG: [`M-04.png`](../06_Diagrams/scheduling/png/M-04.png) · [통합 뷰어에서 보기](../06_Diagrams/scheduling/S1_Core_scheduling_scenarios.html#M-04)

- **결과:** 정해진 offset의 expiry point마다 action이 실행되고, 그 결과 READY가 된 Task 중 최고 우선순위가 dispatch된다.
- **규칙:** ScheduleTable은 Task 완료를 기다리지 않고 **시간(Counter) 기준**으로 다음 expiry point로 진행한다. 반복 설정이면 duration 주기로 계속된다.
- **API/설정:** `OsScheduleTableExpiryPoint`, `OsScheduleTableTaskActivation`, `OsScheduleTableEventSetting`, `StartScheduleTableAbs/Rel/Synchron`, `StopScheduleTable`, `GetScheduleTableStatus`.
- **함정:** expiry point에서 activation 한도 초과 시 해당 activation은 수행되지 않고 ErrorHook에 `E_OS_LIMIT`이 통지된다(T-08).

---

### M-05. `NextScheduleTable` → 전환 경계에서 다음 Table 시작

- **전제:** `ST1` RUNNING 중 `NextScheduleTable(ST1, ST2)` 호출. `ST2`는 state `NEXT`. `ST1`의 전환 경계가 되면 `ST2`가 활성화된다.

![M-05 스케줄링 타임라인](../06_Diagrams/scheduling/svg/M-05.svg)

> PNG: [`M-05.png`](../06_Diagrams/scheduling/png/M-05.png) · [통합 뷰어에서 보기](../06_Diagrams/scheduling/S1_Core_scheduling_scenarios.html#M-05)

- **결과:** 다음 Table은 즉시 시작되지 않고 **현재 Table의 전환 경계**에서 시작된다. 그 뒤 `ST2`의 expiry point action이 적용된다.
- **규칙:** `NextScheduleTable()`은 현재 Table을 바로 멈추지 않는다. 전환 시점/상태(`NEXT`)의 정확한 조건은 SWS OS 7.3.3 및 8.4.15와 Table 설정(Single-shot/Repeating, Initial Offset)을 함께 확인.
- **함정:** `ST2`가 시작되기 전까지는 `ST1`의 expiry point가 계속 적용된다. 전환 시점을 `StartScheduleTableRel`로 오인하지 말 것.
- **API:** `NextScheduleTable(CurrentScheduleTable, NextScheduleTable)`.

---

### M-06. 같은 tick에 여러 action/cascade → READY 집합에서 최고 우선순위

- **전제:** 한 Counter tick에 Alarm `A1`(M p2 activate), Alarm `A2`(H p4 SetEvent), ScheduleTable EP(K p3 activate)가 동시에 expiry. `H`는 Extended Task로 WAITING.

![M-06 스케줄링 타임라인](../06_Diagrams/scheduling/svg/M-06.svg)

> PNG: [`M-06.png`](../06_Diagrams/scheduling/png/M-06.png) · [통합 뷰어에서 보기](../06_Diagrams/scheduling/S1_Core_scheduling_scenarios.html#M-06)

- **결과:** 한 tick에 여러 action이 실행돼도 각 action은 즉시 Task를 실행하지 않고 READY만 만든다. **action 처리 후** READY 최고 우선순위부터 차례대로 실행된다.
- **규칙:** `OsAlarmIncrementCounter` 같은 cascade action이 다른 Counter/Alarm을 깨울 수 있다. 최종 dispatch 대상은 그 시점 READY 집합에서 결정된다.
- **함정:** action 도중 activation 한도 초과(`E_OS_LIMIT`)나 Time Frame(`E_OS_PROTECTION_ARRIVAL`) 위반이 나면 해당 action은 수행되지 않고 hook이 호출된다(P-02). 나머지 action/스케줄링과의 상호작용은 SWS 7.3/7.4 및 설정을 확인.

---

## 6. Protection과 스케줄링 (`P-01`~`P-04`)

> 상세: [`S3_Protection_TimingProtection.md`](S3_Protection_TimingProtection.md), [`S3_Protection_ServiceProtection_ErrorHandling.md`](S3_Protection_ServiceProtection_ErrorHandling.md).
> Timing Protection은 deadline monitoring이 아니다. 위반 시 OS가 `ProtectionHook(Status)`를 호출해 복구 정책을 묻는다.

### P-01. Execution Budget 초과 → ProtectionHook → 다음 READY 실행 ★

- **전제:** `H`(p4) RUNNING, `M`(p2) READY. `OsTaskExecutionBudget`을 H가 실행 중에 초과. ProtectionHook이 `PRO_TERMINATETASKISR`를 반환한다고 가정.

![P-01 스케줄링 타임라인](../06_Diagrams/scheduling/svg/P-01.svg)

> PNG: [`P-01.png`](../06_Diagrams/scheduling/png/P-01.png) · [통합 뷰어에서 보기](../06_Diagrams/scheduling/S1_Core_scheduling_scenarios.html#P-01)

- **결과:** 위반 Task가 강제 종료되고 다음 READY Task로 전환. Task가 선점돼 READY에 있는 시간은 budget을 소모하지 않는다(재개하면 남은 예산에서 계속).
- **규칙:** ProtectionHook이 없으면 `ShutdownOS()`. `PRO_IGNORE`는 `E_OS_PROTECTION_ARRIVAL`에서만 유효하고, TIME 위반에서 `PRO_IGNORE`를 반환하면 `ShutdownOS()`. `PRO_TERMINATETASKISR`은 관련 Task/ISR이 없으면 OS-App 종료, 그것도 안 되면 `ShutdownOS()`.
- **API/설정:** `OsTaskExecutionBudget`, `OsIsrExecutionBudget`, `OsTaskS3_Protection_TimingProtection`, `OsIsrS3_Protection_TimingProtection`.

---

### P-02. Time Frame 위반 → activate/release/ISR가 거부되고 ProtectionHook

- **전제:** `OsTaskTimeFrame`이 5ms. `H`가 최근 activation된 지 3ms 뒤 `L`이 다시 `ActivateTask(H)` 호출.

![P-02 스케줄링 타임라인](../06_Diagrams/scheduling/svg/P-02.svg)

> PNG: [`P-02.png`](../06_Diagrams/scheduling/png/P-02.png) · [통합 뷰어에서 보기](../06_Diagrams/scheduling/S1_Core_scheduling_scenarios.html#P-02)

- **결과:** `ActivateTask`는 **수행되지 않고** ProtectionHook이 호출된다. `PRO_IGNORE` 또는 `PRO_SHUTDOWN`만 유효하며, 다른 값을 반환하면 `ShutdownOS()`.
- **변형(같은 status):**
  - `SetEvent` release가 Time Frame 안에 재발생 → release 수행 안 함 + 이벤트 비트는 설정됨 + ProtectionHook(`E_OS_PROTECTION_ARRIVAL`).
  - Cat2 ISR이 `OsIsrTimeFrame` 안에 재발생 → user ISR을 실행하지 않고 ProtectionHook(`E_OS_PROTECTION_ARRIVAL`).
- **함정:** Time Frame은 "deadline"이 아니라 **최소 도착 간격(inter-arrival)** 이다. `E_OS_PROTECTION_ARRIVAL`은 ProtectionHook 반환값이 제한되는 유일한 status.
- **API/설정:** `OsTaskTimeFrame`, `OsIsrTimeFrame`.

---

### P-03. Lock Budget 초과 → ProtectionHook, 점유 Resource/인터럽트 자동 원복

- **전제:** `L`(p1)가 Resource `R`을 점유한 채 `OsTaskResourceLock` budget을 초과(또는 `SuspendAllInterrupts`를 `OsTaskInterruptLockBudget` 이상 유지). ProtectionHook이 `PRO_TERMINATETASKISR` 반환.

![P-03 스케줄링 타임라인](../06_Diagrams/scheduling/svg/P-03.svg)

> PNG: [`P-03.png`](../06_Diagrams/scheduling/png/P-03.png) · [통합 뷰어에서 보기](../06_Diagrams/scheduling/S1_Core_scheduling_scenarios.html#P-03)

- **결과:** 위반 Task/ISR이 강제 종료되고 OS가 보유 중이던 Resource/spinlock/인터럽트 상태를 원복한다.
- **규칙:** Lock Budget은 **Resource Lock Budget**과 **Interrupt Lock Budget**(All/OS)으로 나뉜다. `E_OS_PROTECTION_LOCKED`에서 `PRO_IGNORE`를 반환하면 `ShutdownOS()`.
- **API/설정:** `OsTaskResourceLock`, `OsIsrResourceLock`, `OsTaskS3_Protection_TimingProtection`, `OsIsrS3_Protection_TimingProtection`, `OsTask[All|OS]InterruptLockBudget`, `OsIsr[All|OS]InterruptLockBudget`.
- **연계:** ExclusiveArea `OS_RESOURCE`/`ALL_INTERRUPT_BLOCKING`/`OS_INTERRUPT_BLOCKING`의 critical section 길이와 직결([`Sx_연계_ExclusiveArea_SchM.md`](Sx_연계_ExclusiveArea_SchM.md)).

---

### P-04. OS-Application terminate/restart → 소속 Task 일괄 제거 후 재스케줄

- **전제:** OS-App `AppA`에 Task `A1`,`A2`, `AppB`에 Task `B1`. `AppA`에 `TerminateApplication(AppA, RESTART)` 또는 ProtectionHook `PRO_TERMINATEAPPL_RESTART`가 발생.

![P-04 스케줄링 타임라인](../06_Diagrams/scheduling/svg/P-04.svg)

> PNG: [`P-04.png`](../06_Diagrams/scheduling/png/P-04.png) · [통합 뷰어에서 보기](../06_Diagrams/scheduling/S1_Core_scheduling_scenarios.html#P-04)

- **결과:** `AppA`의 Task/ISR/Alarm/ScheduleTable이 일괄 제거·중지되고, 다른 OS-App `AppB`의 Task가 계속 스케줄된다. RESTART면 AppA가 `RESTARTING`을 거쳐 `AllowAccess()` 후 `ACCESSIBLE`로 복귀.
- **규칙:** OS-App 강제 종료 시 OS는 해당 App의 모든 Task/ISR 강제 종료, Alarm 취소, ScheduleTable 중지, Spinlock 해제, Cat2 interrupt source 비활성화 등을 수행한다. `PRO_TERMINATEAPPL_RESTART`인데 `OsRestartTask`가 없으면 `ShutdownOS()`.
- **함정:** 종료된 App의 객체는 다른 App에서 접근 불가(`E_OS_ACCESS`). 강제 종료로 사라진 Task가 잡고 있던 Resource/인터럽트는 OS가 원복하므로 "누수가 남아 scheduler가 막힌다"고 가정하지 말 것.
- **API/설정:** `TerminateApplication`, `AllowAccess`, `GetApplicationState`, `OsRestartTask`, `OsApplication` state.

---

## 7. MultiCore / Spinlock (`C-01`~`C-06`)

> 상세: [`S4_MultiCore_Core_and_Partition.md`](../01_Concept/S4_MultiCore_Core_and_Partition.md) §3.3~3.5.
> 핵심: **코어별 스케줄러는 독립**이고, **Resource는 같은 코어 전용**, **Spinlock은 다른 코어 간** busy-wait 보호다.

### C-01. Core0/Core1 독립 병렬 실행 — 다른 코어는 선점하지 않음 ★

- **전제:** Core0에 `Low0`(p1), Core1에 `Low1`(p1). Core0에서 `High0`(p4)가 READY.

![C-01 스케줄링 타임라인](../06_Diagrams/scheduling/svg/C-01.svg)

> PNG: [`C-01.png`](../06_Diagrams/scheduling/png/C-01.png) · [통합 뷰어에서 보기](../06_Diagrams/scheduling/S1_Core_scheduling_scenarios.html#C-01)

- **결과:** Core0의 High0는 Core1의 Low1을 선점하지 못한다. Core1은 자기 코어 READY 중 최고를 계속 실행.
- **규칙:** 스케줄링은 코어별 독립. 같은 우선순위의 FIFO 보장도 같은 코어 안에서만 유효하다. Task/ISR은 스케줄링으로 코어를 옮기지 못한다.
- **함정:** "전체 시스템에서 가장 높은 우선순위 Task"라는 관점은 없다. 코어별 `현재 유효 prio` vs `자기 코어 READY 최고`로 본다.
- **설정:** `OsApplicationCoreRef`로 OS-App이 코어에 바인딩되고, Task/ISR은 그 코어에서만 실행된다.

---

### C-02. Cross-core `ActivateTaskAsyn`/`SetEventAsyn` → 대상 코어에서 reschedule

- **전제:** Core0 `L0`(p1) RUNNING. Core1 `L1`(p1) RUNNING. Core0에서 Core1 소속 `H1`(p4)를 대상으로 activation 호출.

![C-02 스케줄링 타임라인](../06_Diagrams/scheduling/svg/C-02.svg)

> PNG: [`C-02.png`](../06_Diagrams/scheduling/png/C-02.png) · [통합 뷰어에서 보기](../06_Diagrams/scheduling/S1_Core_scheduling_scenarios.html#C-02)

- **결과:** 대상 코어 Core1에서 `H1`이 READY가 되고, Core1의 현재 Task보다 높으면 그 코어에서 선점된다. 호출 코어 Core0의 `L0`은 계속 실행.
- **규칙:**
  - 동기 `ActivateTask`/`SetEvent`: 대상 코어에서 처리 완료까지 기다리고, 오류 시 ErrorHook은 **호출한 코어**에서 실행된다.
  - 비동기 `ActivateTaskAsyn`/`SetEventAsyn`: 상태 반환 없이 요청만 전달, 오류는 global ErrorHook으로 통지된다.
- **함정:** Cross-core 불가 API를 다른 코어 대상으로 호출하면 extended status에서 `E_OS_CORE`. Counter/Alarm/ScheduleTable은 **자기 코어 Counter에만 바인딩**되지만 expiry로 다른 코어 Task/Event를 깨우는 것은 가능하다.

---

### C-03. Spinlock 경합 → `GetSpinlock`은 busy-wait (PCP 없음) ★

- **전제:** Core0 Task `A`가 `S`를 `GetSpinlock(S)`로 점유. Core1 Task `B`(p4)가 같은 `S`를 `GetSpinlock(S)` 요청.

![C-03 스케줄링 타임라인](../06_Diagrams/scheduling/svg/C-03.svg)

> PNG: [`C-03.png`](../06_Diagrams/scheduling/png/C-03.png) · [통합 뷰어에서 보기](../06_Diagrams/scheduling/S1_Core_scheduling_scenarios.html#C-03)

- **결과:** `B`는 `A`가 풀 때까지 Core1에서 spin한다. 획득 후 critical section을 진행하고 `ReleaseSpinlock()`으로 반환.
- **규칙:** Spinlock은 **코어 간** mutual exclusion. Resource/PCP와 달리 **우선순위 승격이 없다** → `A`가 Core0에서 더 높은 Task에게 선점되면 `B`의 대기 시간이 늘어날 수 있다(우선순위 역전은 bounded가 아님). 같은 코어 Task/ISR에 할당된 Spinlock을 잡으려 하면 오류.
- **API/설정:** `OsSpinlock`, `OsSpinlockAccessingApplication`, `OsSpinlockSuccessor`(중첩 순서), `GetSpinlock`, `ReleaseSpinlock`.
- **함정:** critical section은 짧게, lock 순서는 `OsSpinlockSuccessor`에 맞춘다. 같은 코어에서 spinlock 금지.

---

### C-04. `TryToGetSpinlock` 실패 → busy-wait 없이 즉시 반환

- **전제:** C-03과 같은 상황에서 Core1 `B`가 `GetSpinlock` 대신 `TryToGetSpinlock(S, ...)` 호출.

![C-04 스케줄링 타임라인](../06_Diagrams/scheduling/svg/C-04.svg)

> PNG: [`C-04.png`](../06_Diagrams/scheduling/png/C-04.png) · [통합 뷰어에서 보기](../06_Diagrams/scheduling/S1_Core_scheduling_scenarios.html#C-04)

- **결과:** 실패 시 즉시 반환하므로 `B`는 Core1 CPU를 붙잡고 기다리지 않고 다른 작업을 하거나 재시도할 수 있다.
- **규칙:** `TryToGetSpinlock`은 성공/실패를 알려주는 비블로킹 API. 성공 시 얻은 lock은 반드시 `ReleaseSpinlock()`으로 해제.
- **함정:** 실패를 무시하고 바로 무한 재시도하면 결과적으로 `GetSpinlock`과 같은 busy-wait가 된다. 재시도 정책(backoff/작업 전환)을 정해야 한다.

---

### C-05. `OsSpinlockLockMethod` 차이 — spin 중 로컬 간섭 범위

- **전제:** Core1 `B`가 Core0이 점유한 `S`를 기다리는 동안 Core1에 로컬 Cat2 ISR(또는 높은 우선순위 Task)이 발생할 수 있는 상황. `OsSpinlockLockMethod` 설정에 따라 로컬 간섭 방식이 달라진다.

![C-05 스케줄링 타임라인](../06_Diagrams/scheduling/svg/C-05.svg)

> PNG: [`C-05.png`](../06_Diagrams/scheduling/png/C-05.png) · [통합 뷰어에서 보기](../06_Diagrams/scheduling/S1_Core_scheduling_scenarios.html#C-05)

- **결과:** 같은 Spinlock 경합이라도 `OsSpinlockLockMethod`에 따라 spin 중 로컬 ISR/Task가 끼어들 수 있는지, 지연되는지가 달라진다.
- **규칙:** 주요 값(개념): `LOCK_NOTHING`, `LOCK_ALL_INTERRUPTS`, `LOCK_CAT2_INTERRUPTS`, `LOCK_WITH_RES_SCHEDULER`. `LOCK_WITH_RES_SCHEDULER`는 `RES_SCHEDULER`를 사용해 로컬 Task 전환을 억제하는 방식.
- **함정:** 인터럽트를 오래 막는 설정은 ISR latency와 **Interrupt Lock Budget**에 영향을 준다(P-03). 설정값별 정확한 동작/제약은 SWS OS 10.2.30 `OsSpinlock` 및 구현 문서 확인.

---

### C-06. Spinlock 보유 중 금지 API → `E_OS_SPINLOCK`, 강제 종료 시 자동 해제

- **전제:** Core0 Task `A`가 `S`를 보유. `A`가 `WaitEvent()`(또는 `Schedule()`/`TerminateTask()`/`ChainTask()`) 호출.

![C-06 스케줄링 타임라인](../06_Diagrams/scheduling/svg/C-06.svg)

> PNG: [`C-06.png`](../06_Diagrams/scheduling/png/C-06.png) · [통합 뷰어에서 보기](../06_Diagrams/scheduling/S1_Core_scheduling_scenarios.html#C-06)

- **결과:** Spinlock 보유 중 호출한 전환/블록 API는 `E_OS_SPINLOCK`으로 거부되고, Task는 계속 RUNNING이며 Spinlock도 그대로 보유한다. 먼저 `ReleaseSpinlock()` 후 다시 호출해야 한다.
- **규칙:** 금지 API: `WaitEvent`, `Schedule`, `TerminateTask`, `ChainTask` (extended status `E_OS_SPINLOCK`). Spinlock은 ProtectionHook 등으로 Task/OS-App이 강제 종료되거나 `ShutdownOS()` 될 때 OS가 자동 해제한다.
- **함정:** Spinlock 중첩은 `OsSpinlockSuccessor`로 정의된 순서만 허용, 엄격 LIFO, cycle은 offline 검사에서 거부. Resource와 Spinlock을 섞을 때도 LIFO 순서를 지켜야 한다.
- **API/오류:** `E_OS_SPINLOCK` (`SWS_Os_00612`, `SWS_Os_00622`, `SWS_Os_00624`), 자동 해제 (`SWS_Os_00613`/`00614`/`00620`).

---

## 8. 빠른 복습 체크

1. Low RUNNING 중 High가 READY가 되면 무엇이 언제 바뀌나? (T-01, T-02)
2. 같은 우선순위 Task가 READY가 되면 왜 선점하지 않나? (T-03)
3. Non-preemptive Task는 무엇을 막고 무엇을 막지 않나? (T-04, I-01)
4. PCP에서 `R.ceiling`은 어떻게 결정되나? R-01/R-02/R-03의 차이를 설명할 수 있나?
5. Resource를 점유해도 Cat1 ISR이 여전히 선점하는 이유는? (R-06, I-05)
6. Task와 Cat2 ISR이 `SetEvent`로 깨웠을 때 dispatch 시점은 각각 언제인가? (E-02, E-04)
7. Cat1 ISR이 Task를 깨울 수 없는 이유와 대안 decouple 방법은? (I-05)
8. `SuspendAllInterrupts`와 `SuspendOSInterrupts`는 각각 무엇을 막나? (I-06, I-07)
9. Alarm expiry와 ScheduleTable expiry에서 Task가 실행되는 정확한 시점은? (M-01, M-04, M-06)
10. Timing Protection 3요소 위반 시 각각 어떤 status/hook 동작이 나오나? (P-01~P-03)
11. OS-Application 강제 종료 시 소속 Task/Alarm/ScheduleTable/Spinlock은 어떻게 되나? (P-04)
12. Multi-core에서 코어별 스케줄은 어떻게 독립적인가? (C-01, C-02)
13. Spinlock 경합이 Resource/PCP와 다른 점은? (C-03~C-05)

---

## 9. 관련 문서

- 상태도/인터럽트: [`../06_Diagrams/S1_Core_task_states.md`](../06_Diagrams/S1_Core_task_states.md) · [`../06_Diagrams/S1_Core_interrupt_flow.md`](../06_Diagrams/S1_Core_interrupt_flow.md)
- Resource/PCP 상세: [`S1_Core_Resource_PriorityCeiling.md`](S1_Core_Resource_PriorityCeiling.md)
- 시간(Alarm/ScheduleTable): [`S2_Timing_Alarm_vs_ScheduleTable.md`](S2_Timing_Alarm_vs_ScheduleTable.md) · [`../06_Diagrams/S2_Timing_schedule_table.md`](../06_Diagrams/S2_Timing_schedule_table.md)
- 보호: [`S3_Protection_TimingProtection.md`](S3_Protection_TimingProtection.md) · [`S3_Protection_ServiceProtection_ErrorHandling.md`](S3_Protection_ServiceProtection_ErrorHandling.md)
- 멀티코어: [`S4_MultiCore_Core_and_Partition.md`](../01_Concept/S4_MultiCore_Core_and_Partition.md) · [`S4_MultiCore_IOC_Detail.md`](S4_MultiCore_IOC_Detail.md)
- API/엔티티: [`S6_API_OS_API_Reference.md`](S6_API_OS_API_Reference.md) · [`S1_Core_OS_Entities.md`](../01_Concept/S1_Core_OS_Entities.md)
- ExclusiveArea 매핑: [`Sx_연계_ExclusiveArea_SchM.md`](Sx_연계_ExclusiveArea_SchM.md)
- 로드맵: [`00_ROADMAP.md`](../00_ROADMAP.md) · 인덱스: [`05_Notes/README.md`](README.md)


