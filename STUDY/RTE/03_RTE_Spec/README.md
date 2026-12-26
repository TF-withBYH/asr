# 03_RTE_Spec — SWS RTE 읽기 지도

> 원본: [`AUTOSAR_SWS_RTE.pdf`](AUTOSAR_SWS_RTE.pdf) (R4.4, 1267p)
> 요구사항/설정 요약: [`AUTOSAR_SWS_RTE_Summary.xlsx`](AUTOSAR_SWS_RTE_Summary.xlsx)
> 문서 ID 084

---

## 1. 챕터 지도 (핵심만)

| 장 | 페이지 | 내용 | 우선순위 |
|---|---|---|---|
| 1 | p26~35 | 개요, 용어, 문서 규칙 | ★★ |
| **2** | **p73~78** | **RTE Overview (VFB, 통신, concurrency, generator)** | ★★★ |
| **3** | **p79~97** | **Generation process (contract/generation, pre/post-build)** | ★★★ |
| **4.1** | **p98~115** | **Architectural concepts (SWC, port, runnable, behavior)** | ★★★ |
| **4.2** | **p115~230** | **Scheduler, OS objects, Runnable category, RTEEvent, task mapping** | ★★★ |
| **4.3** | **p231~324** | **Communication (S/R, C/S, explicit/implicit, queued)** | ★★★ |
| **4.4** | **p325~353** | **Modes (manager/user, disabling, switch order)** | ★★★ |
| **4.5** | **p354~364** | **Trigger (external/internal/BSW/inter-ECU, queue)** | ★★★ |
| **4.6** | **p365~369** | **Initialization/finalization** | ★★★ |
| 4.7 | p370~387 | Variant handling | ★ |
| 4.8 | p388~392 | Development error | ★ |
| 4.9 | p393~428 | Bypass support | ★ |
| 4.10 | p429~440 | Data transformation | ★★ |
| **5** | **p441~689** | **RTE Reference (API principles, header files, API, lifecycle, callbacks)** | ★★★ |
| **6** | **p690~745** | **Basic Software Scheduler (SchM)** | ★★★ |
| 7 | p746~860 | RIPS (RTE Implementation Plug-In) | ★ |
| **8** | **p861~976** | **RTE ECU Configuration** | ★★★ |
| A | p977~989 | Metamodel restrictions | ★★ |
| B~F | p990~1239 | external req / MISRA / meta classes / ECUC refs / examples | ★ |
| G | p1240~1267 | change history | - |

---

## 2. 먼저 읽을 순서

```text
2 RTE Overview
  → 3 Generation Process
  → 4.1 Architectural concepts
  → 4.2.2 OS / Runnable / RTEEvent / task mapping
  → 4.3.1 Sender/Receiver
  → 4.3.2 Client/Server
  → 4.4 Modes
  → 4.5 Triggers
  → 4.6 Initialization
  → 5.2 API principles + 5.6 API reference
  → 6 BSW Scheduler
  → 8 ECU Configuration
```

> 4.2는 분량이 많지만 **Runnable/RTEEvent/Task**만 잡으면 됩니다.
> 4.3은 통신 표를 만들면서 읽고, 4.4~4.5는 시퀀스로 정리합니다.

---

## 3. RTE의 위치와 생성

### 3.1 RTE가 하는 일

1. SWC 간 통신 (S/R, C/S, mode, trigger, NvBlock)
2. SWC ↔ BSW 통신 (service port)
3. Runnable을 OS task에 매핑하고 task body 생성
4. OS/COM/IOC/NvM/Transformer를 사용해 통신 실현
5. mode machine instance 유지
6. BSW Scheduler (SchM) 생성

### 3.2 생성 phase

| Phase | 입력 | 출력 |
|---|---|---|
| **Contract** | SWC type, port/interface | `Rte_<SWC>.h` (application header) |
| **Generation** | ECU config, system description, SWC internal behavior | RTE code, task body, SchM, IOC config |

- **PreBuild dataset**: generation 시 variant 결정
- **PostBuild dataset**: 런타임/링크 후 variant 선택
- RTE generator는 **ECU마다 하나**의 RTE를 생성한다.
- 같은 입력 → 같은 출력 (deterministic).

---

## 4. 아키텍처 / 스케줄링

### 4.1 SWC / Port / Interface

- `AtomicSwComponentType`: Application, SensorActuator, ServiceProxy, NvBlock,
  Service, ComplexDeviceDriver, EcuAbstraction.
- `PortPrototype`: `PPortPrototype`(provide), `RPortPrototype`(require), `PRPortPrototype`.
- `PortInterface`: S/R, C/S, ModeSwitch, Trigger, NvData.
- `AssemblySwConnector` / `DelegationSwConnector`.

### 4.2 Runnable / RTEEvent

