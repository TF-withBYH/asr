# Core & Partition — AUTOSAR OS의 두 축

> **왜 주요 개념인가**
> AUTOSAR OS의 fault containment 단위는 **OS-Application**이고, Multi-Core R4.4에서는
> OS-Application이 **코어에 바인딩되는 locatable entity**다.
> ECU 설정(EcuC) 관점에서 이 경계를 **Partition**(`EcucPartition`)이라 부르며,
> OS에서의 표현이 곧 **OS-Application**이다. 이 경계를 넘는 통신이 **IOC**다.
>
> 근거: SWS OS 7.6 (p57~60), 7.7 (p61~77), 7.9 (p82~108), 10.2.9~10.2.11 (p208~213),
> SWS RTE 4.3.4 (p301~306), 4.6.1.3 (p367), 5.8.3~5.8.5 (p645~649), App. E.3.1 (p1176)
> 원본: [`AUTOSAR_SWS_OS.pdf`](../03_OS_Spec/AUTOSAR_SWS_OS.pdf) · [`AUTOSAR_SWS_RTE.pdf`](../../RTE/03_RTE_Spec/AUTOSAR_SWS_RTE.pdf)
> **Fault containment 개념 상세**: [`../05_Notes/S3_Protection_FaultContainment.md`](../05_Notes/S3_Protection_FaultContainment.md)

---

## 1. 한 장 요약

| 개념 | 정의 | 핵심 |
|---|---|---|
| **Core** | OS가 제어하는 실행 코어 | logical `CoreId` (`OS_CORE_ID_<n>`, `OS_CORE_ID_MASTER`). `OsNumberOfCores`로 오프라인 설정. 코어별 독립 스케줄 |
| **OS-Application** | Task/ISR/Counter/Alarm/ScheduleTable/Hook/TrustedFunction을 묶은 **fault containment 단위** | OS가 관리하는 객체. 모든 Task/ISR 등은 OS-App에 소속. Trusted / Non-trusted. 상태 `ACCESSIBLE / RESTARTING / TERMINATED` |
| **Partition** | ECU를 기능 단위로 나눈 **`EcucPartition`** (EcuC). SW-C와 BSW module을 담고, 독립적으로 stop/restart 가능 | OS 표현은 **OS-Application**. "One Partition will be implemented using one Os-Application" |
| **Locatable entity** | **하나의 코어에만** 완전히 위치해야 하는 객체 | R4.4 Multi-Core에서 **OS-Application**이 LE. Multi-Core에서는 SC와 무관하게 **필수** |
| **IOC** | OS-Application(= partition) 경계를 넘는 data 통신 | OS의 일부. Sender/Receiver만. RTE가 C/S를 S/R로 변환해 IOC 사용 |

> 한 줄: **Core는 실행의 축, Partition은 격리/배치의 축, 둘을 잇는 단위가 OS-Application이다.**

---

## 2. 관계도

```mermaid
flowchart TB
    subgraph ECU["ECU (Multi-Core)"]
        subgraph C0["Core 0 (logical CoreId 0)"]
            subgraph OA0["OS-Application A = Partition A (trusted)"]
                A0["Task / ISR2 / Counter / Alarm / ScheduleTable / Hook"]
            end
            subgraph OA1["OS-Application B = Partition B (non-trusted)"]
                B0["Task / ISR2 / Counter / Alarm / ScheduleTable / Hook"]
            end
        end
        subgraph C1["Core 1 (logical CoreId 1)"]
            subgraph OA2["OS-Application C = Partition C"]
                C0n["Task / ISR2 / Counter / Alarm / ScheduleTable / Hook"]
            end
        end
    end

    ECUC["EcucPartition (EcuC)"] -. "OsAppEcucPartitionRef (0..1)" .-> OA0
    ECUC -. "OsAppEcucPartitionRef" .-> OA1
    ECUC -. "OsAppEcucPartitionRef" .-> OA2
    CORE0["EcucCoreDefinition (EcuC)"] -. "OsApplicationCoreRef (0..1)" .-> OA0
    CORE0 -. "OsApplicationCoreRef" .-> OA1
    CORE1["EcucCoreDefinition (EcuC)"] -. "OsApplicationCoreRef" .-> OA2

    OA0 <-->|"IOC (같은 코어, 다른 OS-App)"| OA1
    OA1 <-->|"IOC (다른 코어 경계)"| OA2
```

