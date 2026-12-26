# OS ↔ RTE 상호작용 — RTE가 OS에 요구하는 것과 경계

> 근거: SWS RTE **4.2.2** (p119~140), **4.2.4** (p153~156), **4.2.5.5** (p161~165), **4.3.4** (p301~307), **4.6.1** (p365~369), **5.8** (p642~652), **5.10.3** (p675)
> OS 쪽 근거: SWS OS **4.3~4.4**, **7.9~7.10**
> 관련: [`../../OS/05_Notes/Sx_연계_OSAL_RTE_Interaction.md`](../../OS/05_Notes/Sx_연계_OSAL_RTE_Interaction.md) · [`../../OS/05_Notes/Sx_연계_ExclusiveArea_SchM.md`](../../OS/05_Notes/Sx_연계_ExclusiveArea_SchM.md) · [`../../OS/04_Related_Modules/Sx_연계_RTE_Companion.md`](../../OS/04_Related_Modules/Sx_연계_RTE_Companion.md) · [`S5_ModeTrigger_Lifecycle.md`](S5_ModeTrigger_Lifecycle.md) · [`Sx_연계_BSW_Service_Ports.md`](Sx_연계_BSW_Service_Ports.md)

---

## 0. 한 줄 요약

> **RTE는 SWC/BSW를 OS에서 실행하기 위해 "task body"를 생성하고, SWC 대신 OS 서비스(ActivateTask/SetEvent/SetAlarm/ScheduleTable/GetResource/Spinlock/IOC)를 호출**한다.
> Task 매핑/OS 객체 설정은 integrator의 일이고, **SWC는 OS API를 직접 호출할 수 없으며 interrupt context에서 실행되지 않는다**.
> OS 측 정리는 OS 노트와 중복이므로, 이 노트는 **RTE 입장에서의 OS 계약**에 집중한다.

---

## 1. RTE와 OS의 책임 분담

| 주체 | 책임 | 산출물 |
|---|---|---|
| **RTE Configurator / Integrator** | OS task/event/alarm/schedule table/resource/spinlock 설정. runnable/BSW entity → task 매핑 | ECU Configuration, OS 설정 |
| **RTE Generator** | **task body** 코드 생성(Activate/SetEvent/Terminate/ChainTask 호출 포함), RTE 코드/SchM/IOC config 생성 | `Rte.c`/task body/`SchM_*.c`/IOC config |
| **RTE (runtime)** | SWC/BSW 대신 OS API 호출. interrupt decoupling, 데이터 일관성, timeout monitoring, partition 통신 | - |
| **OS** | Task/Event/Alarm/ScheduleTable/Resource/Spinlock/IOC 실행과 보호 | OS 코드 |

- RTE generator는 **task를 만들지 않는다** — task는 OS 설정 객체이고 integrator가 할당한다. RTE는 **task body(code)** 만 생성한다 (4.2.2.1).
  - 예외적으로 `strictConfigurationCheck = false`이면 RTE generator가 OS 객체를 만들/수정할 수 있도록 허용될 수 있다 (`SWS_Rte_05150`).
- **RTE와 SchM은 같은 OS task를 공유**할 수 있다(4.1.8.3).

---

## 2. RTE가 사용하는 OS 객체·서비스 (4.2.2.1)

| OS 객체/서비스 | RTE의 사용 |
|---|---|
| **Task** | task body 생성. activation/resumption은 `ActivateTask()`/`SetEvent()` 또는 alarm/schedule table. task 종료 시 `TerminateTask()`/`ChainTask()` 호출 생성 |
| **OS-Application** | OS가 생성/사용. RTE가 task/runnable 매핑에 사용. partition 경계와 연결 |
| **Event** | RTEEvent/BswEvent 구현에 사용. `SetEvent()`, `WaitEvent()`, `GetEvent()`, `ClearEvent()`. 사용 event는 RTE generator 입력 |
| **Resource** | 데이터 일관성(ExclusiveArea `OS_RESOURCE`)에 사용. `GetResource()`, `ReleaseResource()` |
| **Interrupt 처리** | interrupt disable/enable 서비스로 일관성 확보. **compiler/processor dependent 함수는 사용 금지** |
| **Alarm** | async C/S timeout monitoring(`GetAlarmBase/GetAlarm/SetRelAlarm/SetAbsAlarm/CancelAlarm`), 주기 runnable/BswTimingEvent 활성화 |
| **Schedule Table** | 주기 runnable activation, mode별 schedule table 전환(`RteModeToScheduleTableMapping`) |
| **IOC** | partition/코어 경계 데이터 통신 (`IocSend/IocReceive`) |
| **Spinlock** | 멀티코어 ExclusiveArea(`OS_SPINLOCK`) |
| **Hook** | **integrator가 구현**. RTE generator는 hook을 생성하지 않는다 (4.2.2.1 원문) |

