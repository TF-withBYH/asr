# OS Entity 목록 — AUTOSAR OS 객체/구조 전체 카탈로그

> 근거: SWS OS Ch2 Glossary (p13~17), 7.6~7.10 (p57~116), 7.12 (p119~120), 7.13 (p120~121),
> 10.2~10.4 (p202~261), SWS RTE 4.3.4.4 (p305), App. E.3.1 (p1176)
> 원본: [`AUTOSAR_SWS_OS.pdf`](../03_OS_Spec/AUTOSAR_SWS_OS.pdf) · [`AUTOSAR_SWS_RTE.pdf`](../../RTE/03_RTE_Spec/AUTOSAR_SWS_RTE.pdf)
> 관련: [`S4_MultiCore_Core_and_Partition.md`](S4_MultiCore_Core_and_Partition.md) · [`../99_Cheatsheet/README.md`](../99_Cheatsheet/README.md)

---

## 0. 한눈에 보기

| 분류 | Entity |
|---|---|
| **실행/동기화** | Task, ISR (Cat1/Cat2), Event, Resource, Spinlock |
| **시간/스케줄** | Counter (HW/SW), Alarm, ScheduleTable |
| **격리/구조** | OS-Application, TrustedFunction, Hook, PeripheralArea |
| **통신** | IOC (`OsIoc`) |
| **실행 환경/설정 구조** | Core (`EcucCoreDefinition`), Partition (`EcucPartition`), ApplicationMode, `OsOS` |
| **Config-only 컨테이너** | `Os`, `OsHooks`, `OsTask*`, `OsIsr*`, `OsAlarm*`, `OsScheduleTable*`, `OsIoc*`, `Arti*` 등 (§4) |

> SWS 2.1 용어집의 "OS object" 정의: Task, ISR, Alarm, Event, ScheduleTable, Resource,
> TrustedFunction, Counter, application-specific hook.
> 단 **7.6.1은 Resource/Spinlock이 어떤 OS-Application에도 소유되지 않고 접근 권한만 부여된다**고 명시한다.

```mermaid
flowchart TB
    subgraph OA1["OS-Application A (= Partition A)"]
        T["Task"] --> EV["Event"]
        ISR["ISR (Cat1/Cat2)"]
        CNT["Counter"] --> ALM["Alarm"]
        CNT --> ST["ScheduleTable"]
        TF["TrustedFunction"]
        HK["Hook (app-specific)"]
        PA["PeripheralArea"]
    end
    subgraph OA2["OS-Application B (= Partition B)"]
        OTHER["Task / ISR / ..."]
    end

    OA1 <-->|"IOC (OsIoc)"| OA2
    R["Resource (같은 코어)"] -. "접근 권한" .-> T
    R -. "접근 권한" .-> ISR
    SL["Spinlock (코어 간)"] -. "접근 권한" .-> T
    SL -. "접근 권한" .-> ISR
    CORE["Core / EcucCoreDefinition"] -. "OsApplicationCoreRef" .-> OA1
    CORE -. "OsApplicationCoreRef" .-> OA2
    PART["Partition / EcucPartition"] -. "OsAppEcucPartitionRef" .-> OA1
    PART -. "OsAppEcucPartitionRef" .-> OA2
```

---

## 1. 실행/동기화 Entity