Runnable은 SWC의 실행 단위다. RTE가 RTEEvent에 따라 activate/wakeup한다.

| RTEEvent | 의미 |
|---|---|
| `TimingEvent` | 주기적 시간 |
| `BackgroundEvent` | background task |
| `DataReceivedEvent` | S/R data 수신 |
| `DataReceiveErrorEvent` | 수신 오류 |
| `DataSendCompletedEvent` | explicit send 완료 |
| `DataWriteCompletedEvent` | implicit write 완료 |
| `OperationInvokedEvent` | C/S server 호출 |
| `AsynchronousServerCallReturnsEvent` | async C/S 결과 |
| `SwcModeSwitchEvent` | mode 진입/이탈/전이 |
| `ModeSwitchedAckEvent` | mode switch ack |
| `SwcModeManagerErrorEvent` | mode manager 오류 |
| `ExternalTriggerOccurredEvent` | external trigger |
| `InternalTriggerOccurredEvent` | inter-runnable trigger |
| `InitEvent` | 초기화 |
| `TransformerHardErrorEvent` | transformer 오류 |

### 4.3 Runnable category

| Category | 허용 | Block | 전형적 task |
|---|---|---|---|
| 1A | implicit read/write only | 불가 | basic |
| 1B | explicit read/write 가능 | 불가 | basic/extended |
| 2 | explicit + block (`WaitPoint`) | 가능 | extended |

### 4.4 Task mapping

- RTE generator는 **task를 만들지 않는다.** mapping은 ECU config 입력이다.
- RTE generator는 task body를 생성한다.
- Category 2 runnable은 보통 extended task에 매핑한다.
- Category 1은 basic/extended 모두 가능.
- `RtePositionInTask`로 같은 task 내 실행 순서를 정한다.
- `RteOsTaskChains`로 task chain(`ChainTask`)을 구성할 수 있다.

---

## 5. 통신

### 5.1 Sender/Receiver

| 구분 | Explicit | Implicit |
|---|---|---|
| API | `Rte_Read`, `Rte_Write`, `Rte_Send`, `Rte_Receive` | `Rte_IRead`, `Rte_IWrite`, `Rte_IWriteRef` |
| 시점 | runnable이 직접 호출 | runnable 전후 RTE가 자동 |
| buffer | 호출 시 | task/preemption area 단위 |
| category | 1B/2 (explicit read), 1A/1B/2 (write) | 1A/1B/2 |

- **Unqueued (data semantic)**: last-is-best. `Rte_Read`/`Rte_Write`.
- **Queued (event semantic)**: FIFO. `Rte_Receive`/`Rte_Send`.
- `Rte_Feedback`/`Rte_IsUpdated`로 송신 완료/갱신 여부 확인.
- `Rte_Invalidate`로 invalid value 전달.
- Coherency group: 여러 data element를 같은 age로 읽고/쓴다.

### 5.2 Client/Server

| 구분 | Synchronous | Asynchronous |
|---|---|---|
| Client API | `Rte_Call` 후 결과 즉시 | `Rte_Call` 후 `Rte_Result` |
| Server | `OperationInvokedEvent` | `OperationInvokedEvent` |
| Timeout | `Rte_Call` return | `Rte_Result` return |
| Queue | server queue | server queue + result queue(1) |
| Direct call | 조건부 최적화 | - |

- **Call serialization**: `canBeInvokedConcurrently=FALSE`이면 RTE가 동시 호출을 직렬화.
- **Timeout**: `ServerCallPoint.timeout` > 0이면 monitoring.
- **Transaction handle**: inter-ECU/inter-partition C/S에서 client id + sequence counter.
- **Queue overflow**: client는 timeout을 받는다.
- **Error values**: `RTE_E_TIMEOUT`, `RTE_E_LIMIT`, `RTE_E_COM_STOPPED`, `RTE_E_UNCONNECTED`, `RTE_E_IN_EXCLUSIVE_AREA`, `RTE_E_SEG_FAULT`.

### 5.3 Data consistency

- `Rte_Enter`/`Rte_Exit` (exclusive area)
- "runs inside" exclusive area
- InterRunnableVariable (`Rte_IrvRead`/`Rte_IrvWrite`)
- PerInstanceMemory (`Rte_Pim`)
- implicit buffer/coherency group

---

## 6. Modes

- **Mode manager**: BswM, ComM, EcuM, application SWC.
- **Mode user**: SWC/BSW.
- **Mode machine instance**: mode manager의 `ModeDeclarationGroupPrototype`마다 하나.
- **Mode switch notification**: `Rte_Switch` (non-blocking), `Rte_SwitchAck` (ack).
- **Mode disabling dependency**: 특정 mode 동안 RTEEvent/BswEvent activation을 막는다.
  - runnable을 kill하지 않는다.
  - mode 진입/이탈 transition 동안에도 active.
