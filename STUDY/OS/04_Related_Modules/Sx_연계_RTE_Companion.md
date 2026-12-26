# RTE 연계 읽기 — OS와 함께 보는 RTE / SchM (BSW Scheduler)

> 원본: [`AUTOSAR_SWS_RTE.pdf`](../../../SWS/OS_RTE/AUTOSAR_SWS_RTE.pdf) (R4.4, 1267p, Doc ID 084)
> 원칙: **OS 스터디가 주력**이고, RTE는 **OS와 직접 맞닿는 부분만 companion으로** 읽는다.
> RTE 전체(VFB, 통신 S/R·C/S, RTE API 전체, RIPS, ECU config 전체)는 OS 스터디가 끝난 뒤
> [`../../RTE/00_ROADMAP.md`](../../RTE/00_ROADMAP.md)에서 본격적으로 다룬다.
> OS 로드맵: [`../00_ROADMAP.md`](../00_ROADMAP.md)

---

## 1. OS 단계별 RTE 연계 읽기

| OS 단계 | 함께 볼 RTE / SchM | 핵심 포인트 |
|---|---|---|
| **Stage 1** Core OS / ISR | SWS RTE **4.1.8** (p113~115), **4.2.2** (p119~131), **4.2.4** (p153~156), **6.5.1~6.5.2** (p714~716) | SchM = BSW Scheduler. BswEvent/RunnableEntity/OS Task 관계. ISR → RTE callback → OS service로 task context 전환. `SchM_Enter/Exit` |
| **Stage 2** Counter / Schedule Table | SWS RTE **4.2.2.8~4.2.2.10** (p137~140), **4.6.1** (p365~369), **6.7** (p741~744), **8.9.2.2** (p937) | Timing/Background/InitEvent → runnable, RTE/SchM nested lifecycle, `RteEventToTaskMapping` / `RteBswEventToTaskMapping` |
| **Stage 3** Protection | SWS RTE **4.2.5.5** (p161~165), **8.9.2.1** (p933) | Exclusive Area: `Rte_Enter/Exit`(SWC), `SchM_Enter/Exit`(BSW), `RteExclusiveAreaImplMechanism` → OS Resource / Spinlock / interrupt blocking |
| **Stage 4** Multi-Core / IOC | SWS RTE **4.3.4** (p301), **4.2.5.5** (`OS_SPINLOCK`, p163) | Partition/코어 경계 통신은 RTE가 OS IOC에 위임. multicore exclusive area는 OS spinlock |
| **Stage 5** Scalability / Hook | (직접 연계 적음) SchM Lifecycle/Trigger는 Stage 6에서 함께 확인 | OS Hook/Peripheral/API에 집중 |
| **Stage 6** API / 설정 / 생성 | SWS RTE **Ch6.5** (p714~734), **Ch6.7** (p741~744), **Ch8.9.2** (p930~960) | SchM API 전체, lifecycle, BSW module instance config (`BswEvent→Task`, ExclusiveArea, Trigger, Mode, C/S, S/R) |

### Stage 1 — Core OS / ISR (상세)

읽을 절:
1. SWS RTE **4.1.8** Basic Software Scheduler and Basic Software Modules (p113~115)
2. SWS RTE **4.2.2** OS (p119~131)
   - 4.2.2.1 OS Objects (p119)
   - 4.2.2.2 Basic Software Schedulable Entities (p121)
   - 4.2.2.3 Runnable Entities (p122)
   - 4.2.2.4 RTE Events (p122~124)
   - 4.2.2.5 BswEvents (p124~125)
   - 4.2.2.6 Mapping of Runnable Entities and Basic Software ... (p126~131)
3. SWS RTE **4.2.4** Interrupt decoupling and notifications (p153~156)
   - 4.2.4.2 Interrupts (p154): **SWC는 interrupt context에서 실행될 수 없다**
   - 4.2.4.3 Decoupling interrupts on RTE level (p154~155): ISR이 RTE callback 호출 → RTE가 `ActivateTask()` 또는 `SetEvent()`로 runnable을 task context에서 실행
   - 4.2.4.4 RTE and interrupt categories (p155): **Cat1 ISR은 RTE에 접근할 수 없다** (Cat2만 가능)
   - 4.2.4.5 RTE and BSW Scheduler and BswExecutionContext (p155~156)
4. SWS RTE **6.5.1~6.5.2** `SchM_Enter` / `SchM_Exit` (p714~716)
5. SWS RTE **6.5.11~6.5.12** `SchM_Trigger` / `SchM_ActMainFunction` (p730~733) — 선택

OS 쪽 연결 문서:
- [`../01_Concept/README.md`](../01_Concept/README.md) §4 (Interrupt Handling EXP)
- [`../06_Diagrams/S1_Core_interrupt_flow.md`](../06_Diagrams/S1_Core_interrupt_flow.md)

