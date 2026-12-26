# Trigger — External / Inter-Runnable / Inter-BSW / Inter-ECU와 Queuing

> 근거: SWS RTE **4.5** (p354~365), **5.6.32~5.6.33** (p622~624), **8.5.5** (p913~916), **6.5.11~6.5.12** (p730~733)
> 관련: [`S5_ModeTrigger_Modes.md`](S5_ModeTrigger_Modes.md) · [`S5_ModeTrigger_Lifecycle.md`](S5_ModeTrigger_Lifecycle.md) · [`S3_Scheduling_Runnable_RTEEvent_Task.md`](S3_Scheduling_Runnable_RTEEvent_Task.md) · [`../06_Diagrams/S5_ModeTrigger_mode_trigger.md`](../06_Diagrams/S5_ModeTrigger_mode_trigger.md)

---

## 0. 한 줄 요약

> Trigger는 **source가 "이벤트 발생"을 알리면 연결된 sink의 ExecutableEntity를 활성화**하는 event 기반 activation이다. (Activation 그 자체와는 다르다 — trigger는 activation의 *원인*이다)
> 종류는 **External(SWC) / Inter-Runnable / Inter-BSW / Inter-ECU** 4가지이고, `RteTriggerSourceQueueLength`/`RteBswTriggerSourceQueueLength` > 0이면 **queuing**이 켜진다.

---

## 1. Trigger 4종 비교

| 종류 | Source API | Sink event | 대상 | 절 |
|---|---|---|---|---|
| **External Trigger** | `Rte_Trigger_<p>_<o>()` | `ExternalTriggerOccurredEvent` | SWC trigger sink | 4.5.1 |
| **Inter-Runnable Trigger** | `Rte_IrTrigger_<re>_<o>()` | `InternalTriggerOccurredEvent` | 같은 SWC instance의 runnable | 4.5.2 |
| **Inter-BSW Trigger** | `SchM_Trigger_*()`, `SchM_ActMainFunction_*()` | `BswExternalTriggerOccurredEvent`, `BswInternalTriggerOccurredEvent` | BSW schedulable entity | 4.5.3 |
| **Inter-ECU Trigger** | 발신 RTE가 COM으로 ISignal 전송 | `ExternalTriggerOccurredEvent` | 다른 ECU의 trigger sink | 4.5.4 |

- **Independent event raising**: `TriggerInterface` 안의 여러 Trigger를 각각 독립적으로 raise한다 (`SWS_Rte_07215`, `07546`).
- **Multiplicity** (4.5.1.4):
  - **1:n** (한 trigger source → 하나 이상의 sink) 지원 (`SWS_Rte_07216`).
  - **n:1** (여러 source → 같은 sink의 같은 trigger) **미지원** — generator reject (`SWS_Rte_07039`, `CONSTR_09008`).
- **Synchronized Trigger** (`SwcBswSynchronizedTrigger`): SWC trigger와 BSW `releasedTrigger`가 하나의 공통 trigger처럼 동작. `Rte_Trigger`와 `SchM_Trigger`가 같은 효과 (`SWS_Rte_07218`).
  - synchronized trigger는 ExternalTriggeringPoint/issuedTrigger/BswTriggerDirectImplementation 중 **한 가지 방법으로만** 참조 가능 (`CONSTR_09009`).
- **Inter-ECU trigger** (4.5.4):
  - `SWS_Rte_08411`: 발신 RTE는 trigger에 연결된 ISignal을 `Com_SendSignal`로 전송한다.
  - 수신: data transformation이 없으면 COM notification(0-length signal 수신)만 처리하고 값은 읽지 않는다(`SWS_Rte_08412`). transformation이 있으면 역변환을 수행해 오류를 검출.

---

## 2. Trigger 구현 방식 (4.5.1.1, 4.5.1.3)

Triggered ExecutableEntity 활성화는 **두 가지 방법**이 있다.