| 관계 / 규칙 | 내용 | 근거 |
|---|---|---|
| Partition → OS-Application | `EcucPartition` 1개는 `OsApplication` 1개로 구현 | SWS RTE App. E.3.1 `ECUC_EcuC_00005` |
| OS-Application → Partition | `OsApplication`의 `OsAppEcucPartitionRef`(0..1)가 구현하는 `EcucPartition`을 가리킴 | SWS OS 10.2.9 `ECUC_Os_00392` |
| OS-Application → Core | `OsApplicationCoreRef`(0..1)가 바인딩할 코어(`EcucCoreDefinition`)를 가리킴 | SWS OS 10.2.9 `ECUC_Os_00393`, 7.9.3 `SWS_Os_00573` |
| OS-Application ↔ Core | OS-App은 **하나의 코어에만** 바인딩. 같은 OS-App의 모든 Task와 ISR은 같은 코어에서 실행 | SWS OS 7.9.3 `SWS_Os_00570/00571` |
| Multicore 필수 여부 | Multi-Core에서는 SC1/SC2 포함 **항상 OS-Application 필수** (R4.0부터). Single-Core에서는 SC3/SC4에서만 사용 | SWS OS 7.9.3, `SWS_Os_00764/00763` |
| 경계 의미 | Partition 경계는 **memory protection 경계 + (코어가 다르면) core 경계**. 경계를 넘으면 IOC | SWS OS 7.10.1, SWS RTE 4.3.4 |

> 용어 정리: ECU 설정(EcuC)에서는 `EcucPartition`, OS 스펙에서는 `OsApplication`을 쓴다.
> RTE SWS 4.3.4.4 원문: **"The OS representation of a partition is an OS Application."**

---

## 3. Core (Multi-Core)

### 3.1 Core 식별 · 설정

- `OsNumberOfCores` (`OsOS` 컨테이너): OS가 제어할 최대 코어 수. 오프라인 설정, 값이 없으면 1.
- 논리 CoreId 상수: `OS_CORE_ID_0` ~ `OS_CORE_ID_<OsNumberOfCores-1>`, `OS_CORE_ID_MASTER`.
- HW는 물리 CoreId를 주지만, 설정/매핑은 **논리 CoreId** 기준 (HW 독립).
  `GetCoreID()`가 물리 → 논리 매핑을 담당하며 **`StartOS()` 전에도 호출 가능**.
- OS가 제어하지 않는 코어는 `StartNonAutosarCore()`로 기동하며, 그 코어에서는 AUTOSAR 함수를 호출하면 안 된다.

### 3.2 Core 기동 / 종료

| API | 역할 | 주의 |
|---|---|---|
| `StartCore(CoreId, &rv)` | AUTOSAR OS가 제어할 코어 활성화 | 각 코어 1회만. **`StartOS()` 이후에는 호출 불가**(`E_OS_ACCESS`) |
| `StartNonAutosarCore(CoreId, &rv)` | AUTOSAR 밖 코어(다른 OS 또는 no OS) 활성화 | `StartOS()` 전후 모두 가능 |
| `StartOS(AppMode)` | 해당 코어의 OS 시작. 모든 AUTOSAR 코어에서 호출 | **2회 동기화**. 코어 간 AppMode가 같아야 함(또는 `DONOTCARE`, 최소 1개는 실제 mode) |
| `GetCoreID()` | 현재 논리 CoreId | `StartOS()` 전 호출 가능 |
| `GetNumberOfActivatedCores()` | 기동된 코어 수 | |
| `ShutdownAllCores(Status)` | **동기화된** 전체 종료 | 어느 코어에서든 호출 가능. 모든 코어 동기화 → global ShutdownHook |
| `ShutdownOS(Status)` | **해당 코어만** 종료 | R4.x mode management에서는 사용하지 않음. 모든 코어를 끄려면 각 코어에서 호출 |

**StartOS 2회 동기화 (SWS 7.9.4)**
1. 1차 동기화 → 모든 코어에서 **global StartupHook** 호출 (코어별 분기는 `GetCoreID()`로)
2. OS-Application별 StartupHook은 **그 OS-Application이 바인딩된 코어에서만** 호출
3. 2차 동기화 → 스케줄링 시작

> `StartCore()`로 활성화한 코어가 `StartOS()`를 호출하지 않으면 timeout이 없어 시스템이 hang할 수 있다.

**ShutdownAllCores** (SWS 7.9.7.1)
: OS-App별 ShutdownHook(바인딩된 코어에서) → 모든 코어 동기화 → global ShutdownHook(모든 코어).

### 3.3 코어별 독립 스케줄링

