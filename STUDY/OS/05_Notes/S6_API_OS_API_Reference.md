# OS API Reference — 호출 문맥 · API별 레퍼런스

> 근거: SWS OS R4.4 **Ch8** (p128~193), **7.7.3.2** Tab.1 Allowed Calling Context for OS Service Calls (p71~72), **8.7** Hook functions (p188~190), **7.9** Multi-Core, **8.5~8.6** IOC, SRS OS `SRS_Os_11001`~`11014`
> OSEK 기반 API(`ActivateTask`, `GetResource`, `SetRelAlarm` 등)는 SWS OS Ch8에 함수 정의가 없으므로 **OSEK/VDX OS (ISO 17356-3)** 프로토타입·의미를 기준으로 정리하고, SWS OS 요구사항으로 확인된 제약을 함께 표기한다 (`SWS_Os_00001` backward compatibility).
> 관련: [`S1_Core_OSEK_vs_AUTOSAR_OS.md`](S1_Core_OSEK_vs_AUTOSAR_OS.md) · [`S3_Protection_ServiceProtection_ErrorHandling.md`](S3_Protection_ServiceProtection_ErrorHandling.md) · [`S4_MultiCore_Core_and_Partition.md`](../01_Concept/S4_MultiCore_Core_and_Partition.md) · [`S5_Scalability_Hook_Functions.md`](S5_Scalability_Hook_Functions.md) · [`S4_MultiCore_IOC_Detail.md`](S4_MultiCore_IOC_Detail.md) · [`S2_Timing_Alarm_vs_ScheduleTable.md`](S2_Timing_Alarm_vs_ScheduleTable.md) · [`S3_Protection_FaultContainment.md`](S3_Protection_FaultContainment.md)

---

## 0. 표기 규칙

| 표기 | 의미 |
|---|---|
| `T` | Task 문맥 |
| `C1` | Category 1 ISR 문맥 |
| `C2` | Category 2 ISR 문맥 |
| `EH` | ErrorHook (system / app) |
| `Pre` / `Post` | PreTaskHook / PostTaskHook |
| `Start` / `Shut` | StartupHook / ShutdownHook |
| `ACB` | Alarm Callback |
| `PH` | ProtectionHook |
| `C` | **Extended status에서만** `E_OS_CALLEVEL`로 검사됨 (표의 "C") |
| 공란 | 해당 문맥에서 호출 불가 (문맥 위반 → §4.2) |
| S/A | Synchronous / Asynchronous |
| Reent | Reentrant 여부 |

- `Os.h` 공통 API. Hook prototype은 `Os_Externals.h`, IOC API는 `Ioc.h`.
- 문맥 표(Tab.1)는 SWS OS 7.7.3.2 p71~72의 **Allowed Calling Context for OS Service Calls**를 그대로 요약한 것.

---

## 1. API 분류

| 분류 | 예 | 정의 위치 |
|---|---|---|
| **OSEK/VDX OS 기반** | Task, Event, Resource, Interrupt 제어, Alarm, `StartOS`/`ShutdownOS`, `GetActiveApplicationMode`, OSEK hooks | OSEK/VDX OS (ISO 17356-3) + SWS OS 7.1.2 (`SWS_Os_00001`) |
| **SWS OS Ch8 AUTOSAR 확장** | OS-Application/Protection, ScheduleTable, Counter, Multi-Core, Spinlock, Peripheral, Interrupt source, Asyn, IOC | SWS OS 8.4~8.6 |
| **Hook** | system hook 6종, app-specific hook 3종, IOC pull callback, Alarm Callback(SC1) | SWS OS 8.7, 8.6.2, OSEK |
| **IOC API** | `IocSend/Write/Receive/Read/Group/EmptyQueue` | SWS OS 8.5 → [`S4_MultiCore_IOC_Detail.md`](S4_MultiCore_IOC_Detail.md) |

> SWS OS Ch8에 `ActivateTask`, `GetResource`, `SetRelAlarm` 등이 없는 것은 삭제된 것이 아니라 **OSEK API를 다시 정의하지 않기 때문**이다. → [`S1_Core_OSEK_vs_AUTOSAR_OS.md`](S1_Core_OSEK_vs_AUTOSAR_OS.md) §2

---

## 2. 호출 문맥 매트릭스 (SWS OS 7.7.3.2 Tab.1)

### 2.1 문맥별 허용 API 요약

| 허용 문맥 | API |
|---|---|
| **모든 문맥** (`T, C1, C2, EH, Pre, Post, Start, Shut, ACB, PH`) | `DisableAllInterrupts`, `EnableAllInterrupts`, `SuspendAllInterrupts`, `ResumeAllInterrupts`, `SuspendOSInterrupts`, `ResumeOSInterrupts` |
| `T, C2, EH, Pre, Post, Start, Shut, PH` | `GetApplicationID`, `GetCurrentApplicationID`, `GetApplicationState` |
| `T, C2, EH, Pre, Post, PH` | `GetTaskID` |
| `T, C2, EH, PH` | `GetISRID`, `CheckISRMemoryAccess`, `CheckTaskMemoryAccess`, `CheckObjectAccess`, `CheckObjectOwnership` |
| `T, C2, EH, Pre, Post` | `GetTaskState`, `GetEvent`, `GetAlarm`, `GetAlarmBase` |
| `T, C2, EH, Pre, Post, Start, Shut` | `GetActiveApplicationMode` |
| `T, C2, EH, Start` | `ShutdownOS` |
| `T, C2, EH` (EH는 **self termination만**) | `TerminateApplication` |
| `T, C2` | `ActivateTask`, `ActivateTaskAsyn`, `GetResource`, `ReleaseResource`, `SetEvent`, `SetEventAsyn`, `SetRelAlarm`, `SetAbsAlarm`, `CancelAlarm`, `CallTrustedFunction`, `StartScheduleTableRel`, `StartScheduleTableAbs`, `StopScheduleTable`, `NextScheduleTable`, `StartScheduleTableSynchron`, `SyncScheduleTable`, `SetScheduleTableAsync`, `GetScheduleTableStatus`, `IncrementCounter`, `GetCounterValue`, `GetElapsedValue`, `AllowAccess`, `ControlIdle`, `Read/Write/ModifyPeripheralX`, `EnableInterruptSource`, `DisableInterruptSource`, `ClearPendingInterrupt` |
| `T` only, `C2`는 **C** | `TerminateTask`, `ChainTask`, `Schedule`, `ClearEvent`, `WaitEvent` |
| **`C1`만 가능** | 위 "모든 문맥" interrupt 서비스 6종뿐 (Cat1 ISR은 다른 OS 서비스 호출 불가) |

### 2.2 Tab.1에 별도로 수록되지 않은 API

