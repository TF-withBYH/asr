# S3 — Runnable / RTEEvent / Task 매핑

> 근거: SWS RTE 4.2 (p115~230), 5.7 (p630~641), 8.5 (p877~928)
> 관련 노트: [`../05_Notes/S3_Scheduling_Runnable_RTEEvent_Task.md`](../05_Notes/S3_Scheduling_Runnable_RTEEvent_Task.md) · [`../05_Notes/Sx_연계_OS_RTE_Interaction.md`](../05_Notes/Sx_연계_OS_RTE_Interaction.md)

---

## 1. 실행 모델

```mermaid
flowchart LR
    EV["RTEEvent"] -->|activate / wakeup| RUN["RunnableEntity"]
    RUN -->|mapped to| TASK["OS Task"]
    TASK -->|scheduler| CPU["CPU"]
    ALARM["Alarm / ScheduleTable"] -->|time base| EV
    DATA["DataReceivedEvent"] --> EV
    CS["OperationInvokedEvent"] --> EV
    MODE["SwcModeSwitchEvent"] --> EV
    TRIG["TriggerOccurredEvent"] --> EV
```

> SWC는 task/thread를 직접 만들지 않는다. RTE가 event에 따라 runnable을 실행한다.

---

## 2. Runnable category

| Category | implicit read/write | explicit read/write | block (WaitPoint) | 전형 task |
|---|---|---|---|---|
| 1A | O | X | X | basic |
| 1B | O | O | X | basic / extended |
| 2 | O | O | O | extended |

- Category 2 runnable은 `Rte_Receive`, `Rte_Feedback`, `Rte_SwitchAck`, `Rte_Result`에서 block할 수 있다.
- Category 1A는 가장 단순/예측 가능하다.
- Category 1B는 explicit API를 쓸 수 있지만 block하지 않는다.

---

## 3. Task mapping 규칙

```mermaid
flowchart TB
    R1["Runnable 1A"] -->|basic task| T1["Task 10ms"]
    R2["Runnable 1B"] -->|basic task| T1
    R3["Runnable 2"] -->|extended task| T2["Task Event"]
    R4["Runnable server"] -->|direct call or task| T3["Server Task"]
```

- mapping은 **ECU configuration 입력**이다. RTE generator가 결정하지 않는다.
- 같은 activation period의 category 1 runnable은 하나의 basic task에 묶을 수 있다.
- 다른 period라면 extended task + OS event를 사용하거나 RTE glue code가 call cycle을 보장한다.
- Category 2는 보통 각자 extended task에 매핑한다.
- `RtePositionInTask`가 같은 task 내 순서를 정한다.
- `RteOsTaskChains`는 task chain(`ChainTask`)을 만든다.

---

## 4. Activation vs Wakeup

| 구분 | 의미 | 예 |
|---|---|---|
| Activation | runnable의 새 실행 instance 시작 | TimingEvent, DataReceivedEvent |
| Wakeup | WaitPoint에서 대기 중인 runnable 재개 | `Rte_Receive`, `Rte_Result` |

| WaitPoint API | 해제 event |
|---|---|
| `Rte_Receive` | `DataReceivedEvent` |
| `Rte_Feedback` | `DataSendCompletedEvent` |
| `Rte_SwitchAck` | `ModeSwitchedAckEvent` |
| `Rte_Result` | `AsynchronousServerCallReturnsEvent` |

---

## 5. RTEEvent 15종

| 약어 | Event | 용도 |
|---|---|---|
| T | `TimingEvent` | 주기 |
| BG | `BackgroundEvent` | background |
| DR | `DataReceivedEvent` | S/R 수신 |
| DRE | `DataReceiveErrorEvent` | 수신 오류 |
| DSC | `DataSendCompletedEvent` | explicit send 완료 |
| DWC | `DataWriteCompletedEvent` | implicit write 완료 |
| OI | `OperationInvokedEvent` | C/S server |
| ASCR | `AsynchronousServerCallReturnsEvent` | async C/S 결과 |
| MS | `SwcModeSwitchEvent` | mode entry/exit/transition |
| MSA | `ModeSwitchedAckEvent` | mode ack |
| MME | `SwcModeManagerErrorEvent` | mode manager error |
| ETO | `ExternalTriggerOccurredEvent` | external trigger |
| ITO | `InternalTriggerOccurredEvent` | inter-runnable trigger |
| I | `InitEvent` | init |
| THE | `TransformerHardErrorEvent` | transformer error |

---

## 6. BSW Scheduler

- `BswSchedulableEntity`는 BSW의 main function이다.
- `BswEvent`(Timing, Background, DataReceived, OperationInvoked, Trigger 등)로 activation된다.
- `SchM_ActMainFunction`으로 inter-BSW triggering.
- BSW Scheduler는 AUTOSAR OS만 사용한다. 별도 스케줄러가 아니다.