- 스케줄링은 **코어별로 독립**. 한 코어의 스케줄은 다른 코어의 스케줄을 고려하지 않는다.
- 같은 우선순위 Task라도 **같은 코어**에서는 activation 순서대로, **다른 코어**에서는 activation 순서가 보장되지 않는다.
- 낮은 우선순위 Task가 한 코어에서 높은 우선순위 Task와 병렬 실행될 수 있다.
- Non-preemptive Task는 자기 코어에서만 선점되지 않는다. (다른 코어는 병렬 실행)
- Task/ISR은 스케줄링 알고리즘으로 코어를 바꿀 수 없다.
- `DisableAllInterrupts` / `SuspendAllInterrupts` / `SuspendOSInterrupts` 등 interrupt 제어는 **호출한 코어에만** 적용된다.

### 3.4 Cross-core 호출 규칙 (SWS 7.9.8 표 + 각 절)

| 구분 | API / 동작 | 비고 |
|---|---|---|
| **Cross-core 가능** (access rights 허용 시) | `ActivateTask`, `ChainTask`, `SetEvent`, `GetTaskState`, `GetApplicationState`, `TerminateApplication` | `ActivateTask`/`SetEvent`는 **동기** 호출(원격 코어에서 처리 완료 후 반환). 오류 시 ErrorHook은 **호출한 코어**에서 실행 |
| **Cross-core 가능** (Alarm) | `SetRelAlarm`, `SetAbsAlarm`, `CancelAlarm`, `GetAlarm`, `GetAlarmBase` | 단, Alarm은 **같은 코어의 Counter**에만 바인딩 가능. 만료 시 다른 코어 Task activation/Event set 가능 |
| **Cross-core 가능** (ScheduleTable) | `StartScheduleTableAbs/Rel`, `StopScheduleTable`, `GetScheduleTableStatus` | ScheduleTable도 **같은 코어의 Counter**에만 바인딩. 만료 시 다른 코어 Task/Event 가능 |
| **Cross-core 불가** | `GetCounterValue`, `GetElapsedValue`, `IncrementCounter` | Counter는 소속 OS-App의 코어에서만 증가. 다른 코어에서 접근 금지 |
| **Cross-core 불가** | `CallTrustedFunction` (다른 코어 대상이면 `E_OS_ACCESS`) | Trusted function은 **같은 코어**의 OS-App 것만 호출 가능 |
| **Cross-core 불가** | Resource 사용 | OS generator가 다른 코어 Task/ISR 간 Resource 참조를 **오프라인 거부** |
| **같은 코어만** | `AllowAccess`, `GetTaskID`, `Disable/Enable/Suspend/ResumeAllInterrupts`, `Suspend/ResumeOSInterrupts` | interrupt 제어는 로컬 코어에만 영향 |
| **신규 API** | `GetCoreID`, `GetNumberOfActivatedCores`, `StartCore`, `StartNonAutosarCore`, `ShutdownAllCores`, `GetSpinlock`, `ReleaseSpinlock`, `TryToGetSpinlock` | |
| **비동기 변형** | `ActivateTaskAsyn`, `SetEventAsyn` | 오류를 반환하지 않고 (global) ErrorHook만 호출 |

> Cross-core 불가 API를 cross-core 대상으로 호출하면 extended status에서 **`E_OS_CORE`** 를 반환한다. (SWS_Os_00589)

### 3.5 Spinlock vs Resource

| 구분 | Resource | Spinlock |
|---|---|---|
| 보호 범위 | **같은 코어** Task/ISR 간 | **다른 코어** Task/ISR 간 |
| 대기 방식 | priority ceiling protocol (Task priority 일시 상승) | busy-wait (polling), `GetSpinlock`은 얻을 때까지 대기, `TryToGetSpinlock`은 실패 시 반환 |
| API | `GetResource`, `ReleaseResource` | `GetSpinlock`, `ReleaseSpinlock`, `TryToGetSpinlock` |
| 호출 문맥 | Task / ISR | Task / Cat2 ISR (Cat1 ISR에서 호출 시 동작 정의 안 됨) |
| 같은 코어 사용 | 대상 | **금지** — 같은 코어 Task/ISR에 할당된 spinlock을 잡으려 하면 오류 |
| 중첩/순서 | 엄격 LIFO (`ReleaseResource` 위반 시 `E_OS_NOFUNC`) | `OsSpinlockSuccessor`로 정의한 순서로만 중첩, 엄격 LIFO, cycle 금지(오프라인 검사) |
| 설정 | `OsResource` + 접근 권한 | `OsSpinlock` + `OsSpinlockSuccessor` + 접근 권한, `OsSpinlockLockMethod` |

