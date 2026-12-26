# Mode 전환 — mode manager/user · machine instance · disabling · switch 순서

> 근거: SWS RTE **4.4** (p325~353), **5.6.6/5.6.9/5.6.30~5.6.31** (p571~580, p616~622), **8.5.6** (p917~919), **8.13** (p965~967)
> 관련: [`S5_ModeTrigger_Triggers.md`](S5_ModeTrigger_Triggers.md) · [`S5_ModeTrigger_Lifecycle.md`](S5_ModeTrigger_Lifecycle.md) · [`Sx_연계_BSW_Service_Ports.md`](Sx_연계_BSW_Service_Ports.md) · [`../06_Diagrams/S5_ModeTrigger_mode_trigger.md`](../06_Diagrams/S5_ModeTrigger_mode_trigger.md)

---

## 0. 한 줄 요약

> **Mode manager**가 `Rte_Switch`/`SchM_Switch`로 mode 전환을 시작하면, RTE/SchM이 mode manager의 `ModeDeclarationGroupPrototype`마다 하나씩 유지하는 **mode machine instance**가 전환을 수행한다.
> 전환은 **disabling 활성 → (sync면 종료 대기) → on-exit → on-transition → on-entry → (sync면 종료 대기) → 이전 disabling 해제 → ack** 순서다. **mode disabling은 runnable을 kill하지 않고 새 activation만 막는다.**

---

## 1. 등장 요소 (4.4.1~4.4.2)

| 요소 | 의미 | 연결/정의 |
|---|---|---|
| **Mode manager** | mode 전환을 시작하는 주체. master state machine 보유. BswM, ComM, EcuM 또는 SWC | `PPort`(provide port) + `ModeSwitchInterface` (SWC), `providedModeGroup` (BSW) |
| **Mode user** | 전환 결과에 따라 runnable activation/disabling이 바뀌는 주체. SWC 또는 BSW | `RPort`(require port) + `ModeSwitchInterface`, `requiredModeGroup` (BSW) |
| **Mode machine instance** | manager의 **`ModeDeclarationGroupPrototype`마다 정확히 하나** 존재하는 RTE/SchM 내부 state machine | `RteSwitchPoint`/`ModeAccessPoint`·`requiredModeGroup` |
| **Mode switch notification** | manager → mode machine instance로 전송되는 전환 요청 | `Rte_Switch`/`SchM_Switch`, `ModeSwitchSenderComSpec`의 queueLength |
| **Mode switching ack** | 전환 완료를 manager에 통지 | `Rte_SwitchAck`/`SchM_SwitchAck`, `ModeSwitchedAckEvent`/`BswModeSwitchedAckEvent` |
| **Mode disabling dependency** | 특정 mode(와 그 진입/이탈 전이) 동안 event activation을 막는 의존성 | `ModeSwitchPoint`/`SwcModeSwitchEvent` 등 |

- mode manager는 `ModeAccessPoint`(provided port)를 가질 수 있고, 같은 `ModeDeclarationGroupPrototype`에 대해 **user와 manager 역할을 겸할 수 있다**(4.4.1).
- mode manager가 먼저 전환을 시작하고, 잘못된 phase 정렬을 막기 위해 ack를 활용한다.
- `Rte_Mode`/`SchM_Mode`로 RTE/SchM 관점의 **현재 active mode**를 읽을 수 있다(Enhanced `Rte_Mode`는 transition 상태 조회 포함, 5.6.31).

```mermaid
flowchart LR
    MM["Mode Manager<br/>BswM / ComM / EcuM / SWC"] -->|"Rte_Switch / SchM_Switch"| MI["Mode Machine Instance<br/>(mode manager의 ModeDeclarationGroupPrototype마다 1개)"]
    MI -->|SwcModeSwitchEvent / BswModeSwitchEvent| MU["Mode User<br/>on-exit / on-transition / on-entry"]
    MI -->|ModeSwitchedAckEvent| MM
```

---

## 2. Mode 사용 방식 (4.4.1)

mode user는 ModeDeclaration을 두 방식으로 사용한다.

1. **mode에 따라 runnable을 trigger**
   - `SwcModeSwitchEvent`(or `BswModeSwitchEvent`)의 `ModeActivationKind`에 따라 **on-entry / on-exit / on-transition** runnable을 활성화한다.
   - 한 runnable이 여러 RTEEvent에 의해 on-exit/on-transition/on-entry로 **함께** 지정될 수도 있다.
   - **`SwcModeSwitchEvent`에는 WaitPoint를 지원하지 않는다.**