| Entity | 무엇인가 / 역할 | 소유 / 접근 | Multi-Core · 제약 | 설정 컨테이너 | 주요 API |
|---|---|---|---|---|---|
| **Task** | user code 실행 단위. Basic(block/event 불가) / Extended(`WaitEvent` 가능) | OS-Application 소속 (`OsAppTaskRef`) | 하나의 코어에서만 실행. `ActivateTask`/`ChainTask`/`GetTaskState` cross-core 가능. `ActivateTaskAsyn` | `OsTask` (+ `OsTaskAutostart`, `OsTaskResourceLock`, `OsTaskS3_Protection_TimingProtection`) | `ActivateTask`, `TerminateTask`, `ChainTask`, `Schedule`, `GetTaskID`, `GetTaskState` |
| **ISR** | interrupt handler. **Cat1**: OS bypass, target/compiler 의존, trusted OS-App 소속 필수, 보호 불가. **Cat2**: `ISR()` wrapper, OS 관리, 보호 대상, vector/wrapper 자동 생성 | OS-Application 소속 (`OsAppIsrRef`) | 소속 OS-App의 코어에서 실행. Cat1 ISR은 trusted OS-App에만 소속 가능 | `OsIsr` (+ `OsIsrResourceLock`, `OsIsrS3_Protection_TimingProtection`) | `ISR(name)` macro, `GetISRID`, interrupt source API |
| **Event** | Extended Task의 대기/해제 동기화. event mask | Task에 귀속 (Task가 접근 가능하면 Event도 접근 가능) | `SetEvent` cross-core 가능(동기, 오류 시 호출 코어 ErrorHook). `SetEventAsyn` | `OsEvent` (`OsEventMask`) | `SetEvent`, `ClearEvent`, `GetEvent`, `WaitEvent` |
| **Resource** | 같은 코어 Task/ISR 간 mutual exclusion. priority ceiling protocol. `INTERNAL`/`LINKED`/`STANDARD` | **OS-Application에 소유되지 않음.** `OsResourceAccessingApplication`으로 접근 권한 부여 | **다른 코어 간 공유 불가** (OS generator가 오프라인 거부). Spinlock과 함께 쓰면 strict LIFO | `OsResource` (`OsResourceProperty`, `OsResourceAccessingApplication`, `OsResourceLinkedResourceRef`) | `GetResource`, `ReleaseResource` |
| **Spinlock** | 다른 코어 Task/ISR2 간 mutual exclusion. busy-wait. `OsSpinlockLockMethod`로 lock 방식 설정 | **OS-Application에 소유되지 않음.** `OsSpinlockAccessingApplication`(1..*)로 접근 권한 부여 | 같은 코어 사용 금지(오류). `OsSpinlockSuccessor` 순서로만 중첩, cycle 금지. 보유 중 `TerminateTask`/`ChainTask`/`WaitEvent`/`Schedule` → `E_OS_SPINLOCK`. 강제 종료/`ShutdownOS` 시 자동 해제 | `OsSpinlock` (`OsSpinlockLockMethod`, `OsSpinlockAccessingApplication`, `OsSpinlockSuccessor`) | `GetSpinlock`, `ReleaseSpinlock`, `TryToGetSpinlock` |

> 추가 규칙
> - Resource/Spinlock과의 혼합 중첩은 불가피한 경우가 아니면 피하고, 획득/해제는 **strict LIFO** (`ReleaseResource` 위반 시 `E_OS_NOFUNC`).
> - `OsSpinlockLockMethod` 값: `LOCK_NOTHING`, `LOCK_ALL_INTERRUPTS`, `LOCK_CAT2_INTERRUPTS`, `LOCK_WITH_RES_SCHEDULER`.

---

## 2. 시간/스케줄 Entity

| Entity | 무엇인가 / 역할 | 소유 / 접근 | Multi-Core · 제약 | 설정 컨테이너 | 주요 API |
|---|---|---|---|---|---|
| **Counter** | tick/count 소스. **HARDWARE**(timer 기반, OS internal 또는 GPT) / **SOFTWARE**(`IncrementCounter`로 증가). modulus = `OsCounterMaxAllowedValue + 1` | OS-Application 소속 (`OsAppCounterRef`) | **소속 코어에서만 증가**. `GetCounterValue`, `GetElapsedValue`, `IncrementCounter` cross-core 불가 | `OsCounter` (`OsCounterMaxAllowedValue`, `OsCounterMinCycle`, `OsCounterTicksPerBase`, `OsCounterType`, `OsSecondsPerTick`, `OsCounterAccessingApplication`; 하위 `OsDriver`, `OsTimeConstant`) | `GetCounterValue`, `GetElapsedValue`, `IncrementCounter` |
| **Alarm** | Counter 만료 시 action 수행: `ActivateTask`, `SetEvent`, `Callback`, `IncrementCounter` | OS-Application 소속 (`OsAppAlarmRef`) | **같은 코어의 Counter에만 바인딩**. `SetRelAlarm`/`SetAbsAlarm`/`CancelAlarm`/`GetAlarm`/`GetAlarmBase`는 cross-core 가능. 만료 시 다른 코어 Task/Event 대상 가능 | `OsAlarm` + `OsAlarmAction`(`OsAlarmActivateTask`, `OsAlarmSetEvent`, `OsAlarmCallback`, `OsAlarmIncrementCounter`), `OsAlarmAutostart` | `SetRelAlarm`, `SetAbsAlarm`, `CancelAlarm`, `GetAlarm`, `GetAlarmBase` |
| **ScheduleTable** | 정적으로 정의된 expiry point 집합(offset + task activation + event setting). single-shot/repeating, implicit/explicit sync | OS-Application 소속 (`OsAppScheduleTableRef`) | **같은 코어의 Counter에만 바인딩**. `StartScheduleTableAbs/Rel`/`StopScheduleTable`/`GetScheduleTableStatus` cross-core 가능. expiry action은 다른 코어 Task/Event도 가능 | `OsScheduleTable` + `OsScheduleTableExpiryPoint`, `OsScheduleTableTaskActivation`, `OsScheduleTableEventSetting`, `OsScheduleTableAutostart`, `OsScheduleTableSync`, `OsScheduleTblAdjustableExpPoint` | `StartScheduleTableAbs/Rel/Synchron`, `StopScheduleTable`, `NextScheduleTable`, `SyncScheduleTable`, `SetScheduleTableAsync`, `GetScheduleTableStatus` |