| API | 호출 문맥 / 근거 |
|---|---|
| `StartOS` | OS 시작 전 각 코어의 startup context. Tab.1에는 체크 없음(공란) |
| `GetSpinlock`, `ReleaseSpinlock`, `TryToGetSpinlock` | Task / Category 2 ISR (`SWS_Os_00650`/`00651`, `00653`/`00654`, `00656`/`00657`) — Tab.1 미수록, 7.9.29 규정 |
| `ShutdownAllCores` | "Allowed at TASK level and ISR level and also internally by the OS", 반환하지 않음 (SWS OS 8.4.30) |
| `StartCore` | `StartOS()` 이후 호출 불가 (after StartOS not supported, 8.4.25) |
| `StartNonAutosarCore` | `StartOS()` 전/후 모두 허용, 이 코어에서 `StartOS` 호출 불가 (8.4.26) |
| `GetCoreID`, `GetNumberOfActivatedCores` | Tab.1 미수록 — SWS OS 8.4.23~24 정의 참조 |
| IOC API (`IocSend/Write/Receive/Read/Group/EmptyQueue`) | Tab.1 미수록 — SWS OS 8.5 생성 API 정의 및 IOC 설정(7.10) 참조. → [`S4_MultiCore_IOC_Detail.md`](S4_MultiCore_IOC_Detail.md) |

### 2.3 핵심 해석

- **Cat1 ISR**은 interrupt 제어 6종 외에는 어떤 OS 서비스도 호출할 수 없다 (OS를 거치지 않으므로).
- **Cat2 ISR**에서는 `TerminateTask`, `ChainTask`, `Schedule`, `ClearEvent`, `WaitEvent`가 extended status에서 `E_OS_CALLEVEL`. (표에서 C)
- **`WaitEvent` / `ClearEvent`**도 Cat2 ISR에서 C. `TerminateApplication`은 ErrorHook에서 **self termination만** 가능.
- **ProtectionHook**에서는 `GetApplicationID`, `GetCurrentApplicationID`, `GetApplicationState`, `GetTaskID`, `GetISRID`, `Check*` 계열과 interrupt 제어 6종만 호출 가능. (ProtectionHook은 OS와 같은 권한으로 실행되지만 호출 가능한 OS 서비스는 제한)
- **Alarm Callback**에서는 interrupt 제어 6종만 허용. (그래서 Callback은 SC1 전용이기도 하다)
- 그 밖의 문맥 위반은 `SWS_Os_00088`: 요청 서비스를 수행하지 않고 `E_OS_CALLEVEL` 또는 invalid value 반환 (단, Cat1 ISR 내부는 예외).

---

## 3. 그룹별 API 레퍼런스

### 3.1 Task · Event

> OSEK/VDX OS 기반 API. SWS OS Ch8에 함수 정의 없음. 반환값은 대표 코드만 표기(전체 목록은 OSEK/ISO 17356-3). `ActivateTaskAsyn`/`SetEventAsyn`은 Ch8 확장(8.4.38~39)이라 §3.6에 함께 정리.

| API | Syntax | Context | 주요 반환 / 설명 |
|---|---|---|---|
| `ActivateTask` | `StatusType ActivateTask(TaskType TaskID)` | `T, C2` | `E_OK`, `E_OS_LIMIT`(activation 한도 초과), `E_OS_ID`, `E_OS_ACCESS`, `E_OS_CORE`(cross-core 불가 시) 등. 다른 코어 Task도 권한이 있으면 동기 호출 가능 (`SWS_Os_00596`~`00599`) |
| `TerminateTask` | `StatusType TerminateTask(void)` | `T` (`C2`: **C**) | 호출 Task 종료. 정상 종료 시 반환하지 않음. Spinlock 보유 중이면 `E_OS_SPINLOCK` (`SWS_Os_00612`) |
| `ChainTask` | `StatusType ChainTask(TaskType TaskID)` | `T` (`C2`: **C**) | 호출 Task 종료 + 대상 Task activation. Spinlock 보유 중 `E_OS_SPINLOCK` (`SWS_Os_00612`) |
| `Schedule` | `StatusType Schedule(void)` | `T` (`C2`: **C**) | 명시적 재스케줄 지점. Spinlock 보유 중 `E_OS_SPINLOCK` (`SWS_Os_00624`) |
| `GetTaskID` | `StatusType GetTaskID(TaskRefType TaskID)` | `T, C2, EH, Pre, Post, PH` | 현재(훅을 부른) Task 식별자 반환 |
| `GetTaskState` | `StatusType GetTaskState(TaskType TaskID, TaskStateRefType State)` | `T, C2, EH, Pre, Post` | `E_OK`, `E_OS_ID`. Task 상태 조회, cross-core 가능 |
| `SetEvent` | `StatusType SetEvent(TaskType TaskID, EventMaskType Mask)` | `T, C2` | `E_OK`, `E_OS_ID`, `E_OS_ACCESS` 등. cross-core 동기 호출 가능 (`SWS_Os_00602`~`00605`) |
| `ClearEvent` | `StatusType ClearEvent(EventMaskType Mask)` | `T` (`C2`: **C**) | 호출 Task의 event mask 지움 |
| `GetEvent` | `StatusType GetEvent(TaskType TaskID, EventMaskRefType Mask)` | `T, C2, EH, Pre, Post` | 현재 event mask 조회 |
| `WaitEvent` | `StatusType WaitEvent(EventMaskType Mask)` | `T` (`C2`: **C**) | Extended Task 전용. Spinlock 보유 중 `E_OS_SPINLOCK` (`SWS_Os_00622`) |

- **Event는 Task에 귀속**된다. Task에 접근 권한이 있으면 Event도 접근 가능하므로 `OsEventAccessingApplication` 같은 별도 권한 목록이 없다 ([`S1_Core_OS_Entities.md`](../01_Concept/S1_Core_OS_Entities.md) §6~7).
- `TerminateTask`/`ChainTask` 없이 Task가 반환하면 OS가 종료 + ErrorHook `E_OS_MISSINGEND`, 보유 Resource 해제, 인터럽트 금지 원복 (`SWS_Os_00052`, `00069`, `00070`, `00239`).

---

### 3.2 Resource · Interrupt 제어

| API | Syntax | Context | 주요 반환 / 설명 |
|---|---|---|---|
| `GetResource` | `StatusType GetResource(ResourceType ResID)` | `T, C2` | `E_OK`, `E_OS_ID`, `E_OS_ACCESS`(system ceiling/u권한 위반), `E_OS_DISABLEDINT`(인터럽트 금지/중지 중 호출, `SWS_Os_00093`) 등 |
| `ReleaseResource` | `StatusType ReleaseResource(ResourceType ResID)` | `T, C2` | LIFO 순서 위반/미보유 → `E_OS_NOFUNC` (`SWS_Os_00801`). 무효 ID → `E_OS_ID` |

