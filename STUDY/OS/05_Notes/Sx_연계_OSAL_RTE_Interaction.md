# OSAL & OS ↔ RTE 상호작용 (SWS OS 4.3~4.4)

> 근거: SWS OS **4.3 Interaction with the RTE** (p20), **4.4 Operating System Abstraction Layer (OSAL)** (p21)
> RTE 쪽 근거: SWS RTE **4.1.8** (p113~115), **4.2.2** (p119~131), **4.2.4** (p153~156), **4.2.5.5** (p161~165), **4.6.1** (p365~369), **4.6.1.3** (p367), **7.10.6** (OS IOC)
> 관련: [`Sx_연계_RTE_Companion.md`](../04_Related_Modules/Sx_연계_RTE_Companion.md) · [`Sx_연계_ExclusiveArea_SchM.md`](Sx_연계_ExclusiveArea_SchM.md) · [`S6_API_OS_Generation_Consistency.md`](S6_API_OS_Generation_Consistency.md) · [`S4_MultiCore_multicore_ioc.md`](../06_Diagrams/S4_MultiCore_multicore_ioc.md) · [`S4_MultiCore_Core_and_Partition.md`](../01_Concept/S4_MultiCore_Core_and_Partition.md) §5

---

## 0. 한 줄 요약

> **OSAL은 "AUTOSAR OS가 아닌 다른 OS 위에서도 AUTOSAR SWC/BSW를 돌리기 위한 이식성 계층"**이다. OSAL의 인터페이스는 AUTOSAR OS가 정의한 인터페이스와 **정확히 동일**하다고 명시돼 있다.
> **AUTOSAR OS ↔ RTE 관계**는 "RTE가 SWC runnable을 OS Task로 매핑하고, OS 서비스 호출은 RTE/SchM이 대신 수행"하는 구조다. **SWC는 OS API를 직접 호출하지 않는다.**

---

## 1. OSAL (SWS OS 4.4)

- **정의(원문 요지)**: "Systems that do not use the OS defined in AUTOSAR can provide a platform for the execution of AUTOSAR software components using an Operating System Abstraction Layer. The interface to the OSAL is exactly that defined for the AUTOSAR OS."
- 즉 **AUTOSAR OS가 아닌 OS(또는 abstraction layer)를 쓰는 시스템**에서, AUTOSAR SWC/BSW가 OS 서비스를 쓰기 위한 공통 인터페이스가 OSAL이고, 그 API 표면은 AUTOSAR OS API와 동일하다.
- 함의:
  - AUTOSAR OS를 쓰는 시스템에서는 OSAL이 사실상 AUTOSAR OS API 그 자체다(별도 API가 추가되지 않음).
  - BSW/RTE가 OS 구현에 직접 종속되지 않도록 **이식성 경계**를 제공한다.
  - OSAL은 새로운 OS 서비스나 새로운 스케줄링 모델을 정의하는 것이 아니다. **Task/ISR/Resource/Alarm/ScheduleTable/IOC 등 AUTOSAR OS API 의미는 그대로**다.
- 관련 확인 포인트:
  - MCAL 위 BSW가 OS 서비스를 어떤 헤더/API로 호출하는가 (`Os.h`, `Os_Externals.h` 등)
  - non-AUTOSAR OS 이식 시 OSAL이 감싸는 범위(멀티코어, protection, IOC 등은 구현 부담)

> OSAL은 SWS OS 4.4에서 요구사항(shall)이 아니라 **배경/제약 설명**으로만 다뤄진다. 요구사항 ID가 없는 이유이기도 하다.

---

## 2. SWS OS 4.3 Interaction with the RTE

- AUTOSAR 시스템 설정(ECU configuration)은 SWC의 **runnable을 OS Task(1개 이상)에 매핑**한다.
- 같은 Task에 매핑된 runnable들은 **같은 Task 문맥**(우선순위, Task 상태, activation/event)을 공유한다.
- RTE는 이 매핑 정보를 사용해 Task body, event 처리, runnable 호출 코드를 생성하고, 실행을 위해 OS 서비스를 호출한다.
- SWC는 OS API를 직접 호출하지 않고 RTE API(`Rte_*`)만 사용한다.
  - 예외적으로 OS service interface(예: `GetApplicationID`)는 RTE를 통해 제공될 수 있다.