> ScheduleTable 상태: `STOPPED`, `RUNNING`, `NEXT`, `WAITING`(explicit sync), `RUNNING_AND_SYNCHRONOUS`.

---

## 3. 격리/구조 · 통신 Entity

| Entity | 무엇인가 / 역할 | 소유 / 접근 | 제약 | 설정 컨테이너 | 주요 API |
|---|---|---|---|---|---|
| **OS-Application** | OS object 묶음. **fault containment 단위**. **Partition의 OS 표현**. Trusted / Non-trusted. 상태 `APPLICATION_ACCESSIBLE` / `APPLICATION_RESTARTING` / `APPLICATION_TERMINATED` | 최상위 컨테이너. 각 Task/ISR/Alarm/Counter/ScheduleTable이 참조됨 | Multi-Core에서 **하나의 코어에만 바인딩**(`OsApplicationCoreRef`). 같은 OS-App의 Task/ISR은 같은 코어. Multi-Core에서는 SC1/SC2 포함 **필수**. Single-Core에서는 SC3/SC4만 | `OsApplication` (`OsTrusted`, `OsTrustedApplicationWithProtection`, `OsApplicationCoreRef`, `OsAppEcucPartitionRef`, `OsRestartTask`, `OsAppTaskRef`, `OsAppIsrRef`, `OsAppAlarmRef`, `OsAppCounterRef`, `OsAppScheduleTableRef`; 하위 `OsApplicationHooks`, `OsApplicationTrustedFunction`) | `GetApplicationID`, `GetCurrentApplicationID`, `GetApplicationState`, `TerminateApplication`, `AllowAccess`, `CheckObjectOwnership`, `CheckObjectAccess` |
| **TrustedFunction** | trusted OS-Application이 제공하는 서비스. 다른 OS-App이 `CallTrustedFunction`으로 호출 | Trusted OS-Application 소속 | **같은 코어의 OS-App**만 호출 가능 (다른 코어 대상이면 `E_OS_ACCESS`). trusted OS-App만 제공 가능 | `OsApplicationTrustedFunction` (`OsTrustedFunctionName`) | `CallTrustedFunction` |
| **Hook** | OS가 특정 시점에 호출하는 user function. **system hook**: Startup/Shutdown/Error/PreTask/PostTask/Protection. **OS-App hook**: StartupHook_&lt;Appl&gt;/ShutdownHook_&lt;Appl&gt;/ErrorHook_&lt;Appl&gt; | system hook은 전역, app hook은 OS-Application 소속 | Multi-Core: global StartupHook은 모든 코어, app StartupHook은 바인딩된 코어에서만. ShutdownAllCores: app ShutdownHook → 동기화 → global ShutdownHook | `OsHooks` (`OsStartupHook`, `OsShutdownHook`, `OsErrorHook`, `OsPreTaskHook`, `OsPostTaskHook`, `OsProtectionHook`), `OsApplicationHooks` (`OsAppStartupHook`, `OsAppShutdownHook`, `OsAppErrorHook`) | callback 함수 |
| **PeripheralArea** | non-trusted(또는 protection 적용 trusted) OS-App이 접근 가능한 peripheral 주소 영역/권한 | `OsPeripheralAreaAccessingApplication`으로 접근 권한 부여 | 권한 없는 peripheral 접근은 `E_OS_PROTECTION_MEMORY` | `OsPeripheralArea` (`OsPeripheralAreaId`, `OsPeripheralAreaStartAddress`, `OsPeripheralAreaEndAddress`, `OsPeripheralAreaAccessingApplication`) | `ReadPeripheral8/16/32`, `WritePeripheral8/16/32`, `ModifyPeripheral8/16/32` |
| **IOC (`OsIoc`)** | OS-Application(= partition) 경계를 넘는 data 통신. OS의 일부 | OS-Application 간 통신 채널 (sender/receiver의 OS-App 참조) | **Sender/Receiver만**, 1:1 / N:1 / N:M(unqueued만), queued/unqueued, **non-reentrant**. 같은 OS-App 내부에는 사용하지 않음 | `OsIoc` (`OsIocCommunication`, `OsIocSenderProperties`, `OsIocReceiverProperties`, `OsIocDataProperties`) | `IocSend_<Id>`, `IocReceive_<Id>` (generated) |