2. **mode disabling dependency**
   - 특정 mode 동안 특정 RTEEvent/BswEvent에 의한 activation을 막는다. (아래 §3)

`RteModeToScheduleTableRef`(8.5.2)로 mode별 OS Schedule Table을 전환할 수도 있다.

---

## 3. Mode Disabling (4.4.1, 4.4.4)

- **`SWS_Rte_02503`**: RTEEvent e가 mode m에 disabling dependency를 가지면, RTE/SchM은 m으로의 전이 중·m 자체·m에서 나가는 전이 중에 e에 의한 runnable/BSW entity activation을 **하지 않는다**.
  - mode disabling은 "**mode 진입 중, mode 안, mode 이탈 중**" 모두 active다.
- **`SWS_Rte_02504`** / **`SWS_Rte_07531`**: mode disabling은 **실행 중인 runnable/BSW entity를 kill하지 않는다.**
- **WaitPoint wakeup은 막지 않는다** — disabling은 activation만 막는다.
- 같은 `ModeDeclarationGroupPrototype`에 연결된 모든 mode user의 disabling이 결합된다. "어떤 disabling dependency도 active하지 않음"일 때만 enabled.
- `SWS_Rte_02500`: mode 의존 runnable은 전환 중 실행/종료 보장을 위해 **category 1**이어야 한다. category 2는 예측 가능한 실행 시간이 없어 mode disabling으로 종료할 수 없다.
- `SWS_Rte_02663` 제약: mode disabling dependent ExecutableEntity는 on-exit/on-entry보다 **우선순위가 같거나 높은** task에 매핑돼야 sync 전환에서 종료 대기가 보장된다.
- 우선순위가 더 높은 task에 매핑된 runnable은 우선순위 상속/preemption으로 처리.
- mode disabling이 가능한 예: cyclic trigger runnable을 mode별 disabling (bsw는 mode별 schedule table로 구현 가능).

```mermaid
flowchart TB
    EV["RTEEvent / BswEvent"] --> CHK{"해당 mode의 disabling active?"}
    CHK -->|yes| BLOCK["새 activation 차단"]
    CHK -->|no| RUN["activate"]
    RUN -.->|"이미 실행 중이면 kill하지 않음"| RUN
```

---

## 4. Mode Machine Instance 배치와 Common Mode Machine (4.4.5)

| 조건 | mode machine instance 소유 | 초기화 |
|---|---|---|
| SWC port에 instantiate된 `ModeDeclarationGroupPrototype`, BSW와 **synchronize 안 됨** | **RTE** | `Rte_Start` 또는 `Rte_Init` (아래 §5) |
| BSW module의 `providedModeGroup` | **Basic Software Scheduler(SchM)** | `SchM_Init` |
| SWC의 것과 BSW `providedModeGroup`이 **`SwcBswMapping.synchronizedModeGroup`** 으로 synchronize | **공통 mode machine instance 1개만 생성**, **SchM 소유** | `SchM_Init` |

- 공통 mode machine은 `SchM_Init`에서 초기화된다. 이 시점에는 RTE가 아직 초기화 전이라 runnable scheduling이 비활성 → initial mode의 on-entry runnable은 호출되지 않을 수 있고, RTE 초기화까지 mode가 더 전환될 수 있다.
- **`SWS_Rte_07582`**: 공통 mode machine instance가 transition 중이 아니면, **RTE 초기화 시 현재 active mode의 on-entry runnable을 실행**한다.
- **`SWS_Rte_07583`**: 공통 mode machine instance는 **RTE 초기화 중 transition 진입 금지**.
- **`SWS_Rte_CONSTR_09014`**: synchronized ModeDeclarationGroupPrototype 쌍은 `ModeSwitchPoint`(RTE API)와 `managedModeGroup`(SchM API) 중 **한쪽만** 참조해야 한다(둘 중 하나의 API만 제공).
- synchronized mode group이면 `Rte_Switch` 호출과 `SchM_Switch` 호출이 같은 효과를 낸다(최적화로 `Rte_Switch`가 `SchM_Switch`를 부를 수도 있음, 4.1.8.6.2).

---

## 5. Mode Machine Instance 초기화 (4.4.6)