#### Interrupt 제어 6종 (S/A: 해당 없음, void)

| API | Syntax | Context | 설명 |
|---|---|---|---|
| `DisableAllInterrupts` / `EnableAllInterrupts` | `void DisableAllInterrupts(void)` / `void EnableAllInterrupts(void)` | **모든 문맥** | 모든 인터럽트 disable/enable |
| `SuspendAllInterrupts` / `ResumeAllInterrupts` | `void SuspendAllInterrupts(void)` / `void ResumeAllInterrupts(void)` | **모든 문맥** | 중첩 가능한 인터럽트 suspend/resume (Cat1 포함 전체) |
| `SuspendOSInterrupts` / `ResumeOSInterrupts` | `void SuspendOSInterrupts(void)` / `void ResumeOSInterrupts(void)` | **모든 문맥** | Cat2 ISR(OS 관리 interrupt)만 suspend/resume |

**공통 규칙·제약**
- `StartOS()` 전과 `ShutdownOS()` 후에도 제공 (`SWS_Os_00299`).
- 대응 없는 enable/resume는 OS가 아무 동작도 하지 않음 (`SWS_Os_00092`).
- Cat2 ISR이 원복 없이 종료하면 OS가 대신 원복 + ErrorHook `E_OS_DISABLEDINT` (`SWS_Os_00368`).
- 인터럽트가 disable/suspend된 상태에서 (interrupt 서비스 제외) 다른 OS 서비스를 호출하면 무시되고 `E_OS_DISABLEDINT` (`SWS_Os_00093`).
- Multi-Core: 호출한 **코어에만** 영향 (`SWS_Os_00590`~`00595`).
- `SuspendAllInterrupts`는 timing monitoring timer까지 막을 수 있어 해당 코드는 trusted여야 한다. → [`S3_Protection_TimingProtection.md`](S3_Protection_TimingProtection.md) §5

---

### 3.3 Counter · Alarm

#### Alarm (OSEK 기반)

| API | Syntax | Context | 주요 반환 / 설명 |
|---|---|---|---|
| `SetRelAlarm` | `StatusType SetRelAlarm(AlarmType AlarmID, TickType increment, TickType cycle)` | `T, C2` | `increment == 0` → `E_OS_VALUE` (`SWS_Os_00304`), 범위 오류 `E_OS_VALUE`, `E_OS_ID`. `cycle != 0` 반복, `0`이면 single-shot. 다른 코어 Alarm에도 호출 가능 (`SWS_Os_00636`) |
| `SetAbsAlarm` | `StatusType SetAbsAlarm(AlarmType AlarmID, TickType start, TickType cycle)` | `T, C2` | 절대 Counter 값 기준. `E_OK`, `E_OS_ID`, `E_OS_VALUE`, `E_OS_STATE` |
| `CancelAlarm` | `StatusType CancelAlarm(AlarmType AlarmID)` | `T, C2` | `E_OK`, `E_OS_ID` |
| `GetAlarm` | `StatusType GetAlarm(AlarmType AlarmID, TickRefType Tick)` | `T, C2, EH, Pre, Post` | 남은 tick 반환. `E_OK`, `E_OS_ID`, `E_OS_NOFUNC`(만료 전/alarm 꺼짐) |
| `GetAlarmBase` | `StatusType GetAlarmBase(AlarmType AlarmID, AlarmBaseRefType Info)` | `T, C2, EH, Pre, Post` | `E_OK`, `E_OS_ID` |

- 만료 action: `OsAlarmActivateTask`, `OsAlarmSetEvent`, `OsAlarmCallback`(SC1 전용, `SWS_Os_00242`), `OsAlarmIncrementCounter`.
- 만료 시점 action 실패(예: `E_OS_LIMIT`)는 `SetRelAlarm` 반환값이 아니라 이후 **ErrorHook**으로 보고된다. → [`S2_Timing_Alarm_vs_ScheduleTable.md`](S2_Timing_Alarm_vs_ScheduleTable.md) §1.1

#### Counter (SWS OS 8.4.17~19)

| API | Syntax | S/A · Reent | Context | 반환 / 설명 | SC |
|---|---|---|---|---|---|
| `IncrementCounter` | `StatusType IncrementCounter(CounterType CounterID)` | Sync, **may cause rescheduling** · Reentrant | `T, C2` | `E_OK`, `E_OS_ID`(무효 ID 또는 HW Counter를 SW로 증가 불가). Alarm action 실행 중 오류(`E_OS_LIMIT` 등)가 나도 ErrorHook만 호출하고 서비스 자체는 `E_OK` (`SWS_Os_00321`) | 전 SC |
| `GetCounterValue` | `StatusType GetCounterValue(CounterType CounterID, TickRefType Value)` | Sync · Reentrant | `T, C2` | `E_OK`, `E_OS_ID`. 현재 Counter 값 | 전 SC |
| `GetElapsedValue` | `StatusType GetElapsedValue(CounterType CounterID, TickRefType Value, TickRefType ElapsedValue)` | Sync · Reentrant | `T, C2` | `E_OK`, `E_OS_ID`, `E_OS_VALUE`(Value > max). `Value` in: 이전 값 / out: 현재 값, `ElapsedValue`: 경과 tick. 2회 이상 wrap된 경우 결과가 틀릴 수 있음 (`SWS_Os_00533`) | 전 SC |

- Counter는 소속 OS-Application의 코어에서만 증가. 다른 코어에서 조회/증가 불가 (`E_OS_CORE`). → [`S4_MultiCore_Core_and_Partition.md`](../01_Concept/S4_MultiCore_Core_and_Partition.md) §3.4

---

### 3.4 Schedule Table (SWS OS 8.4.9~8.4.16)

> 문맥은 모두 `T, C2`. 나머지 반환/제약 상세: [`S2_Timing_Alarm_vs_ScheduleTable.md`](S2_Timing_Alarm_vs_ScheduleTable.md), SWS OS 7.3~7.4.