- **Resource와 Spinlock은 OS-Application에 소유되지 않는다.** 사용하려면 접근 권한을 명시적으로 부여해야 한다.
- Spinlock을 잡은 상태에서 `TerminateTask`/`ChainTask`/`WaitEvent`/`Schedule` 호출 → `E_OS_SPINLOCK`.
  강제 종료(protection hook 등) 시 점유 중인 spinlock은 OS가 자동 해제한다.
- `OsSpinlockLockMethod`로 spin 중 간섭을 OS가 자동으로 막을 수 있다(예: interrupt suspend).

---

## 4. Partition / OS-Application

### 4.1 OS-Application이 담는 것

- **소속 객체**: Task, ISR, Counter, Alarm, ScheduleTable, Hook(Startup/Shutdown/Error), TrustedFunction, (선택) restart task
- **소속되지 않는 것**: Resource, Spinlock → 접근 권한만 명시적으로 부여
- 같은 OS-Application 안의 객체는 서로 접근 가능. 다른 OS-Application 객체 접근은 **설정으로 허용된 경우에만** 가능.
- OS-Application 사용 시 모든 Task/ISR/Counter/Alarm/ScheduleTable은 **반드시** 어느 OS-Application에 소속되어야 한다.
- 권한/소속 확인 API: `GetApplicationID`, `GetCurrentApplicationID`, `CheckObjectOwnership`, `CheckObjectAccess`
- Cat1 ISR을 OS-Application과 함께 쓰면 Cat1 ISR은 **trusted OS-Application** 소속이어야 한다.

### 4.2 Trusted vs Non-trusted

| 구분 | Trusted | Non-trusted |
|---|---|---|
| 실행 모드 | privileged mode 가능 | non-privileged mode만 |
| memory 접근 | unrestricted (`OsTrustedApplicationWithProtection=TRUE`면 write 보호) | 제한, MPU로 보호 |
| OS API | unrestricted | 제한, 접근 검사 대상 |
| timing protection | monitoring/protection 비활성 가능 | 항상 적용 |
| fault 가정 | OS는 trusted가 memory fault를 내지 않는다고 가정. fault 시 system shutdown 가능성 | fault 격리/복구 대상 (`ProtectionHook`) |
| TrustedFunction | 제공 가능 | 호출만 가능 (권한 필요) |

> 상세: [`S3_Protection_Trusted_NonTrusted.md`](S3_Protection_Trusted_NonTrusted.md) — 위 비교의 근거, `CallTrustedFunction` 흐름/스케줄링·타이밍 규칙, RTE Trusted Partition·포인터 검증

### 4.3 OS-Application 상태와 수명

```mermaid
stateDiagram-v2
    [*] --> APPLICATION_ACCESSIBLE: StartOS() 후,<br/>StartupHook 전
    APPLICATION_ACCESSIBLE --> APPLICATION_RESTARTING: TerminateApplication(RESTART)<br/>또는 ProtectionHook(PRO_TERMINATEAPPL_RESTART)
    APPLICATION_RESTARTING --> APPLICATION_ACCESSIBLE: AllowAccess()
    APPLICATION_ACCESSIBLE --> APPLICATION_TERMINATED: TerminateApplication(NO_RESTART)<br/>또는 ProtectionHook(PRO_TERMINATEAPPL)
    APPLICATION_RESTARTING --> APPLICATION_TERMINATED: restart 실패/<br/>OsRestartTask 없음
```

| 상태 | 의미 | 다른 OS-App의 객체 접근 |
|---|---|---|
| `APPLICATION_ACCESSIBLE` | 정상. OS-App 시작 직후 기본 상태 | 허용 (설정된 권한 범위) |
| `APPLICATION_RESTARTING` | restart 중 | 거부 (`E_OS_ACCESS`) |
| `APPLICATION_TERMINATED` | 종료됨, 상태가 바뀌지 않음 | 거부 (`E_OS_ACCESS`) |

**종료 시 OS가 하는 일 (SWS_Os_00447 / 7.8)**
- OS-App의 모든 running/ready/waiting Task/ISR 종료
- OS-App의 ISR interrupt source 비활성화 (Cat2 ISR 소속 interrupt 포함)
- OS-App의 모든 Alarm 취소, ScheduleTable 중지
- 점유 중인 spinlock 자동 해제

