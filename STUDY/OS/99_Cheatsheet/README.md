# OS 치트시트

> 공부하면서 계속 갱신하는 요약본. (근거: AUTOSAR CP R4.4 SRS / SWS / EXP)
> 상세: [`../00_ROADMAP.md`](../00_ROADMAP.md) · [`../03_OS_Spec/README.md`](../03_OS_Spec/README.md)

---

## 1. 핵심 용어

| 용어 | 의미 |
|---|---|
| OSEK OS | ISO 17356-3 기반의 정적 RTOS. AUTOSAR OS의 기반 |
| Basic Task | 스스로 block 불가, event 사용 불가 |
| Extended Task | `WaitEvent()`로 block 가능 |
| Category 1 ISR | OS를 거치지 않는 ISR. 보호/타이밍 대상 아님 |
| Category 2 ISR | OS가 관리하는 ISR |
| Counter | tick source (hardware/software) |
| Alarm | counter 만료 시 action |
| Schedule Table | 정적 expiry point 집합 |
| Expiry Point | task activation/event setting 시점 |
| OS-Application | OS object 묶음, fault containment 단위. **Partition의 OS 표현** |
| Partition | ECU를 나눈 기능/격리 단위 (`EcucPartition`). OS에서는 OS-Application으로 구현 (1:1) |
| Core | OS가 제어하는 실행 코어. logical `CoreId` (`OS_CORE_ID_<n>`), `OsNumberOfCores` |
| Locatable entity | 한 코어에만 완전히 위치해야 하는 객체. R4.4 Multi-Core에서는 OS-Application |
| Trusted / Non-trusted | privileged / non-privileged 실행 권한 |
| IOC | Inter-OS-Application Communicator |
| Spinlock | 코어 간 mutual exclusion |
| Scalability Class | SC1~SC4 기능 묶음 |
| ProtectionHook | protection error 시 호출되는 hook |
| ARTI | 디버깅/트레이싱 hook (draft) |

---

## 2. Task / ISR

| 항목 | Basic Task | Extended Task |
|---|---|---|
| WaitEvent | 불가 | 가능 |
| 상태 | SUSPENDED/READY/RUNNING | +WAITING |
| 전형 | Cat1 runnable, BSW main | Cat2 runnable |

| 항목 | Cat1 ISR | Cat2 ISR |
|---|---|---|
| OS 개입 | 없음 (bypass) | OS wrapper |
| OS 상호작용 | enable/disable all interrupts만 | 대부분의 OS call (일부 illegal) |
| Latency | **낮음** (장점) | 높음 |
| OS 지원 | 없음 (target/compiler 의존) | `ISR(name)` macro, vector·제어 코드 OS 생성 (장점) |
| Interrupt logic 제어 | target 의존 | OS |
| 다른 thread와 보호 | 전체 interrupt 차단 (TASK 쪽) | OS RESOURCE / interrupt disable |
| 보호 | 불가 → **trusted 필수** | memory/timing/service |
| Runtime 비용 | 낮음 | wrapper 비용↑, OS RAM/ROM 사용↑ |
| 사용 | 제한적 (도착률/latency/jitter) | **기본/선호** (일반 peripheral) |

### Interrupt 처리 흐름 (EXP Interrupt Handling Ch6)

- **Cat1**: Device IRQ → Interrupt Logic → CPU(state save) → vector → `Interrupt Frame Entry`(`__interrupt` 등)
  → user handler(처리 + dismiss) → `Interrupt Frame Exit`(register 복원 + RETI) → CPU state 복원
- **Cat2**: Device IRQ → Interrupt Logic → CPU → vector → **OS preamble/wrapper** → `ISR(name)` user code
  (처리 + dismiss, OS call 가능) → **OS 재진입 (Task activation 확인 → Task Dispatch)** → OS exit 코드(RETI) → 복원
- Cat2 ISR 종료 시 더 높은 우선순위 Task가 READY면 그 시점에 dispatch된다.