- RTE/SWC 연계 상세는 본 노트 범위를 넘으므로 [`Sx_연계_RTE_Companion.md`](../04_Related_Modules/Sx_연계_RTE_Companion.md) §1~3과 `STUDY/RTE/` 문서를 참고한다.

---

## 3. OS ↔ RTE/SchM 경계에서 누가 무엇을 하나

| actor | 담당 | OS와의 접점 |
|---|---|---|
| **SWC** | `Rte_*` API만 호출 | OS API 직접 호출 금지 |
| **RTE Generator** | RTE 코드, Task body, SchM 생성 | `ActivateTask`, `SetEvent`, `SetRelAlarm`, ScheduleTable API, `GetResource`/`SuspendAllInterrupts`/`GetSpinlock`, `IocSend/IocReceive` 호출 코드 생성 |
| **SchM (BSW Scheduler)** | BSW용 scheduling/binding 계층 | `SchM_Enter/Exit` 본문 → OS 서비스, lifecycle `SchM_Init/Start/StartTiming/Deinit` |
| **BSW module** | `SchM_*` API 또는 OS 서비스 사용 | `Os.h` / `SchM_<bsnp>.h` / `Ioc.h` |
| **OS Generator** | `Os.c/Os.h`, vector table, Cat2 wrapper, IOC 코드 | RTE가 만든 IOC configuration을 입력으로 IOC 코드(`Ioc.h`) 생성 |
| **OS** | 스케줄링/보호/통신 primitive 실행 | Task/ISR/Event/Alarm/ScheduleTable/Resource/Spinlock/IOC |

---

## 4. RTE/SWC 개념 → OS 메커니즘 매핑

| RTE/SWC 쪽 개념 (SWS RTE) | OS 쪽 실제 메커니즘 |
|---|---|
| `RunnableEntity` | Task body 안에서 호출되는 함수 (RTE가 매핑) |
| `RTEEvent` (Timing/Background/Init/DataReceived...) | OS `ActivateTask`/`SetEvent`/Alarm/ScheduleTable 등으로 트리거 |
| Interrupt → SWC 실행 | ISR → RTE callback → `ActivateTask()`/`SetEvent()`로 **task context 전환** (SWC는 interrupt context에서 실행되지 않음, RTE 4.2.4) |
| Cat1 ISR | RTE에 접근 **불가** (RTE 4.2.4.4) |
| `BswSchedulableEntity` / `BswEvent` | OS Task에 매핑, SchM이 `BswEvent`에 따라 활성화 |
| `Rte_Enter/Exit` (SWC), `SchM_Enter/Exit` (BSW) | OS Resource / Spinlock / Interrupt suspend / NONE (`RteExclusiveAreaImplMechanism`) |
| Inter-OS-Application 통신 (partition 경계) | OS **IOC** (`IocSend_<Id>`/`IocReceive_<Id>`) |
| Mode machine / `Rte_Switch` / `SchM_Switch` | mode machine instance (OS-Application 경계·동기화 규칙) |
| Lifecycle | `SchM_Init` → `Rte_Start` → `Rte_Stop` → `SchM_Deinit` (EcuM 호출) |
| Partition restart | `Rte_PartitionTerminated/Restarting` ↔ `OsRestartTask`/`AllowAccess`/`Rte_RestartPartition` |

> 상세 매핑/읽기 순서는 [`Sx_연계_RTE_Companion.md`](../04_Related_Modules/Sx_연계_RTE_Companion.md) §1~2, 스케줄링/보호 매핑은 [`Sx_연계_ExclusiveArea_SchM.md`](Sx_연계_ExclusiveArea_SchM.md) 참조.

---

## 5. OS ↔ RTE 연계에서 자주 놓치는 제약