| API | Syntax | S/A · Reent | 반환값 | 주요 제약 |
|---|---|---|---|---|
| `StartScheduleTableRel` | `StatusType StartScheduleTableRel(ScheduleTableType ScheduleTableID, TickType Offset)` | Sync · Reentrant | `E_OK`, `E_OS_ID`, `E_OS_VALUE`, `E_OS_STATE` | Offset 0 또는 `> MaxAllowedValue − InitialOffset` → `E_OS_VALUE`; implicit sync table이면 `E_OS_ID` (`SWS_Os_00452`); 이미 시작 → `E_OS_STATE` |
| `StartScheduleTableAbs` | `StatusType StartScheduleTableAbs(ScheduleTableType ScheduleTableID, TickType Start)` | Sync · Reentrant | `E_OK`, `E_OS_ID`, `E_OS_VALUE`, `E_OS_STATE` | `Start > MaxAllowedValue` → `E_OS_VALUE`; implicit sync면 `RUNNING_AND_SYNCHRONOUS`로 시작 |
| `StopScheduleTable` | `StatusType StopScheduleTable(ScheduleTableType ScheduleTableID)` | Sync · Reentrant | `E_OK`, `E_OS_ID`, `E_OS_NOFUNC` | 이미 STOPPED → `E_OS_NOFUNC`. 즉시 STOPPED |
| `NextScheduleTable` | `StatusType NextScheduleTable(ScheduleTableType From, ScheduleTableType To)` | Sync · Reentrant | `E_OK`, `E_OS_ID`, `E_OS_NOFUNC`, `E_OS_STATE` | From이 STOPPED/NEXT → `E_OS_NOFUNC`; To가 STOPPED 아님 → `E_OS_STATE`; 다른 Counter 또는 다른 sync strategy → `E_OS_ID` (`SWS_Os_00330`, `00484`) |
| `StartScheduleTableSynchron` | `StatusType StartScheduleTableSynchron(ScheduleTableType ScheduleTableID)` | Sync · Reentrant | `E_OK`, `E_OS_ID`, `E_OS_STATE` | explicit sync 전용, 반환 시 `WAITING` 보장 (`SWS_Os_00435`). **SC2 / SC4만** (`SWS_Os_00525`) |
| `SyncScheduleTable` | `StatusType SyncScheduleTable(ScheduleTableType ScheduleTableID, TickType Value)` | Sync · Reentrant | `E_OK`, `E_OS_ID`, `E_OS_VALUE`, `E_OS_STATE` | sync count 제공. `Value ≥ Duration` → `E_OS_VALUE` (`SWS_Os_00455`); STOPPED/NEXT → `E_OS_STATE`; not EXPLICIT → `E_OS_ID`. **SC2 / SC4만** (`SWS_Os_00526`) |
| `SetScheduleTableAsync` | `StatusType SetScheduleTableAsync(ScheduleTableType ScheduleTableID)` | Sync · Reentrant | `E_OK`, `E_OS_ID`, `E_OS_STATE` | 동기화 중단(table은 계속 처리). STOPPED/NEXT/WAITING → `E_OS_STATE` (`SWS_Os_00483`). **SC2 / SC4만** (`SWS_Os_00527`) |
| `GetScheduleTableStatus` | `StatusType GetScheduleTableStatus(ScheduleTableType ScheduleTableID, ScheduleTableStatusRefType ScheduleStatus)` | Sync · Reentrant | `E_OK`, `E_OS_ID` | 상태 ref: `STOPPED` / `RUNNING` / `NEXT` / `WAITING` / `RUNNING_AND_SYNCHRONOUS`. `GetScheduleTableStatus` availability: 전 SC |

- `StopScheduleTable`/`StartScheduleTable*`/`NextScheduleTable`/`GetScheduleTableStatus` availability: 전 SC.
- Expiry Point action 실패(예: Task activation `E_OS_LIMIT`)는 API 반환값이 아니라 **ErrorHook**으로 보고된다. → [`S2_Timing_Alarm_vs_ScheduleTable.md`](S2_Timing_Alarm_vs_ScheduleTable.md) §1.1

---

### 3.5 Lifecycle · OS-Application · Protection

| API | Syntax | S/A · Reent | Context | 반환 / 설명 | SC/가용 |
|---|---|---|---|---|---|
| `StartOS` | `void StartOS(AppModeType Mode)` | — | OS 시작 전 각 코어 | 반환 없음(첫 `StartOS()` 호출은 반환하지 않음, `SWS_Os_00424`). 모든 OS-App을 StartupHook 전에 ACCESSIBLE로 설정 (`SWS_Os_00500`) | 전 SC |
| `ShutdownOS` | `void ShutdownOS(StatusType Error)` | — | `T, C2, EH, Start` | ShutdownHook 반환 후 interrupt disable + endless loop (`SWS_Os_00425`). non-trusted OS-App의 호출은 무시 (`SWS_Os_00054`). 호출 코어만 종료 | 전 SC |
| `GetActiveApplicationMode` | `AppModeType GetActiveApplicationMode(void)` | — | `T, C2, EH, Pre, Post, Start, Shut` | 현재 active application mode 반환 (OSEK API) | 전 SC |
| `GetApplicationID` | `ApplicationType GetApplicationID(void)` | Sync · Reentrant | `T, C2, EH, Pre, Post, Start, Shut, PH` | 호출자가 원래 소속된 OS-Application ID 또는 `INVALID_OSAPPLICATION` (`SWS_Os_00261`/`00262`) | **SC3/4 + multi-core** (`SWS_Os_00514`) |
| `GetCurrentApplicationID` | `ApplicationType GetCurrentApplicationID(void)` | Sync · Reentrant | `T, C2, EH, Pre, Post, Start, Shut, PH` | 현재 실행 중인 OS-Application ID 또는 `INVALID_OSAPPLICATION`. `CallTrustedFunction` 내부가 아니면 `GetApplicationID()`와 동일 (API 설명) | **SC3/4** (`SWS_Os_00800`) |
| `GetISRID` | `ISRType GetISRID(void)` | Sync · Reentrant | `T, C2, EH, PH` | 현재 실행 중 ISR ID 또는 `INVALID_ISR` | 전 SC |
| `AllowAccess` | `StatusType AllowAccess(void)` | Sync · Reentrant | `T, C2` | 호출한 OS-Application 자신을 `RESTARTING → ACCESSIBLE`로. `E_OK`, `E_OS_STATE`(잘못된 상태) | **SC3/4** |
| `TerminateApplication` | `StatusType TerminateApplication(ApplicationType Application, RestartType RestartOption)` | Sync · Reentrant | `T, C2, EH` (EH는 self만) | `E_OK`, `E_OS_ID`, `E_OS_VALUE`, `E_OS_ACCESS`, `E_OS_STATE`. `RestartOption`: `RESTART`/`NO_RESTART`. self termination은 반환하지 않음. non-trusted는 자기 OS-App만 종료 가능 | **SC3/4** |
| `GetApplicationState` | `StatusType GetApplicationState(ApplicationType Application, ApplicationStateRefType Value)` | Sync · Reentrant | `T, C2, EH, Pre, Post, Start, Shut, PH` | `E_OK`, `E_OS_ID`. 상태: `APPLICATION_ACCESSIBLE` / `RESTARTING` / `TERMINATED` | **SC3/4** |
| `CallTrustedFunction` | `StatusType CallTrustedFunction(TrustedFunctionIndexType FunctionIndex, TrustedFunctionParameterRefType FunctionParams)` | 호출 대상 함수에 따라 Sync/Async · Reentrant (재스케줄 가능) | `T, C2` | `E_OK`, `E_OS_SERVICEID`(정의되지 않은 index → ErrorHook, `SWS_Os_00100`). 다른 코어 대상이면 `E_OS_ACCESS` (`SWS_Os_00623`) | **SC3/4** |
| `CheckISRMemoryAccess` | `AccessType CheckISRMemoryAccess(ISRType ISRID, MemoryStartAddressType Address, MemorySizeType Size)` | Sync · Reentrant | `T, C2, EH, PH` | 접근 권한 비트 정보 반환(읽기/쓰기/실행, stack 영역 여부) | **SC3/4** |
| `CheckTaskMemoryAccess` | `AccessType CheckTaskMemoryAccess(TaskType TaskID, MemoryStartAddressType Address, MemorySizeType Size)` | Sync · Reentrant | `T, C2, EH, PH` | 위와 동일 (Task 대상) | **SC3/4** |
| `CheckObjectAccess` | `ObjectAccessType CheckObjectAccess(ApplicationType ApplID, ObjectTypeType ObjectType, void ...)` | Sync · Reentrant | `T, C2, EH, PH` | `ACCESS`/`NO_ACCESS`. Task/ISR/Resource/Counter/Alarm/ScheduleTable에 대한 접근 권한 검사. 권한 없이 호출 가능 (`SWS_Os_00450`) | **SC3/4** |
| `CheckObjectOwnership` | `ApplicationType CheckObjectOwnership(ObjectTypeType ObjectType, void ...)` | Sync · Reentrant | `T, C2, EH, PH` | 객체 소유 OS-Application 반환, 없으면 `INVALID_OSAPPLICATION` | **SC3/4 + multi-core** |

