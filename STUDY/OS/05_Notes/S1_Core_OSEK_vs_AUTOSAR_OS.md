# OSEK OS ↔ AUTOSAR OS — 제약·확장·마이그레이션

> 근거: SWS OS **7.1** (p36~39: 7.1.2.1 Restrictions on OSEK OS, 7.1.2.2 Undefined Behaviour in OSEK OS, 7.1.2.3 Extensions to OSEK OS), **1** (p12), **4.1~4.2** (p20), **12.6~12.7** (p269~270)
> 관련: [`S1_Core_Resource_PriorityCeiling.md`](S1_Core_Resource_PriorityCeiling.md) · [`S6_API_OS_Generation_Consistency.md`](S6_API_OS_Generation_Consistency.md) · [`Sx_연계_OSAL_RTE_Interaction.md`](Sx_연계_OSAL_RTE_Interaction.md) · [`01_Concept/README.md`](../01_Concept/README.md) · [`99_Cheatsheet/README.md`](../99_Cheatsheet/README.md) §1

---

## 0. 한 줄 요약

> **AUTOSAR OS = OSEK/VDX OS(ISO 17356-3)와 API backward-compatible** (`SWS_Os_00001`) **+ AUTOSAR 확장(protection, multi-core, schedule table sync, IOC 등) + 일부 OSEK 동작의 제한/명확화**.
> SWS OS Ch8은 AUTOSAR 확장 API 중심이고, OSEK 기본 API(`ActivateTask`, `GetResource`, `SetRelAlarm` 등)는 OSEK 명세 정의를 그대로 따른다.

---

## 1. 관계 구조

```text
┌─────────────────────────────────────────────────────────────┐
│ AUTOSAR OS (SWS OS)                                         │
│  ├─ OSEK OS API (ISO 17356-3)  ← backward compatible 요구   │
│  │    Task, Event, Resource, Alarm, Counter, Interrupt...   │
│  ├─ Restrictions / clarifications on OSEK behaviour (7.1.2)│
│  └─ AUTOSAR extensions (7.1.2.3, SWS OS 7.x / 8.4)          │
│       ScheduleTable(+sync), OS-Application, Protection,     │
│       TrustedFunction, Multi-Core/Spinlock, IOC,            │
│       Stack Monitoring, SWFRT, Peripheral/Interrupt APIs... │
└─────────────────────────────────────────────────────────────┘
```

- SWS OS **7.1.2** 요구사항 `SWS_Os_00001`: "The Operating System module shall provide an API that is **backward compatible with the OSEK OS API**".
- OSEK/VDX OS는 ISO 17356-3으로 표준화되었다. AUTOSAR SWS OS는 OSEK 부분을 다시 쓰지 않고(7.1.2.1 "OSEK declarations" 등) 차이점·확장만 규정하는 구조다.

---

## 2. SWS OS Ch8에 있는 API vs 없는 API

| 구분 | 대표 API | 정의 위치 |
|---|---|---|
| **OSEK 기반 (Ch8에 함수 정의 없음)** | `StartOS`, `ShutdownOS`, `ActivateTask`, `TerminateTask`, `ChainTask`, `Schedule`, `GetTaskID`, `GetTaskState`, `SetEvent`, `ClearEvent`, `GetEvent`, `WaitEvent`, `GetResource`, `ReleaseResource`, `SetRelAlarm`, `SetAbsAlarm`, `CancelAlarm`, `GetAlarm`, `GetAlarmBase`, `DisableAllInterrupts`/`EnableAllInterrupts`, `SuspendAllInterrupts`/`ResumeAllInterrupts`, `SuspendOSInterrupts`/`ResumeOSInterrupts` | OSEK/VDX OS (ISO 17356-3) + SWS OS 7.1.2의 backward compatibility |
| **SWS OS Ch8에 명시된 AUTOSAR 확장 API** | `GetApplicationID`, `GetCurrentApplicationID`, `GetISRID`, `CallTrustedFunction`, `CheckISRMemoryAccess`, `CheckTaskMemoryAccess`, `CheckObjectAccess`, `CheckObjectOwnership`, `StartScheduleTableRel/Abs/Synchron`, `StopScheduleTable`, `NextScheduleTable`, `SyncScheduleTable`, `SetScheduleTableAsync`, `GetScheduleTableStatus`, `IncrementCounter`, `GetCounterValue`, `GetElapsedValue`, `TerminateApplication`, `AllowAccess`, `GetApplicationState`, `GetNumberOfActivatedCores`, `GetCoreID`, `StartCore`, `StartNonAutosarCore`, `GetSpinlock`, `ReleaseSpinlock`, `TryToGetSpinlock`, `ShutdownAllCores`, `ControlIdle`, `ReadPeripheralX/WritePeripheralX/ModifyPeripheralX`, `EnableInterruptSource/DisableInterruptSource/ClearPendingInterrupt`, `ActivateTaskAsyn`, `SetEventAsyn`, `Ioc*`, `SyncScheduleTable` 등 | SWS OS Ch8 (p128~193) |