- 초기화 경로가 **`Rte_Start`** 또는 **`Rte_Init`** 중 어디로 가는지 결정된다.

| 조건 | 초기화 시점 |
|---|---|
| initial mode의 on-entry runnable이 어떤 `RteInitializationRunnableBatch`에도 매핑되지 않음 | **`Rte_Start`** (`SWS_Rte_06766`) |
| initial mode의 on-entry runnable이 `RteInitializationRunnableBatch`에 매핑됨 | **`Rte_Init_<batch>`** (`SWS_Rte_06767`) |

- **BSW용 mode machine instance**는 `SchM_Init`에서 initial mode로 전환한다 (`SWS_Rte_07532`).
- **초기 mode 전환**은 "이전 mode"가 없으므로 on-exit/on-transition/ack/disabling 해제 단계는 생략하고, 다음만 수행한다 (`SWS_Rte_02544`, `07532`):
  - `SWS_Rte_02661`: initial mode의 mode disabling 활성화
  - `SWS_Rte_02564`: initial mode의 **on-entry** runnable 실행
- SWC 자체의 초기화/종료도 mode 전환 메커니즘으로 처리할 수 있다 (4.6.2): 적절한 mode의 `SwcModeSwitchEvent`(on-entry/on-exit)로 init/finalization runnable을 trigger. 또는 `InitEvent`.
  - category 2 runnable은 예측 실행시간이 없으므로 **종료 조건을 implementer/application이** 정해야 한다(mode 정보 등). 최종적으로 shutdown 시 RTE가 종료.

---

## 6. Mode Switch 절차 (4.4.4, 4.4.7, 4.4.8)

### 6.1 `Rte_Switch`/`SchM_Switch`의 즉시 동작 (`SWS_Rte_02667`)

1. mode machine instance가 **transition 중**이고 **notification queue full** → **즉시 error 반환**.
2. transition 중이고 queue에 여유 → notification을 **queue에 넣는다**.
3. transition 중이 아님 → transition 시작 (`SWS_Rte_02665` 순서).

- mode switch notification queue는 **mode machine instance마다** 있고, `ModeSwitchSenderComSpec.queueLength`로 크기 결정. FIFO, 가득 차면 notification discard (`SWS_Rte_02718`~`02723`). 최소 1.
- `SWS_Rte_02668`: transition 직후 queue에 대기 중인 notification이 있으면 **바로 다음 transition**을 시작한다. (빠른 연속 전환 시 `Rte_Mode`가 중간 mode를 못 볼 수 있음)
- **`SWS_Rte_02669`**: next mode와 previous mode가 같아도 **transition은 수행**한다.

### 6.2 전환 단계 순서 (`SWS_Rte_02665`, 1~10)

| # | 단계 | 요구사항 | sync일 때 대기 |
|---|---|---|---|
| 1 | **next mode의 mode disabling 활성화** (전환 진입과 동시) | `SWS_Rte_02661` | - |
| 2 | 새로 disabled된 ExecutableEntity **종료 대기** | `SWS_Rte_07152` | O |
| 3 | **on-exit** ExecutableEntity 실행 (이전 mode) | `SWS_Rte_02562` | - |
| 4 | on-exit 종료 대기 | `SWS_Rte_07153` | O |
| 5 | **on-transition** ExecutableEntity 실행 (prev→next) | `SWS_Rte_02707` | - |
| 6 | on-transition 종료 대기 | `SWS_Rte_02708` | O |
| 7 | **on-entry** ExecutableEntity 실행 (next mode) | `SWS_Rte_02564` | - |
| 8 | on-entry 종료 대기 | `SWS_Rte_07154` | O |
| 9 | **이전 mode disabling 해제** (next mode의 disabling만 유지) → transition 완료 | `SWS_Rte_02563` | - |
| 10 | **`ModeSwitchedAckEvent` trigger** + notification dequeuing | `SWS_Rte_02587`, `SWS_Rte_02721` | - |

- core-local mode user group별로 순서대로 수행. **다른 core의 mode user group은 1~9를 병렬** 수행 가능하고, **10은 전체 mode machine instance에 대해 1~9가 끝난 뒤** 실행 (`SWS_Rte_02665`).
- **synchronous** (`SWS_Rte_02630`): 모든 단계를 mode machine instance 전체에 대해 동기적으로 수행.
- **asynchronous** (`SWS_Rte_07151`): wait 조건(2,4,6,8)을 생략.
  - **모든 mode user가 asynchronous를 지원**(`supportsAsynchronousModeSwitch = TRUE`)하고 관련 설정이 있을 때만 async 사용. **하나라도 미지원이면 sync** (`SWS_Rte_07150`).
