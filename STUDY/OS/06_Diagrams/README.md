# 06_Diagrams — OS 다이어그램

기존 다이어그램은 Mermaid 문법이라 VS Code의 *Mermaid Chart* 확장이나 [mermaid.live](https://mermaid.live)에서 바로 렌더링됩니다.
**읽기만 하지 말고, 빈 종이에 직접 다시 그려보세요.**

> **스케줄링 시나리오 43개**는 flowchart/sequence가 아니라 **CPU 실행 타임라인(Gantt) SVG/PNG**로 정리되어 있다.
> → [`scheduling/S1_Core_scheduling_scenarios.html`](scheduling/S1_Core_scheduling_scenarios.html) (통합 뷰어) · [`scheduling/svg/`](scheduling/svg/) · [`scheduling/png/`](scheduling/png/) · [`../05_Notes/S1_Core_Scheduling_Scenarios.md`](../05_Notes/S1_Core_Scheduling_Scenarios.md)

---

## 1. 전체 구조

```mermaid
flowchart TB
    subgraph APP["Application SWC"]
        SWC1["SWC A"]
        SWC2["SWC B"]
    end

    subgraph RTE["RTE / BSW Scheduler"]
        RUN["Runnable / BswSchedulableEntity"]
        IOC["IOC"]
    end

    subgraph OS["AUTOSAR OS"]
        TASK["Task / ISR"]
        SCHED["Priority Scheduler"]
        OBJ["Counter / Alarm / ScheduleTable"]
        PROT["Memory / Timing / Service Protection"]
    end

    subgraph APP2["OS-Application"]
        OA1["OS-App 1 (trusted)"]
        OA2["OS-App 2 (non-trusted)"]
    end

    subgraph HW["MCAL / HW"]
        GPT["GPT / Timer"]
        MCU["Mcu"]
        MPU["MPU"]
    end

    SWC1 --> RUN --> TASK
    SWC2 --> RUN
    TASK --> SCHED
    OBJ --> TASK
    TASK --> PROT
    PROT --> MPU
    GPT --> OBJ
    MCU --> OS
    OA1 --- TASK
    OA2 --- TASK
    RUN --> IOC --> RUN
```

---

## 2. Task 상태

```mermaid
stateDiagram-v2
    [*] --> SUSPENDED
    SUSPENDED --> READY: ActivateTask
    READY --> RUNNING: dispatch
    RUNNING --> READY: preempt
    RUNNING --> SUSPENDED: TerminateTask
    RUNNING --> WAITING: WaitEvent
    WAITING --> READY: SetEvent
    READY --> SUSPENDED: ChainTask (self)
```

| 상태 | 의미 |
|---|---|
| `SUSPENDED` | 활성화되지 않음 |
| `READY` | 실행 준비 |
| `RUNNING` | 실행 중 |
| `WAITING` | event 대기 (Extended Task) |

---

## 3. Schedule Table

```mermaid
flowchart LR
    subgraph TABLE["Schedule Table (duration = 50 ticks)"]
        EP1["EP1 offset 4<br/>TaskA"] --> EP2["EP2 offset 12<br/>EventP:TaskC"]
        EP2 --> EP3["EP3 offset 20<br/>TaskA, TaskE"]
        EP3 --> EP4["EP4 offset 32<br/>EventQ:TaskC, TaskE"]
        EP4 --> EP5["EP5 offset 40<br/>TaskB, TaskF"]
    end
    EP5 -->|Final Delay 10| END["logical end (50)"]
    END -->|repeating| EP1
```

---

## 4. Multi-Core / IOC

```mermaid
flowchart LR
    subgraph C0["Core 0 (master)"]
        T0["Task A"]
        OA0["OS-App 0"]
    end
    subgraph C1["Core 1 (slave)"]
        T1["Task B"]
        OA1["OS-App 1"]
    end
    subgraph IOC["IOC (OS part)"]
        BUF["shared buffer / queue"]
    end
    T0 -->|IocSend| BUF
    BUF -->|IocReceive| T1
    T1 -->|IocSend| BUF
    BUF -->|IocReceive| T0
```

> Core ↔ OS-Application ↔ Partition 관계, cross-core 호출 제약, partition restart 흐름:
> [`../01_Concept/S4_MultiCore_Core_and_Partition.md`](../01_Concept/S4_MultiCore_Core_and_Partition.md)

---

## 5. 상세 시퀀스

| 파일 | 흐름 | 한 줄 요약 |
|---|---|---|
| [`S1_Core_task_states.md`](S1_Core_task_states.md) | Task 상태/스케줄링 | core OS |
| [`S2_Timing_schedule_table.md`](S2_Timing_schedule_table.md) | Expiry point/동기화 | time-triggered |
| [`S3_Protection_protection.md`](S3_Protection_protection.md) | OS-Application/보호/Hook | fault containment |
| [`S4_MultiCore_multicore_ioc.md`](S4_MultiCore_multicore_ioc.md) | Core 기동/IOC | multi-core |
| [`S1_Core_interrupt_flow.md`](S1_Core_interrupt_flow.md) | Cat1/Cat2 interrupt 흐름/설정/보호 | interrupt handling (EXP) |

---

## 6. 직접 그려볼 것 (연습)

1. Basic Task 3개(우선순위 1/2/3)의 선점 시나리오
2. Extended Task가 `WaitEvent()` 후 `SetEvent()`로 깨어나는 흐름
3. Duration 20, EP 3개, single-shot schedule table의 시간축
4. Implicit sync와 explicit sync의 차이를 같은 시간축에 그리기
5. `ProtectionHook`이 `PRO_TERMINATEAPPL_RESTART`를 반환할 때의 상태 전이
6. 4-core 기동과 `ShutdownAllCores()`의 동기화 지점
7. Cat1/Cat2 interrupt 요청→복귀 흐름과 OS 개입 지점
8. Cat1 handler와 TASK 사이 critical section 보호 위치

---

## 7. 스케줄링 시나리오 타임라인 (Gantt)

| 항목 | 내용 |
|---|---|
| 시나리오 노트 | [`../05_Notes/S1_Core_Scheduling_Scenarios.md`](../05_Notes/S1_Core_Scheduling_Scenarios.md) (43개) |
| 통합 뷰어 | [`scheduling/S1_Core_scheduling_scenarios.html`](scheduling/S1_Core_scheduling_scenarios.html) — 카테고리 필터 |
| SVG 원본 | `scheduling/svg/{T,R,E,I,M,P,C}-xx.svg` |
| PNG 스냅샷 | `scheduling/png/{T,R,E,I,M,P,C}-xx.png` |
| 데이터/생성 스크립트 | `scheduling/scenario_data.mjs` · `scheduling/render_timelines.mjs` |
