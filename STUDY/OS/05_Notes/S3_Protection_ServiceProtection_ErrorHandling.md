# Service Protection & Error Handling — 오류 코드, ErrorHook, ProtectionHook

> 근거: SWS OS **7.7.3** (p70~76), **7.8** (p78~81), **7.1.2** (p36~39), **7.12.2** (p119~120), **8.1~8.4** (p128~193), **9.2~9.3** (p195~196)
> 관련: [`S3_Protection_Trusted_NonTrusted.md`](../01_Concept/S3_Protection_Trusted_NonTrusted.md) · [`S4_MultiCore_Core_and_Partition.md`](../01_Concept/S4_MultiCore_Core_and_Partition.md) §4.3~4.4 · [`06_Diagrams/S3_Protection_protection.md`](../06_Diagrams/S3_Protection_protection.md) · [`S5_Scalability_Hook_Functions.md`](S5_Scalability_Hook_Functions.md) · [`S3_Protection_TimingProtection.md`](S3_Protection_TimingProtection.md) · [`S3_Protection_StackMonitoring.md`](S3_Protection_StackMonitoring.md)

---

## 0. 한 줄 요약

> **Protection 3종(Memory/Timing/Service) 중 Service Protection**은 "잘못된 API 사용"을 OS가 막아 오류 코드/ErrorHook으로 알려주는 기능이다.
> **ErrorHook**은 "서비스 호출이 실패"했을 때(호출자가 오류를 돌려받음), **ProtectionHook**은 "보호 위반(fault)"이 발생했을 때(OS가 복구 정책을 물음) 호출된다.
> 두 hook의 목적·문맥·반환값을 섞지 않는 것이 핵심이다.

---

## 1. Service Protection 5개 범주 (SWS OS 7.7.3)

| # | 범주 (절) | 대표 상황 | OS 반응 / 오류 |
|---|---|---|---|
| 1 | **Invalid object parameter or out of range value** (7.7.3.1) | 잘못된 Task/Alarm/Resource ID, 범위 밖 tick 값, NULL pointer, 쓸 수 없는 out-param 주소 | `E_OS_ID`, `E_OS_VALUE`, `E_OS_PARAM_POINTER`, `E_OS_ILLEGAL_ADDRESS` |
| 2 | **Service calls from wrong context** (7.7.3.2) | Task 전용 API를 ISR에서 호출, Cat1 ISR에서 OS 서비스 호출, Task가 `TerminateTask()` 없이 반환, Cat2 ISR이 interrupt/resource를 원복하지 않고 종료 | `E_OS_CALLEVEL` 등, 누락 원복은 OS가 대신 수행 + ErrorHook(`E_OS_MISSINGEND`/`E_OS_DISABLEDINT`/`E_OS_RESOURCE`) |
| 3 | **Services with undefined behaviour** (7.7.3.3) | 대응되는 disable 없이 enable/resume 호출, 인터럽트 금지 상태에서 다른 OS 서비스 호출 | no-op 또는 서비스 무시 + `E_OS_DISABLEDINT` |
| 4 | **Service restrictions for non-trusted OS-Applications** (7.7.3.4) | non-trusted가 `ShutdownOS()` 호출, 다른 OS-App 종료 시도 | 무시 / `E_OS_ACCESS` |
| 5 | **Service calls on objects in different OS-Applications** (7.7.3.5) | 접근 권한 없는 객체, 상태가 `APPLICATION_ACCESSIBLE`이 아닌 OS-App의 객체 접근, cross-core 불가 API를 cross-core 대상에 호출 | `E_OS_ACCESS`, `E_OS_CORE` |

### 1.1 잘못된 파라미터/값

- **extended status**에서 모든 pointer 인자를 검사해 NULL이면 `E_OS_PARAM_POINTER` (`SWS_Os_00566`).
- out-parameter로 받은 주소가 호출 OS-Application이 쓸 수 없는 주소면 `E_OS_ILLEGAL_ADDRESS` (`SWS_Os_00051`).
- `SetRelAlarm`의 `increment == 0` → standard/extended 모두 `E_OS_VALUE` (`SWS_Os_00304`).
- ScheduleTable API의 offset/start 범위 검사 → `E_OS_VALUE` (예: `StartScheduleTableRel`의 Offset이 0이거나 `OsCounterMaxAllowedValue - InitialOffset` 초과, `SWS_Os_00332`, `SWS_Os_00276`).

### 1.2 잘못된 호출 문맥