### Interrupt 설정 책임 (EXP Ch4 / Ch7)

| 모듈 | 책임 |
|---|---|
| OS | vector, priority, category, name / vector table·Cat2 wrapper·interrupt logic 코드 생성 |
| BSW Scheduler (RTE) | critical section enter/exit 코드, 참조 TASK/ISR/RESOURCE 정보 |
| Device driver | handler C 코드 직접 작성 (name·category가 OS 설정과 일치), device interrupt 설정 |

### Cat1 사용 원칙 / Critical section (EXP Ch7.3 / Ch8)

- Cat1은 **예외적**: 도착률↑(Cat2 wrapper overhead), Cat2로 부족한 latency, 낮은 jitter.
- Cat1 handler는 driver 안에 두고 **최대한 빨리 decouple** (driver 바로 위 interface에서 buffer).
- Cat1 handler / 전체 interrupt 차단 코드는 **trusted** (timing protection 불가, monitoring timer도 막힘).
- Cat1↔TASK 보호: TASK 쪽 `SuspendAllInterrupts`/`ResumeAllInterrupts`
- Cat2↔TASK/ISR 보호: OS RESOURCE (같은 우선순위 Cat2끼리는 불필요)
- BSW Scheduler: suspend/resume all interrupts(단순·blocking↑) vs RESOURCE(정보 필요·high-prio 시간↓)

```text
SUSPENDED --ActivateTask--> READY --dispatch--> RUNNING
RUNNING --TerminateTask--> SUSPENDED
RUNNING --WaitEvent--> WAITING --SetEvent--> READY
RUNNING --preempt--> READY
```

---

## 3. Counter / Alarm / Schedule Table

### Counter

| 파라미터 | 의미 |
|---|---|
| `OsCounterMaxAllowedValue` | counter modulus - 1 |
| `OsCounterMinCycle` | alarm/schedule table 최소 cycle |
| `OsCounterTicksPerBase` | base 당 tick |
| `OsCounterType` | HARDWARE / SOFTWARE |
| `OsCounterSecondsPerTick` | tick당 시간 |

### Alarm action

- `ActivateTask`
- `SetEvent`
- `Callback`
- `IncrementCounter`

`SetRelAlarm(Alarm, increment, cycle)` / `SetAbsAlarm(Alarm, start, cycle)`.

### Schedule Table

| 상태 | 의미 |
|---|---|
| `STOPPED` | 미동작 |
| `RUNNING` | 처리 중 |
| `NEXT` | 현재 table 종료 후 전환 |
| `WAITING` | explicit sync count 대기 |
| `RUNNING_AND_SYNCHRONOUS` | 동기화 완료 |

| API | 역할 |
|---|---|
| `StartScheduleTableAbs/Rel` | 시작 |
| `StopScheduleTable` | 중지 |
| `NextScheduleTable` | 전환 |
| `GetScheduleTableStatus` | 상태 |
| `StartScheduleTableSynchron` | explicit sync 시작 |
| `SyncScheduleTable` | sync count 제공 |
| `SetScheduleTableAsync` | sync 중단 |

---

## 4. OS-Application / Protection

| 상태 | 의미 |
|---|---|
| `APPLICATION_ACCESSIBLE` | 접근 가능 |
| `APPLICATION_RESTARTING` | restart 중 |
| `APPLICATION_TERMINATED` | 종료 |

| 보호 | 대상 | 오류 |
|---|---|---|
| Memory | data/code/stack/peripheral | `E_OS_PROTECTION_MEMORY` |
| Timing | execution/lock/arrival | `E_OS_PROTECTION_TIME`, `ARRIVAL`, `LOCKED` |
| Service | API context/param/object | `E_OS_ACCESS`, `E_OS_ID`, `E_OS_VALUE`, `E_OS_ILLEGAL_ADDRESS`, `E_OS_CORE` |

