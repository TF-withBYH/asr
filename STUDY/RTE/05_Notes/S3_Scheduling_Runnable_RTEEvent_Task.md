# Runnable · RTEEvent · Task 매핑 — RTE 실행 모델

> 근거: SWS RTE **4.1.3~4.1.4** (p100~111), **4.2.2** (p119~140), **4.2.3** (p141~152), **4.2.4** (p153~156), **4.2.6** (p167~168), **5.7** (p630~641), **8.5.1~8.5.2** (p879~904), **8.12** (p964)
> 관련: [`S1_Core_VFB_RTE_Role.md`](S1_Core_VFB_RTE_Role.md) · [`S6_API_Configuration_Containers.md`](S6_API_Configuration_Containers.md) · [`Sx_연계_OS_RTE_Interaction.md`](Sx_연계_OS_RTE_Interaction.md) · [`../06_Diagrams/S3_Scheduling_runnable_mapping.md`](../06_Diagrams/S3_Scheduling_runnable_mapping.md)

---

## 0. 한 줄 요약

> **SWC는 task를 만들지 않는다. RunnableEntity가 실행 단위이고, RTEEvent가 Runnable을 activate(새 실행) 또는 wakeup(WaitPoint 재개)하며, 어느 OS Task에 매핑할지는 ECU Configuration(RteEventToTaskMapping)이 결정한다.**
> RTE generator는 **task를 만들지 않고 task body만 생성**한다.

---

## 1. 실행 모델

```mermaid
flowchart LR
    EV["RTEEvent<br/>(Timing, DataReceived, OperationInvoked, ...)"] -->|ACT: activate<br/>WUP: wakeup| RUN["RunnableEntity"]
    RUN -->|mapped by<br/>RteEventToTaskMapping| TASK["OS Task"]
    OS["OS: Alarm / ScheduleTable / Event"] --> EV
    RUN -->|WaitPoint API| WP["Rte_Receive / Rte_Result ..."]
    WP -.->|WUP event| EV
```

- **ExecutableEntity** = RunnableEntity + BswSchedulableEntity의 상위 개념 (RTE/SchM이 활성화하는 실행 단위).
- **RunnableEntity** = SWC의 schedulable 부분. task에 매핑되거나, 다른 Rte API 호출 문맥에서 **직접 함수 호출(direct function call)** 로 활성화된다(예: direct call server runnable).
- 모든 RunnableEntity는 **RTEEvent의 결과로 RTE가 활성화**한다. `startOnEvent`에 어떤 RTEEvent도 지정되지 않으면 RTE에 의해 절대 활성화되지 않는다(단, BswSchedulableEntity와 매핑될 수 있음).
- **BswSchedulableEntity** = BSW의 main processing function.
  - BswSchedulableEntity도 basic/extended task 양쪽에 매핑 가능.
  - RunnableEntity와 매핑되지 않은 BswSchedulableEntity는 **wait state 진입 금지** — category 1 runnable과 동등.
  - RunnableEntity와 매핑된 BswSchedulableEntity는 그 runnable의 category에 따라 취급된다. (주로 Service/ECU Abstraction/CDD에서 사용)
- 실행 instance는 **하나의 runnable의 동시 실행(concurrency)** 관점에서 정의된다.
  - `canBeInvokedConcurrently = FALSE` → 실행 instance 1개.
  - `TRUE` → 잘 정의된 개수의 실행 instance(예: direct call server는 ServerCallPoint마다 1개).

---

## 2. Runnable Category (1A / 1B / 2)

| Category | 허용 기능 | Block(WaitPoint) | 전형적 task |
|---|---|---|---|
| **1A** | implicit read/write만 (VariableAccess in dataReadAccess/dataWriteAccess) | 불가 | basic (또는 extended) |
| **1B** | implicit + **explicit** read/write 가능 (`Rte_Read/Write` 등) | 불가 | basic / extended |
| **2** | explicit + **WaitPoint** 사용 가능 | 가능 | **extended** (보통 1개 runnable = 1 task) |

- category는 **runnable의 feature로 결정**된다:
  - explicit read/write API를 쓰면 최소 **1B** 이상.
  - **WaitPoint**(blocking API)가 있으면 **category 2**.
- Category 1A는 실행 시간이 유한함을 보장하는 가장 단순한 유형.
- Category 1B는 explicit API는 쓰지만 block하지 않는다.
- Category 2는 WaitPoint에서 block할 수 있어 실행 시간을 예측할 수 없다 → mode disabling으로도 kill할 수 없고, shutdown 시에는 RTE가 종료한다. (4.6.2)