- OS-Application 강제 종료 시 정리 동작·재시작 흐름은 [`S3_Protection_ServiceProtection_ErrorHandling.md`](S3_Protection_ServiceProtection_ErrorHandling.md) §4, [`S3_Protection_FaultContainment.md`](S3_Protection_FaultContainment.md) §2.3 참조.
- `CallTrustedFunction` 동작 상세는 [`S3_Protection_Trusted_NonTrusted.md`](../01_Concept/S3_Protection_Trusted_NonTrusted.md) §3.

---

### 3.6 Multi-Core · Spinlock · Asyn API (SWS OS 8.4.23~8.4.31, 8.4.38~39)

| API | Syntax | S/A · Reent | Context | 반환 / 설명 |
|---|---|---|---|---|
| `GetNumberOfActivatedCores` | `uint32 GetNumberOfActivatedCores(void)` | Sync · Reentrant | Tab.1 미수록 | `StartCore`로 활성화된 코어 수 (macro일 수 있음) |
| `GetCoreID` | `CoreIdType GetCoreID(void)` | Sync · Reentrant | Tab.1 미수록 | 현재 코어의 논리적 고유 ID |
| `StartCore` | `void StartCore(CoreIdType CoreID, StatusType* Status)` | Sync · **Non Reentrant** | Tab.1 미수록 | `StartOS()` 이후 호출 불가. 대상 코어 활성화, OUT `Status`로 성공 여부 확인. 활성화된 코어는 `StartOS`를 호출해야 함 |
| `StartNonAutosarCore` | `void StartNonAutosarCore(CoreIdType CoreID, StatusType* Status)` | Sync · **Non Reentrant** | Tab.1 미수록 | `StartOS()` 전/후 모두 허용. 이 코어에서 `StartOS` 호출 불가 |
| `ShutdownAllCores` | `void ShutdownAllCores(StatusType Error)` | Sync · Reentrant | Task/ISR level + OS 내부 (8.4.30) | 반환 없음. 모든 AUTOSAR 코어 shutdown |
| `ControlIdle` | `StatusType ControlIdle(CoreIdType CoreID, IdleModeType IdleMode)` | Sync · **Non Reentrant** | `T, C2` | `E_OK`, `E_OS_ID`(ext, invalid core/idleMode). idle 시 동작 선택(기본 `IDLE_NO_HALT`), HW 의존 |
| `GetSpinlock` | `StatusType GetSpinlock(SpinlockIdType SpinlockId)` | Sync · Reentrant | `T, C2` | `E_OK`; ext: `E_OS_ID`, `E_OS_INTERFERENCE_DEADLOCK`(같은 코어 중복), `E_OS_NESTING_DEADLOCK`(successor 순서 위반), `E_OS_ACCESS`. busy polling, deschedule 없음 |
| `ReleaseSpinlock` | `StatusType ReleaseSpinlock(SpinlockIdType SpinlockId)` | Sync · Reentrant | `T, C2` | `E_OK`; ext: `E_OS_ID`, `E_OS_STATE`(미점유), `E_OS_ACCESS`, `E_OS_NOFUNC`(LIFO 순서 위반) |
| `TryToGetSpinlock` | `StatusType TryToGetSpinlock(SpinlockIdType SpinlockId, TryToGetSpinlockType* Success)` | Sync · Reentrant | `T, C2` | `Success`: `TRYTOGETSPINLOCK_SUCCESS` / `NOSUCCESS`. 다른 코어가 점유 중이면 `Success = NOSUCCESS`로 반환. 오류 코드는 `GetSpinlock`과 동일 계열 |
| `ActivateTaskAsyn` | `void ActivateTaskAsyn(TaskType id)` | **Async** · Reentrant | `T, C2` | 반환 없음. cross-core Task activation용. 오류는 caller에 반환되지 않고 (global) ErrorHook으로 보고될 수 있음. **OS-Application 지원 시스템** (`SWS_Os_00816`) |
| `SetEventAsyn` | `void SetEventAsyn(TaskType id, EventMaskType m)` | **Async** · Reentrant | `T, C2` | 반환 없음. cross-core 이벤트 설정용. 오류는 ErrorHook으로 보고 (`SWS_Os_00817`) |

- `GetSpinlock`/`TryToGetSpinlock`/`ReleaseSpinlock`은 Tab.1에 없고 SWS OS 7.9.29의 호출 문맥 요구사항으로 확인 (Task/Cat2 ISR).
- Spinlock 보유 중 `WaitEvent`/`Schedule`/`TerminateTask`/`ChainTask` → `E_OS_SPINLOCK` (`SWS_Os_00622`, `00624`, `00612`). 강제 종료/OS-App 종료/`ShutdownOS` 시 OS가 점유 Spinlock 해제 (`SWS_Os_00613`/`00614`/`00620`).
- cross-core 규칙(가능 API/불가 API, `E_OS_CORE`)은 [`S4_MultiCore_Core_and_Partition.md`](../01_Concept/S4_MultiCore_Core_and_Partition.md) §3.4.