- Schedule Table, Event, Resource, Alarm 등 **사용하는 OS 객체는 모두 RTE generator 입력의 일부**이고 integrator가 OS 설정에 할당한다 (4.2.2.1).
- `SWS_Rte_05147`: IOC 사용 시 RTE generator가 Ioc configuration을 생성. OS generator가 이를 입력으로 `Ioc.h`/IOC 코드를 만든다.
- RTE는 OS API를 **제한 없이** 쓸 수 있다고 5.10.3에 명시되어 있으나, 실제 사용은 구현/RTE 설정에 달렸다.

---

## 3. Interrupt Decoupling — interrupt → task context (4.2.4)

### 3.1 원칙

- **SWC는 interrupt context에서 실행될 수 없다** (`SWS_Rte_03600`, `SRS_Rte_00099`). hardware independence/determinism 때문.
- SWC는 interrupt를 명시적으로 막을 수 없다 — 데이터 일관성은 RTE 기능으로 해결.
- interrupt(또는 COM callback)와 SWC runnable activation 사이에 **반드시 decoupling 지점**이 있으며, **늦어도 RTE 레벨**에서 일어난다.
- RTE의 decoupling 구현 옵션 예:
  - ISR이 RTE callback 호출 → RTE가 `ActivateTask()`로 runnable이 있는 task를 시작.
  - 이미 주기적으로 도는 task라면 더 복잡한 방식 가능.
  - ISR이 RTE callback 호출 → WaitPoint에서 대기 중인 runnable을 깨우기 위해 RTE가 OS event를 set.
- RTE는 **COM callback**을 제공해 COM이 이벤트를 RTE에 통지한다 (`SWS_Rte_03530`). COM callback으로 runnable activation(`03531`)과 category 2 runnable WaitPoint wakeup(`03532`)을 지원한다.

### 3.2 Interrupt category

- **Cat1 ISR은 RTE에 접근할 수 없다** (`CONSTR_09012`). OS 통제 밖이기 때문.
- `SWS_Rte_03594`: SwcBswRunnableMapping이 **Cat1 `BswInterruptEntity`** 와 runnable을 연결하면 **generator reject**.
- Cat2 ISR은 RTE callback을 사용할 수 있다.

### 3.3 BswExecutionContext (4.2.4.5)

- direct function call(triggered/on-entry/on-transition/on-exit/ModeSwitchAck)은 **실행 권한이 더 높은 context로의 호출을 허용하면 안 된다** (`constr_4086`).
- `Rte_Trigger`/`SchM_Trigger`/`SchM_ActMainFunction`/`Rte_Switch`/`SchM_Switch`에서 direct call 조건의 일부로 이 제약이 참조된다.

> OS 측 interrupt 흐름 상세: [`../../OS/05_Notes/Sx_연계_OSAL_RTE_Interaction.md`](../../OS/05_Notes/Sx_연계_OSAL_RTE_Interaction.md) · [`../../OS/06_Diagrams/S1_Core_interrupt_flow.md`](../../OS/06_Diagrams/S1_Core_interrupt_flow.md)

---

## 4. Task body의 정체

- **task body** = RTE generator가 생성하는 C 코드 조각. 그 안에:
  - 매핑된 runnable/BSW entity 호출
  - activated/ready 상태에 따른 분기(extended task: OS event clear/get 후 해당 runnable 호출)
  - task 종료 시 `TerminateTask()` 또는 task chain의 `ChainTask()`
  - runnable 실행 전후 implicit buffer copy-in/copy-out, activation offset 처리, mode disabling 체크 등