- async 전환에서 on-entry/on-transition/on-exit/ModeSwitchAck runnable은 `Rte_Switch`/`SchM_Switch` API **안에서 direct call**될 수 있다 (`SWS_Rte_07173` 조건: async, minimum start distance 없음, 같은 partition, constr_4086 충족). 이 경우 task mapping이 없을 수도 있다.
- on-entry/on-transition/on-exit은 같은 mode machine instance에서 **on-exit → on-transition → on-entry 순서로 같은 task**에 매핑하는 것이 권장된다 (`SWS_Rte_02662`).

### 6.3 Ack (4.4.8, 5.6.9)

- manager는 `ModeSwitchedAckEvent`/`BswModeSwitchedAckEvent`로 전환 완료를 통지받는다 (`SWS_Rte_02679`, `07559`).
  - 통지 시점: 전환 완료, **mode user가 매핑된 partition의 stop/restart 감지**, 또는 **timeout**.
- `Rte_SwitchAck`/`SchM_SwitchAck`는 ack **상태를 실제로 읽는 API**로 별도 생성된다. (Bsw는 WaitPoint가 없으므로 `SchM_SwitchAck`는 절대 block하지 않는다)
- 사용 패턴: `Rte_Switch` 후 blocking `Rte_SwitchAck`(extended task 필요), 또는 polling, 또는 `ModeSwitchedAckEvent`로 runnable activation.
- `SWS_Rte_07056`: `ModeSwitchedAckRequest.timeout > 0`이면 receive mode와 무관하게 timeout monitoring.
- `SWS_Rte_07058`: ack 상태는 **last-is-best**로 버퍼링. 새 notification 전송 시 또는 timeout 후 완료 시 status가 overwrite된다. → 반복 호출 시 다른 값이 나올 수 있다.
- `SWS_Rte_07059`: timeout 0 → monitoring 없음. `SWS_Rte_07060`: timeout이 나도 RTE는 **transition을 완료**한다.
- `SWS_Rte_02730`: `ModeSwitchedAckEvent`를 참조하는 runnable이 WaitPoint로 쓰이면 **reject**.
- async + WaitPoint로 ack를 받으면 Request timeout과 WaitPoint timeout 두 값이 필요하고 다르면 reject (`SWS_Rte_07057`, `constr_4012`).

---

## 7. Mode 전환 오류 처리 (4.4.9)

partition 기반 시스템에서 전환 통신은 partition 경계를 넘을 수 있어 두 오류 시나리오가 있다.

### 7.1 Mode user가 종료된 경우

- mode user partition이 terminate되면 manager가 mode user들과 out-of-sync가 된다.
- RTE는 manager에게 이상을 통지하고, **자동으로 default mode로 전환**할 수 있다(또는 initial mode 재진입 같은 기본 동작). → mode user 재초기화/안전 동작 보장.
- `modeManagerErrorBehavior.errorReactionPolicy`:
  - `defaultMode`: 지정된 default mode로 전환.
  - `lastMode`: 재초기화 동안 마지막 mode 유지 — manager가 명시적으로 mode를 결정하게 함. restart 중 마지막 mode의 disabling을 활성화 (`SWS_Rte_06797`).

### 7.2 Mode manager가 종료된 경우

- user가 manager와 out-of-sync가 된다.
- `SWS_Rte_06795`~`06793`:
  - **전환 도중** manager partition이 terminate되면 **전환을 완료**하고 **ack는 skip** (`06785`, `06786`).
  - **queue의 mode switch notification을 모두 clear** (`06787`).
  - `modeUserErrorBehavior.errorReactionPolicy`에 따라:
    - `lastMode`: 마지막 mode 유지 (`06788`)
    - `defaultMode`: `defaultMode`를 notification queue에 enqueue (`06789`)
    - **미정의면 `initialMode`** 를 queue에 enqueue (`06790`)
  - 순서: 전환 완료/ack skip → queue clear → last/default/initial (`06791`).
  - manager partition이 terminated/restarting/restarted여도 **queue의 notification을 dequeue해 실행**한다 (`06792`). → defaultMode가 유효해진다.
  - manager partition이 restart되면 **`SwcModeManagerErrorEvent`로 runnable을 활성화**한다 (`06793`).