> 시험/면접에서 "왜 `GetResource`가 SWS OS Ch8에 없나?"라고 물으면: **OSEK API backward compatibility(7.1.2)이며 Ch8은 AUTOSAR 확장 API 중심**이라고 답하면 된다.
> 단, `GetCounterValue`/`GetElapsedValue`/`IncrementCounter`/ScheduleTable API는 Ch8에 AUTOSAR 형태로 명시되어 있다.
> **API별 signature·호출 문맥·반환값 상세**: [`S6_API_OS_API_Reference.md`](S6_API_OS_API_Reference.md)

---

## 3. AUTOSAR OS 7.1.2의 제한/명확화 (대표 예)

> 전체 목록은 SWS OS **7.1.2.1** (p36~37)와 **7.1.2.2** (p37~38) 원문 표를 참고. 아래는 요구사항으로 확인되는 대표 항목.

| 항목 | 내용 | 요구사항 |
|---|---|---|
| **Alarm Callback** | **Scalability Class 1에서만 허용** (SC2~4에서는 Alarm Callback 설정 시 일관성 검사 Error) | `SWS_Os_00242`, `SWS_Os_00461` |
| `SetRelAlarm` increment=0 | `increment == 0`이면 standard/extended 모두 `E_OS_VALUE` 반환 | `SWS_Os_00304` |
| 첫 `StartOS()` | OS를 시작하는 **첫 `StartOS()` 호출은 반환하지 않는다** | `SWS_Os_00424` |
| `ShutdownOS()` 후 | `ShutdownHook()`이 반환하면 OS는 모든 인터럽트를 disable하고 **endless loop**에 들어간다 | `SWS_Os_00425` |
| 인터럽트 서비스 | `DisableAllInterrupts`, `EnableAllInterrupts`, `SuspendAllInterrupts`, `ResumeAllInterrupts`를 **`StartOS()` 전과 `ShutdownOS()` 후에도** 제공 | `SWS_Os_00299` |
| Software Counter | Alarm 만료 시 **software counter를 증가**시키는 action 허용 | `SWS_Os_00301` |
| Alarm Autostart | 미리 설정된 **absolute alarm**을 OS 시작 시 자동 시작 가능 | `SWS_Os_00476` |
| NULL pointer | extended status에서 모든 pointer 인자 NULL 검사 → `E_OS_PARAM_POINTER` | `SWS_Os_00566` |

### 7.1.2.2 Undefined Behaviour in OSEK OS

- OSEK 명세에서 "정의되지 않은 동작"으로 남아 있던 부분들을 AUTOSAR OS가 어떻게 다룰지 정리한 절(p37~38).
- 대표적으로 잘못된 문맥 호출, 대응 없는 resume/enable, 서비스 오용에 대해 no-op/오류 반환/ErrorHook 통지로 동작이 규정된다.
  → [`S3_Protection_ServiceProtection_ErrorHandling.md`](S3_Protection_ServiceProtection_ErrorHandling.md) §1~2

---

## 4. AUTOSAR OS 확장 요약 (7.1.2.3 이후)