**API 규칙**
- `TerminateApplication(App, RESTART | NO_RESTART)`: caller가 소속 OS-App이면 반환하지 않음(자기 자신 종료). 다른 OS-App이면 반환.
  Non-trusted는 **자기 OS-App만** 종료 가능. Trusted는 다른 OS-App도 종료 가능.
- `RESTART`: `OsRestartTask`가 설정되어 있으면 활성화하고 상태를 `APPLICATION_RESTARTING`으로. `OsRestartTask`가 없으면 restart는 일어나지 않는다.
- ProtectionHook이 `PRO_TERMINATEAPPL_RESTART`를 반환했는데 `OsRestartTask`가 없으면 `ShutdownOS()`.
- `AllowAccess()`: 호출한 OS-App 자신의 상태를 `RESTARTING → ACCESSIBLE`로 변경 (그 외 상태면 `E_OS_STATE`).
- `GetApplicationState()`로 상태 조회.

### 4.4 Partition(= OS-Application) stop / restart 흐름

```
[Protection error] OS가 ProtectionHook 호출 → PRO_TERMINATEAPPL_RESTART 반환
  │  (일반 종료 API TerminateApplication(A, RESTART)도 OS 상태 전이는 동일)
  │  - 대상 OS-App A의 Task/ISR 종료, Alarm/ScheduleTable 중지, interrupt 비활성
  │  - A의 상태 → APPLICATION_RESTARTING (다른 OS-App에서 A 객체 접근 시 E_OS_ACCESS)
  │  - OsRestartTask 활성화
  ▼
[ProtectionHook 문맥] RTE에 통지 (1회, flag 설정 수준으로 최소화)
  │  - Rte_PartitionTerminated_<PID>() : partition 종료/재시작 시작 통지
  │  - Rte_PartitionRestarting_<PID>() : restart 가능한 partition의 재시작 시작 통지
  │    → RTE는 해당 partition으로/부터의 통신을 무시하고 runnable을 실행하지 않음
  ▼
[OsRestartTask 문맥]
  │  - AllowAccess() : A의 상태 APPLICATION_RESTARTING → APPLICATION_ACCESSIBLE
  │  - Rte_RestartPartition_<PID>() : RTE 초기 환경 복원 + 통신 재개
  │    (initial values, modes, queued events, sequence counters 등)
  ▼
정상 동작 재개
```

> SWS RTE는 `Rte_PartitionTerminated`/`Rte_PartitionRestarting`을 **ProtectionHook 문맥에서만, partition당 1회** 호출하도록 제약한다
> (`SWS_Rte_CONSTR_09039`, `SWS_Rte_CONSTR_09040`).

| RTE API | 호출 문맥 | 역할 |
|---|---|---|
| `Rte_PartitionTerminated_<PID>()` | ProtectionHook (1회) | partition이 종료/재시작됨을 통지. 이후 RTE는 해당 partition과의 통신을 무시 |
| `Rte_PartitionRestarting_<PID>()` | ProtectionHook (1회) | restart 가능한 partition이 재시작 중임을 통지. 통신 무시, 추후 재시작 가능 |
| `Rte_RestartPartition_<PID>()` | 해당 partition의 `RestartTask` | RTE 리소스/초기 환경 복원, 통신 재개. `PartitionTerminated`/`PartitionRestarting`으로 stop 통지되지 않았으면 무시 |

- RTE는 `Rte_PartitionTerminated`/`Rte_PartitionRestarting`에서 **flag 설정만** 하고 실제 정리는 다른 Task로 지연한다. (ProtectionHook 문맥은 partition-local data가 일관되지 않을 수 있음)
- `PartitionCanBeRestarted=TRUE`인 partition의 SW-C는 restart를 견딜 수 있어야 한다 (`handleTerminationAndRestart = canBeTerminatedAndRestarted`).
- Partition 경계 통신은 inter-ECU와 유사한 **connectionless** 의미론: 수신 partition이 stop이어도 송신은 성공, 송신 partition이 stop이면 수신은 timeout으로 통지.

### 4.5 설정 매핑 (`EcucPartition` ↔ `OsApplication`)