| ProtectionHook 반환 | 동작 |
|---|---|
| `PRO_IGNORE` | 계속 (arrival만) |
| `PRO_TERMINATETASKISR` | task/ISR 종료 |
| `PRO_TERMINATEAPPL` | OS-App 종료 |
| `PRO_TERMINATEAPPL_RESTART` | 종료 후 restart |
| `PRO_SHUTDOWN` | `ShutdownOS()` |

### Trusted vs Non-trusted

| 항목 | Trusted | Non-trusted |
|---|---|---|
| 실행 모드 | privileged 가능 | non-privileged (`SWS_Os_00058`) |
| memory | unrestricted (`OsTrustedApplicationWithProtection=TRUE`면 write 제한) | MPU 보호, 다른 OS-App write 차단 |
| timing protection | 선택 적용 가능 (`SWS_Os_00089`) | 모든 Task/Cat2 ISR 의무 적용 (`SWS_Os_00028`) |
| service | `ShutdownOS` 허용, 다른 OS-App `TerminateApplication` 가능 | `ShutdownOS` 무시(`SWS_Os_00054`), 자기 OS-App만 종료 |
| control register | 접근 가능 | 접근 불가 (`SWS_Os_00096`) |
| peripheral | 직접 R/W 가능(`OsTrustedApplicationWithProtection=FALSE`) | 할당된 peripheral만 `*PeripheralX` API |
| fault | memory fault 없음 가정, fault 시 shutdown 가능성 | fault 격리/복구 대상 (`ProtectionHook`) |
| TrustedFunction | **제공 가능** + 호출 | 호출만 가능 |
| 설정 | `OsTrusted=TRUE`, `OsTrustedApplicationWithProtection`, `OsTrustedApplicationDelayTimingViolationCall`, `OsApplicationTrustedFunction` | `OsTrusted=FALSE`(기본) |

**TrustedFunction (`CallTrustedFunction`)** — SC3/SC4, Task/Cat2 ISR에서 호출, **같은 코어만**(다른 코어 `E_OS_ACCESS`), 제공 OS-App의 protection 설정으로 실행, "current application"은 호출자 유지. timing protection은 꺼지지 않으며 violation 통지는 `OsTrustedApplicationDelayTimingViolationCall`에 따라 지연. 파라미터 주소/권한 검사는 trusted function(및 RTE 경유 시 RTE) 책임.

> 상세: [`../01_Concept/S3_Protection_Trusted_NonTrusted.md`](../01_Concept/S3_Protection_Trusted_NonTrusted.md)

---

## 5. Multi-Core / IOC

### Core / OS-Application / Partition

| 관계 / 규칙 | 내용 |
|---|---|
| Core ↔ OS-App | `OsApplicationCoreRef`; OS-App은 **하나의 코어에만** 바인딩. 같은 OS-App의 Task/ISR은 같은 코어에서 실행 (`SWS_Os_00570/00571`) |
| Multicore 필수 | SC1/SC2 포함 OS-Application **항상 필수**. Single-core에서는 SC3/SC4에서만 사용 |
| Partition ↔ OS-App | `OsAppEcucPartitionRef`; "OS representation of a partition is an OS Application" (RTE SWS 4.3.4.4) |
| 경계별 통신 | 같은 OS-App → RTE 직접 / 다른 OS-App(같은 코어 포함) → IOC / 다른 ECU → COM |
| Partition restart | `TerminateApplication(RESTART)` → `APPLICATION_RESTARTING` → `Rte_PartitionRestarting`/`Terminated`(ProtectionHook) → `OsRestartTask` → `AllowAccess()` → `Rte_RestartPartition`(RestartTask) |
| Cross-core 가능 | `ActivateTask`, `ChainTask`, `SetEvent`, Task/Alarm/ScheduleTable 조작 API, `TerminateApplication` |
| Cross-core 불가 | Counter 증감·조회, `CallTrustedFunction`, Resource, interrupt 제어(로컬만), `AllowAccess`/`GetTaskID` → 불가 API는 `E_OS_CORE` (단 `CallTrustedFunction`은 `E_OS_ACCESS`) |

