# 03_OS_Spec — SWS OS 읽기 지도

> 원본: [`AUTOSAR_SWS_OS.pdf`](AUTOSAR_SWS_OS.pdf) (R4.4, 276p)
> 요구사항/설정 요약: [`AUTOSAR_SWS_OS_Summary.xlsx`](AUTOSAR_SWS_OS_Summary.xlsx)
> 문서 ID 034

---

## 1. 챕터 지도

| 장 | 페이지 | 내용 | 우선순위 |
|---|---|---|---|
| 1 | p12 | 개요: static, priority-based, protection | ★★★ |
| 2 | p13~17 | 용어 (counter, schedule table, OS-Application, timing) | ★★★ |
| 4 | p20~24 | 제약 (OSEK, RTE, multi-core, HW) | ★★★ |
| 5 | p25 | 의존성 (IOC, global time) | ★★ |
| **7.1** | **p36~39** | **Core OS / OSEK restrictions** | ★★★ |
| **7.2** | **p39** | **Software Free Running Timer** | ★★ |
| **7.3** | **p40~46** | **Schedule Tables (구조/상태/제어)** | ★★★ |
| **7.4** | **p47~56** | **Schedule Table Synchronization** | ★★★ |
| 7.5 | p56 | Stack Monitoring | ★★ |
| **7.6** | **p57~60** | **OS-Application** | ★★★ |
| **7.7** | **p61~77** | **Protection (memory/timing/service)** | ★★★ |
| **7.8** | **p78~81** | **Protection Error Handling** | ★★★ |
| **7.9** | **p82~108** | **Multi-Core** | ★★★ |
| **7.10** | **p108~116** | **IOC** | ★★★ |
| 7.11 | p116~118 | Scalability Class 1~4 | ★★★ |
| 7.12 | p119~120 | Hook Functions | ★★ |
| 7.13 | p120~121 | Hardware peripheral access | ★★ |
| 7.14 | p121~123 | Interrupt source API | ★★ |
| 7.15 | p123 | Error classification | ★ |
| 7.16 | p124~127 | ARTI (draft) | ★ |
| **8** | **p128~193** | **API specification** | ★★★ |
| 9 | p194~201 | Sequence diagrams | ★★ |
| **10** | **p202~261** | **Configuration Specification** | ★★★ |
| 11 | p262~264 | Generation of the OS | ★★ |
| 12 | p265~273 | Application Notes | ★★ |
| 13~14 | p274~275 | Service ports / memory protection outlook | ★ |

---

## 2. 먼저 읽을 순서

```text
1 → 2 → 4 → 7.1
  → 7.6 OS-Application
  → 7.7 Protection
  → 7.8 Protection Error Handling
  → 7.2 Counter
  → 7.3 Schedule Table
  → 7.4 Synchronization
  → 7.9 Multi-Core
  → 7.10 IOC
  → 7.11 Scalability
  → 7.12 Hook
  → 8 API
  → 10 Configuration
  → 11 Generation
```

> 7.6~7.8(OS-Application/보호)을 7.3~7.4(Schedule Table)보다 먼저 읽으면,
> "누가 어떤 자원을 소유하는가"가 명확해집니다. 단, OSEK core(7.1)는 반드시 먼저.

---

## 3. Core OS 요약

### 3.1 Task

| 구분 | Basic Task | Extended Task |
|---|---|---|
| block 가능? | 불가 | `WaitEvent()` 가능 |
| Event | 사용 불가 | 사용 가능 |
| 전형적 매핑 | Cat1 runnable, BSW main function | Cat2 runnable, 복잡한 시퀀스 |
| 종료 | `TerminateTask()` | `TerminateTask()` / event wait |

Task 상태:
```text
SUSPENDED --ActivateTask--> READY --dispatch--> RUNNING
RUNNING --TerminateTask--> SUSPENDED
RUNNING --WaitEvent--> WAITING --SetEvent--> READY
RUNNING --preempt--> READY --dispatch--> RUNNING
```