| 컨테이너 / 파라미터 | 소속 | 의미 |
|---|---|---|
| `EcucPartition` (`ECUC_EcuC_00005`) | EcuC | ECU 위 partition 정의. **하나의 partition은 하나의 OS-Application으로 구현** |
| `EcucPartitionBswModuleExecution` | `EcucPartition` | 이 partition이 BSW module을 실행함 (BSW는 이런 partition에서만 실행 가능) |
| `EcucPartitionQmBswModuleExecution` | `EcucPartition` | 이 partition이 QM BSW를 실행함 |
| `PartitionCanBeRestarted` | `EcucPartition` | partition restart 가능 여부. TRUE면 partition 내 SW가 restart를 처리할 수 있어야 함 |
| `EcucPartitionSoftwareComponentInstanceRef` | `EcucPartition` | 이 partition에서 실행할 SW-C instance 참조 |
| `EcucPartitionBswModuleDistinguishedPartition` | `EcucPartition` | BSW module의 abstract partition을 concrete partition에 매핑 |
| `OsAppEcucPartitionRef` (`ECUC_Os_00392`) | `OsApplication` | 이 OS-Application이 구현하는 `EcucPartition` 참조 (0..1) |
| `OsApplicationCoreRef` (`ECUC_Os_00393`) | `OsApplication` | 이 OS-Application이 바인딩되는 core(`EcucCoreDefinition`) 참조 (0..1) |
| `OsTrusted` | `OsApplication` | trusted 여부 (default false) |
| `OsTrustedApplicationWithProtection` | `OsApplication` | trusted도 memory protection 적용할지 |
| `OsRestartTask` | `OsApplication` | restart 시 활성화할 Task (0..1) |
| `OsApplicationHooks` | `OsApplication` | `OsAppStartupHook`, `OsAppShutdownHook`, `OsAppErrorHook` |
| `OsApplicationTrustedFunction` | `OsApplication` | `OsTrustedFunctionName` (제공할 trusted function) |

### 4.6 다른 모듈에서의 partition

| 모듈 | partition 관련 지점 | 문서 |
|---|---|---|
| **RTE** | partition별로 RTE 실행 논리가 분할됨. inter-partition 통신은 IOC/SchM 사용. partition stop/restart 시 `Rte_Partition*` API | [`RTE/03_RTE_Spec/README.md`](../../RTE/03_RTE_Spec/README.md), SWS RTE 4.3.4 · 4.6.1.3 · 5.8.3~5.8.5 |
| **BswM** | partition별 `BswMConfig` 1개. `BswM_BswMPartitionRestarted()`(partition 재시작 통지), `BswM_WdgM_RequestPartitionReset()`(WdgM의 reset 요청) | [`BswM/99_Cheatsheet/README.md`](../../BswM/99_Cheatsheet/README.md), [`IMMEDIATE_vs_DEFERRED.md`](../../BswM/99_Cheatsheet/S2_Arbitration_IMMEDIATE_vs_DEFERRED.md) |
| **WdgM** | supervised entity가 `WdgMEcucPartitionRef`로 partition 참조. local FAILED 시 BswM에 partition reset 요청 | [`WdgM/99_Cheatsheet/README.md`](../../WdgM/99_Cheatsheet/README.md), [`03_failure_to_reset.md`](../../WdgM/06_Diagrams/S5_FailureAPI_failure_to_reset.md) |
| **EcuM** | multi-core에서 core마다 EcuM instance, master가 전체 조정 | [`EcuM/00_ROADMAP.md`](../../EcuM/00_ROADMAP.md) |

---

## 5. 경계별 통신

### 5.1 판단표

| 송신 → 수신 | 경계 | 메커니즘 |
|---|---|---|
| 같은 OS-Application (= 같은 partition, 같은 코어) | 없음 | RTE 내부 통신 (direct call 최적화 가능: sync + `canBeInvokedConcurrently` + no task mapping 등) |
| 다른 OS-Application, 같은 코어 | memory protection 경계 | RTE → **IOC** (`IocSend_<Id>` / `IocReceive_<Id>`) |
| 다른 OS-Application, 다른 코어 | core 경계 (+ partition) | RTE → **IOC** |
| 다른 ECU | ECU 경계 | COM |

> 같은 OS-Application이면서 다른 코어인 경우는 **없다** — OS-Application은 하나의 코어에만 바인딩된다.
> 같은 OS-Application 안에서는 IOC를 쓰지 않는 것이 원칙(더 비효율적). 단, N:1 통신에서 모든 sender/receiver가
> 같은 OS-Application에 있지 않으면 IOC를 사용해야 한다.

### 5.2 IOC 핵심