1. **SWC는 OS API를 직접 호출할 수 없다.** OS 객체는 통합자가 설정하고, RTE가 SWC 대신 OS 서비스를 호출한다.
2. **SWC Runnable은 interrupt context에서 실행되지 않는다.** ISR은 RTE callback을 통해 `ActivateTask`/`SetEvent`로 task context를 깨운다 (RTE 4.2.4.x).
3. **Cat1 ISR은 RTE에 접근할 수 없다.** Cat1 ISR과 SWC가 공유하는 데이터 보호는 driver/TASK 쪽 `SuspendAllInterrupts` 등으로 처리해야 한다.
4. **RTE Generator와 OS Generator의 순서/입력**: IOC는 RTE generator가 만든 IOC configuration을 OS generator가 입력으로 받아 `Ioc.h`/코드를 생성한다.
5. **OS-Application(파티션) 경계**: 서로 다른 OS-App(같은 코어 포함) 통신은 IOC, 같은 OS-App 내부는 RTE가 직접 처리한다.
6. **RTE/SchM lifecycle**: `SchM_Init` → `Rte_Start` → `Rte_Stop` → `SchM_Deinit`. `SchM_Enter/Exit`는 OS 초기화 후~SchM 초기화 전에도 호출 가능해야 한다(`SWS_Rte_07578`).
7. **보호 연계**: RTE가 Trusted Partition/Trusted Function을 생성하면 OS의 `OsApplication`/`CallTrustedFunction`/memory protection 설정과 일치해야 한다.
8. **OSAL**: AUTOSAR OS가 아닌 OS 이식 시에도 API 표면은 AUTOSAR OS와 동일해야 SWC/BSW/RTE 코드가 그대로 동작한다.

---

## 6. 체크 질문

1. OSAL의 정의와 존재 이유는? OSAL API와 AUTOSAR OS API의 관계는?
2. SWS OS 4.3은 runnable과 OS Task의 관계를 어떻게 설명하나?
3. SWC가 OS API를 직접 호출하지 않는 이유와, 대신 누가 호출하는가?
4. ISR에서 SWC Runnable을 실행할 때 RTE와 OS가 각각 무엇을 하나?
5. Cat1 ISR이 RTE에 접근할 수 없는 이유와 그 영향은?
6. IOC는 왜 OS의 일부이고, RTE generator와 OS generator의 역할 분담은?
7. SchM lifecycle 4단계의 순서는?
8. Exclusive Area 설정이 OS primitive로 어떻게 내려가는가?
9. AUTOSAR OS가 아닌 OS에 이식할 때 OSAL이 감춰 주는 것과 감추지 못하는 것은?

---

## 7. 관련 스펙 / 문서

- SWS OS **4.3** (p20), **4.4** (p21)
- SWS OS **7.10.6** (IOC configuration and generation, p112), **11.3** (OS generation)
- SWS RTE **4.1.8**, **4.2.2**, **4.2.4**, **4.2.5.5**, **4.6.1**, **6.5**, **6.7**, **8.9.2**
- [`Sx_연계_RTE_Companion.md`](../04_Related_Modules/Sx_연계_RTE_Companion.md) — OS 단계별 RTE/SchM 연결
- [`Sx_연계_ExclusiveArea_SchM.md`](Sx_연계_ExclusiveArea_SchM.md) — Exclusive Area ↔ OS primitive
- [`S4_MultiCore_IOC_Detail.md`](S4_MultiCore_IOC_Detail.md) — IOC semantics/API
- [`S4_MultiCore_Core_and_Partition.md`](../01_Concept/S4_MultiCore_Core_and_Partition.md) §5, [`S4_MultiCore_multicore_ioc.md`](../06_Diagrams/S4_MultiCore_multicore_ioc.md)
- [SWS OS PDF](../../../SWS/OS_RTE/AUTOSAR_SWS_OS.pdf) · [SWS RTE PDF](../../../SWS/OS_RTE/AUTOSAR_SWS_RTE.pdf)