| 영역 | 확장 내용 | 정리 문서 |
|---|---|---|
| **시간/스케줄링** | Schedule Table + Implicit/Explicit Synchronization, `NextScheduleTable`, adjustable expiry point, Software Free Running Timer | [`S2_Timing_schedule_table.md`](../06_Diagrams/S2_Timing_schedule_table.md) (P2: ScheduleTable 심화 예정) |
| **Stack Monitoring** | Task/Cat2 ISR stack fault 감지 + `E_OS_STACKFAULT` | [`S3_Protection_StackMonitoring.md`](S3_Protection_StackMonitoring.md) |
| **OS-Application & Protection** | OS-Application, Trusted/Non-trusted, Memory/Timing/Service Protection, ProtectionHook, OS-App hooks | [`S3_Protection_Trusted_NonTrusted.md`](../01_Concept/S3_Protection_Trusted_NonTrusted.md), [`S3_Protection_TimingProtection.md`](S3_Protection_TimingProtection.md), [`S3_Protection_ServiceProtection_ErrorHandling.md`](S3_Protection_ServiceProtection_ErrorHandling.md) |
| **Trusted Functions** | `CallTrustedFunction`, `TrustedFunction` export | [`S3_Protection_Trusted_NonTrusted.md`](../01_Concept/S3_Protection_Trusted_NonTrusted.md) §3 |
| **Multi-Core** | `StartCore`/`StartNonAutosarCore`, `ShutdownAllCores`, cross-core API 규칙, `ActivateTaskAsyn`/`SetEventAsyn`, `ControlIdle` | [`S4_MultiCore_Core_and_Partition.md`](../01_Concept/S4_MultiCore_Core_and_Partition.md) §3, [`S4_MultiCore_multicore_ioc.md`](../06_Diagrams/S4_MultiCore_multicore_ioc.md) |
| **Spinlock** | 코어 간 mutual exclusion, `OsSpinlockLockMethod`, `OsSpinlockSuccessor` | [`S1_Core_Resource_PriorityCeiling.md`](S1_Core_Resource_PriorityCeiling.md) §7, [`S4_MultiCore_Core_and_Partition.md`](../01_Concept/S4_MultiCore_Core_and_Partition.md) §3.5 |
| **IOC** | Inter-OS-Application Communicator (OS의 일부) | [`S4_MultiCore_IOC_Detail.md`](S4_MultiCore_IOC_Detail.md) |
| **Peripheral / Interrupt source API** | `Read/Write/ModifyPeripheralX`, `Enable/DisableInterruptSource`, `ClearPendingInterrupt` | [`S3_Protection_Trusted_NonTrusted.md`](../01_Concept/S3_Protection_Trusted_NonTrusted.md) §2.1, [`S6_API_OS_Generation_Consistency.md`](S6_API_OS_Generation_Consistency.md) |
| **Hooks** | app-specific Startup/Shutdown/Error hook + system hooks | [`S5_Scalability_Hook_Functions.md`](S5_Scalability_Hook_Functions.md) |
| **OSAL** | 비-AUTOSAR OS 위에서 동일 AUTOSAR OS API 표면 제공 | [`Sx_연계_OSAL_RTE_Interaction.md`](Sx_연계_OSAL_RTE_Interaction.md) |

---

## 5. 마이그레이션 (12.6~12.7)

| 절 | 주제 | 요지 |
|---|---|---|
| **12.6** (p269) | Migration from OIL to XML | OSEK OIL(Implementation Language) 설정 파일 → AUTOSAR ECU configuration(ECUC XML)로 전환. OS 설정 입력 형식·파라미터 매핑이 달라진다(예: `Os`/`OsOS`/`OsTask` 컨테이너, `OsApplication` 등). |
| **12.7** (p270) | Migrating RES_SCHEDULER in AUTOSAR OS | OSEK의 `RES_SCHEDULER`를 AUTOSAR OS에서 어떻게 다룰지/마이그레이션할지 지침. `OsUseResScheduler` 설정·Resource 접근 권한·Spinlock 모델과의 관계를 확인해야 한다. |