| 항목 | 내용 |
|---|---|
| 소속 | **OS의 일부** (`SWS_Os_00671`). OS가 protection boundary를 넘을 수 있음 |
| 통신 형태 | **Sender/Receiver만**. C/S는 RTE가 S/R로 변환 |
| Multiplicity | 1:1, N:1, N:M (**N:M은 unqueued만**) |
| Queue | queued(FIFO, event semantics) / unqueued(last-is-best, data semantics). queued는 queue length 설정 |
| 데이터 | atomic operation당 하나의 data item (1:1은 여러 item 동시 전송 가능, endianness 변환 없음) |
| 일관성 | queued 순서 유지, 데이터 atomic, lock 메커니즘(interrupt lock/spinlock/lock-free)은 표준화되지 않음 |
| Notification | receiver callback(Cat2 ISR/trap 문맥 가능) 또는 RTE polling. callback에서 runnable을 실행하면 안 됨 |
| Reentrancy | **non-reentrant** — 같은 IOC API를 동시에 호출 금지 |
| Cross-core signaling | 가능: task activation, schedule table, event, alarm, spinlock. **불가**: OS Resource, `DisableAllInterrupts` |

### 5.3 IOC 생성 순서 (SWS OS 7.10.6)

1. ECU Configuration에서 SW-C/BSW module의 OS-Application·코어 배치를 정의
2. **RTE generator**: data element별 `IocSend_<Id>`/`IocReceive_<Id>` 호출과
   **IOC Configuration Description**(XML, communication operation별 block) 생성
3. **IOC/OS generator**: IOC Configuration Description + HW description으로 IOC 코드와 `Ioc.h` 생성

### 5.4 IOC가 하지 않는 것

- Client/Server 직접 통신 (RTE가 S/R로 변환)
- N:M queued 통신, endianness 변환
- IOC channel 측정/계측 표준 지원
- SW-C의 직접 IOC 호출 (SW-C는 RTE를 통해서만; BSW도 원칙적으로 RTE 경유, CDD만 예외적으로 직접 IOC configuration 작성 가능)

---

## 6. 설정 컨테이너 요약 (Core / Partition 관련)

| 컨테이너 | 주요 파라미터 | 역할 |
|---|---|---|
| `OsOS` | `OsNumberOfCores`, `OsScalabilityClass`, hooks, `OsStatus` | 제어 코어 수, SC, system hook |
| `OsApplication` | `OsTrusted`, `OsTrustedApplicationWithProtection`, `OsApplicationCoreRef`, `OsAppEcucPartitionRef`, `OsRestartTask`, `OsAppTaskRef/IsrRef/AlarmRef/CounterRef/ScheduleTableRef`, `OsApplicationHooks`, `OsApplicationTrustedFunction` | OS-Application = partition의 OS 표현 |
| `OsSpinlock` | `OsSpinlockSuccessor`, `OsSpinlockAccessingApplication`, `OsSpinlockLockMethod` | 코어 간 mutual exclusion |
| `OsResource` | `OsResourceProperty`, `OsResourceAccessingApplication` 등 | 같은 코어 내 mutual exclusion |
| `OsIoc` | communication, queue, data property | OS-Application 경계 data 통신 |
| `EcucPartition` (EcuC) | `EcucPartitionBswModuleExecution`, `EcucPartitionQmBswModuleExecution`, `PartitionCanBeRestarted`, `EcucPartitionSoftwareComponentInstanceRef`, `EcucPartitionBswModuleDistinguishedPartition` | ECU 기능/격리 단위 |
| `EcucCoreDefinition` (EcuC) | CoreId | `OsApplicationCoreRef`의 대상 |

---

## 7. 자주 헷갈리는 포인트

1. **OS-Application과 Partition은 "완전히 같은 말"이라기보다, Partition의 OS 표현이 OS-Application**이다.
   EcuC에서 `EcucPartition`으로 정의하고, OS 설정에서 `OsAppEcucPartitionRef`로 연결한다. (partitioned 시스템에서는 1:1)
2. **OS-Application은 Multi-Core에서 SC1/SC2라도 필수**다. (memory protection을 안 쓰더라도 코어 배치 단위로 필요)
3. **OS-Application은 하나의 코어에만 바인딩**된다. "같은 OS-App, 다른 코어"는 존재하지 않는다.
4. **Resource는 같은 코어, Spinlock은 코어 간**. Resource를 다른 코어 Task끼리 공유하면 OS generator가 거부한다.
5. **Counter는 소속 코어에서만 증가**하고, Alarm/ScheduleTable은 같은 코어의 Counter에만 연결된다.
   (하지만 Alarm/ScheduleTable을 조작하는 API와 만료 시 Task/Event 동작은 cross-core 가능)