### WaitPoint를 만드는 API (4.2.2.4)

| WaitPoint API | 해제하는 RTEEvent |
|---|---|
| `Rte_Receive()` | `DataReceivedEvent` |
| `Rte_Feedback()` | `DataSendCompletedEvent` |
| `Rte_SwitchAck()` | `ModeSwitchedAckEvent` |
| `Rte_Result()` | `AsynchronousServerCallReturnsEvent` |

---

## 3. RTEEvent 15종 (Table 4.1)

| 약어 | RTEEvent | 용도 | ACT | WUP |
|---|---|---|---|---|
| T | `TimingEvent` | 주기적 시간 | O | X |
| BG | `BackgroundEvent` | background | O | X |
| DR | `DataReceivedEvent` | S/R 수신 | O | O |
| DRE | `DataReceiveErrorEvent` | S/R 수신 오류 | O | O |
| DSC | `DataSendCompletedEvent` | **explicit** send 완료 | O | O |
| DWC | `DataWriteCompletedEvent` | **implicit** write 완료 | O | O |
| OI | `OperationInvokedEvent` | C/S server 호출 | O | O |
| ASCR | `AsynchronousServerCallReturnsEvent` | async C/S 결과 | O | O |
| MS | `SwcModeSwitchEvent` | mode entry/exit/transition | O | O |
| MSA | `ModeSwitchedAckEvent` | mode switch ack | O | O |
| MME | `SwcModeManagerErrorEvent` | mode manager 오류 | O | X |
| ETO | `ExternalTriggerOccurredEvent` | external trigger | O | O |
| ITO | `InternalTriggerOccurredEvent` | inter-runnable trigger | O | O |
| I | `InitEvent` | 초기화 | O | O |
| THE | `TransformerHardErrorEvent` | transformer 오류 | O | X |

- 각 RTEEvent는 **ACT(activate)** 또는 **WUP(wakeup)** 로 동작한다(Table 4.2).
  - **모든 종류의 RTEEvent가 Activation에는 쓰일 수 있다.**
  - Wakeup은 일부 종류만(WUP 표시) — WaitPoint와 짝을 이룬다.
- Activation은 **runnable 안에 별도 API가 필요 없다.** RTE가 SWC Description 설정에 따라 활성화한다.
- WaitPoint 진입은 **명시적 RTE API 호출**이 필요하고, RTE(+OS)가 그 API 안에 WaitPoint를 구현한다.

### 다중 RTEEvent / pretty restrictions

- 같은 runnable instance를 **여러 RTEEvent(다른 종류 포함)** 가 활성화할 수 있다 (`SWS_Rte_03520`, `SWS_Rte_03524`).
  - `canBeInvokedConcurrently = FALSE`여도 동시 실행이 불가능하도록 구성(mode별 activation 등)하면 허용.
  - 단, **`OperationInvokedEvent`로 trigger되는 server runnable**은 다른 종류의 RTEEvent로 trigger할 수 없다(호환 operation의 OperationInvokedEvent만 가능, `SWS_Rte_03526`).
- **Provide activating event**(4.2.3.3): runnable이 어떤 RTEEvent로 활성화됐는지 조회.
  - Contract phase에서 `Rte_ActivatingEvent_<name>` 타입(bit vector, uint8/16/32)과 `Rte_ActivatingEvent_<name>_<activation>`(2^bitPosition) 매크로를 생성 (`SWS_Rte_08051`~`08053`).
  - `ExecutableEntityActivationReason.bitPosition` 최대 31.

---

## 4. Activation / Wakeup / 상태 머신 (4.2.3)

### 4.1 Activation vs Wakeup

| 구분 | 의미 |
|---|---|
| **Activation** | runnable의 새 실행 instance 시작. (예: TimingEvent) |
| **Wakeup** | block된 WaitPoint에서 대기 중인 runnable 재개. (예: `Rte_Receive`의 DataReceivedEvent) |

### 4.2 실행 instance 상태 머신 (Fig 4.17)

- 핵심 개념:
  - **activation counter**: pending activation 수. queue length까지 누적 가능.
  - **debounceTimer / minimumStartInterval**: 같은 실행 instance가 `minimumStartInterval` 안에 두 번 시작되지 않도록 지연.
  - **ModeDisabling** 상태: enabled/disabled에 따라 activation 차단.
  - **RTE/SchM of the partition running** 조건: partition stop/restart 시 실행 instance를 start/release하지 않는다.