---

### 3.7 Peripheral · Interrupt source API (SWS OS 8.4.32~8.4.37)

| API | Syntax | S/A · Reent | Context | 반환 / 설명 |
|---|---|---|---|---|
| `ReadPeripheral8/16/32` | `StatusType ReadPeripheral8(AreaIdType Area, const uint8* Address, uint8* ReadValue)` (16/32 동형) | Sync · Reentrant | `T, C2` | `E_OK`, `E_OS_ID`(Area 범위 밖, ext), `E_OS_VALUE`(Address가 Area 밖, ext), `E_OS_CALLEVEL`(ext), `E_OS_ACCESS`(호출 Task/ISR에 권한 없음). 주소 내용 읽기 |
| `WritePeripheral8/16/32` | `StatusType WritePeripheral8(AreaIdType Area, uint8* Address, uint8 WriteValue)` (16/32 동형) | Sync · Reentrant | `T, C2` | 반환 코드 동일. 주소에 값 쓰기 |
| `ModifyPeripheral8/16/32` | `StatusType ModifyPeripheral8(AreaIdType Area, uint8* Address, uint8 Clearmask, uint8 Setmask)` (16/32 동형) | Sync · Reentrant | `T, C2` | 반환 코드 동일. `*Address = ((*Address & Clearmask) &#124; Setmask)` |
| `EnableInterruptSource` | `StatusType EnableInterruptSource(ISRType ISRID, boolean ClearPending)` | Sync · Reentrant | `T, C2` | `E_OK`, `E_OS_ID`(Cat2 ISR ID 아님, ext), `E_OS_CALLEVEL`(ext), `E_OS_ACCESS`(ISR 소유 OS-App 아님), `E_OS_NOFUNC`(이미 enabled, ext, `SWS_Os_00809`). Interrupt controller 레지스터로 enable + `ClearPending=TRUE`면 pending flag clear |
| `DisableInterruptSource` | `StatusType DisableInterruptSource(ISRType ISRID)` | Sync · Reentrant | `T, C2` | 위와 동일; `E_OS_NOFUNC`(이미 disabled, ext, `SWS_Os_00809`). Interrupt source disable |
| `ClearPendingInterrupt` | `StatusType ClearPendingInterrupt(ISRType ISRID)` | Sync · Reentrant | `T, C2` | `E_OK`, `E_OS_ID`, `E_OS_CALLEVEL`, `E_OS_ACCESS`. pending flag만 clear (`SWS_Os_00814`) |

- 대상은 **Category 2 interrupt source**만 (`OsIsrCategory == CATEGORY_2`, `SWS_Os_00808`).
- 오류 감지 시 적절한 StatusType 반환 + ErrorHook 호출 (`SWS_Os_00810`).
- Peripheral API는 `OsPeripheralArea`의 `OsPeripheralAreaStartAddress`~`EndAddress` 범위 안에서만 동작하며 `OsPeripheralAreaAccessingApplication` 권한 검사 (`SWS_Os_00806`). 상세: [`S3_Protection_Trusted_NonTrusted.md`](../01_Concept/S3_Protection_Trusted_NonTrusted.md) §2.1, [`S3_Protection_StackMonitoring.md`](S3_Protection_StackMonitoring.md) §1.

---

### 3.8 IOC · Hook · Callback 요약

#### IOC API (SWS OS 8.5, 8.6.2) — 상세는 [`S4_MultiCore_IOC_Detail.md`](S4_MultiCore_IOC_Detail.md)

| API | Semantic | 반환값 | Reentrancy |
|---|---|---|---|
| `Std_ReturnType IocSend_<IocId>[_<SenderId>](Data IN, [uint16 numberOfBytesIN])` | event (queued) | `IOC_E_OK`, `IOC_E_LIMIT`, `IOC_E_LENGTH` | sender별 생성, 같은 sender의 동시 호출 금지(다른 sender 함수는 병렬 가능) |
| `Std_ReturnType IocWrite_<IocId>[_<SenderId>](Data IN, [uint16 numberOfBytesIN])` | data (last-is-best) | `IOC_E_OK`, `IOC_E_LENGTH` | 동일 |
| `Std_ReturnType IocReceive_<IocId>(Data OUT, [uint16* numberOfBytesOUT])` | event (queued) | `IOC_E_OK`, `IOC_E_NO_DATA`, `IOC_E_LOST_DATA` | receiver별 생성, 같은 receiver 동시 호출 금지 |
| `Std_ReturnType IocRead_<IocId>(Data OUT, [uint16* numberOfBytesOUT])` | data (last-is-best) | `IOC_E_OK` | 동일 |
| `IocSendGroup_<Id>`, `IocWriteGroup_<Id>`, `IocReceiveGroup_<Id>`, `IocReadGroup_<Id>` | group (1:1) | 각 semantic과 동일 | 동일 |
| `Std_ReturnType IocEmptyQueue_<IocId>(void)` | event (queued) | `IOC_E_OK` | **Non reentrant** |

#### Hook prototype (SWS OS 8.7 + OSEK)

| Hook | Prototype | 비고 |
|---|---|---|
| `ProtectionHook` | `ProtectionReturnType ProtectionHook(StatusType Fatalerror)` | SWS OS 8.7.1; Sync · Reentrant; `Os_Externals.h`; **SC2/3/4** (`SWS_Os_00542`). 반환값 5종 |
| `StartupHook_<App>` | `void StartupHook_<App>(void)` | 8.7.2; Sync · Reentrant; `Os_Externals.h`; **SC3/4** (`SWS_Os_00543`); 표준 `StartupHook()` 뒤에 호출 (`SWS_Os_00236`) |
| `ErrorHook_<App>` | `void ErrorHook_<App>(StatusType Error)` | 8.7.3; Sync · Reentrant; **SC3/4** (`SWS_Os_00544`); 일반 `ErrorHook()` 뒤에 호출 (`SWS_Os_00246`) |
| `ShutdownHook_<App>` | `void ShutdownHook_<App>(StatusType Fatalerror)` | 8.7.4; Sync · Reentrant; **SC3/4** (`SWS_Os_00545`); 일반 `ShutdownHook()` 전에 호출 (`SWS_Os_00237`) |
| system hooks (OSEK + 7.12) | `StartupHook(void)`, `ShutdownHook(StatusType Error)`, `ErrorHook(StatusType Error)`, `PreTaskHook(void)`, `PostTaskHook(void)` | SWS OS 7.12, OSEK/ISO 17356-3 |
| Alarm Callback | (OsAlarmCallback으로 설정) | **SC1 전용** (`SWS_Os_00242`); Alarm Callback 문맥에서는 interrupt 서비스 6종만 호출 가능 (Tab.1) |
| IOC pull callback | `void <ReceiverPullCB>(void)` | `OsIocReceiverPullCB` 설정, 수신 코어에서 데이터 수신마다 호출, 수신 OS-App 권한 (`SWS_Os_00757`~`00761`) |