6. **`CallTrustedFunction`은 같은 코어만**. 다른 코어 대상이면 `E_OS_ACCESS`.
7. **IOC는 같은 OS-Application 안에서 쓰지 않는다.** 같은 경계 안은 RTE가 직접 처리한다.
8. **Partition restart 통지 API는 ProtectionHook 문맥에서 호출**되고(`Rte_PartitionTerminated`/`Rte_PartitionRestarting`),
   실제 RTE 환경 복원은 `RestartTask` 문맥의 `Rte_RestartPartition`에서 한다.
9. **`AllowAccess()`는 자기 OS-App 상태만** `RESTARTING → ACCESSIBLE`로 바꾼다.
10. **BswM/WdgM의 "partition reset"** 은 OS-Application restart와 연결되지만, WdgM이 직접 OS를 호출하지 않고
    `BswM_WdgM_RequestPartitionReset()`으로 BswM에 요청한다.
11. **StartOS는 2번 동기화**한다. global StartupHook은 모든 코어, OS-App별 StartupHook은 바인딩된 코어에서만 실행된다.
12. **`StartCore()`는 `StartOS()` 이후 호출 불가**(`E_OS_ACCESS`), `ShutdownOS()`는 해당 코어만 종료.

---

## 8. 체크 질문 (답을 가리고 풀어보기)

1. Core, OS-Application, Partition의 관계를 한 문장으로 설명하시오.
2. Multi-Core에서 OS-Application이 SC1/SC2에서도 필요한 이유는?
3. OS-Application을 코어에 바인딩하는 설정 파라미터는?
4. Partition을 OS-Application에 연결하는 설정 파라미터는?
5. 같은 OS-Application의 Task와 ISR이 서로 다른 코어에서 실행될 수 있는가?
6. Cross-core 호출이 가능한 API 4개와 불가능한 API 4개를 드시오.
7. Counter, Alarm, ScheduleTable의 cross-core 제약은?
8. `E_OS_CORE`는 언제 반환되는가?
9. Resource와 Spinlock의 보호 범위·대기 방식을 비교하시오.
10. OS-Application이 `APPLICATION_RESTARTING`일 때 다른 OS-App에서 그 객체에 접근하면?
11. `AllowAccess()`와 `OsRestartTask`의 역할은?
12. `Rte_PartitionTerminated`, `Rte_PartitionRestarting`, `Rte_RestartPartition`의 호출 문맥과 역할은?
13. 같은 코어의 다른 OS-Application, 다른 코어의 OS-Application과 통신할 때 각각 무엇을 쓰나?
14. IOC가 지원하는 통신 형태와 지원하지 않는 통신 형태는?
15. IOC 생성 3단계에서 RTE generator와 IOC/OS generator는 각각 무엇을 만드나?
16. StartOS의 2회 동기화 지점과 StartupHook 호출 규칙은?
17. Trusted와 Non-trusted OS-Application의 차이 3가지는?
18. `TerminateApplication(RESTART)` 시 `OsRestartTask`가 없으면 어떻게 되나?

---

## 9. 연결 문서

- OS Entity 목록: [`S1_Core_OS_Entities.md`](S1_Core_OS_Entities.md)
- Trusted / Non-trusted: [`S3_Protection_Trusted_NonTrusted.md`](S3_Protection_Trusted_NonTrusted.md)
- 로드맵: [`../00_ROADMAP.md`](../00_ROADMAP.md) Stage 4
- SWS OS: [`../03_OS_Spec/README.md`](../03_OS_Spec/README.md) §5~6, §9
- 요구사항: [`../02_Requirements/README.md`](../02_Requirements/README.md) §2.4, §2.6 (`SRS_Os_11001`, `SRS_Os_80005` 등)
- 다이어그램: [`../06_Diagrams/S4_MultiCore_multicore_ioc.md`](../06_Diagrams/S4_MultiCore_multicore_ioc.md), [`../06_Diagrams/S3_Protection_protection.md`](../06_Diagrams/S3_Protection_protection.md)
- 관련 모듈: [`../04_Related_Modules/README.md`](../04_Related_Modules/README.md) §2, [`Sx_연계_RTE_Companion.md`](../04_Related_Modules/Sx_연계_RTE_Companion.md)
- RTE 스펙: [`../../RTE/03_RTE_Spec/README.md`](../../RTE/03_RTE_Spec/README.md) §8 (partition restart)
- 치트시트: [`../99_Cheatsheet/README.md`](../99_Cheatsheet/README.md) §5