- **queue는 server runnable(OperationInvokedEvent)만 사용**한다. 그 외 ExecutableEntity는 unqueued.
  - queued data element를 여러 `DataReceivedEvent`로 활성화하면, **runnable이 큐를 모두 dequeue할 책임**을 진다.
- `minimumStartInterval`은 activation을 **지연(debounce)** 해 최소 간격 안에 재시작되지 않게 한다.

### 4.3 Activation offset (4.2.3.2)

- task를 공유하는 여러 시간기반 runnable에 **offset**을 줄 수 있다 (CPU 부하 분산, 다른 주기 runnable을 같은 task에 매핑해 data sharing 등).
- RTE는 **task의 공유 기준점으로부터의 activation offset**을 존중해야 한다 (`SWS_Rte_07000`). BswSchedulableEntity도 동일(`SWS_Rte_07520`).
- task period는 모든 runnable period/offset의 **GCD**로 자동 계산된다.
- **제약 (`SWS_Rte_CONSTR_09010`)**: 모든 runnable/BSW entity의 WCET < GCD. WCET가 GCD보다 크면 동작이 **정의되지 않는다**.
- 예: R1 100ms/offset 20ms, R2 100ms/offset 60ms, R3 100ms/offset 100ms → task T1 period = GCD = 20ms.

### 4.4 다중 트리거/concurrency 규칙 (4.2.6)

- `canBeInvokedConcurrently = TRUE` → 같은 instance의 동시 활성화를 지원해야 한다 (`SWS_Rte_03523`). FALSE면 금지.
- BSW: `isReentrant = TRUE`일 때만 BswSchedulableEntity 동시 활성화 지원 (`SWS_Rte_07525`).
- 같은 SWC type의 **서로 다른 instance**는 항상 동시 실행 허용(별개 runnable로 취급).

---

## 5. Task Mapping 규칙 (4.2.2.6 · 8.5.1)

> **RTE는 runnable→task 매핑을 결정하지 않는다.** 매핑은 ECU Configuration의 입력이며, RTE generator는 **task body**를 생성한다.

### 5.1 Category별 매핑

| Runnable 유형 | 매핑 가능한 task |
|---|---|
| Category 1 (1A/1B) | basic **또는** extended |
| Category 2 (WaitPoint) | **extended** (일반적으로 각자 own task; 같은 task에 여러 cat2도 금지되진 않지만 RTE/tool 제약 가능, delay 커질 수 있음) |
| SynchronousServerCallPoint 포함 | 원칙적으로 **extended**. 단 timeout monitoring 불필요 & 같은 partition server / direct call & server가 cat1이면 basic 가능 |

- **basic task에 category 1 runnable 여러 개** 매핑:
  - 같은 activation period이거나, **sequence order(실행 순서)가 지정**돼야 한다.
  - period가 다르면 **extended task + OS event**(`RteUsedOsEventRef`) 또는 RTE glue code로 주기를 맞춘다.
  - `RtePositionInTask`가 같은 task 내 실행 순서를 정한다.
- **Category 2**는 extended task에서 OS event로 구분해 Active/WAIT한다. (task는 종료되지 않음)
- `RtePositionInTask`:
  - 주기 task면 같은 task 내 **실행 순서**.
  - event-activated task면 **평가/실행 순서**(결정적 지연 부여).
- **RteEventToTaskMapping** 필드(8.5.1):
  - `RteEventRef` (어떤 RTEEvent인지 — mapping의 기준)
  - `RteMappedToTaskRef` (OsTask)
  - `RtePositionInTask`
  - `RteUsedOsEventRef` (extended task용 OsEvent)
  - `RteActivationOffset`
  - (이 외 `RteServerQueueLength`, sync point 관련 등)
- 같은 RTEEvent instance를 **여러 task mapping이 참조하면 reject** (`SWS_Rte_07843`).
- direct function call(서버/triggered/on-entry/on-transition/on-exit/ModeSwitchAck)이어도 mapping container는 **제공**해야 한다(`SWS_Rte_06798`).

### 5.2 RteOsInteraction (8.5.2 / 8.12)

- `RteUsedOsActivation`: task/entity 활성화 속성 (alarm/schedule table/task 참조, expected activation offset/tick 등)
- `RteModeToScheduleTableMapping`: mode별 schedule table 전환
- `RteOsTaskChain`: task chain(`ChainTask`). predecessor/successor OsTask 참조 — runnable monitoring(=`SRS_Rte_00193`)
- `RteSyncPoint`: 같은 event source지만 **다른 코어/파티션의 task**로 매핑된 경우 cross-core 동기화 지점. predecessor/successor로 sync point 전/후 실행을 정한다.