> API별 호출 가능 문맥 매트릭스(SWS OS 7.7.3.2 Tab.1): [`S6_API_OS_API_Reference.md`](S6_API_OS_API_Reference.md) §2

- 잘못된 문맥(Task/ISR/Hook 종류 불일치)에서 서비스를 호출하면 **아무 동작도 하지 않고** `E_OS_CALLEVEL`(또는 서비스의 invalid value)을 반환한다 (`SWS_Os_00088`). 단, Cat1 ISR에서 허용된 서비스는 예외.
- **Task가 `TerminateTask()`/`ChainTask()` 없이 entry function에서 반환**:
  - OS가 해당 Task를 종료 (`SWS_Os_00052`), PostTaskHook이 있으면 호출
  - 보유 중이던 OSEK Resource 해제 (`SWS_Os_00070`), 인터럽트 금지 상태 원복 (`SWS_Os_00239`)
  - ErrorHook 설정 시 `E_OS_MISSINGEND` 통지 (`SWS_Os_00069`)
- **Cat2 ISR이 interrupt disable/suspend를 원복하지 않고 종료**: OS가 원복 + ErrorHook에 `E_OS_DISABLEDINT` (`SWS_Os_00368`).
- **Cat2 ISR이 `GetResource()` 후 `ReleaseResource()` 없이 종료**: OS가 해제 + ErrorHook에 `E_OS_RESOURCE` (`SWS_Os_00369`).

### 1.3 정의되지 않은 동작의 명시적 처리

- 대응되는 `DisableAllInterrupts()`/`SuspendAllInterrupts()`/`SuspendOSInterrupts()` 없이 `Enable...`/`Resume...`을 호출하면 **OS는 아무 동작도 하지 않는다** (`SWS_Os_00092`).
- Task/ISR/Hook이 인터럽트를 disable/suspend한 상태에서 (인터럽트 서비스를 제외한) 다른 OS 서비스를 호출하면 **서비스를 무시하고**, StatusType을 반환하는 서비스라면 `E_OS_DISABLEDINT`를 반환한다 (`SWS_Os_00093`).

### 1.4 non-trusted / 다른 OS-Application 접근

- non-trusted OS-Application이 `ShutdownOS()`를 호출하면 **무시**된다 (`SWS_Os_00054`).
- 접근 권한(`Os*AccessingApplication`)이 없는 객체를 대상으로 서비스를 호출하면 `E_OS_ACCESS` (`SWS_Os_00056`).
- 대상 OS-Application이 `APPLICATION_ACCESSIBLE`이 아니면(RESTARTING/TERMINATED) 다른 OS-App의 객체 접근을 거부하고 `E_OS_ACCESS` (`SWS_Os_00504`, `SWS_Os_00509`).
- cross-core를 지원하지 않는 API를 다른 코어 대상에 호출하면 extended status에서 `E_OS_CORE` (`SWS_Os_00589`). 단 `CallTrustedFunction`이 다른 코어 대상이면 `E_OS_ACCESS` (`SWS_Os_00623`).

> Trusted/non-trusted의 전체 권한 비교·TrustedFunction 규칙은 [`S3_Protection_Trusted_NonTrusted.md`](../01_Concept/S3_Protection_Trusted_NonTrusted.md) 참조.

---

## 2. StatusType / 오류 코드 정리

> 정확한 standard/extended 구분·반환 조건은 SWS OS **8.1.1 / 8.3** 및 OSEK 명세를 함께 확인. 아래는 본문에 등장하는 주요 코드.