| 방식 | 설명 | 조건/제약 |
|---|---|---|
| **OS Task activation** | sink의 triggered ExecutableEntity가 매핑된 OS task를 `ActivateTask`로 깨운다 (`SWS_Rte_07213`) | 일반 방식. sink가 낮은 우선순위 task면 비동기적으로 반환 |
| **Direct function call** | `Rte_Trigger`/`SchM_Trigger` API 호출 안에서 sink ExecutableEntity를 직접 호출 (`SWS_Rte_07214`) | ① minimum start distance 없음 ② source와 sink가 **같은 partition** ③ `BswTriggerDirectImplementation` 미정의 ④ `constr_4086` 충족 ⑤ **queuing 미설정** |

- `BswTriggerDirectImplementation`(BSW trigger source용): trigger source가 **직접 OS task를 activation**하는 방식. 이 경우 `SchM_Trigger` API는 생성되지 않는다 (`SWS_Rte_07548`, `07264`).
  - `BswTriggerDirectImplementation`과 `issuedTrigger`는 **상호배타** (`CONSTR_09007`).
  - queue가 설정(`queued`)이면 BSW trigger source가 직접 queue를 구현하거나 OS의 `OsTaskActivation > 1`로 쌓아야 한다.

---

## 3. 동기 vs 비동기 동작 (4.5.6)

`Rte_Trigger`/`SchM_Trigger` 호출이 언제 반환되나? — sink task의 우선순위에 달려 있다.

- **synchronous**: sink의 모든 trigger event가
  - caller task보다 **높은 우선순위** task에 매핑되었거나
  - direct function call로 활성화되는 경우
  → 호출이 반환되기 전에 sink ExecutableEntity가 **모두 실행**된다.
- **asynchronous**: sink event 중 하나라도 caller task보다 **낮은 우선순위** task에 매핑된 경우
  → 호출 반환 시점에 sink가 아직 다 실행되지 않았을 수 있다.
- 전체 그룹(mode/activate)과 마찬가지로 trigger도 task 우선순위로 동기성이 결정된다는 점이 핵심.

---

## 4. Queuing of Triggers (4.5.5)

- 목적: **released trigger 횟수 = triggered ExecutableEntity 실행 횟수**가 되도록 보장. (연결된 ExecutableEntity가 다른 RTEEvent로도 활성화되지 않는 경우)
- 따라서 trigger queue는 **FIFO queue라기보다 counter에 가깝다.**

| 요구사항 | 내용 |
|---|---|
| `SWS_Rte_07087` | `RteTriggerSourceQueueLength` / `RteBswTriggerSourceQueueLength` > 0이면 External/InterRunnable/InterBSW trigger queueing 지원. **`swImplPolicy` 값과 무관하게** queue 설정 가능 |
| `SWS_Rte_07088` | trigger emitter API(`Rte_IrTrigger`, `Rte_Trigger`, `SchM_Trigger`, `SchM_ActMainFunction`) 호출 시 queuing이 설정돼 있고 최대 queue length를 넘지 않으면 **enqueue** |
| `SWS_Rte_07089` | emitter가 연결된 모든 triggered ExecutableEntity의 **실행 종료를 통지받으면 dequeue**. mode disabling으로 실행이 안된 경우에도 실행된 것처럼 dequeue(무한 대기 방지) |
| `SWS_Rte_07090` | dequeue 성공 시 연결된 모든 triggered ExecutableEntity를 활성화. 단 **마지막으로 dequeue된 trigger는 재activation하지 않는다** |

### 동작 예 (4.5.5 Fig 4.51)

- A: trigger 발생, queue empty → 모든 sink activate + enqueue(1).
- B: sink 전부 종료 → dequeue(0), 마지막이었으므로 **재activation 없음**.
- C: 다시 trigger 발생 → activate + enqueue.
- D: 다시 trigger 발생, queue에 이미 1 → **activate하지 않고 enqueue만(2)**.
- E: sink 종료 → dequeue(1), 아직 남아있으므로 **activate**.

- `swImplPolicy`와 관계없이 queue 설정이 가능하지만, queue 설정은 ECU dynamic behavior에 부수효과가 있어 **integrator의 설계 결정**이다.
- 구현 힌트: 연결된 모든 event가 같은 OS task에만 매핑되면 OS의 `OsTaskActivation > 1`로 counter를 구현할 수 있다.