- Hook 호출 순서·시퀀스·권한: [`S5_Scalability_Hook_Functions.md`](S5_Scalability_Hook_Functions.md)
- interrupt/error 처리 문맥의 `ErrorHook` 호출 규칙: [`S3_Protection_ServiceProtection_ErrorHandling.md`](S3_Protection_ServiceProtection_ErrorHandling.md) §3

---

## 4. 공통 규칙

### 4.1 StatusType / ErrorHook

| 구분 | 규칙 |
|---|---|
| **extended status** | `OsStatus = EXTENDED`일 때 `E_OS_ID`, `E_OS_VALUE` 등 상세 오류 코드 검사. SC3/SC4는 강제 (`SWS_Os_00327`), Service Protection은 EXTENDED 필요 (`SWS_Os_00050`) |
| **standard status** | `E_OK`/오류 구분 최소. extended-only 코드는 반환되지 않음 |
| **ErrorHook** | StatusType 반환 서비스의 오류 시 system ErrorHook → (오류 OS-App의) app ErrorHook 순. **StatusType 없는 void 서비스는 원칙적으로 ErrorHook 미호출**, 예외: `ActivateTaskAsyn`/`SetEventAsyn`은 (global) ErrorHook만 호출 (`SWS_Os_00367`, `00816`, `00817`) |
| **비동기 실패** | Alarm/ScheduleTable expiry action(예: Task activation `E_OS_LIMIT`) 실패는 `SetRelAlarm`/`StartScheduleTable*` 반환값이 아니라 **ErrorHook**으로 통지 (`SWS_Os_00321`, [`S2_Timing_Alarm_vs_ScheduleTable.md`](S2_Timing_Alarm_vs_ScheduleTable.md) §1.1) |
| **오류 코드 전체 표** | [`S3_Protection_ServiceProtection_ErrorHandling.md`](S3_Protection_ServiceProtection_ErrorHandling.md) §2 |

### 4.2 잘못된 문맥 / 정의되지 않은 동작

| 규칙 | 내용 | 근거 |
|---|---|---|
| 문맥 위반 | 서비스를 수행하지 않고 `E_OS_CALLEVEL` 또는 invalid value 반환 (Cat1 ISR 내부는 예외) | `SWS_Os_00088` |
| `C` 표시 | extended status에서만 `E_OS_CALLEVEL`로 검사 (`TerminateTask`/`ChainTask`/`Schedule`/`ClearEvent`/`WaitEvent`를 Cat2 ISR에서 호출) | Tab.1 note |
| 대응 없는 enable/resume | 아무 동작도 하지 않음 | `SWS_Os_00092` |
| 인터럽트 금지 상태에서 OS 서비스 | 무시 + `E_OS_DISABLEDINT` | `SWS_Os_00093` |
| Cat2 ISR 원복 누락 | OS가 원복 + ErrorHook `E_OS_DISABLEDINT` / `E_OS_RESOURCE` | `SWS_Os_00368`, `00369` |
| Task가 `TerminateTask`/`ChainTask` 없이 반환 | OS가 종료, Resource 해제, 인터럽트 원복 + ErrorHook `E_OS_MISSINGEND` | `SWS_Os_00052`, `00069`, `00070`, `00239` |

### 4.3 Cross-core / Spinlock / Resource 관련 공통 규칙

| 규칙 | 내용 | 근거 |
|---|---|---|
| Cross-core 가능 | `ActivateTask`, `ChainTask`, `SetEvent`, `GetTaskState`, `GetApplicationState`, `TerminateApplication`, Alarm/ScheduleTable 조작 계열 등 | [`S4_MultiCore_Core_and_Partition.md`](../01_Concept/S4_MultiCore_Core_and_Partition.md) §3.4 |
| Cross-core 불가 | Counter 조회/증가, `CallTrustedFunction`(`E_OS_ACCESS`), Resource, interrupt 제어(로컬 코어만) 등 → extended에서 `E_OS_CORE` (`CallTrustedFunction`만 `E_OS_ACCESS`) | `SWS_Os_00589`, `00623` |
| Spinlock 보유 중 | `WaitEvent`/`Schedule`/`TerminateTask`/`ChainTask` → `E_OS_SPINLOCK` | `SWS_Os_00622`, `00624`, `00612` |
| Spinlock/Resource 해제 순서 | strict LIFO. 위반 시 `E_OS_NOFUNC` (`SWS_Os_00801`). 같은 코어 Spinlock 점유 시도 → 오류 | [`S1_Core_Resource_PriorityCeiling.md`](S1_Core_Resource_PriorityCeiling.md) §4 |
| `StartCore` after StartOS | `E_OS_ACCESS` (extended, `SWS_Os_00606`) | [`S5_Scalability_Hook_Functions.md`](S5_Scalability_Hook_Functions.md) §2 |
| `ShutdownOS` non-trusted | 호출 무시 (`SWS_Os_00054`) | [`S3_Protection_Trusted_NonTrusted.md`](../01_Concept/S3_Protection_Trusted_NonTrusted.md) §2.2 |

### 4.4 Scalability Class별 API 가용성 요약

| SC | 사용 가능한 주요 API |
|---|---|
| **SC1** | OSEK base, `IncrementCounter`/`GetCounterValue`/`GetElapsedValue`, ScheduleTable 기본(`StartRel/Abs`, `Stop`, `Next`, `GetStatus`), `GetISRID`, `ActivateTaskAsyn`/`SetEventAsyn`(OS-Application 지원 시스템) |
| **SC2 / SC4** | SC1 + ScheduleTable explicit sync (`StartScheduleTableSynchron`, `SyncScheduleTable`, `SetScheduleTableAsync`), ProtectionHook |
| **SC3 / SC4** | SC1 + OS-Application/Protection 계열: `GetApplicationID`, `GetCurrentApplicationID`, `CallTrustedFunction`, `Check*`, `TerminateApplication`, `AllowAccess`, `GetApplicationState`, app-specific hooks(`StartupHook_<App>`, `ErrorHook_<App>`, `ShutdownHook_<App>`) · Peripheral/Interrupt source API(protection 연계) |
| **Multi-Core** | `GetCoreID`, `GetNumberOfActivatedCores`, `StartCore`, `StartNonAutosarCore`, `ShutdownAllCores`, Spinlock API, IOC + cross-core 규칙. OS-Application은 SC1/SC2에서도 필수 (`SWS_Os_00764`) |

> 정확한 SC별 표는 SWS OS 7.11.2 / 각 API의 Availability 요구사항 참조. (`SWS_Os_00514`, `00800`, `00525`~`00527`, `00542`~`00545` 등)