> `PeripheralArea`의 API는 OS가 생성하는 data-specific API다. SWC/BSW는 OS API를 직접 호출하지 않고 RTE를 통한다.

---

## 4. 실행 환경 / 구조 Entity (OS object는 아니지만 OS 설정·동작의 축)

| Entity | 무엇인가 / 역할 | 관련 설정 | 관련 API / 규칙 |
|---|---|---|---|
| **Core** | OS가 제어하는 실행 코어. HW 물리 CoreId와 별도로 **논리 CoreId** 사용 | `OsOS.OsNumberOfCores`, EcuC `EcucCoreDefinition` | `StartCore`, `StartNonAutosarCore`, `GetCoreID`, `GetNumberOfActivatedCores`, `ShutdownAllCores`, `ShutdownOS`; `OS_CORE_ID_<n>`, `OS_CORE_ID_MASTER` |
| **Partition (`EcucPartition`)** | ECU를 나눈 기능/격리 단위. SW-C와 BSW module을 담음. **하나의 partition은 하나의 OS-Application으로 구현** | EcuC `EcucPartition` (`EcucPartitionBswModuleExecution`, `EcucPartitionQmBswModuleExecution`, `PartitionCanBeRestarted`, `EcucPartitionSoftwareComponentInstanceRef`, `EcucPartitionBswModuleDistinguishedPartition`) | `OsApplication.OsAppEcucPartitionRef`; RTE의 `Rte_PartitionTerminated/Restarting/RestartPartition` |
| **ApplicationMode (`OsAppMode`)** | `StartOS(AppMode)`에 전달되는 mode. autostart Task/Alarm/ScheduleTable 중 무엇을 시작할지 결정. `OSDEFAULTAPPMODE` 필수 | `OsAppMode` | Multi-Core: 모든 코어가 같은 AppMode, 또는 `DONOTCARE`(최소 1개 코어는 실제 mode) |
| **`OsOS`** | OS 전역 설정 컨테이너 | `OsNumberOfCores`, `OsScalabilityClass`, `OsStatus`, hooks, stack monitoring 등 | `Os` 모듈 루트 아래 |

---

## 5. Config-only 컨테이너 전체 목록 (SWS OS Ch10)

> 아래 컨테이너들은 독립 실행 객체가 아니라 **entity의 속성/하위 구조를 정의하는 설정 컨테이너**다.
> Ch10의 10.2.x / 10.3.x / 10.4.x 순서 그대로 나열했다.