- task body는 OS Task의 entry function(또는 RUN/GetResource wrapper 등) 연동 방식으로 들어간다.
- **task chain** (`RteOsTaskChain`, 8.12): `ChainTask()` 호출을 생성해 task 연결 가능 (`SWS_Rte_04558`, `04559`). task chain으로 chaining loop(T1→T2→T1)은 금지.

---

## 5. 데이터 일관성에서 OS로 내려가는 것 (4.2.5.5)

| `RteExclusiveAreaImplMechanism` | OS 메커니즘 |
|---|---|
| `ALL_INTERRUPT_BLOCKING` | `SuspendAllInterrupts`/`ResumeAllInterrupts` |
| `OS_INTERRUPT_BLOCKING` | `SuspendOSInterrupts`/`ResumeOSInterrupts` |
| `OS_RESOURCE` | `GetResource`/`ReleaseResource` (PCP) |
| `OS_SPINLOCK` | `GetSpinlock`/`ReleaseSpinlock` (multicore) |
| `NONE` | 어떤 OS 서비스도 사용 안 함 |
| `RTE_PLUGIN` | RIPS 플러그인 (4.2.5.5 / 7.3.5) |

- `OS_SPINLOCK`은 `RteExclusiveAreaImplementation`에서는 금지(`CONSTR_03510`). BSW/파티션 경계 등에만.
- **OS가 non-preemptive**로만 구성되면 RTE는 일관성 코드를 생략/최적화할 수 있다 (4.2.2.1).
- RTE EA 구현은 **SWC instance별로 다를 수 있다**.

> 상세: [`../../OS/05_Notes/Sx_연계_ExclusiveArea_SchM.md`](../../OS/05_Notes/Sx_연계_ExclusiveArea_SchM.md) · [`S4_Communication_DataConsistency.md`](S4_Communication_DataConsistency.md)

---

## 6. Partition / IOC (4.3.4)

- partition의 OS 표현은 **OS-Application**. `EcucPartition` ↔ `OsAppEcucPartitionRef` 연결.
- RTE는 inter-partition 통신을 **IOC**로 위임한다. IOC는 OS가 OS generator 입력(RTE가 만든 IOC config)으로 생성.

```mermaid
flowchart LR
    SWC1["SWC in Partition A"] -->|Rte_Send/Read| RTE1["RTE (Partition A)"]
    RTE1 -->|IocSend_<id>| IOC["OS IOC"]
    IOC -->|IocReceive_<id>| RTE2["RTE (Partition B)"]
    RTE2 --> SWC2["SWC in Partition B"]
```

- **inter-partition BSW 통신**: IOC로 부족한 S/R·C/S는 SchM 메커니즘이 같은 패턴으로 제공하고 내부적으로 IOC 사용 가능.
- **Trusted/Non-trusted**:
  - trusted partition은 같은 코어의 다른 partition OS object에 full access, restart/terminate되지 않는다고 가정.
  - untrusted → trusted 호출은 OS `CallTrustedFunction`.
  - `SWS_Rte_02761`: untrusted partition task가 다른 partition의 BSW/SWC를 pure function이 아니면 direct call 금지(memory protection 없어도).
  - pointer 파라미터는 RTE가 호출자 partition 소유 여부를 검증(`02752`, `02753`).
- **Partition stop/restart** (4.6.1.3):
  - `Rte_PartitionTerminated_<PID>`/`Rte_PartitionRestarting_<PID>`는 **ProtectionHook** 문맥에서 1회 호출(flag 수준).
  - `Rte_RestartPartition_<PID>`는 **RestartTask**에서 호출. 초기 환경(signal init value, mode, queued event, sequence counter) 복원 + 통신 재개.
  - restart 가능한 partition에 매핑된 SWC는 `handleTerminationAndRestart = canBeTerminatedAndRestarted`여야 generator가 accept (`SWS_Rte_07610`).
  - RTE는 terminated/restarting partition의 ExecutableEntity를 activate/start/release하지 않는다 (`SWS_Rte_07604`).
  - OS 관점 흐름(ProtectionHook → OsRestartTask → AllowAccess → Rte_RestartPartition)은 [`../../OS/05_Notes/Sx_연계_OSAL_RTE_Interaction.md`](../../OS/05_Notes/Sx_연계_OSAL_RTE_Interaction.md) · [`../03_RTE_Spec/README.md`](../03_RTE_Spec/README.md) §8.1 참조.

---