| 코드 | 의미 | 등장 상황(예) |
|---|---|---|
| `E_OK` | 성공 | — |
| `E_OS_ACCESS` | 접근 권한 없음 / 허용되지 않은 조작 | 권한 없는 객체(`SWS_Os_00056`), non-ACCESSIBLE OS-App 객체(`SWS_Os_00509`), non-trusted의 다른 OS-App 종료 시도 등 |
| `E_OS_CALLEVEL` | 호출 문맥 오류 | Task 전용 API를 ISR/Hook에서 호출 (`SWS_Os_00088`) |
| `E_OS_ID` | 잘못된 객체 ID | `SWS_Os_00509` 계열 각 API의 invalid ID (extended) |
| `E_OS_VALUE` | 파라미터 범위 오류 | `SetRelAlarm(increment=0)` (`SWS_Os_00304`), ScheduleTable offset/start 범위 |
| `E_OS_PARAM_POINTER` | NULL pointer (extended) | `SWS_Os_00566` |
| `E_OS_ILLEGAL_ADDRESS` | out-param 주소가 쓰기 불가 | `SWS_Os_00051` |
| `E_OS_NOFUNC` | 해당 동작 수행 불가 | Resource/Spinlock LIFO 위반(`SWS_Os_00801`), 이미 stopped인 table stop 등 |
| `E_OS_STATE` | 객체 상태가 요청과 불일치 | 이미 시작된 ScheduleTable 재시작 등 |
| `E_OS_LIMIT` | Task activation 한도 초과 | 직접 `ActivateTask()`는 반환값, Alarm/ScheduleTable expiry action에서는 ErrorHook로 통지 (`SWS_Os_00321`) → [`S2_Timing_Alarm_vs_ScheduleTable.md`](S2_Timing_Alarm_vs_ScheduleTable.md) §1.1 |
| `E_OS_RESOURCE` | Resource를 해제하지 않고 종료 | Cat2 ISR 누수 시 ErrorHook (`SWS_Os_00369`) |
| `E_OS_DISABLEDINT` | 인터럽트 금지 상태에서 서비스 호출 / ISR 원복 누락 | `SWS_Os_00093`, `SWS_Os_00368` |
| `E_OS_MISSINGEND` | Task가 `TerminateTask`/`ChainTask` 없이 반환 | `SWS_Os_00069` |
| `E_OS_CORE` | cross-core 불가 서비스를 다른 코어 대상으로 호출 (extended) | `SWS_Os_00589` |
| `E_OS_SPINLOCK` | Spinlock 보유 상태에서 금지된 서비스 호출 (extended) | `WaitEvent`(`SWS_Os_00622`), `Schedule`(`SWS_Os_00624`), `TerminateTask`/`ChainTask`(`SWS_Os_00612`) |
| `E_OS_SERVICEID` | 정의되지 않은 Trusted Function index | `CallTrustedFunction` 시 ErrorHook (`SWS_Os_00100`) |
| `E_OS_STACKFAULT` | Stack Monitoring fault | ProtectionHook/ShutdownOS (`SWS_Os_00068`, `SWS_Os_00396`) |
| `E_OS_PROTECTION_MEMORY` | Memory protection 위반 | ProtectionHook (`SWS_Os_00044`) |
| `E_OS_PROTECTION_TIME` | Execution Budget 초과 | ProtectionHook (`SWS_Os_00064`, `SWS_Os_00210`) |
| `E_OS_PROTECTION_ARRIVAL` | Time Frame(최소 도착 간격) 위반 | ProtectionHook (`SWS_Os_00466`, `SWS_Os_00467`, `SWS_Os_00048`) |
| `E_OS_PROTECTION_LOCKED` | Resource/Interrupt Lock Budget 초과 | ProtectionHook (`SWS_Os_00033`, `SWS_Os_00037`) |
| `E_OS_PROTECTION_EXCEPTION` | HW exception (div0, illegal instruction 등) | ProtectionHook (`SWS_Os_00245`) |

> `E_OS_PROTECTION_*`, `E_OS_STACKFAULT`, `E_OS_SERVICEID` 등은 **보호 오류/감지 status**로 ProtectionHook 또는 ErrorHook의 인자로 전달되는 경우가 많다. 서비스 반환값과 혼동하지 말 것.

---

## 3. ErrorHook — "서비스 오류" 처리

### 3.1 호출 흐름

```mermaid
sequenceDiagram
    autonumber
    participant T as Task / ISR / Hook
    participant OS as OS
    participant EH as system ErrorHook()
    participant AH as app ErrorHook_<App>()

    T->>OS: StatusType 반환 서비스 호출 (예: ActivateTask)
    OS->>OS: 오류 감지 (extended status)
    OS->>EH: ErrorHook(Status)  (설정 시)
    EH->>AH: ErrorHook_<App>(Status)  (오류 OS-App에 app hook 설정 시)
    OS-->>T: StatusType (E_OS_xxx) 반환
```

- **system hook이 먼저, app-specific hook이 나중**이다. 오류가 난 OS-Application에 `ErrorHook_<App>`가 설정돼 있으면 system ErrorHook 뒤에 호출된다 (`SWS_Os_00246`).
- app-specific ErrorHook은 해당 **OS-Application의 접근 권한**으로 실행된다 (`SWS_Os_00085`).
- `OSError…()` macro를 설정된 모든 ErrorHook에 제공하고, global 설정 파라미터 2개로 on/off 한다 (`SWS_Os_00439`).
- **StatusType을 반환하지 않는 서비스는 원칙적으로 ErrorHook을 올리지 않는다.** 단 `ActivateTaskAsyn`/`SetEventAsyn`은 예외로 (global) ErrorHook만 호출한다 (`SWS_Os_00367`, `SWS_Os_00816`, `SWS_Os_00817`).
- system/app-specific ErrorHook 정의는 SWS OS **8.7.3**, 시퀀스는 **9.2** (p195) 참조.