- OIL→XML: OS generator 입력이 OIL에서 ECUC XML로 바뀌면서, generator가 읽는 파일(SWS_Os_00172), 일관성 검사(11.2), MemMap wrapping(`SWS_Os_00815`) 등이 AUTOSAR 툴체인 기준으로 동작한다. → [`S6_API_OS_Generation_Consistency.md`](S6_API_OS_Generation_Consistency.md)
- `RES_SCHEDULER`를 단순히 "예전처럼" 쓰지 말고, 같은 목적을 `SuspendAllInterrupts`/Resource/Spinlock 중 무엇으로 대체할지 설계해야 한다. → [`S1_Core_Resource_PriorityCeiling.md`](S1_Core_Resource_PriorityCeiling.md) §3

> 12.6~12.7의 구체적 절차/표는 SWS OS 원문(p269~270)을 직접 확인해 프로젝트에 맞게 요약할 것. 본 노트는 위치와 영향 범위만 정리한다.

---

## 6. 헷갈리기 쉬운 포인트

1. **"OSEK OS의 상위 호환"** = API backward compatibility이지, OSEK의 모든 동작/설정을 그대로 허용한다는 뜻이 아니다. **제한(restrictions)과 명확화(undefined behaviour 처리)** 가 추가됐다.
2. **Alarm Callback은 SC1 전용**이다. SC2~4에서 쓰면 일관성 검사 Error.
3. **첫 `StartOS()`는 반환하지 않는다.** `ShutdownOS()` 후에는 hook이 반환돼도 인터럽트 disable + endless loop.
4. **SWS OS Ch8에 없는 OSEK API**(`ActivateTask`, `GetResource`, `SetRelAlarm` 등)는 "없는 기능"이 아니라 OSEK 명세 정의를 따른다.
5. **Schedule Table / Stack Monitoring / OS-Application / Multi-Core / IOC / Protection**은 AUTOSAR OS의 확장 영역이다.
6. **RES_SCHEDULER는 OSEK 유산**이다. AUTOSAR OS에서는 `OsUseResScheduler`, 접근 권한, Spinlock과의 역할 구분을 확인한다.

---

## 7. 체크 질문

1. AUTOSAR OS와 OSEK OS의 관계를 한 문장으로 설명하면?
2. `SWS_Os_00001`이 요구하는 것은 무엇인가?
3. SWS OS Ch8에 `ActivateTask`/`GetResource`/`SetRelAlarm`이 없는 이유는?
4. AUTOSAR OS가 OSEK OS에 추가한 **제한** 3가지와 **확장** 3가지를 들어 보라.
5. Alarm Callback은 어느 Scalability Class에서만 허용되나?
6. 첫 `StartOS()` 호출과 `ShutdownOS()` 이후의 동작은?
7. `StartOS()` 이전/`ShutdownOS()` 이후에도 쓸 수 있는 서비스는?
8. OIL → XML 마이그레이션과 `RES_SCHEDULER` 마이그레이션은 각각 어느 절에 있나?
9. OSEK의 undefined behaviour가 AUTOSAR OS에서 어떻게 명확화됐는지 예를 들어 설명하라.

---

## 8. 관련 스펙 / 문서

- SWS OS **1** (p12), **4.1~4.2** (p20), **7.1** (p36~39), **12.6~12.7** (p269~270)
- SWS OS **8.4** (AUTOSAR 확장 API 목록)
- [`01_Concept/README.md`](../01_Concept/README.md) — OSEK core/용어, Cat1/Cat2
- [`03_OS_Spec/README.md`](../03_OS_Spec/README.md) §3, §8~9
- [`99_Cheatsheet/README.md`](../99_Cheatsheet/README.md) §1, §10
- [`S1_Core_Resource_PriorityCeiling.md`](S1_Core_Resource_PriorityCeiling.md) · [`Sx_연계_OSAL_RTE_Interaction.md`](Sx_연계_OSAL_RTE_Interaction.md) · [`S6_API_OS_Generation_Consistency.md`](S6_API_OS_Generation_Consistency.md)
- [SWS OS PDF](../../../SWS/OS_RTE/AUTOSAR_SWS_OS.pdf) · [OS 요구사항 요약 xlsx](../03_OS_Spec/AUTOSAR_SWS_OS_Summary.xlsx)