### 3.2 ISR

| 구분 | Category 1 | Category 2 |
|---|---|---|
| OS 개입 | 없음 (bypass) | OS wrapper (종료 시 OS 재진입 → Task dispatch) |
| 보호 대상 | 아님 (handler는 trusted여야 함) | memory/timing/service protection |
| OS API | enable/disable all interrupts만 | 대부분의 OS API (일부 illegal) |
| 설정/vector | target/compiler 의존 | OS generator가 vector table·wrapper 생성 |
| Latency | 낮음 | 높음 |
| 사용 사례 | 제한적 (도착률/latency/jitter) | 일반 peripheral interrupt (선호) |

> Category 1 ISR을 쓰면 protection이 불가능하고 handler 자체가 trusted여야 하므로,
> 보호가 필요한 시스템에서는 Category 1을 피하는 것이 원칙이다.
> Interrupt 흐름·모듈별 설정 책임·critical section 상세는
> [`../01_Concept/README.md`](../01_Concept/README.md) §4와
> [`../06_Diagrams/S1_Core_interrupt_flow.md`](../06_Diagrams/S1_Core_interrupt_flow.md) 참고.

### 3.3 Resource / Event / Alarm / Counter

- **Resource**: 같은 코어 내 task/ISR 간 mutual exclusion. priority ceiling protocol.
- **Event**: Extended Task에만. `SetEvent`, `WaitEvent`, `ClearEvent`, `GetEvent`.
- **Counter**: hardware/software tick source. `OsCounterMaxAllowedValue`, `OsCounterMinCycle`,
  `OsCounterTicksPerBase`.
- **Alarm**: counter 만료 시 action. `ActivateTask`, `SetEvent`, `Callback`, `IncrementCounter`.
  - relative: `SetRelAlarm(Alarm, increment, cycle)`
  - absolute: `SetAbsAlarm(Alarm, start, cycle)`
- **Software counter**: `IncrementCounter()`로 tick. hardware counter 부족 시 cascade.

---

## 4. Schedule Table

### 4.1 구조

- **Expiry Point**: offset + task activation set + event setting set.
- **Duration**: schedule table modulus (ticks).
- **Initial Offset**: 첫 expiry point offset.
- **Final Delay**: final expiry point ~ logical end.
- **Delay**: 인접 expiry point 사이 tick 수.

### 4.2 상태

| 상태 | 의미 |
|---|---|
| `SCHEDULETABLE_STOPPED` | 처리되지 않음 |
| `SCHEDULETABLE_RUNNING` | expiry point 처리 중 |
| `SCHEDULETABLE_NEXT` | 현재 table 종료 후 전환 대기 |
| `SCHEDULETABLE_WAITING` | explicit sync에서 sync count 대기 |
| `SCHEDULETABLE_RUNNING_AND_SYNCHRONOUS` | 동기화 완료 상태 |

### 4.3 API

| API | 역할 |
|---|---|
| `StartScheduleTableAbs(Tbl, Start)` | absolute counter value에서 시작 |
| `StartScheduleTableRel(Tbl, Offset)` | now 기준 상대 시작 |
| `StopScheduleTable(Tbl)` | 즉시 중지 |
| `NextScheduleTable(Cur, Next)` | 현재 종료 후 다음 table로 |
| `GetScheduleTableStatus(Tbl, &Status)` | 상태 조회 |
| `StartScheduleTableSynchron(Tbl)` | explicit sync, sync count 전까지 WAITING |
| `SyncScheduleTable(Tbl, Value)` | sync counter 값 제공 |
| `SetScheduleTableAsync(Tbl)` | explicit sync 중단 |

### 4.4 Synchronization

- **Implicit**: schedule table의 drive counter가 곧 sync counter.
  - duration = `OsCounterMaxAllowedValue + 1`
  - absolute start만 허용 (`StartScheduleTableAbs`)