| # | 컨테이너 | 연결 entity / 역할 |
|---|---|---|
| 10.2.1 | `Os` | OS 모듈 설정 루트 |
| 10.2.2 | `OsAlarmSetEvent` | Alarm의 `SetEvent` action 정의 |
| 10.2.3 | `OsAlarm` | **Alarm** (Counter ref, action, accessing application 등) |
| 10.2.4 | `OsAlarmAction` | Alarm action 구조 |
| 10.2.5 | `OsAlarmActivateTask` | Alarm의 `ActivateTask` action |
| 10.2.6 | `OsAlarmAutostart` | Alarm autostart 설정 |
| 10.2.7 | `OsAlarmCallback` | Alarm callback action |
| 10.2.8 | `OsAlarmIncrementCounter` | Alarm의 `IncrementCounter` action |
| 10.2.9 | `OsApplication` | **OS-Application** |
| 10.2.10 | `OsApplicationHooks` | OS-Application별 hook (`OsAppStartupHook`, `OsAppShutdownHook`, `OsAppErrorHook`) |
| 10.2.11 | `OsApplicationTrustedFunction` | **TrustedFunction** (`OsTrustedFunctionName`) |
| 10.2.12 | `OsAppMode` | **ApplicationMode** |
| 10.2.13 | `OsCounter` | **Counter** (+ `OsDriver`, `OsTimeConstant`) |
| 10.2.14 | `OsEvent` | **Event** (`OsEventMask`) |
| 10.2.15 | `OsDriver` | Hardware Counter를 구동할 GPT channel binding (`OsGptChannelRef`) |
| 10.2.16 | `OsHooks` | system hook (`OsStartupHook`, `OsShutdownHook`, `OsErrorHook`, `OsPreTaskHook`, `OsPostTaskHook`, `OsProtectionHook`) |
| 10.2.17 | `OsIsr` | **ISR** (category, priority, vector 등) |
| 10.2.18 | `OsIsrResourceLock` | ISR resource lock budget 설정 |
| 10.2.19 | `OsIsrS3_Protection_TimingProtection` | ISR timing protection 설정 |
| 10.2.20 | `OsOS` | OS 전역 설정 |
| 10.2.21 | `OsPeripheralArea` | **PeripheralArea** |
| 10.2.22 | `OsResource` | **Resource** |
| 10.2.23 | `OsScheduleTable` | **ScheduleTable** |
| 10.2.24 | `OsScheduleTableAutostart` | ScheduleTable autostart 설정 |
| 10.2.25 | `OsScheduleTableEventSetting` | expiry point의 event setting |
| 10.2.26 | `OsScheduleTableExpiryPoint` | expiry point(offset, action) |
| 10.2.27 | `OsScheduleTableTaskActivation` | expiry point의 task activation |
| 10.2.28 | `OsScheduleTblAdjustableExpPoint` | explicit sync 시 조정 가능한 expiry point |
| 10.2.29 | `OsScheduleTableSync` | explicit sync용 sync counter 연결 |
| 10.2.30 | `OsSpinlock` | **Spinlock** |
| 10.2.31 | `OsTask` | **Task** |
| 10.2.32 | `OsTaskAutostart` | Task autostart 설정 |
| 10.2.33 | `OsTaskResourceLock` | Task resource lock budget 설정 |
| 10.2.34 | `OsTaskS3_Protection_TimingProtection` | Task timing protection 설정 |
| 10.2.35 | `OsTimeConstant` | 시간 값 ↔ timer tick 변환 상수 (timing protection 등) |
| 10.3.1 | `OsIoc` | **IOC** 루트 |
| 10.3.2 | `OsIocCommunication` | IOC communication block (buffer length, queue, data/sender/receiver properties) |
| 10.3.3 | `OsIocSenderProperties` | IOC sender 속성 (sender OS-App ref, function impl kind) |
| 10.3.4 | `OsIocReceiverProperties` | IOC receiver 속성 (receiver OS-App ref, pull callback 등) |
| 10.3.5 | `OsIocDataProperties` | IOC data item 속성 (index, init value, data type ref) |
| 10.4.1 | `ArtiHardware` | ARTI (draft) HW 정보 |
| 10.4.2 | `ArtiHwCoreClass` | ARTI (draft) core class |
| 10.4.3 | `ArtiHwCoreInstance` | ARTI (draft) core instance |
| 10.4.4 | `ArtiOs` | ARTI (draft) OS 정보 |
| 10.4.5 | `ArtiOsClass` | ARTI (draft) OS class |
| 10.4.6 | `ArtiOsInstance` | ARTI (draft) OS instance |
| 10.4.7 | `ArtiOsTaskClass` | ARTI (draft) task class |
| 10.4.8 | `ArtiOsTaskInstance` | ARTI (draft) task instance |