---

## 5. Inter-Runnable Triggering (4.5.2)

- 한 SWC instance 안에서 runnable이 같은 instance의 다른 runnable 활성화를 요청한다.
- `SWS_Rte_07555`: `Rte_IrTrigger` 호출은 연결된 `InternalTriggerOccurredEvent`의 triggered runnable들을 activate한다.
- External trigger처럼 OS task activation 또는 direct function call로 구현(조건은 4.5.1과 동일).
- source runnable은 `InternalTriggeringPoint`로 trigger를 발행한다.

---

## 6. Inter-BSW Trigger (4.5.3)

- BSW module의 `releasedTrigger`와 BSW schedulable entity의 `requiredTrigger`를 연결.
- `SchM_Trigger`(외부 trigger) / `SchM_ActMainFunction`(inter-BSW) API로 발행.
- BswTriggerDirectImplementation으로 직접 task activation 가능(위 §2).
- BSW entity 활성화 후 실행 종료 시 `SchM`이 queue dequeue.

---

## 7. 설정 (8.5.5, 8.5.2)

- `RteExternalTriggerConfig` / `RteInternalTriggerConfig` (8.5.5, p913~916):
  - **`RteTriggerSourceQueueLength`** — SWC trigger source queue 길이.
- `RteBswExternalTriggerConfig` / `RteBswInternalTriggerConfig` (8.9.2, p947~949):
  - **`RteBswTriggerSourceQueueLength`** — BSW trigger source queue 길이.
- `RteSwComponentInstance`의 trigger config가 trigger source/sink instance에 매핑된다.
- 상세: [`S6_API_Configuration_Containers.md`](S6_API_Configuration_Containers.md)

---

## 8. 헷갈리기 쉬운 포인트

1. **Trigger는 activation과 다르다.** trigger event가 activation(또는 wakeup)의 원인이다.
2. External/InterRunnable/InterBSW trigger는 source→sink 연결이고, **n:1은 미지원**.
3. **Direct function call 조건에 "queuing 미설정"** 이 포함된다.
4. Queue는 **counter** — 마지막 dequeue에서는 재activation하지 않는다.
5. Trigger target이 mode disabling으로 차단돼도 queue는 정상 dequeue된다.
6. `BswTriggerDirectImplementation`이 있으면 `SchM_Trigger` API가 생성되지 않는다.

---

## 9. 체크 질문

1. Trigger 4종의 source API와 sink event를 각각 말하라.
2. n:1 trigger가 지원되나? (아니오, generator reject)
3. Direct function call 조건 5가지는?
4. Trigger가 synchronous하게 동작하는 조건은?
5. Trigger queue가 counter에 가깝다는 말의 의미는?
6. queue에 trigger가 이미 있을 때 새 trigger가 오면? (enqueue만, 재activation 없음)
7. 마지막 dequeue 후 재activation 여부는?
8. `RteTriggerSourceQueueLength`와 `RteBswTriggerSourceQueueLength`의 차이는?
9. `SwcBswSynchronizedTrigger`는 무엇을 하나?
10. Inter-ECU trigger 수신에서 `Com_ReceiveSignal`을 호출하지 않는 경우는?

---

## 10. 연결 문서

- Mode: [`S5_ModeTrigger_Modes.md`](S5_ModeTrigger_Modes.md)
- Lifecycle: [`S5_ModeTrigger_Lifecycle.md`](S5_ModeTrigger_Lifecycle.md)
- 스케줄링: [`S3_Scheduling_Runnable_RTEEvent_Task.md`](S3_Scheduling_Runnable_RTEEvent_Task.md)
- BSW 연계: [`Sx_연계_BSW_Service_Ports.md`](Sx_연계_BSW_Service_Ports.md)
- 다이어그램: [`../06_Diagrams/S5_ModeTrigger_mode_trigger.md`](../06_Diagrams/S5_ModeTrigger_mode_trigger.md)