> 상세: [`../01_Concept/S4_MultiCore_Core_and_Partition.md`](../01_Concept/S4_MultiCore_Core_and_Partition.md)

### API

| API | 역할 |
|---|---|
| `StartCore` | AUTOSAR core 활성화 (StartOS 후 호출 불가 → `E_OS_ACCESS`) |
| `StartNonAutosarCore` | non-AUTOSAR core 활성화 |
| `StartOS` | 해당 core OS 시작 |
| `GetCoreID` | 현재 core ID |
| `GetNumberOfActivatedCores` | 활성 core 수 |
| `ShutdownAllCores` | 전체 동기 종료 |
| `ShutdownOS` | 해당 core만 종료 |
| `GetSpinlock` / `ReleaseSpinlock` / `TryToGetSpinlock` | spinlock |

| IOC 항목 | 내용 |
|---|---|
| 통신 | Sender/Receiver만 |
| Multiplicity | 1:1, N:1, N:M(unqueued) |
| Queue | queued/unqueued |
| API | `IocSend_<Id>`, `IocReceive_<Id>` |
| 생성 | RTE config → OS generator → `Ioc.h` |
| 제약 | non-reentrant, client/server 직접 불가 |

---

## 6. Scalability Class

| 기능 | SC1 | SC2 | SC3 | SC4 |
|---|---|---|---|---|
| OSEK OS / Counter / SWFRT / ScheduleTable / S3_Protection_StackMonitoring | O | O | O | O |
| ProtectionHook | - | O | O | O |
| Timing Protection | - | O | - | O |
| Global time sync | - | O | - | O |
| Memory Protection | - | - | O | O |
| OS-Application / Service Protection / TrustedFunction | - | - | O | O |

> SC3/SC4는 extended status가 강제된다.

---

## 7. Hook

| Hook | 시점 | 범위 |
|---|---|---|
| `StartupHook` | StartOS 후, scheduling 전 | system / OS-App |
| `ShutdownHook` | ShutdownOS | system / OS-App |
| `ErrorHook` | OS service error | system / OS-App |
| `PreTaskHook` | task 시작 전 | system |
| `PostTaskHook` | task 종료 후 | system |
| `ProtectionHook` | protection error | system |

---

## 8. API 그룹

> 호출 문맥(어느 문맥에서 호출 가능한지)·signature·반환값 상세: [`../05_Notes/S6_API_OS_API_Reference.md`](../05_Notes/S6_API_OS_API_Reference.md)

| 그룹 | API |
|---|---|
| Task | `ActivateTask`, `TerminateTask`, `ChainTask`, `Schedule`, `GetTaskID`, `GetTaskState` |
| Event | `SetEvent`, `ClearEvent`, `GetEvent`, `WaitEvent` |
| Resource | `GetResource`, `ReleaseResource` |
| Alarm | `SetRelAlarm`, `SetAbsAlarm`, `CancelAlarm`, `GetAlarm`, `GetAlarmBase` |
| Counter | `GetCounterValue`, `GetElapsedValue`, `IncrementCounter` |
| ScheduleTable | `StartScheduleTableAbs/Rel/Synchron`, `StopScheduleTable`, `NextScheduleTable`, `SyncScheduleTable`, `GetScheduleTableStatus` |
| Application | `GetApplicationID`, `GetCurrentApplicationID`, `TerminateApplication`, `AllowAccess`, `GetApplicationState` |
| Protection | `CallTrustedFunction`, `CheckObjectAccess`, `CheckObjectOwnership` |
| Multi-Core | `StartCore`, `StartNonAutosarCore`, `GetCoreID`, `GetNumberOfActivatedCores`, `ShutdownAllCores` |
| Spinlock | `GetSpinlock`, `ReleaseSpinlock`, `TryToGetSpinlock` |
| IOC | `IocSend_<Id>`, `IocReceive_<Id>` |
| Peripheral | `ReadPeripheralX`, `WritePeripheralX`, `ModifyPeripheralX` |