### Stage 2 — Counter / Schedule Table (상세)

- SWS RTE **4.2.2.8~4.2.2.10** TimingEvent/BackgroundEvent/InitEvent activated runnables (p137~140)
  → OS의 alarm/schedule table/counter와 RTE event mapping 이해
- SWS RTE **4.6.1** Initialization and Finalization of the RTE (p365~369)
  → `SchM_Init` → `Rte_Start` → `Rte_Stop` → `SchM_Deinit` nested lifecycle
- SWS RTE **6.7** Basic Software Scheduler Lifecycle API Reference (p741~744)
- SWS RTE **8.9.2.2** BswEvent to task mapping (p937), RTE 치트시트의 `RteEventToTaskMapping`, `RteOsInteraction`

### Stage 3 — Protection (상세)

- SWS RTE **4.2.5.5** Exclusive Areas (p161~165)
- `RteExclusiveAreaImplMechanism` 값 (p163):
  - `ALL_INTERRUPT_BLOCKING`
  - `OS_INTERRUPT_BLOCKING`
  - `OS_RESOURCE`
  - `OS_SPINLOCK`
  - `NONE`
  - `RTE_PLUGIN`
- SWS RTE **8.9.2.1** BSW ExclusiveArea configuration (p933)
- OS의 Memory/Timing/Service protection과 RTE protection은 별개지만, **critical section 구현이 OS Resource / Spinlock / interrupt blocking으로 내려간다**는 점에서 연결된다.

### Stage 4 — Multi-Core / IOC (상세)

- SWS RTE **4.3.4** Inter-Partition communication (p301)
- SWS RTE **4.2.5.5**의 `OS_SPINLOCK` (p163): 다른 코어의 Task/ISR2가 공유 자원에 접근할 때 OS spinlock 사용
- RTE가 partition/core 경계를 넘을 때 OS IOC(`IocSend_<id>`/`IocReceive_<id>`)를 사용한다는 점만 확인
- **Partition stop/restart**: SWS RTE **4.6.1.3** (p367), **5.8.3~5.8.5** (p645~649) — `Rte_PartitionTerminated`/`Rte_PartitionRestarting`(ProtectionHook) → `OsRestartTask` → `AllowAccess()` → `Rte_RestartPartition`(RestartTask)
- 개념 정리: [`../01_Concept/S4_MultiCore_Core_and_Partition.md`](../01_Concept/S4_MultiCore_Core_and_Partition.md) (Partition ↔ OS-Application, IOC 경계, restart 흐름)

### Stage 6 — API / 설정 / 생성 (상세)

- SWS RTE **6.5** API Reference (p714~734): SchM API 전체
- SWS RTE **6.7** Lifecycle API (p741~744)
- SWS RTE **8.9.2** BSW Module Instance configuration (p930~960)
  - 8.9.2.1 BSW ExclusiveArea configuration (p933)
  - 8.9.2.2 BswEvent to task mapping (p937)
  - 8.9.2.3 BSW Trigger (p945)
  - 8.9.2.4 BSW ModeDeclarationGroup (p950)
  - 8.9.2.5 BSW Client Server (p953)
  - 8.9.2.6 BSW Sender Receiver (p955)
  - 8.9.2.7 BSW Mode Machine Instance (p957)

---

## 2. OS ↔ RTE / SchM 핵심 연결점

| 주제 | OS 쪽 | RTE / SchM 쪽 | 기억할 점 |
|---|---|---|---|
| **실행 단위** | Task / ISR | `RunnableEntity`(SWC), `BswSchedulableEntity`(BSW main function) | 둘 다 OS Task로 매핑되어 실행된다 |
| **이벤트 → 실행** | `ActivateTask`, `SetEvent`, Alarm, ScheduleTable | `RTEEvent`, `BswEvent` → OS Task mapping | RTE는 task를 만들지 않고 **task body만 생성**한다. 매핑은 ECU config 입력 |
| **ISR → SWC** | Cat1/Cat2 ISR | RTE callback → `ActivateTask()`/`SetEvent()` | **SWC는 interrupt context에서 실행되지 않는다.** Cat1 ISR은 RTE 접근 불가 |
| **Critical section** | Resource, SuspendAllInterrupts, Spinlock | `Rte_Enter/Exit`(SWC), `SchM_Enter/Exit`(BSW), `RteExclusiveAreaImplMechanism` | SchM critical section이 OS Resource/Spinlock/interrupt block으로 구현된다 |
| **Multi-core / IOC** | OS-Application, IOC, Spinlock | partition 경계 IOC 연동, `OS_SPINLOCK` | RTE가 경계를 넘을 때 OS IOC를 사용한다 |
| **Lifecycle** | `StartOS()`/`ShutdownOS()` | `SchM_Init` → `Rte_Start` → `Rte_Stop` → `SchM_Deinit` (EcuM 호출) | nested lifecycle. `SchM_Deinit`는 `Rte_Stop` 이후 |
| **용어** | Interrupt EXP의 "BSW Scheduler" | SWS RTE Ch4/Ch6의 **SchM** | 같은 대상이다 |

