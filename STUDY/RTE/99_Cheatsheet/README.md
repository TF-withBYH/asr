# RTE 치트시트

> 공부하면서 계속 갱신하는 요약본. (근거: AUTOSAR CP R4.4 SRS / SWS / EXP)
> 상세: [`../00_ROADMAP.md`](../00_ROADMAP.md) · [`../03_RTE_Spec/README.md`](../03_RTE_Spec/README.md)

---

## 1. 핵심 용어

| 용어 | 의미 |
|---|---|
| VFB | Virtual Functional Bus. SWC를 배치와 무관하게 연결하는 추상 버스 |
| RTE | VFB의 ECU별 구현. ECU마다 하나 생성 |
| SWC | Software Component. Port로 통신 |
| Port | `PPort`/`RPort`/`PRPort` |
| PortInterface | S/R, C/S, ModeSwitch, Trigger, NvData |
| RunnableEntity | SWC의 실행 단위 |
| RTEEvent | Runnable을 activate/wakeup하는 event |
| WaitPoint | Category 2 runnable이 block하는 지점 |
| Task body | RTEEvent→Runnable 호출을 담은 OS task 코드 |
| SchM | Basic Software Scheduler |
| BswSchedulableEntity | BSW의 main function |
| Mode machine instance | mode manager의 mode group별 상태 머신 |
| Mode disabling | 특정 mode 동안 event activation 차단 |
| Trigger | event 기반 activation (external/internal/BSW/ECU) |
| IOC | Inter-OS-Application Communicator |
| RIPS | RTE Implementation Plug-In Service |
| PIM | PerInstanceMemory |
| IRV | InterRunnableVariable |

---

## 2. RTE 생성

| Phase | 입력 | 출력 |
|---|---|---|
| Contract | SWC type, port/interface | `Rte_<SWC>.h` |
| Generation | ECU config, system description, internal behavior | RTE code, task body, SchM, IOC config |

- RTE는 **ECU마다 하나**.
- 같은 입력 → 같은 출력.
- PreBuild / PostBuild variant.
- RTE generator는 task를 만들지 않고 **task body**만 만든다.

---

## 3. Runnable / RTEEvent / Task

| Category | implicit | explicit | block | 전형 task |
|---|---|---|---|---|
| 1A | O | X | X | basic |
| 1B | O | O | X | basic/extended |
| 2 | O | O | O | extended |

| Event | 약어 | 용도 |
|---|---|---|
| `TimingEvent` | T | 주기 |
| `BackgroundEvent` | BG | background |
| `DataReceivedEvent` | DR | S/R 수신 |
| `DataReceiveErrorEvent` | DRE | 수신 오류 |
| `DataSendCompletedEvent` | DSC | explicit send 완료 |
| `DataWriteCompletedEvent` | DWC | implicit write 완료 |
| `OperationInvokedEvent` | OI | C/S server |
| `AsynchronousServerCallReturnsEvent` | ASCR | async C/S 결과 |
| `SwcModeSwitchEvent` | MS | mode entry/exit/transition |
| `ModeSwitchedAckEvent` | MSA | mode ack |
| `SwcModeManagerErrorEvent` | MME | mode manager error |
| `ExternalTriggerOccurredEvent` | ETO | external trigger |
| `InternalTriggerOccurredEvent` | ITO | inter-runnable trigger |
| `InitEvent` | I | init |
| `TransformerHardErrorEvent` | THE | transformer error |

| WaitPoint API | 해제 event |
|---|---|
| `Rte_Receive` | `DataReceivedEvent` |
| `Rte_Feedback` | `DataSendCompletedEvent` |
| `Rte_SwitchAck` | `ModeSwitchedAckEvent` |
| `Rte_Result` | `AsynchronousServerCallReturnsEvent` |

---

## 4. Communication

### 4.1 S/R

| 구분 | Explicit | Implicit |
|---|---|---|
| Read | `Rte_Read`, `Rte_Receive` | `Rte_IRead` |
| Write | `Rte_Write`, `Rte_Send` | `Rte_IWrite`, `Rte_IWriteRef` |
| 시점 | 직접 호출 | runnable 전후 자동 |
| buffer | 호출 시 | task/preemption area |

| 구분 | Unqueued | Queued |
|---|---|---|
| semantic | last-is-best | FIFO |
| API | `Rte_Read`/`Rte_Write` | `Rte_Receive`/`Rte_Send` |
| overflow | 덮어씀 | 오류/limit |

### 4.2 C/S

| 구분 | Sync | Async |
|---|---|---|
| 호출 | `Rte_Call` | `Rte_Call` |
| 결과 | 즉시 return | `Rte_Result` |
| timeout | `Rte_Call` | `Rte_Result` |
| queue | server queue | server queue + result queue(1) |

- `canBeInvokedConcurrently=FALSE` → call serialization.
- direct function call 최적화 조건: same partition, sync, canBeInvokedConcurrently, no task mapping 등.
- inter-ECU: transaction handle(client id + sequence counter).
- queue overflow → client timeout.

### 4.3 Error values