---

## 5. 빠른 참고 — 목적별 API

| 목적 | API / 설정 | 관련 노트 |
|---|---|---|
| 주기 Task 활성화 | Alarm(`SetRelAlarm`, `cycle`) 또는 ScheduleTable | [`S2_Timing_Alarm_vs_ScheduleTable.md`](S2_Timing_Alarm_vs_ScheduleTable.md) |
| Task 간 동기화(대기/해제) | Extended Task + `WaitEvent`/`SetEvent`/`ClearEvent`/`GetEvent` | §3.1 |
| 같은 코어 상호배제 | `GetResource`/`ReleaseResource` (PCP) | [`S1_Core_Resource_PriorityCeiling.md`](S1_Core_Resource_PriorityCeiling.md) |
| 코어 간 상호배제 | `GetSpinlock`/`ReleaseSpinlock`/`TryToGetSpinlock` | [`S1_Core_Resource_PriorityCeiling.md`](S1_Core_Resource_PriorityCeiling.md) §7 |
| Critical section (RTE/BSW) | `Rte_Enter/Exit`, `SchM_Enter/Exit` → OS primitive | [`Sx_연계_ExclusiveArea_SchM.md`](Sx_연계_ExclusiveArea_SchM.md) |
| 다른 OS-Application과 통신 | IOC (`IocSend/Write/Receive/Read…`) | [`S4_MultiCore_IOC_Detail.md`](S4_MultiCore_IOC_Detail.md) |
| OS-Application 종료/재시작 | `TerminateApplication`, `AllowAccess`, `GetApplicationState`, ProtectionHook | [`S3_Protection_FaultContainment.md`](S3_Protection_FaultContainment.md), [`S3_Protection_ServiceProtection_ErrorHandling.md`](S3_Protection_ServiceProtection_ErrorHandling.md) §4 |
| 다른 OS-App의 trusted 서비스 호출 | `CallTrustedFunction` | [`S3_Protection_Trusted_NonTrusted.md`](../01_Concept/S3_Protection_Trusted_NonTrusted.md) §3 |
| Peripheral 접근 | `Read/Write/ModifyPeripheralX` | [`S3_Protection_Trusted_NonTrusted.md`](../01_Concept/S3_Protection_Trusted_NonTrusted.md) §2.1 |
| Cat2 interrupt source 제어 | `Enable/DisableInterruptSource`, `ClearPendingInterrupt` | §3.7 |
| 오류 처리 | ErrorHook(서비스 오류), ProtectionHook(보호 fault) | [`S3_Protection_ServiceProtection_ErrorHandling.md`](S3_Protection_ServiceProtection_ErrorHandling.md) |

---

## 6. 체크 질문

1. Cat1 ISR에서 호출할 수 있는 OS 서비스는 몇 가지이며 무엇인가?
2. `TerminateTask`, `ChainTask`, `Schedule`을 Cat2 ISR에서 호출하면 언제 검사되는가? (표의 C 의미)
3. ProtectionHook과 Alarm Callback에서 각각 호출 가능한 API의 공통점/차이는?
4. ErrorHook에서 호출할 수 있는 API와 호출할 수 없는 API를 구분하라.
5. `GetApplicationID()`와 `GetCurrentApplicationID()`의 차이와 각각의 가용 SC는?
6. `GetTaskID()`가 ProtectionHook에서 허용되는 이유와, `GetTaskState()`가 ProtectionHook에서 불가한 점은?
7. `CallTrustedFunction()`이 다른 코어의 OS-Application을 대상으로 하면 어떤 오류인가?
8. `TerminateApplication()`을 ErrorHook에서 호출할 때의 제약은?
9. `GetSpinlock`의 extended status 오류 코드 4가지를 설명하라.
10. `ActivateTaskAsyn`/`SetEventAsyn`은 왜 StatusType을 반환하지 않으며 오류는 어디로 보고되나?
11. `GetElapsedValue()`의 `Value` 파라미터는 in/out으로 각각 무엇을 의미하고, 어떤 알려진 한계가 있나?
12. `EnableInterruptSource()`가 이미 enable된 source에 호출되면 어떤 값이 반환되나? (extended)
13. Schedule Table API 반환값에 `E_OS_LIMIT`이 없는 이유와, 실제 activation 한도 초과는 어디로 보고되나?
14. SC1~SC4 및 Multi-Core에서 각각 사용할 수 없는/추가되는 대표 API를 분류하라.

---

## 7. 관련 스펙 / 문서

- SWS OS **Ch8** (p128~193): 8.1~8.3 constants/types, 8.4 Function definitions, 8.5 IOC, 8.6 Expected Interfaces, 8.7 Hook functions
- SWS OS **7.7.3.2** Tab.1 Allowed Calling Context for OS Service Calls (p71~72), **7.7.3** Service Protection (p70~76)
- SWS OS **7.9** Multi-Core (p82~108), **7.10** IOC (p108~116), **7.11** Scalability (p116~118), **7.12** Hooks (p119~120)
- OSEK/VDX OS (ISO 17356-3): OSEK 기반 API 프로토타입/의미 (`SWS_Os_00001` backward compatibility)
- 로컬 노트:
  - [`S1_Core_OSEK_vs_AUTOSAR_OS.md`](S1_Core_OSEK_vs_AUTOSAR_OS.md) — Ch8에 없는 API/확장 API 구분
  - [`S3_Protection_ServiceProtection_ErrorHandling.md`](S3_Protection_ServiceProtection_ErrorHandling.md) — `E_OS_*`, ErrorHook/ProtectionHook
  - [`S4_MultiCore_Core_and_Partition.md`](../01_Concept/S4_MultiCore_Core_and_Partition.md) §3 — cross-core 규칙
  - [`S5_Scalability_Hook_Functions.md`](S5_Scalability_Hook_Functions.md) · [`S4_MultiCore_IOC_Detail.md`](S4_MultiCore_IOC_Detail.md) · [`S2_Timing_Alarm_vs_ScheduleTable.md`](S2_Timing_Alarm_vs_ScheduleTable.md) · [`S1_Core_Resource_PriorityCeiling.md`](S1_Core_Resource_PriorityCeiling.md) · [`Sx_연계_ExclusiveArea_SchM.md`](Sx_연계_ExclusiveArea_SchM.md)
  - [`99_Cheatsheet/README.md`](../99_Cheatsheet/README.md) §8 (API 그룹) · [`03_OS_Spec/README.md`](../03_OS_Spec/README.md) §8 (API 지도)
- [SWS OS PDF](../../../SWS/OS_RTE/AUTOSAR_SWS_OS.pdf) · [OS 요구사항 요약 xlsx](../03_OS_Spec/AUTOSAR_SWS_OS_Summary.xlsx)