### 3.2 ErrorHook을 올리는 경우 vs 안 올리는 경우

| 구분 | 예 |
|---|---|
| StatusType 반환 서비스에서 extended status 오류 | 대부분의 `E_OS_*` 반환 시 |
| 원복 누락 감지 | `E_OS_MISSINGEND`, `E_OS_DISABLEDINT`, `E_OS_RESOURCE` |
| 비동기 API 오류 | `ActivateTaskAsyn`, `SetEventAsyn` → 호출자에 반환 없이 (global) ErrorHook만 |
| StatusType 없는 일반 void 서비스 | 원칙적으로 hook 호출 없음 |

---

## 4. ProtectionHook — "보호 오류" 처리

### 4.1 호출 조건과 실행 권한

- Memory/Timing/Service protection 위반 또는 stack fault/HW exception이 발생하면 OS가 `ProtectionHook(Status)`를 호출한다.
- ProtectionHook은 **OS와 같은 권한(trusted)**으로 실행된다 (`SWS_Os_00211`). → 보호 오류를 안전하게 판단/복구할 책임이 integrator에게 있다.
- **ProtectionHook이 설정돼 있지 않으면** 보호 오류 시 `ShutdownOS()`가 호출된다 (`SWS_Os_00107`).
- 시퀀스: SWS OS **9.3** (p196).

### 4.2 반환값과 OS 동작

| 반환값 | OS 동작 | 근거 |
|---|---|---|
| `PRO_IGNORE` | **`E_OS_PROTECTION_ARRIVAL`일 때만 유효** → 사용자에게 제어 반환. 그 외 status에서 반환하면 `ShutdownOS()` | `SWS_Os_00106`, `SWS_Os_00506`, `SWS_Os_00475` |
| `PRO_TERMINATETASKISR` | 오류 Task/Cat2 ISR 강제 종료. 보유 Resource 해제, 인터럽트 금지 원복. 연관 Task/ISR이 없으면 실행 중 OS-App 종료, 그것도 없으면 `ShutdownOS()` | `SWS_Os_00553`, `SWS_Os_00108`, `SWS_Os_00109`, `SWS_Os_00243` |
| `PRO_TERMINATEAPPL` | 오류 OS-Application 강제 종료. 해당 OS-App에 연결할 수 없으면 `ShutdownOS()` | `SWS_Os_00554`, `SWS_Os_00244` |
| `PRO_TERMINATEAPPL_RESTART` | 오류 OS-App 강제 종료 후 재시작. `OsRestartTask`가 설정돼 있지 않으면 `ShutdownOS()` | `SWS_Os_00555`, `SWS_Os_00557`, `SWS_Os_00111` |
| `PRO_SHUTDOWN` | `ShutdownOS()` 호출 | `SWS_Os_00556` |

- `E_OS_PROTECTION_ARRIVAL`로 ProtectionHook이 호출된 경우 유효한 반환값은 `PRO_IGNORE` 또는 `PRO_SHUTDOWN`뿐이다. 다른 값을 반환하면 `ShutdownOS()`가 호출된다 (`SWS_Os_00506`).

### 4.3 OS-Application 강제 종료 시 OS가 하는 일

- 해당 OS-App의 모든 Task/ISR 강제 종료
- 모든 Alarm 취소
- 모든 ScheduleTable 중지
- 해당 OS-App 소속 Cat2 ISR의 interrupt source 비활성화
- (`SWS_Os_00110`, `SWS_Os_00447`) + 점유 중 spinlock 해제(`SWS_Os_00613`/`00614`)

> OS-Application 상태 전이(`RESTARTING` → `AllowAccess()` → `ACCESSIBLE`)와 partition restart 흐름은 [`S4_MultiCore_Core_and_Partition.md`](../01_Concept/S4_MultiCore_Core_and_Partition.md) §4.3~4.4 참조.

---

## 5. ErrorHook vs ProtectionHook 한눈에