---

## 3. SchM (BSW Scheduler) 최소 요약

### 3.1 정체

- 별도 스케줄러가 아니라 **RTE generator가 RTE와 함께 생성하는 BSW 통합 계층**이다.
- 자체 task/stack을 만들지 않고 **AUTOSAR OS만 사용**한다.
- namespace는 `SchM_` prefix. 생성 파일 예: `SchM_<bsnp>.h`, `SchM_<bsnp>Type.h` (vendorApiInfix가 있으면 `_<vi>_<ai>`가 붙음).
- Lifecycle API는 `Rte_Main.h`에 선언되고, SchM API는 각 BSW 모듈의 Module Interlink Header(`SchM_<bsnp>.h`)를 include해서 사용한다.

### 3.2 역할

1. **BSW main function 스케줄링**: `BswSchedulableEntity`를 `BswEvent`에 따라 OS Task 안에서 실행.
   같은 OS Task 안에서 Runnable과 BswSchedulableEntity의 실행 순서를 설정대로 보장한다.
2. **BSW 간 통신 wrapper**: C/S, S/R, Mode, Trigger.
3. **Exclusive area 제공**: `SchM_Enter/Exit`로 BSW 모듈 critical section 보호.
4. **Per-instance data 접근**: calibration parameter(`SchM_CData`), per-instance memory(`SchM_Pim`).

`BswEvent` 종류: `BswTimingEvent`, `BswBackgroundEvent`, `BswDataReceivedEvent`, `BswInternalTriggerOccurredEvent`, `BswExternalTriggerOccurredEvent`, `BswModeSwitchEvent`, `BswModeSwitchedAckEvent`, `BswAsynchronousServerCallReturnsEvent`, `BswModeManagerErrorEvent` 등.
`BswOperationInvokedEvent`는 `BswCalledEntity`(C/S 서버 함수)를 트리거한다.
BswEvent가 시작하는 `BswSchedulableEntity`는 **OS Task에 매핑**되어야 하며, 매핑되지 않으면 RTE generator가 설정을 reject한다(direct function call 예외).

### 3.3 API 요약

| 그룹 | API | 역할 / 주의점 |
|---|---|---|
| Exclusive area | `SchM_Enter`, `SchM_Exit` | critical section 진입/종료. 같은 area 중첩 불가, 다른 area는 LIFO 중첩 가능. Task/Cat1/Cat2 ISR 문맥에서 호출 가능하며, SchM 초기화 전에도 호출 가능 |
| C/S | `SchM_Call`, `SchM_Result` | BSW 모듈 간 client-server 호출 및 비동기 결과 수집. non-reentrant 서버는 호출 직렬화. partition 경계는 IOC로 매핑 |
| S/R | `SchM_Send`, `SchM_Receive` | explicit S/R, queued(event) semantic. partition 경계에서는 shared buffer/IOC 사용 |
| Mode | `SchM_Switch`, `SchM_Mode`, `SchM_SwitchAck` | mode switch 요청, 현재 mode 조회(enhanced는 previous/next 포함), 전환 완료 ack. synchronized mode group은 Rte와 같은 mode machine instance 공유 |
| Trigger | `SchM_Trigger`, `SchM_ActMainFunction` | external/internal trigger event로 `BswSchedulableEntity` 활성화. queued면 `SCHM_E_LIMIT` 반환 가능 |
| Data / Memory | `SchM_CData`, `SchM_Pim` | instance별 calibration parameter(read-only), per-instance memory 포인터 |
| Lifecycle | `SchM_Init`, `SchM_Start`, `SchM_StartTiming`, `SchM_Deinit`, `SchM_GetVersionInfo` | 초기화, 초기화 완료(`BswM_Init` 전), 주기 이벤트 시작, 종료, 버전 |

공통 return/status: `SCHM_E_OK`, `SCHM_E_LIMIT`, `SCHM_E_NO_DATA`, `SCHM_E_TRANSMIT_ACK`, `SCHM_E_TIMEOUT`, `SCHM_E_LOST_DATA` 등.

### 3.4 Lifecycle

```text
SchM_Init() → Rte_Start() → Rte_Stop() → SchM_Deinit()
```