`RTE_E_OK`, `RTE_E_TIMEOUT`, `RTE_E_LIMIT`, `RTE_E_COM_STOPPED`, `RTE_E_COM_BUSY`,
`RTE_E_UNCONNECTED`, `RTE_E_IN_EXCLUSIVE_AREA`, `RTE_E_SEG_FAULT`, `RTE_E_NO_DATA`.

---

## 5. Mode

| API | 역할 |
|---|---|
| `Rte_Switch` | mode switch notification (non-blocking) |
| `Rte_SwitchAck` | switch 완료 ack |
| `Rte_Mode` | 현재 mode 조회 |

Mode switch 순서 (sync):
1. next mode disabling 활성화
2. disabled runnable 종료 대기
3. on-exit 실행/대기
4. on-transition 실행/대기
5. on-entry 실행/대기
6. previous mode disabling 해제
7. `ModeSwitchedAckEvent`

- mode disabling은 **새 activation만** 막는다.
- async switch는 wait 생략. 모든 user가 지원할 때만.
- common mode machine은 `SwcBswMapping`으로 SWC/BSW를 동기화.

---

## 6. Trigger

| 종류 | API | Sink event |
|---|---|---|
| External | `Rte_Trigger` | `ExternalTriggerOccurredEvent` |
| Inter-runnable | `Rte_IrTrigger` | `InternalTriggerOccurredEvent` |
| Inter-BSW | `SchM_Trigger`, `SchM_ActMainFunction` | `BswExternal/InternalTriggerOccurredEvent` |
| Inter-ECU | COM signal | `ExternalTriggerOccurredEvent` |

- queue: `RteTriggerSourceQueueLength` / `RteBswTriggerSourceQueueLength`.
- queue는 counter. 마지막 dequeue에서는 재activation 없음.
- n:1 trigger 미지원.

---

## 7. Lifecycle

```text
SchM_Init() → Rte_Start() → Rte_Stop() → SchM_Deinit()
```

| API | 역할 |
|---|---|
| `SchM_Init` | BSW Scheduler/BSW mode machine init (background event 시작) |
| `SchM_Start` | BSW Scheduler 초기화 완료 (BswM_Init 전에 호출) |
| `SchM_StartTiming` | 주기적 BswTimingEvent activation 시작 |
| `Rte_Start` | RTE/mode machine/init runnable |
| `Rte_Stop` | RTE 종료 |
| `SchM_Deinit` | BSW Scheduler 종료 |
| `Rte_PartitionTerminated` | partition 종료 통지 |
| `Rte_PartitionRestarting` | partition restart 통지 |
| `Rte_RestartPartition` | partition restart 요청 |

---

## 8. API 그룹

| 그룹 | API |
|---|---|
| S/R write | `Rte_Write`, `Rte_Send`, `Rte_Feedback`, `Rte_Invalidate` |
| S/R read | `Rte_Read`, `Rte_DRead`, `Rte_Receive`, `Rte_IsUpdated` |
| C/S | `Rte_Call`, `Rte_Result` |
| Mode | `Rte_Switch`, `Rte_SwitchAck`, `Rte_Mode` |
| Trigger | `Rte_Trigger`, `Rte_IrTrigger` |
| Implicit | `Rte_IRead`, `Rte_IWrite`, `Rte_IWriteRef`, `Rte_IInvalidate`, `Rte_IStatus` |
| IRV | `Rte_IrvRead`, `Rte_IrvWrite`, `Rte_IrvIRead`, `Rte_IrvIWrite` |
| Memory | `Rte_Pim`, `Rte_CData`, `Rte_Prm` |
| Exclusive | `Rte_Enter`, `Rte_Exit` |
| Availability | `Rte_IsAvailable`, `Rte_SetAvailable` |
| Lifecycle | `Rte_Start`, `Rte_Stop`, `Rte_Init`, `Rte_StartTiming`, `Rte_PartitionTerminated`, `Rte_PartitionRestarting`, `Rte_RestartPartition` |
| SchM | `SchM_Enter`, `SchM_Exit`, `SchM_Call`, `SchM_Result`, `SchM_Send`, `SchM_Receive`, `SchM_Switch`, `SchM_Mode`, `SchM_SwitchAck`, `SchM_Trigger`, `SchM_ActMainFunction`, `SchM_Init`, `SchM_Start`, `SchM_StartTiming`, `SchM_Deinit` |

---

## 9. 설정 컨테이너

| 컨테이너 | 역할 |
|---|---|
| `Rte` | 모듈 루트 |
| `RteGeneration` | generation parameter |
| `RteSwComponentInstance` | ECU에 배치된 SWC instance |
| `RteSwComponentType` | SWC type 설정 |
| `RteEventToTaskMapping` | event → task, position, OS event |
| `RteOsInteraction` | OS activation, schedule table, task chain |
| `RteImplicitCommunication` | implicit buffer/coherency |
| `RteExclusiveAreaImplementation` | exclusive area |
| `RteInitializationRunnableBatch` | init runnable 묶음 |
| `RteInitializationBehavior` | 변수 초기화 전략 |
| `RtePostBuildVariantConfiguration` | post-build variant |
| `RteBswGeneral` / `RteBswModuleInstance` | BSW Scheduler |
| `RteBswEventToTaskMapping` | BswEvent → OsTask |
| `RteModeToScheduleTableMapping` | mode → schedule table |
| `RteExternalTriggerConfig` / `RteInternalTriggerConfig` | trigger |
| `RteNvRamAllocation` | NvBlock RAM allocation |
| `RteDistributedSharedModeQueue` | cross-core shared mode queue |
| `RteRips` | RIPS |