- **Explicit**: drive counter와 별도 sync counter.
  - duration = sync counter modulus
  - 같은 tick resolution
  - `StartScheduleTableSynchron` + `SyncScheduleTable`
  - `OsScheduleTableMaxShorten` / `MaxLengthen` / precision으로 drift 보정

---

## 5. OS-Application / Protection

### 5.1 OS-Application

- Task, ISR, Alarm, Counter, ScheduleTable, Hook, TrustedFunction의 묶음.
- **Partition(EcuC `EcucPartition`)의 OS 표현** — `OsAppEcucPartitionRef`로 연결. 상세: [`Core & Partition`](../01_Concept/S4_MultiCore_Core_and_Partition.md)
- 상태: `APPLICATION_ACCESSIBLE`, `APPLICATION_RESTARTING`, `APPLICATION_TERMINATED`.
- Trusted: privileged mode, 보호 우회 가능. Non-trusted: non-privileged, 보호 적용.
  → Trusted/Non-trusted 비교·`CallTrustedFunction`·RTE Trusted Partition: [`S3_Protection_Trusted_NonTrusted.md`](../01_Concept/S3_Protection_Trusted_NonTrusted.md)
- `TerminateApplication()`, `AllowAccess()`, `GetApplicationState()`, `OsRestartTask`.

### 5.2 Protection 3종

| 종류 | 대상 | 핵심 파라미터 | 오류 |
|---|---|---|---|
| Memory | data/code/stack/peripheral | MPU, `OsTrustedApplicationWithProtection` | `E_OS_PROTECTION_MEMORY` |
| Timing | execution/lock/arrival | `OsTaskExecutionBudget`, `OsTaskTimeFrame`, `OsTaskResourceLockBudget`, `OsIsr...` | `E_OS_PROTECTION_TIME`, `E_OS_PROTECTION_ARRIVAL`, `E_OS_PROTECTION_LOCKED` |
| Service | API context/parameter/object | extended status, access rights | `E_OS_ACCESS`, `E_OS_ID`, `E_OS_VALUE`, `E_OS_ILLEGAL_ADDRESS`, `E_OS_CORE` |

### 5.3 ProtectionHook

| 반환값 | 동작 |
|---|---|
| `PRO_IGNORE` | 무시하고 계속 (arrival error에서만 허용) |
| `PRO_TERMINATETASKISR` | fault task/ISR 강제 종료 |
| `PRO_TERMINATEAPPL` | fault OS-Application 종료 |
| `PRO_TERMINATEAPPL_RESTART` | 종료 후 restart |
| `PRO_SHUTDOWN` | `ShutdownOS()` |

> ProtectionHook이 없으면 protection error는 `ShutdownOS()`로 이어진다.

---

## 6. Multi-Core / IOC

### 6.1 Multi-Core

- master core가 slave core를 `StartCore()`로 활성화.
- 모든 AUTOSAR core는 `StartOS()`를 호출해야 하며, StartOS는 **2번 동기화**한다.
  1. global StartupHook 전
  2. OS-Application별 StartupHook 후, 스케줄링 시작 전
- 코어별 독립 스케줄. 같은 우선순위라도 코어 간 실행 순서는 보장되지 않는다.
- OS-Application이 **locatable entity**이며 하나의 코어에 바인딩된다.
- `ShutdownAllCores()` = 동기화 종료, `ShutdownOS()` = 해당 코어만 종료.
- spinlock: `GetSpinlock`, `ReleaseSpinlock`, `TryToGetSpinlock`.
- cross-core 제약·partition restart·경계별 통신 상세: [`Core & Partition`](../01_Concept/S4_MultiCore_Core_and_Partition.md)

### 6.2 IOC