- **Mode switch 순서** (synchronous):
  1. next mode disabling 활성화
  2. disabled executable 종료 대기
  3. on-exit 실행/대기
  4. on-transition 실행/대기
  5. on-entry 실행/대기
  6. previous mode disabling 해제
  7. `ModeSwitchedAckEvent`
- **Asynchronous**: wait 조건을 생략. 모든 mode user가 지원할 때만.
- **Common mode machine**: SWC mode group과 BSW providedModeGroup이 `SwcBswMapping`으로 동기화된 경우.
  SchM이 소유하고 `SchM_Init`에서 초기화된다.

---

## 7. Triggers

| 종류 | API | 대상 |
|---|---|---|
| External trigger | `Rte_Trigger` | SWC trigger sink |
| Inter-runnable | `Rte_IrTrigger` | 같은 SWC instance의 runnable |
| Inter-BSW | `SchM_Trigger` / `SchM_ActMainFunction` | BSW schedulable entity |
| Inter-ECU | COM signal | 다른 ECU |

- Trigger는 **activation**과 유사하지만 trigger event 기반이다.
- Queuing: `RteTriggerSourceQueueLength` / `RteBswTriggerSourceQueueLength` > 0.
- Queue는 counter에 가깝다. 마지막 dequeue에서는 재activation하지 않는다.
- Direct function call 최적화 조건: same partition, no minimum start distance, no queue 등.

---

## 8. Initialization / Finalization

```text
EcuM
  → SchM_Init()
  → Rte_Start()
  → (scheduling)
  → Rte_Stop()
  → SchM_Deinit()
```

- `SchM_Init`은 BSW Scheduler와 BSW mode machine instance를 초기화한다.
- `Rte_Start`는 RTE mode machine instance, common mode machine on-entry runnable,
  initialization runnable batch를 실행한다.
- `Rte_Stop`/`SchM_Deinit`은 종료 순서를 지킨다.
- RTE 초기화 전에는 Runnable activation이 차단된다.

### 8.1 Partition stop / restart (inter-partition)

- **Partition ↔ OS-Application**: RTE SWS 4.3.4.4 원문 "The OS representation of a partition is an OS Application."
  OS 설정에서는 `OsAppEcucPartitionRef`로 연결된다. (`EcucPartition` = EcuC의 partition 정의)
- inter-partition 통신은 inter-ECU처럼 **connectionless** 의미론: 수신 partition이 stop이어도 송신은 성공하고,
  송신 partition이 stop이면 수신은 timeout으로 통지된다. RTE 실행 논리는 partition별로 분할된다. (RTE SWS 4.3.4)
- stop/restart 중 RTE는 해당 partition의 Runnable을 실행하지 않고, 통신을 무시하며, event/activation을 폐기한다. (4.6.1.3)

| RTE API | 호출 문맥 | 역할 |
|---|---|---|
| `Rte_PartitionTerminated_<PID>()` | ProtectionHook (1회) | partition 종료/재시작됨을 통지. flag 수준 처리만 허용 |
| `Rte_PartitionRestarting_<PID>()` | ProtectionHook (1회) | restart 가능한 partition이 재시작 중임을 통지 |
| `Rte_RestartPartition_<PID>()` | 해당 partition의 `RestartTask` | RTE 초기 환경(initial values, modes, queued events, sequence counters) 복원 + 통신 재개 |

> 상세 개념·OS 설정 매핑: [`../../OS/01_Concept/S4_MultiCore_Core_and_Partition.md`](../../OS/01_Concept/S4_MultiCore_Core_and_Partition.md)

### 8.2 Trusted Partition / Trusted Function (inter-partition)

- RTE SWS 4.3.4.5: **Trusted Partition**은 같은 코어의 다른 partition OS object에 full access 가능. BSW가 trusted partition에 있다고 가정하며, trusted partition은 **terminate/restart되지 않는다**고 가정한다.
- untrusted partition → trusted partition 호출은 OS `CallTrustedFunction`으로 구현한다. **untrusted↔untrusted, 다른 코어 사이에는 사용 불가.**
- RTE는 stop/restart 가능한 partitioned 시스템에서 untrusted partition의 Task가 다른 partition의 BSW/SW-C를 **pure function이 아니면 direct call하지 않는다** (`SWS_Rte_02761`). memory protection이 없어도 적용된다.
- 포인터 검증: untrusted partition이 composite/OUT/IN reference 파라미터를 trusted partition으로 넘길 때 RTE가 호출자 partition 소유 여부를 검사한다 (`SWS_Rte_02752/02753`, 4.3.4.6).
- trusted function 실행 중 호출자 partition은 terminate/restart되지 않는다(다른 trusted partition이 원인이면 trusted function 반환 후 지연).

> 상세: [`../../OS/01_Concept/S3_Protection_Trusted_NonTrusted.md`](../../OS/01_Concept/S3_Protection_Trusted_NonTrusted.md)