---

## 10. 헷갈리기 쉬운 포인트

1. **RTE는 생성 코드**다. 직접 작성하지 않는다.
2. **RTE는 ECU마다 하나**다.
3. **RTE가 task를 만들지 않는다.** task body만 생성한다.
4. **Task mapping은 ECU config 입력**이다.
5. **Category 2는 block 가능**, 보통 extended task.
6. **Implicit communication은 runnable 전후 자동**.
7. **Queued=event, unqueued=data(last-is-best)**.
8. **C/S는 내부적으로 S/R로 변환**될 수 있다.
9. **Direct function call은 조건부 최적화**다.
10. **Mode switch는 즉시 끝나지 않는다.** mode machine instance가 상태 유지.
11. **Mode disabling은 runnable을 kill하지 않는다.**
12. **Trigger는 activation과 다르다.**
13. **IOC는 RTE가 OS에 위임**한다.
14. **SchM은 별도 스케줄러가 아니라 OS 위의 통합 계층**이다.
15. **Lifecycle 순서**: `SchM_Init → Rte_Start → Rte_Stop → SchM_Deinit`.

---

## 11. Self-test (답을 가리고 풀어보기)

1. VFB와 RTE의 관계는?
2. RTE generation의 두 phase는?
3. Contract phase 산출물은?
4. RTE가 task를 만들지 않는 이유는?
5. Runnable category 1A/1B/2의 차이는?
6. RTEEvent 5가지만 말해보라.
7. Activation과 Wakeup의 차이는?
8. S/R explicit/implicit의 차이는?
9. Queued/unqueued semantic은?
10. C/S sync/async의 차이는?
11. Call serialization은 무엇인가?
12. C/S timeout은 어디서 반환되나?
13. Mode switch 7단계는?
14. Mode disabling은 runnable을 kill하나?
15. Trigger 4종은?
16. RTE/SchM lifecycle 순서는?
17. `SchM_Enter/Exit`의 역할은?
18. `Rte_Pim`과 `Rte_Irv`의 차이는?

<details>
<summary>정답 보기</summary>

1. VFB는 추상 버스, RTE는 그 ECU별 구현.
2. Contract phase, Generation phase.
3. `Rte_<SWC>.h` application header.
4. Task mapping은 ECU configuration 입력이기 때문.
5. 1A implicit only/no block, 1B explicit+implicit/no block, 2 block 가능.
6. Timing, DataReceived, OperationInvoked, ModeSwitch, ExternalTriggerOccurred 등.
7. Activation은 새 instance 시작, Wakeup은 WaitPoint에서 재개.
8. Explicit은 API 직접 호출, implicit은 runnable 전후 자동 read/write.
9. Queued=event/history/FIFO, unqueued=data/last-is-best.
10. Sync는 `Rte_Call`에서 결과, async는 `Rte_Result`에서 결과.
11. `canBeInvokedConcurrently=FALSE`일 때 RTE가 동시 호출을 직렬화.
12. Sync는 `Rte_Call`, async는 `Rte_Result`의 `RTE_E_TIMEOUT`.
13. disabling 활성 → disabled 종료 대기 → on-exit → on-transition → on-entry → disabling 해제 → ack.
14. 아니오. 새 activation만 막는다.
15. External, inter-runnable, inter-BSW, inter-ECU.
16. `SchM_Init → Rte_Start → Rte_Stop → SchM_Deinit`.
17. Exclusive area(critical section) 진입/이탈.
18. PIM은 instance별 영구 메모리, IRV는 같은 SWC instance의 runnable 간 공유 변수.

</details>

---

## 12. 문서 페이지 지도

| 주제 | SRS | SWS |
|---|---|---|
| 개요/VFB | 2 (p16) | Ch2 (p73~78) |
| 생성 | 4.1.5 (p42~46) | Ch3 (p79~97) |
| 아키텍처 | 4.1.3 (p27~37) | 4.1 (p98~115) |
| 스케줄링/Runnable | 4.1.1 (p20~23) | 4.2 (p115~230) |
| S/R | 4.1.2 (p24~27) | 4.3.1 (p231~284) |
| C/S | 4.1.2 (p24~27) | 4.3.2 (p284~324) |
| Mode | 4.1.7 | 4.4 (p325~353) |
| Trigger | 4.1.7 | 4.5 (p354~364) |
| Init/Final | 4.1.9/4.1.12 | 4.6 (p365~369) |
| API | 4.1.10 (p82~94) | Ch5 (p441~689) |
| BSW Scheduler | 4.1.5 (p42~46) | Ch6 (p690~745) |
| Config | - | Ch8 (p861~976) |