| 구분 | ErrorHook | ProtectionHook |
|---|---|---|
| 언제 | OS **서비스 호출**이 실패/오류일 때 | **보호 위반(fault)** 감지 시 (memory/timing/stack/exception) |
| 누가 원인 | 호출자 코드(API 오용) | 비정상 동작/공격/버그 |
| 목적 | 오류 통지/로깅, 호출자는 StatusType으로 결과 받음 | 복구 정책 결정(무시/종료/재시작/shutdown) |
| 실행 권한 | system hook / app hook(해당 OS-App 접근 권한) | OS와 같은 권한(trusted) |
| 반환값 | 없음(void) | `ProtectionReturnType` (복구 정책) |
| 없을 때 | 오류는 호출자 반환값으로만 전달 | protection error 시 `ShutdownOS()` |
| 시퀀스 | SWS OS 9.2 | SWS OS 9.3 |

---

## 6. 실전 체크리스트

- [ ] extended status(`OsStatus = EXTENDED`)를 켰는가? (SC3/SC4는 강제, `SWS_Os_00327`)
- [ ] Service Protection을 쓰려면 extended status가 필수 (`SWS_Os_00050` — 일관성 검사 오류)
- [ ] ProtectionHook이 없을 때의 기본 동작(ShutdownOS)을 감수할 수 있는가?
- [ ] non-trusted OS-App에 `ShutdownOS`/타 OS-App 종료를 허용하지 않았는가?
- [ ] ErrorHook에서 로그만 남기는지, 복구를 시도하는지 명확히 했는가? (ErrorHook은 정책 결정 hook가 아님)
- [ ] Cat2 ISR / Task가 Resource·인터럽트를 원복하지 않고 끝나는 경로가 없는가?

---

## 7. 체크 질문

1. Service Protection의 5개 범주와 각각의 대표 오류 코드는?
2. Task가 `TerminateTask()` 없이 반환하면 OS는 어떤 순서로 무엇을 하는가?
3. Cat2 ISR이 `ReleaseResource()`를 빠뜨리고 종료하면 어떤 status가 어디로 통지되나?
4. `ErrorHook`과 `ProtectionHook`은 각각 언제 호출되고 반환값 유무가 어떻게 다른가?
5. system ErrorHook과 app-specific ErrorHook의 호출 순서는?
6. `E_OS_DISABLEDINT`가 발생하는 두 가지 대표 상황은?
7. ProtectionHook이 `PRO_IGNORE`를 반환할 수 있는 status는 무엇이고, 다른 status에서 반환하면 어떻게 되나?
8. `PRO_TERMINATEAPPL_RESTART`를 반환했는데 `OsRestartTask`가 없으면 어떻게 되나?
9. `E_OS_CORE`와 `E_OS_ACCESS`는 각각 어떤 경계 위반을 나타내나?
10. StatusType 없는 void 서비스는 정말 ErrorHook을 전혀 호출하지 않나? (예외는?)

---

## 8. 관련 스펙 / 문서

- SWS OS **7.7.3** (Service Protection, p70~76), **7.8** (Protection Error Handling, p78~81)
- SWS OS **8.1.1** (StatusType error codes), **8.7** (hook functions), **9.2~9.3** (Error/ProtectionHook sequence)
- [`S3_Protection_Trusted_NonTrusted.md`](../01_Concept/S3_Protection_Trusted_NonTrusted.md) — non-trusted 제한, TrustedFunction
- [`S4_MultiCore_Core_and_Partition.md`](../01_Concept/S4_MultiCore_Core_and_Partition.md) — OS-App 상태, restart 흐름
- [`S3_Protection_FaultContainment.md`](S3_Protection_FaultContainment.md) — 결함 격리/봉쇄, 경계·탐지·복구 3단계
- [`S5_Scalability_Hook_Functions.md`](S5_Scalability_Hook_Functions.md) — 모든 hook의 시점/순서/시퀀스
- [`S3_Protection_TimingProtection.md`](S3_Protection_TimingProtection.md) · [`S3_Protection_StackMonitoring.md`](S3_Protection_StackMonitoring.md) — ProtectionHook으로 연결되는 보호 오류
- [`06_Diagrams/S3_Protection_protection.md`](../06_Diagrams/S3_Protection_protection.md) — 보호 3종·상태·hook 다이어그램
- [SWS OS PDF](../../../SWS/OS_RTE/AUTOSAR_SWS_OS.pdf) · [OS 요구사항 요약 xlsx](../03_OS_Spec/AUTOSAR_SWS_OS_Summary.xlsx)