---

## 9. API 지도 (Ch5~6)

### 9.1 RTE API

| 그룹 | API | 페이지 |
|---|---|---|
| S/R write | `Rte_Write`, `Rte_Send`, `Rte_Feedback`, `Rte_Invalidate` | p565~578 |
| S/R read | `Rte_Read`, `Rte_DRead`, `Rte_Receive`, `Rte_IsUpdated` | p581~627 |
| C/S | `Rte_Call`, `Rte_Result` | p588~597 |
| Mode | `Rte_Switch`, `Rte_SwitchAck`, `Rte_Mode` | p571~580, p616~621 |
| Trigger | `Rte_Trigger`, `Rte_IrTrigger` | p622~624 |
| Implicit | `Rte_IRead`, `Rte_IWrite`, `Rte_IWriteRef`, `Rte_IInvalidate`, `Rte_IStatus` | p600~608 |
| IRV | `Rte_IrvRead`, `Rte_IrvWrite`, `Rte_IrvIRead`, `Rte_IrvIWrite` | p608~614 |
| Memory | `Rte_Pim`, `Rte_CData`, `Rte_Prm` | p597~600 |
| Exclusive | `Rte_Enter`, `Rte_Exit` | p614~616 |
| Lifecycle | `Rte_Start`, `Rte_Stop`, `Rte_Init`, `Rte_StartTiming`, `Rte_PartitionTerminated`, `Rte_PartitionRestarting`, `Rte_RestartPartition` | p642~652 |
| Availability | `Rte_IsAvailable`, `Rte_SetAvailable` | p629~630 |

### 9.2 SchM API

| API | 역할 |
|---|---|
| `SchM_Enter` / `SchM_Exit` | exclusive area (critical section) |
| `SchM_Call` / `SchM_Result` | BSW C/S |
| `SchM_Send` / `SchM_Receive` | BSW S/R |
| `SchM_Switch` / `SchM_Mode` | BSW mode |
| `SchM_Trigger` | BSW external trigger |
| `SchM_ActMainFunction` | inter-BSW triggering |
| `SchM_Init` / `SchM_Start` / `SchM_StartTiming` / `SchM_Deinit` | lifecycle |

---

## 10. 설정 컨테이너 (Ch8)

| 컨테이너 | 역할 |
|---|---|
| `Rte` | 모듈 루트 |
| `RteGeneration` | generation parameter |
| `RteSwComponentInstance` | ECU에 배치된 SWC instance |
| `RteSwComponentType` | SWC type 단위 설정 |
| `RteEventToTaskMapping` | RTEEvent → OsTask, position, event |
| `RteOsInteraction` | RTE ↔ OS (activation, schedule table, task chain) |
| `RteImplicitCommunication` | implicit buffer/coherency |
| `RteExclusiveAreaImplementation` | exclusive area 구현 |
| `RteInitializationRunnableBatch` | init runnable 묶음 |
| `RteInitializationBehavior` | 변수 초기화 전략 |
| `RtePostBuildVariantConfiguration` | post-build variant set |
| `RteBswGeneral` / `RteBswModuleInstance` | BSW Scheduler |
| `RteBswEventToTaskMapping` | BswEvent → OsTask |
| `RteModeToScheduleTableMapping` | mode → schedule table |
| `RteExternalTriggerConfig` / `RteInternalTriggerConfig` | trigger |
| `RteNvRamAllocation` | NvBlock RAM allocation |
| `RteDistributedSharedModeQueue` | cross-core shared mode queue |
| `RteRips` | RTE Implementation Plug-In |

---

## 11. 이 챕터에서 답할 것

- [x] RTE/VFB/SWC/BSW/OS/COM 관계
- [x] Contract/Generation phase
- [x] Port/Interface/Connector
- [x] Runnable category 1A/1B/2
- [x] RTEEvent 15종
- [x] Activation vs Wakeup
- [x] Runnable → Task mapping 규칙
- [x] S/R explicit/implicit, queued/unqueued
- [x] C/S sync/async, timeout, serialization
- [x] Mode machine/mode disabling/switch order
- [x] Trigger 4종/queue
- [x] RTE/SchM lifecycle
- [x] RTE/SchM API
- [x] RTE configuration container

> 심화 노트: [`../05_Notes/README.md`](../05_Notes/README.md)

---

## 12. 연결 문서

- 개념: [`../01_Concept/README.md`](../01_Concept/README.md)
- 요구사항: [`../02_Requirements/README.md`](../02_Requirements/README.md)
- 다이어그램: [`../06_Diagrams/README.md`](../06_Diagrams/README.md)
- 치트시트: [`../99_Cheatsheet/README.md`](../99_Cheatsheet/README.md)
- 심화 노트: [`../05_Notes/README.md`](../05_Notes/README.md)