---

## 6. 소유/권한 관점 요약

| 구분 | 해당 Entity | 규칙 |
|---|---|---|
| **OS-Application 소유** | Task, ISR, Counter, Alarm, ScheduleTable, Event(Task 경유), TrustedFunction, app-specific Hook | OS-Application 사용 시 모든 Task/ISR/Counter/Alarm/ScheduleTable은 반드시 소속. 같은 OS-App 객체는 상호 접근 가능 |
| **OS-Application에 소유되지 않음** | Resource, Spinlock | 사용하려면 `Os*AccessingApplication`으로 접근 권한을 명시 부여. (SWS 7.6.1) |
| **System/전역** | `OsOS`, system Hook, ProtectionHook, `OsHooks`, Core | OS 전역. ProtectionHook/PreTaskHook/PostTaskHook은 system hook만 |
| **경계 연결/통신** | OS-Application, Partition, Core, IOC | OS-App이 코어에 바인딩, Partition이 OS-App으로 구현, OS-App 경계 통신은 IOC |
| **접근 권한 파라미터** | `OsTaskAccessingApplication`, `OsAlarmAccessingApplication`, `OsCounterAccessingApplication`, `OsSchTblAccessingApplication`, `OsResourceAccessingApplication`, `OsSpinlockAccessingApplication`, `OsPeripheralAreaAccessingApplication` | 대상 객체별로 접근 가능한 OS-Application을 지정 |

> 주의: 접근 권한은 **대상 객체 쪽에** `Os*AccessingApplication`으로 정의된다.
> (예: Task에 접근할 OS-App 목록은 `OsTaskAccessingApplication`)

---

## 7. 헷갈리기 쉬운 포인트

1. **Event는 Task에 귀속**된다. Task가 접근 가능하면 Event도 접근 가능하므로 Event에는 별도 accessing-application 목록이 없다. (SWS 7.6.1)
2. **Resource/Spinlock은 OS-Application 소유가 아니다.** "OS-Application이 Resource를 소유한다"고 기억하면 `Os*AccessingApplication` 권한 모델이 헷갈린다.
3. **`OsApplication`은 OS object가 아니라 컨테이너**이고, 그 안의 Task/ISR/Alarm/Counter/ScheduleTable/Hook/TrustedFunction이 OS object다.
4. **PeripheralArea는 OS-App 소유 객체라기보다 접근 권한/주소 영역**이다. Non-trusted는 여기 등록된 peripheral만 접근 가능.
5. **IOC는 OS의 일부**이고 OS-App 간 경계 전용이다. 같은 OS-App 내부 통신에 쓰지 않는다.
6. **Core/Partition/AppMode/`OsOS`는 실행 환경·설정 구조**이지 Task처럼 API로 활성화/종료되는 OS object가 아니다.
7. **Config-only 컨테이너**는 독립 entity가 아니라 entity의 속성/하위 구조다. (예: `OsAlarmAction`은 Alarm의 action, `OsScheduleTableExpiryPoint`는 ScheduleTable의 구성요소)

---

## 8. 연결 문서

- 개념: [`S4_MultiCore_Core_and_Partition.md`](S4_MultiCore_Core_and_Partition.md) · [`README.md`](README.md)
- Trusted / Non-trusted: [`S3_Protection_Trusted_NonTrusted.md`](S3_Protection_Trusted_NonTrusted.md)
- SWS OS 읽기 지도: [`../03_OS_Spec/README.md`](../03_OS_Spec/README.md) §9 (설정 컨테이너)
- 요구사항: [`../02_Requirements/README.md`](../02_Requirements/README.md)
- 다이어그램: [`../06_Diagrams/README.md`](../06_Diagrams/README.md)
- 치트시트: [`../99_Cheatsheet/README.md`](../99_Cheatsheet/README.md) §1 · §9
- RTE 연계: [`../04_Related_Modules/Sx_연계_RTE_Companion.md`](../04_Related_Modules/Sx_연계_RTE_Companion.md)