- `SchM_Init`: EcuM이 호출. BSW Scheduler/BSW mode machine instance 초기화, initial mode on-entry 실행, **BswBackgroundEvent** 활성화 시작.
- `SchM_Start`: BSW Scheduler 초기화 완료 단계. **`BswM_Init()` 전에 호출**.
- `SchM_StartTiming`: 주기적 **BswTimingEvent** 활성화 시작.
- `SchM_Deinit`: **`Rte_Stop` 이후**에만 호출 가능. 호출 후에는 BswSchedulableEntity를 activate/start하지 않음.
- `SchM_Init`/`SchM_Start`/`SchM_StartTiming`은 EcuM이 core마다 한 번만 호출.
- RTE 초기화 전에는 `SchM_Enter`/`SchM_Exit`만 사용 가능.

### 3.5 관련 설정 / 문서

- RTE 설정 컨테이너: `RteBswGeneral`, `RteBswModuleInstance`, `RteBswEventToTaskMapping`, `RteEventToTaskMapping`, `RteOsInteraction`, `RteExclusiveAreaImplementation`
- RTE 스터디 문서: [`../../RTE/00_ROADMAP.md`](../../RTE/00_ROADMAP.md), [`../../RTE/03_RTE_Spec/README.md`](../../RTE/03_RTE_Spec/README.md), [`../../RTE/99_Cheatsheet/README.md`](../../RTE/99_Cheatsheet/README.md)
- Interrupt 관점: [`../01_Concept/README.md`](../01_Concept/README.md) §4.3, §4.6 / [`../06_Diagrams/S1_Core_interrupt_flow.md`](../06_Diagrams/S1_Core_interrupt_flow.md)
- Exclusive Area 상세 정리: [`../05_Notes/Sx_연계_ExclusiveArea_SchM.md`](../05_Notes/Sx_연계_ExclusiveArea_SchM.md)
- OS 심화 노트 인덱스: [`../05_Notes/README.md`](../05_Notes/README.md) — 연계(`Sx_연계_OSAL_RTE_Interaction.md`, `S4_MultiCore_IOC_Detail.md`), 보호/훅/생성 노트 링크

---

## 4. 지금은 미루는 RTE 내용 (OS 끝나고 RTE 로드맵에서)

- RTE Overview / VFB, Contract·Generation phase 전체 (SWS RTE Ch2~3)
- S/R, C/S, Mode, Trigger 통신 상세 (SWS RTE 4.3~4.5)
- RTE API reference 전체 (Ch5), RIPS (Ch7)
- RTE ECU Configuration 전체 (Ch8)
- SWS RTE 4.2 전체를 정독하지 말고 위 표의 절만 발췌해서 읽기

---

## 5. RTE 원문 페이지 지도

| 주제 | 절 | 페이지 |
|---|---|---|
| BSW Scheduler와 BSW module | 4.1.8 | p113~115 |
| OS objects / BswSchedulableEntity / RunnableEntity | 4.2.2.1~4.2.2.3 | p119~122 |
| RTEEvents / BswEvents | 4.2.2.4~4.2.2.5 | p122~125 |
| Runnable/Bsw entity mapping | 4.2.2.6 | p126~131 |
| Timing/Background/InitEvent runnables | 4.2.2.8~4.2.2.10 | p137~140 |
| Interrupt decoupling | 4.2.4 | p153~156 |
| RTE와 interrupt category(Cat1 불가) | 4.2.4.4 | p155 |
| RTE / BSW Scheduler / BswExecutionContext | 4.2.4.5 | p155~156 |
| Exclusive Areas | 4.2.5.5 | p161~165 |
| Inter-Partition communication | 4.3.4 | p301 |
| RTE/SchM initialization/finalization | 4.6.1 | p365~369 |
| SchM API Reference | 6.5 | p714~734 |
| `SchM_Enter/Exit` | 6.5.1~6.5.2 | p714~716 |
| SchM Lifecycle API | 6.7 | p741~744 |
| BSW module instance configuration | 8.9.2 | p930~960 |
| BswEvent to task mapping | 8.9.2.2 | p937 |

---

## 6. 체크 질문

1. SchM(BSW Scheduler)은 왜 별도의 스케줄러가 아니라 RTE 생성 코드 계층인가?
2. `BswSchedulableEntity` / `BswEvent` / OS Task는 어떻게 연결되나?
3. ISR에서 SWC Runnable이 직접 실행될 수 없는 이유와 RTE의 decoupling 방식은?
4. Cat1 ISR이 RTE에 접근할 수 없는 이유는?
5. `SchM_Enter/Exit`는 OS의 어떤 메커니즘으로 구현될 수 있나? (`RteExclusiveAreaImplMechanism` 값)
6. RTE와 SchM의 lifecycle 순서는? `SchM_Start`와 `SchM_StartTiming`의 차이는?
7. Interrupt EXP의 "BSW Scheduler"는 SWS RTE의 어느 모듈인가?