### 7.3 ModeDeclaration 매핑 (4.4.10)

- manager와 user의 ModeDeclarationGroup이 다를 수 있다 → `modeDeclarationMapping`.
- manager의 여러 ModeDeclaration을 user의 하나로 매핑하는 건 **허용**, 반대로 **user의 여러 ModeDeclaration을 manager의 하나로 매핑하는 것은 reject** (`SWS_Rte_08513`, constr_1209 — 모드는 상호배타).
- mapping이 존재하면 manager의 **모든 ModeDeclaration**이 mapping돼야 한다 (`SWS_Rte_08514`, constr_1210). user 쪽 mode가 매핑되지 않는 것만 지원.

### 7.4 Distributed Shared Mode Queue (4.4.11)

- 여러 mode machine instance(예: key state, engine state)의 전환 **순서를 보장**해야 할 때 사용하는 FIFO queue (`RteDistributedSharedModeQueue` 설정, 8.13).
- 한 mode machine instance 전환의 on-entry/on-transition/on-exit이 여러 partition/코어에 걸쳐 있을 때 task들을 **동시에 trigger**(chained task 제외)하고, **한 번에 하나의 mode machine instance만 transition**한다 (`SWS_Rte_06834`, `06835`, `06838`).
- `SWS_Rte_06837`: 단계 순서는 동일(`SWS_Rte_02665` 1~10)하되, step 1~2는 각 partition에서 동기, step 3~8은 코어별로 병렬.

---

## 8. 설정 컨테이너 (8.5.6, 8.13)

- `RteSwComponentInstance` 하위:
  - `RteModeMachineInstanceConfig` (8.5.6, p917~919): mode machine instance 설정(initialMode 등).
  - `ModeSwitchSenderComSpec.queueLength` — notification queue 크기.
  - `ModeSwitchedAckRequest.timeout` — ack timeout.
  - `ModeDeclarationMapping`, `modeManagerErrorBehavior`, `modeUserErrorBehavior` 등.
- `RteModeToScheduleTableMapping` (8.5.2): mode별 schedule table 전환.
- `RteDistributedSharedModeQueue` (8.13): cross-core shared mode queue 구성.
- 상세: [`S6_API_Configuration_Containers.md`](S6_API_Configuration_Containers.md)

---

## 9. 체크 질문

1. mode manager / mode user / mode machine instance를 각각 정의하라.
2. mode machine instance는 몇 개 만들어지나? (manager의 ModeDeclarationGroupPrototype마다 1개)
3. mode disabling은 runnable을 kill하나? (아니오 — 새 activation만 차단, WaitPoint wakeup은 차단 안 함)
4. mode disabling이 active인 구간은? (다음 mode 전이 중, mode 안, mode 이탈 전이 중)
5. synchronous mode switch 10단계 순서를 말하라.
6. asynchronous mode switch 조건과 차이는?
7. `Rte_Switch`가 transition 중 호출되면 queue full 여부에 따라 어떻게 되나?
8. common mode machine instance는 어디에 소유/초기화되나?
9. `Rte_Start` vs `Rte_Init` 초기 mode 전환은 무엇이 결정하나?
10. mode manager/user partition이 terminate되면 각각 어떻게 동작하나?
11. `ModeSwitchedAckEvent`와 `Rte_SwitchAck`의 역할 차이는?
12. Distributed Shared Mode Queue의 목적과 동작은?

---

## 10. 연결 문서

- Trigger: [`S5_ModeTrigger_Triggers.md`](S5_ModeTrigger_Triggers.md)
- Lifecycle: [`S5_ModeTrigger_Lifecycle.md`](S5_ModeTrigger_Lifecycle.md)
- BSW 연계(BswM/ComM/EcuM): [`Sx_연계_BSW_Service_Ports.md`](Sx_연계_BSW_Service_Ports.md)
- 다이어그램: [`../06_Diagrams/S5_ModeTrigger_mode_trigger.md`](../06_Diagrams/S5_ModeTrigger_mode_trigger.md)
- SWS RTE: [`../03_RTE_Spec/README.md`](../03_RTE_Spec/README.md) §6