## 7. Lifecycle 경계 (4.6.1)

- EcuM이 `SchM_Init` → `Rte_Start` → … → `Rte_Stop` → `SchM_Deinit` 호출.
- **`Rte_Start`는 각 core에서 독립 호출**(`SWS_Rte_07615`), 호출된 core에 매핑된 partition의 startup을 포함(`07616`).
- **OS가 사용 가능**해야 `Rte_Start` 호출 가능(startup phase II 끝). RTE가 쓸 OS/COM/memory 리소스 할당.
- `Rte_Stop`은 **OS가 아직 살아 있을 때**(shutdown phase I 시작) 호출.
- `SWS_Rte_03600`(interrupt context 금지)와 함께 **RTE 초기화 전/stop 후 runnable activation 금지**.

> 상세: [`S5_ModeTrigger_Lifecycle.md`](S5_ModeTrigger_Lifecycle.md)

---

## 8. OS 관점 참고 문서

- OS/RTE 관계 정리: [`../../OS/05_Notes/Sx_연계_OSAL_RTE_Interaction.md`](../../OS/05_Notes/Sx_연계_OSAL_RTE_Interaction.md)
- Exclusive Area/SchM: [`../../OS/05_Notes/Sx_연계_ExclusiveArea_SchM.md`](../../OS/05_Notes/Sx_연계_ExclusiveArea_SchM.md)
- RTE Companion(OS 스터디용): [`../../OS/04_Related_Modules/Sx_연계_RTE_Companion.md`](../../OS/04_Related_Modules/Sx_연계_RTE_Companion.md)
- Core & Partition: [`../../OS/01_Concept/S4_MultiCore_Core_and_Partition.md`](../../OS/01_Concept/S4_MultiCore_Core_and_Partition.md)
- Trusted/NonTrusted: [`../../OS/01_Concept/S3_Protection_Trusted_NonTrusted.md`](../../OS/01_Concept/S3_Protection_Trusted_NonTrusted.md)
- IOC 상세: [`../../OS/05_Notes/S4_MultiCore_IOC_Detail.md`](../../OS/05_Notes/S4_MultiCore_IOC_Detail.md)

---

## 9. 체크 질문

1. RTE generator는 task를 만드는가? (아니오, task body만)
2. RTE가 사용하는 OS 객체/서비스를 5개 이상 말하라.
3. "SWC는 interrupt context에서 실행되지 않는다"의 요구사항 ID와 근거는? (`SWS_Rte_03600`)
4. Cat1 ISR이 RTE에 접근하면? (`CONSTR_09012`, generator reject `03594`)
5. COM callback으로 category 2 runnable을 어떻게 깨우나?
6. Inter-partition 통신에서 RTE가 OS에 위임하는 기능은?
7. `Rte_PartitionTerminated`는 어떤 문맥에서 불리고 무엇을 하나?
8. RTE가 trusted partition의 pure-function이 아닌 코드 direct call을 제한하는 요구사항은?
9. `OS_SPINLOCK`이 `RteExclusiveAreaImplementation`에서 금지되는 근거는?
10. `Rte_Start`가 core별로 호출된다는 것은?
11. Schedule Table/alarm은 누가 설정하고 RTE는 어떻게 사용하나?
12. OS가 non-preemptive이면 RTE에 어떤 최적화가 가능한가?

---

## 10. 연결 문서

- 다이어그램: [`../06_Diagrams/S1_VFB_architecture.md`](../06_Diagrams/S1_VFB_architecture.md) · [`../06_Diagrams/S3_Scheduling_runnable_mapping.md`](../06_Diagrams/S3_Scheduling_runnable_mapping.md)
- 스케줄링 노트: [`S3_Scheduling_Runnable_RTEEvent_Task.md`](S3_Scheduling_Runnable_RTEEvent_Task.md)
- 일관성 노트: [`S4_Communication_DataConsistency.md`](S4_Communication_DataConsistency.md)
- Lifecycle: [`S5_ModeTrigger_Lifecycle.md`](S5_ModeTrigger_Lifecycle.md)
- BSW 연계: [`Sx_연계_BSW_Service_Ports.md`](Sx_연계_BSW_Service_Ports.md)
- RTE Spec 요약: [`../03_RTE_Spec/README.md`](../03_RTE_Spec/README.md) §8.1~8.2