### 5.3 BSW Scheduler 쪽

- BswEvent(Timing/Background/DataReceived/OperationInvoked/Trigger 등)는 **WaitPoint를 지원하지 않는다** (BswEvents에는 WaitPoint 없음).
- `SWS_Rte_07516`: BswEvent를 시작하는 schedulable entity가 OS task에 매핑되지 않으면 reject — **direct function call로 구현되는 BswEvent는 예외**.
- `SWS_Rte_07517`: 같은 task 내 SchedulableEntity 실행 순서를 존중.
- `SWS_Rte_07518`: 같은 OS task 안에서 Runnable과 SchedulableEntity를 **임의 순서로 섞어 실행**할 수 있어야 한다.

---

## 6. Interrupt Decoupling (4.2.4)

- SWC는 **interrupt context에서 실행될 수 없다** (4.2.4.2). ISR은 **RTE callback**을 호출하고, RTE가 `ActivateTask()` / `SetEvent()`로 runnable을 task context에서 시작한다(4.2.4.3).
- **Cat1 ISR은 RTE에 접근할 수 없다.** Cat2 ISR만 RTE callback을 사용할 수 있다 (4.2.4.4).
- ISR과 SWC가 공유하는 데이터 보호는 SWC/RTE가 아니라 driver/task 쪽에서 처리해야 한다.
- BSW Scheduler와 BswExecutionContext(4.2.4.5): BSW 모듈이 RTE callback을 통해 wakeup되는 경계.
- 상세 OS 관점: [`../../OS/05_Notes/Sx_연계_OSAL_RTE_Interaction.md`](../../OS/05_Notes/Sx_연계_OSAL_RTE_Interaction.md) · [`../../OS/04_Related_Modules/Sx_연계_RTE_Companion.md`](../../OS/04_Related_Modules/Sx_연계_RTE_Companion.md)

---

## 7. RTE가 사용하는 OS 객체 (4.2.2.1)

- RTE는 integrator가 설정한 OS 객체를 **SWC 대신 호출**한다: Task activation, Event, Alarm, Schedule Table, Resource, Spinlock, IOC.
- Schedule Table도 RTE generator 입력의 일부이며, RTE configurator가 OS 설정에 필요한 schedule table을 할당한다.
- OS가 **non-preemptive** 전략이면 RTE가 data consistency 메커니즘을 최적화할 수 있다.
- **Hook function은 integrator가 구현**한다 — RTE generator가 시스템/애플리케이션 hook을 생성하지 않는다(필요한 BSW 설정 정보가 RTE에 없기 때문, 4.2.2.1).

---

## 8. 체크 질문

1. Runnable category 1A/1B/2의 차이를 각각 말하라.
2. Category를 결정하는 두 가지 feature는? (explicit API 사용, WaitPoint)
3. RTEEvent 15종을 약어와 함께 나열하라.
4. Activation과 Wakeup의 차이는?
5. WaitPoint 4쌍(API ↔ 해제 event)을 말하라.
6. RTE가 task를 만들지 않는다는 것의 의미는? (task body만 생성, mapping은 입력)
7. Category 2가 보통 extended task에 매핑되는 이유는?
8. 같은 basic task에 여러 runnable을 매핑하는 조건은?
9. `RtePositionInTask`의 역할은? (basic task의 순서/결정적 지연)
10. Activation offset의 GCD 제약(`CONSTR_09010`)은?
11. Cat1 ISR이 RTE에 접근할 수 없다는 것은?
12. `RteOsTaskChain`/`RteSyncPoint`는 각각 언제 쓰나?
13. BswEvent가 WaitPoint를 못 쓰면 어떻게 처리되나?
14. `OperationInvokedEvent` runnable의 특별한 제약은?

---

## 9. 연결 문서

- 통신: [`S4_Communication_SenderReceiver.md`](S4_Communication_SenderReceiver.md) · [`S4_Communication_ClientServer.md`](S4_Communication_ClientServer.md)
- 일관성: [`S4_Communication_DataConsistency.md`](S4_Communication_DataConsistency.md)
- 설정: [`S6_API_Configuration_Containers.md`](S6_API_Configuration_Containers.md)
- OS 연계: [`Sx_연계_OS_RTE_Interaction.md`](Sx_연계_OS_RTE_Interaction.md)
- 다이어그램: [`../06_Diagrams/S3_Scheduling_runnable_mapping.md`](../06_Diagrams/S3_Scheduling_runnable_mapping.md)