---

## 9. 설정 컨테이너

> OS object/구조 전체 목록과 소유·권한·설정 매핑: [`../01_Concept/S1_Core_OS_Entities.md`](../01_Concept/S1_Core_OS_Entities.md)

| 컨테이너 | 역할 |
|---|---|
| `Os` | 모듈 루트 |
| `OsOS` | `OsNumberOfCores`(제어 코어 수, default 1), SC, stack monitoring, hook, status |
| `OsTask` | priority, schedule, activation, autostart, event/resource, timing |
| `OsIsr` | category, priority, vector, resource, timing |
| `OsCounter` | max/min cycle, ticks/base, type |
| `OsAlarm` | counter, action, autostart |
| `OsScheduleTable` | counter, duration, repeating, expiry point, sync |
| `OsApplication` | `OsTrusted`, `OsTrustedApplicationWithProtection`, `OsApplicationCoreRef`, `OsAppEcucPartitionRef`, `OsRestartTask`, hooks, `OsApplicationTrustedFunction` |
| `EcucPartition` (EcuC) | partition 정의(`EcucPartitionBswModuleExecution`, `PartitionCanBeRestarted`, `EcucPartitionSoftwareComponentInstanceRef` 등) |
| `OsResource` | property, linked resource, access |
| `OsSpinlock` | `OsSpinlockSuccessor`, `OsSpinlockAccessingApplication`, `OsSpinlockLockMethod` |
| `OsEvent` | mask |
| `OsIoc` | communication, queue, data property |
| `OsPeripheralArea` | address range, access |

---

## 10. 헷갈리기 쉬운 포인트

1. **AUTOSAR OS = OSEK OS + extensions/restrictions**.
2. **동적 객체 생성/동적 메모리 없음**.
3. **Cat1 ISR은 보호 대상이 아니다.**
4. **Schedule Table은 counter 하나에만 연결**된다.
5. **Implicit sync는 drive counter = sync source**.
6. **Explicit sync는 별도 sync counter** + `StartScheduleTableSynchron`/`SyncScheduleTable`.
7. **OS-Application은 fault containment region**.
8. **Timing protection은 deadline monitoring이 아니다.**
9. **ProtectionHook이 없으면 ShutdownOS()**.
10. **Multi-core에서 OS-Application은 필수**.
11. **Resource는 같은 코어, Spinlock은 코어 간**.
12. **IOC는 sender/receiver만** 지원.
13. **IOC는 non-reentrant**.
14. **SC3/SC4는 extended status 강제**.
15. **StartOS()는 2번 동기화**한다.
16. **Cat1은 latency 장점, Cat2는 OS 지원·이식성 장점**.
17. **Cat2 ISR 종료 시 OS가 재진입해 Task activation을 확인**한다.
18. **Cat1은 전체 interrupt enable/disable만, Cat2는 대부분의 OS call 가능**.
19. **Cat1 handler와 전체 interrupt 차단 코드는 trusted**여야 한다.
20. **Interrupt handler는 BSW Scheduler thunk 없이 device driver 안**에 둔다.
21. **Cat1 설정은 target 의존, Cat2는 OS generator가 vector table/wrapper 생성**.
22. **OS-Application이 곧 partition의 OS 표현** — `EcucPartition` ↔ `OsApplication`은 `OsAppEcucPartitionRef`로 연결.
23. **Multi-core에서 OS-Application은 SC와 무관하게 필수**이며, 하나의 OS-App은 하나의 코어에만 바인딩된다.
24. **Counter/Resource/CallTrustedFunction/interrupt 제어는 코어 경계를 넘지 못한다.** (불가 API는 `E_OS_CORE`, `CallTrustedFunction`은 `E_OS_ACCESS`)
25. **IOC는 같은 OS-Application 안에서는 쓰지 않는다.** 다른 OS-App(같은 코어 포함)과 다른 코어 경계에서만 사용.
26. **Partition restart 통지(`Rte_PartitionTerminated/Restarting`)는 ProtectionHook 문맥**, 실제 RTE 복원(`Rte_RestartPartition`)은 `RestartTask` 문맥.
27. **`AllowAccess()`는 자기 OS-App을 `RESTARTING → ACCESSIBLE`로만 바꾼다.**
28. **Trusted = 보호 항상 끄기 아님.** `OsTrustedApplicationWithProtection=TRUE`면 trusted도 memory protection 적용, timing protection도 가능.
29. **TrustedFunction은 trusted OS-App만 제공**, 같은 코어만 호출, 실행 중 "current application"은 호출자 유지. `CallTrustedFunction`은 caller timing protection을 끄지 않는다.
30. **Non-trusted는 `ShutdownOS()` 무시, 자기 OS-App만 `TerminateApplication` 가능.** ProtectionHook은 OS와 같은 권한의 trusted code다.