- OS-Application 경계(코어/메모리 파티션)를 넘는 통신.
- **Sender/Receiver만** 지원. Client/Server는 RTE가 S/R로 변환.
- 1:1, N:1, N:M(unqueued) 지원.
- queued / unqueued, queue length 설정.
- receiver notification callback (ISR/trap 또는 RTE notification).
- RTE generator가 IOC configuration description을 만들고, OS generator가 `Ioc.h`/IOC 코드를 생성.
- `IocSend_<Id>`, `IocReceive_<Id>` 형태의 data-specific API.
- IOC는 non-reentrant. 같은 API를 동시에 호출하면 안 된다.

---

## 7. Scalability / Hook / 기타

### 7.1 SC1~SC4

| 기능 | SC1 | SC2 | SC3 | SC4 |
|---|---|---|---|---|
| OSEK OS / Counter / SWFRT / ScheduleTable / S3_Protection_StackMonitoring | O | O | O | O |
| ProtectionHook | - | O | O | O |
| Timing Protection | - | O | - | O |
| Global time sync | - | O | - | O |
| Memory Protection | - | - | O | O |
| OS-Application / Service Protection / TrustedFunction | - | - | O | O |

### 7.2 Hook

| Hook | 시점 | 범위 |
|---|---|---|
| `StartupHook` | StartOS 후, 스케줄링 전 | system / OS-Application |
| `ShutdownHook` | ShutdownOS 시 | system / OS-Application |
| `ErrorHook` | OS service error | system / OS-Application |
| `PreTaskHook` | task 시작 전 | system |
| `PostTaskHook` | task 종료 후 | system |
| `ProtectionHook` | protection error | system |

### 7.3 Peripheral access

- Non-trusted OS-Application은 privileged peripheral register에 직접 접근할 수 없다.
- OS가 `ReadPeripheral8/16/32`, `WritePeripheral8/16/32`, `ModifyPeripheral8/16/32` API 제공.
- `OsPeripheralAreaStartAddress`, `OsPeripheralAreaEndAddress`, `OsPeripheralAreaAccessingApplication`로 권한 설정.

---

## 8. API 지도 (Ch8)

| 그룹 | 대표 API | 페이지 |
|---|---|---|
| Task | `ActivateTask`, `TerminateTask`, `ChainTask`, `Schedule`, `GetTaskID`, `GetTaskState` | p134~173 |
| Event | `SetEvent`, `ClearEvent`, `GetEvent`, `WaitEvent` | p134~173 |
| Resource | `GetResource`, `ReleaseResource` | p134~173 |
| Alarm | `SetRelAlarm`, `SetAbsAlarm`, `CancelAlarm`, `GetAlarm`, `GetAlarmBase` | p134~173 |
| Counter | `GetCounterValue`, `GetElapsedValue`, `IncrementCounter` | p134~173 |
| ScheduleTable | `StartScheduleTableAbs/Rel/Synchron`, `StopScheduleTable`, `NextScheduleTable`, `SyncScheduleTable`, `GetScheduleTableStatus` | p134~173 |
| Application | `GetApplicationID`, `GetCurrentApplicationID`, `TerminateApplication`, `AllowAccess`, `GetApplicationState` | p134~173 |
| Protection | `CallTrustedFunction`, `CheckObjectAccess`, `CheckObjectOwnership` | p134~173 |
| Multi-Core | `StartCore`, `StartNonAutosarCore`, `GetCoreID`, `GetNumberOfActivatedCores`, `ShutdownAllCores` | p134~173 |
| Spinlock | `GetSpinlock`, `ReleaseSpinlock`, `TryToGetSpinlock` | p134~173 |
| IOC | `IocSend_<Id>`, `IocReceive_<Id>` (generated) | p173~186 |
| Hook | `StartupHook`, `ShutdownHook`, `ErrorHook`, `ProtectionHook`, `PreTaskHook`, `PostTaskHook` | p188~190 |
| Peripheral | `ReadPeripheralX`, `WritePeripheralX`, `ModifyPeripheralX` | p120~121 |