---

## 11. Self-test (답을 가리고 풀어보기)

1. Basic Task와 Extended Task의 차이는?
2. Cat1/Cat2 ISR의 차이는?
3. Task 상태 4가지는?
4. Schedule Table의 expiry point/offset/duration은?
5. Schedule Table 상태 5가지는?
6. Implicit/Explicit sync의 차이는?
7. OS-Application 상태 3가지는?
8. Memory/Timing/Service protection은 각각 무엇을 막나?
9. Timing protection 3요소는?
10. ProtectionHook 반환값 5가지는?
11. ProtectionHook이 없으면 어떻게 되나?
12. SC1~SC4의 기능 차이는?
13. Multi-core 기동에서 StartOS()는 몇 번 동기화하나?
14. Resource와 Spinlock의 차이는?
15. IOC가 지원하는 통신 형태는?
16. IOC는 누가 생성하나?
17. Cat1/Cat2의 latency와 OS 지원 측면 장점은 각각?
18. Cat2 ISR이 종료되면 OS는 무엇을 하나?
19. Cat1 ISR에서 호출 가능한 OS 서비스는?
20. Cat1은 언제 허용되나?
21. Cat1 handler와 전체 interrupt 차단 코드가 trusted여야 하는 이유는?
22. Interrupt 설정에서 OS / BSW Scheduler / Device driver의 책임은?
23. OS-Application과 partition은 어떻게 연결되나?
24. Multi-core에서 OS-Application이 SC1/SC2에서도 필수인 이유는?
25. Cross-core 가능 API 3개와 불가능 API 3개는?
26. Partition restart 시 RTE API 3종의 호출 문맥과 역할은?
27. Trusted / Non-trusted OS-Application의 차이 4가지는?
28. TrustedFunction 호출 시 실행 설정·현재 application·timing protection은 어떻게 되나?

<details>
<summary>정답 보기</summary>

1. Basic은 block/event 불가, Extended는 `WaitEvent()` 가능.
2. Cat1은 OS bypass/보호 불가, Cat2는 OS 관리/보호 가능.
3. SUSPENDED, READY, RUNNING, WAITING.
4. Expiry point = action 시점, offset = 시작 기준 tick, duration = table modulus.
5. STOPPED, RUNNING, NEXT, WAITING, RUNNING_AND_SYNCHRONOUS.
6. Implicit은 drive counter 자체가 sync source, explicit은 별도 sync counter 사용.
7. APPLICATION_ACCESSIBLE, APPLICATION_RESTARTING, APPLICATION_TERMINATED.
8. Memory=다른 OS-App의 memory 수정, Timing=execution/arrival/lock 한계, Service=API/object 오용.
9. Execution Budget, Lock Budget, Time Frame.
10. PRO_IGNORE, PRO_TERMINATETASKISR, PRO_TERMINATEAPPL, PRO_TERMINATEAPPL_RESTART, PRO_SHUTDOWN.
11. `ShutdownOS()`가 호출된다.
12. SC1=OSEK+ScheduleTable, SC2=+Timing, SC3=+Memory/Service, SC4=SC2+SC3.
13. 2번.
14. Resource는 같은 코어 내 mutual exclusion, Spinlock은 코어 간 busy-wait mutual exclusion.
15. Sender/Receiver (1:1, N:1, N:M unqueued).
16. RTE generator가 만든 IOC configuration을 기반으로 OS generator가 생성.
17. Cat1=낮은 latency, Cat2=`ISR()` macro/vector·wrapper 자동 생성 등 OS 지원과 이식성.
18. Task activation을 확인하고, 더 높은 우선순위 Task가 READY면 user priority로 dispatch한다.
19. 모든 interrupt를 enable/disable 하는 서비스만 (OS 데이터 구조 접근 불가).
20. 도착률↑(Cat2 wrapper overhead), Cat2로 부족한 latency, 낮은 jitter가 필요할 때.
21. Cat1과 전체 interrupt 차단 코드에는 temporal/spatial protection(timing monitoring timer 포함)을 적용할 수 없기 때문.
22. OS=vector/priority/category/name·코드 생성, BSW Scheduler=critical section/RESOURCE, Device driver=handler C 코드·device 설정.
23. `OsAppEcucPartitionRef`로 `OsApplication`이 구현하는 `EcucPartition`을 참조. RTE SWS 4.3.4.4: partition의 OS 표현이 OS-Application.
24. Multi-core에서는 OS-Application이 코어에 바인딩되는 locatable entity이자 Task/ISR 배치 단위라서 SC와 무관하게 필수.
25. 가능: `ActivateTask`, `SetEvent`, `ChainTask`/Alarm·ScheduleTable 조작/TerminateApplication. 불가: Counter 증감·조회, `CallTrustedFunction`, Resource/interrupt 제어.
26. `Rte_PartitionTerminated`/`Rte_PartitionRestarting`은 ProtectionHook 문맥에서 partition 종료/재시작 통지(flag 수준), `Rte_RestartPartition`은 RestartTask 문맥에서 RTE 환경 복원·통신 재개.
27. 실행 모드 privileged vs non-privileged / memory 제한 / timing protection 의무 vs 선택 / service 제한(`ShutdownOS` 무시, 자기 OS-App만 종료) / TrustedFunction 제공 가능 여부.
28. 제공 trusted OS-App의 protection 설정으로 실행, "current application"은 호출자 OS-App 유지, caller timing protection은 유지되고 violation 통지는 `OsTrustedApplicationDelayTimingViolationCall`에 따라 지연.

</details>

---

## 12. 문서 페이지 지도

| 주제 | SRS | SWS |
|---|---|---|
| Core OS / OSEK | 4.2 (p12~14) | 7.1 (p36~39) |
| Schedule Table | 4.3 (p15~16) | 7.3 (p40~46) |
| Sync | 4.3.2.3 (p16) | 7.4 (p47~56) |
| Stack monitoring | 4.4 (p17) | 7.5 (p56) |
| OS-Application | 4.2.2.2 (p13~14) | 7.6 (p57~60) |
| Memory protection | 4.5.2 (p18~20) | 7.7.1 (p61~64) |
| Timing protection | 4.5.3 (p20) | 7.7.2 (p64~69) |
| Service protection | 4.5.4 (p20~23) | 7.7.3 (p70~77) |
| Protection error | 4.5.5 (p22~23) | 7.8 (p78~81) |
| Trusted / TrustedFunction | 4.2.2 / 4.5 | 7.6.1 (p57~60), 7.7.5 (p77~78), 8.4.4 (p137~139), 10.2.9~10.2.11 (p208~213) · RTE 4.3.4.5 |
| Multi-core | 4.9~4.13 (p28~34) | 7.9 (p82~108) |
| Core / Partition / OS-App 매핑 | 4.9~4.13 (p28~34) | 7.6 (p57~60), 7.9.3 (p83~84), 10.2.9~10.2.11 (p208~213) · RTE 4.3.4, 5.8.3~5.8.5 |
| IOC | 4.9.2 / 4.13 | 7.10 (p108~116) |
| Scalability | 4.7 (p25) | 7.11 (p116~118) |
| Hook | - | 7.12 (p119~120) |
| API | - | Ch8 (p128~193) |
| Config | - | Ch10 (p202~261) |
| Generation | - | Ch11 (p262~264) |