> 정확한 signature/return value는 Ch8 표를 직접 확인한다. 표에는 calling context 제약도 함께 있다.
> **호출 문맥 매트릭스·API별 상세(Prototype, S/A, Reentrancy, 반환값)**: [`../05_Notes/S6_API_OS_API_Reference.md`](../05_Notes/S6_API_OS_API_Reference.md)

---

## 9. 설정 컨테이너 지도 (Ch10)

| 컨테이너 | 역할 |
|---|---|
| `Os` | 모듈 루트 |
| `OsOS` | `OsNumberOfCores`, `OsScalabilityClass`, `OsS3_Protection_StackMonitoring`, `OsStatus`, hook, `OsUseResScheduler` |
| `OsTask` | priority, schedule, activation, autostart, event/resource ref, timing protection |
| `OsIsr` | category, priority, vector, resource ref, timing protection |
| `OsCounter` | max allowed value, min cycle, ticks per base, type, seconds per tick |
| `OsAlarm` | counter ref, action(activate/set event/callback/increment), autostart |
| `OsScheduleTable` | counter ref, duration, repeating, expiry point, autostart, sync |
| `OsApplication` | `OsTrusted`, `OsApplicationCoreRef`(코어 바인딩), `OsAppEcucPartitionRef`(구현하는 `EcucPartition`), hooks, `OsRestartTask`, accessing application, `OsApplicationTrustedFunction` |
| `OsResource` | property, linked resource, accessing application |
| `OsSpinlock` | `OsSpinlockSuccessor`, `OsSpinlockAccessingApplication`, `OsSpinlockLockMethod` |
| `OsEvent` | event mask |
| `OsIoc` | IOC communication, queue, data property |
| `OsPeripheralArea` | start/end address, accessing application |

---

## 10. 이 챕터에서 답할 것

- [ ] OSEK core와 AUTOSAR 확장의 차이
- [ ] Basic/Extended Task, Cat1/Cat2 ISR
- [ ] Schedule Table 구조/상태/API
- [ ] Implicit/Explicit synchronization
- [ ] OS-Application 상태/권한
- [ ] Trusted / Non-trusted 비교 + TrustedFunction
- [ ] Memory/Timing/Service protection
- [ ] ProtectionHook 반환값
- [ ] Multi-core 기동/종료/spinlock
- [ ] Core / OS-Application / Partition 관계와 cross-core 제약
- [ ] IOC 생성/통신 semantic
- [ ] SC1~SC4
- [ ] Hook 6종
- [ ] API/설정 컨테이너

---

## 11. 연결 문서

- 개념: [`../01_Concept/README.md`](../01_Concept/README.md)
- 개념 심화: [`../01_Concept/S4_MultiCore_Core_and_Partition.md`](../01_Concept/S4_MultiCore_Core_and_Partition.md)
- **OS Entity 목록**: [`../01_Concept/S1_Core_OS_Entities.md`](../01_Concept/S1_Core_OS_Entities.md)
- **Trusted / Non-trusted**: [`../01_Concept/S3_Protection_Trusted_NonTrusted.md`](../01_Concept/S3_Protection_Trusted_NonTrusted.md)
- 요구사항: [`../02_Requirements/README.md`](../02_Requirements/README.md)
- 다이어그램: [`../06_Diagrams/README.md`](../06_Diagrams/README.md)
- 치트시트: [`../99_Cheatsheet/README.md`](../99_Cheatsheet/README.md)
- **심화 노트 인덱스**: [`../05_Notes/README.md`](../05_Notes/README.md) — Sx_연계_ExclusiveArea_SchM, S1_Core_Resource_PriorityCeiling, S3_Protection_TimingProtection, S3_Protection_ServiceProtection_ErrorHandling, S3_Protection_StackMonitoring, S5_Scalability_Hook_Functions, S6_API_OS_Generation_Consistency, S1_Core_OSEK_vs_AUTOSAR_OS, S4_MultiCore_IOC_Detail, Sx_연계_OSAL_RTE_Interaction