### EXP Interrupt Handling 페이지 지도

| 주제 | 챕터 | 페이지 |
|---|---|---|
| 용어 / acronym | Ch2 | p5 |
| 설정 요약 (모듈별 책임) | Ch4 | p7~8 |
| Cat1/Cat2 비교 | Ch5.1 | p9~10 |
| Cat1 동작 흐름 | Ch6.1 | p11~12 |
| Cat2 동작 흐름 | Ch6.2 | p13~14 |
| Driver/OS/BSW Scheduler 설정, critical section | Ch7 | p15~20 |
| Cat1 사용 권장 / decoupling / trust | Ch8 | p21~22 |

---

## 13. 심화 노트 (`05_Notes/`)

> 인덱스: [`../05_Notes/README.md`](../05_Notes/README.md)

| 주제 | 노트 |
|---|---|
| Exclusive Area ↔ OS/SchM | [`Sx_연계_ExclusiveArea_SchM.md`](../05_Notes/Sx_연계_ExclusiveArea_SchM.md) |
| OSAL & OS↔RTE | [`Sx_연계_OSAL_RTE_Interaction.md`](../05_Notes/Sx_연계_OSAL_RTE_Interaction.md) |
| Resource & Priority Ceiling | [`S1_Core_Resource_PriorityCeiling.md`](../05_Notes/S1_Core_Resource_PriorityCeiling.md) |
| Timing Protection | [`S3_Protection_TimingProtection.md`](../05_Notes/S3_Protection_TimingProtection.md) |
| Service Protection & Error/ProtectionHook | [`S3_Protection_ServiceProtection_ErrorHandling.md`](../05_Notes/S3_Protection_ServiceProtection_ErrorHandling.md) |
| Stack Monitoring | [`S3_Protection_StackMonitoring.md`](../05_Notes/S3_Protection_StackMonitoring.md) |
| Hook Functions + Ch9 시퀀스 | [`S5_Scalability_Hook_Functions.md`](../05_Notes/S5_Scalability_Hook_Functions.md) |
| OS Generation & Consistency Check | [`S6_API_OS_Generation_Consistency.md`](../05_Notes/S6_API_OS_Generation_Consistency.md) |
| OSEK OS ↔ AUTOSAR OS | [`S1_Core_OSEK_vs_AUTOSAR_OS.md`](../05_Notes/S1_Core_OSEK_vs_AUTOSAR_OS.md) |
| IOC 상세 (API/semantic/callback) | [`S4_MultiCore_IOC_Detail.md`](../05_Notes/S4_MultiCore_IOC_Detail.md) |
| 주기 Task 활성화: Alarm vs Schedule Table | [`S2_Timing_Alarm_vs_ScheduleTable.md`](../05_Notes/S2_Timing_Alarm_vs_ScheduleTable.md) |
| Fault containment (결함 격리/봉쇄) | [`S3_Protection_FaultContainment.md`](../05_Notes/S3_Protection_FaultContainment.md) |
| OS API 호출 문맥·API별 레퍼런스 | [`S6_API_OS_API_Reference.md`](../05_Notes/S6_API_OS_API_Reference.md) |
