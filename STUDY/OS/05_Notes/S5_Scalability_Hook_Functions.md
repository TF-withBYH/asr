# Hook Functions — 시점·순서·권한과 시퀀스(Ch9)

> 근거: SWS OS **7.12** (p119~120), **8.7** (p188~190), **9.2~9.5** (p195~198), **10.2.10/10.2.16** (`OsApplicationHooks`/`OsHooks`), **7.9.4** (p84~86), **7.9.7** (p88~89)
> 관련: [`S3_Protection_ServiceProtection_ErrorHandling.md`](S3_Protection_ServiceProtection_ErrorHandling.md) · [`S6_API_OS_Generation_Consistency.md`](S6_API_OS_Generation_Consistency.md) · [`S3_Protection_Trusted_NonTrusted.md`](../01_Concept/S3_Protection_Trusted_NonTrusted.md) · [`S4_MultiCore_multicore_ioc.md`](../06_Diagrams/S4_MultiCore_multicore_ioc.md) · [`S3_Protection_protection.md`](../06_Diagrams/S3_Protection_protection.md)

---

## 0. 한 줄 요약

> OS Hook은 **OS가 정해진 시점에 불러 주는 사용자 함수**다.
> **system hook**은 OS 전역, **OS-Application-specific hook**은 Startup/Shutdown/Error 3종만 존재하며 해당 OS-App의 접근 권한으로 실행된다.
> **호출 순서가 핵심**: Startup은 system → app, Shutdown은 app → system, ErrorHook은 system → app.

---

## 1. Hook 종류 한눈에

| Hook | 구분 | 호출 시점 | 범위 | 주요 근거 |
|---|---|---|---|---|
| `StartupHook` | system | `StartOS()` 후, 스케줄링 시작 전 | 모든 AUTOSAR 코어 | `SWS_Os_00579` |
| `ShutdownHook` | system | OS 종료 시 (`ShutdownOS`/fatal error) | 해당 코어(종료 정책별) | `SWS_Os_00425`, `SWS_Os_00762` |
| `ErrorHook` | system | OS 서비스 오류 시 | 오류가 발생한 코어 | `SWS_Os_00246` |
| `PreTaskHook` | system | Task 실행 시작 직전 | system | SWS OS 7.12 |
| `PostTaskHook` | system | Task 종료 직후 | system | `SWS_Os_00071` |
| `ProtectionHook` | system | Protection error/fault 시 | system | `SWS_Os_00211` |
| `StartupHook_<App>` | **app-specific** | 해당 OS-App 시작 시 | OS-App이 바인딩된 코어 | `SWS_Os_00060`, `SWS_Os_00226` |
| `ShutdownHook_<App>` | **app-specific** | OS 종료 시, 해당 OS-App | OS-App이 바인딩된 코어 | `SWS_Os_00112`, `SWS_Os_00586`, `SWS_Os_00225` |
| `ErrorHook_<App>` | **app-specific** | 해당 OS-App에서 오류 시 | 오류가 난 OS-App | `SWS_Os_00246`, `SWS_Os_00085` |

- **app-specific hook은 Startup/Shutdown/Error 3종뿐**이다 (SWS_Os_00445: OS-App은 Trusted Functions, Tasks, ISRs, Alarms, Schedule tables, Counters, startup/error/shutdown hooks로 구성).
- ProtectionHook/PreTaskHook/PostTaskHook은 system hook만 존재한다.

### 설정 위치

| 컨테이너 (SWS OS 10.2) | 파라미터 | 연결 |
|---|---|---|
| `OsHooks` (10.2.16) | `OsStartupHook`, `OsShutdownHook`, `OsErrorHook`, `OsPreTaskHook`, `OsPostTaskHook`, `OsProtectionHook` | system hook |
| `OsApplicationHooks` (10.2.10) | `OsAppStartupHook`, `OsAppShutdownHook`, `OsAppErrorHook` | OS-Application별 hook |

`OSError…()` macro는 설정된 모든 ErrorHook에 제공되고, OIL과 유사한 global 설정 파라미터 2개로 on/off 한다 (`SWS_Os_00439`).

### Scalability Class와의 관계

| Hook | SC 관련 |
|---|---|
| ProtectionHook | SC1에서 미지원, SC2~SC4에서 지원 (`S3_Protection_protection`·치트시트 SC 표) |
| Timing Protection + Pre/PostTaskHook | 함께 설정하면 일관성 검사 **warning** (`SWS_Os_00562`) |
| SC3/SC4 | extended status 강제 (`SWS_Os_00327`) — ErrorHook이 유효하게 동작하려면 필요 |

---

## 2. Startup — system hook → app-specific hook

```mermaid
sequenceDiagram
    autonumber
    participant C as 각 AUTOSAR Core
    participant OS as OS
    participant GH as StartupHook() (system)
    participant AH as StartupHook_<App>() (app)

    C->>OS: StartOS(AppMode)
    Note over OS: 모든 코어 StartOS() 1차 동기화<br/>(AppMode 일치 검사, SWS_Os_00608)
    Note over OS: 모든 OS-App 상태 → APPLICATION_ACCESSIBLE<br/>(SWS_Os_00500)
    OS->>GH: StartupHook()  (모든 코어)
    OS->>AH: StartupHook_<App>()  (OS-App 바인딩 코어, 해당 OS-App 권한)
    Note over OS: 2차 동기화 (SWS_Os_00579)
    Note over OS: 스케줄링 시작 (autostart Task/Alarm/ScheduleTable)
```

- OS-Application 상태는 **모든 StartupHook 전에** `APPLICATION_ACCESSIBLE`로 설정된다 (`SWS_Os_00500`).
- system `StartupHook`이 app-specific `StartupHook_<App>`보다 **먼저** 호출된다 (`SWS_Os_00236`).
- `StartupHook_<App>`은 해당 OS-App의 **접근 권한**으로 실행된다 (`SWS_Os_00226`).
- 멀티코어: 모든 AUTOSAR 코어가 **스케줄링 시작 전, global StartupHook 후** 동기화된다 (`SWS_Os_00579`). 시퀀스: [`S4_MultiCore_multicore_ioc.md`](../06_Diagrams/S4_MultiCore_multicore_ioc.md) §1
- **AppMode 불일치**: 둘 이상의 코어가 `DONOTCARE`가 아닌 서로 다른 AppMode로 `StartOS()`를 호출하면 1차 동기화에서 감지되어 **스케줄링 시작 안 함, 어떤 StartupHook도 호출 안 함, 모든 코어가 endless loop** (`SWS_Os_00608`).

---

## 3. Shutdown — app-specific hook → system hook

`ShutdownAllCores()` 기준 (SWS OS 7.9.7):

```mermaid
sequenceDiagram
    autonumber
    participant C as 각 Core
    participant OS as OS
    participant AH as ShutdownHook_<App>() (app)
    participant GH as ShutdownHook() (system)

    C->>OS: ShutdownAllCores(Status)
    OS->>AH: ShutdownHook_<App>()<br/>(OS-App 바인딩 코어에서, 해당 OS-App 권한)
    Note over OS: 모든 코어 동기화 (SWS_Os_00587)
    OS->>GH: ShutdownHook() (모든 코어, SWS_Os_00588)
    Note over OS: hook 반환 후: 모든 인터럽트 disable + endless loop (SWS_Os_00425)
```

| 규칙 | 내용 | 근거 |
|---|---|---|
| app hook 위치 | OS-Application이 바인딩된 **코어에서** 호출 | `SWS_Os_00586` |
| app hook 권한 | 해당 OS-App 접근 권한으로 실행 | `SWS_Os_00225` |
| system hook 전 동기화 | global ShutdownHook 전에 **모든 코어 동기화** | `SWS_Os_00587` |
| system hook 범위 | **모든 코어에서** global ShutdownHook 호출 | `SWS_Os_00588` |
| 순서 | app-specific ShutdownHook → system ShutdownHook | `SWS_Os_00237` |
| hook 반환 후 | 모든 인터럽트 disable 후 infinite loop | `SWS_Os_00425` |
| fatal internal error | 모든 코어 shutdown | `SWS_Os_00762` |
| `ShutdownOS()` | 호출한 코어만 종료 (각 코어에서 호출 가능) | `SWS_Os_00617`, `SWS_Os_00616` |
| PostTaskHook | `ShutdownOS()` 호출 시 PostTaskHook은 호출되지 않음 | `SWS_Os_00071` |

> `ShutdownOS()`와 `ShutdownAllCores()`의 차이, partition restart 흐름은 [`S4_MultiCore_Core_and_Partition.md`](../01_Concept/S4_MultiCore_Core_and_Partition.md) §3.2 · [`S4_MultiCore_multicore_ioc.md`](../06_Diagrams/S4_MultiCore_multicore_ioc.md) 참조.

---

## 4. ErrorHook — system → app

```mermaid
sequenceDiagram
    autonumber
    participant T as Task / ISR / Hook
    participant OS as OS
    participant EH as ErrorHook() (system)
    participant AH as ErrorHook_<App>() (app)

    T->>OS: OS service 호출
    OS->>OS: extended status 오류 감지
    OS->>EH: ErrorHook(Status)
    OS->>AH: ErrorHook_<App>(Status)  (오류 OS-App에 설정된 경우)
    OS-->>T: StatusType 반환
```

- system ErrorHook 뒤에 app-specific `ErrorHook_<App>`이 호출된다 (`SWS_Os_00246`).
- app-specific ErrorHook은 해당 OS-App의 접근 권한으로 실행된다 (`SWS_Os_00085`).
- StatusType을 반환하지 않는 서비스는 ErrorHook을 호출하지 않는다. 단 `ActivateTaskAsyn`/`SetEventAsyn`은 예외 (`SWS_Os_00367`, `SWS_Os_00816`, `SWS_Os_00817`).
- 어떤 오류가 어떤 코드로 오는지는 [`S3_Protection_ServiceProtection_ErrorHandling.md`](S3_Protection_ServiceProtection_ErrorHandling.md) §2~3 참조.

---

## 5. ProtectionHook — OS 권한의 복구 정책 hook

```mermaid
sequenceDiagram
    autonumber
    participant F as Faulty Task/ISR
    participant OS as OS
    participant PH as ProtectionHook(Status)

    F->>OS: protection error / fault<br/>(MEMORY / TIME / ARRIVAL / LOCKED / STACKFAULT / EXCEPTION)
    OS->>PH: ProtectionHook(Status)  (OS와 같은 권한)
    PH-->>OS: ProtectionReturnType
    alt PRO_TERMINATETASKISR
        OS->>F: 강제 종료 (+ Resource 해제, 인터럽트 원복)
    else PRO_TERMINATEAPPL / _RESTART
        OS->>OS: OS-App 종료 (Alarm 취소, ScheduleTable 중지, Cat2 ISR 비활성화)
    else PRO_SHUTDOWN
        OS->>OS: ShutdownOS()
    end
```

- ProtectionHook은 **OS와 동일한 권한(trusted)**으로 실행된다 (`SWS_Os_00211`).
- hook이 없으면 protection error는 `ShutdownOS()` (`SWS_Os_00107`).
- 반환값별 동작·제약(특히 ARRIVAL만 `PRO_IGNORE` 허용)은 [`S3_Protection_ServiceProtection_ErrorHandling.md`](S3_Protection_ServiceProtection_ErrorHandling.md) §4 참조.

---

## 6. PreTaskHook / PostTaskHook

- Task의 실행 시작 직전(`PreTaskHook`) / 종료 직후(`PostTaskHook`)에 불리는 system hook.
- `ShutdownOS()`가 호출되면 PostTaskHook은 호출되지 않는다 (`SWS_Os_00071`).
- Timing Protection과 함께 쓰면 일관성 검사 warning (`SWS_Os_00562`).
- 실행 오버헤드가 민감한 시스템에서는 hook 자체가 스케줄링/타이밍에 영향을 주므로 최소화한다.

---

## 7. 헷갈리기 쉬운 포인트

1. **app-specific hook은 3종만**: Startup, Shutdown, Error. ProtectionHook/Pre/PostTaskHook은 app hook이 없다.
2. **Startup 순서는 system → app**, **Shutdown 순서는 app → system**, **Error 순서는 system → app**. (Shutdown만 방향이 반대!)
3. **app hook은 "그 OS-App이 바인딩된 코어"에서만** 실행된다. global hook은 모든 코어에서 실행된다.
4. **StartupHook 전에 모든 OS-App은 이미 ACCESSIBLE 상태**다 (`SWS_Os_00500`).
5. **ShutdownHook이 반환해도 OS는 끝나지 않았다**: 인터럽트 disable + endless loop (`SWS_Os_00425`).
6. **ProtectionHook은 OS와 같은 권한**. 그 안에서 호출하는 코드는 trusted code여야 한다.
7. **ErrorHook은 서비스 오류**, **ProtectionHook은 보호 fault** — 서로 대체 관계가 아니다.
8. AppMode 불일치로 StartOS가 실패하면 **어떤 StartupHook도 호출되지 않는다** (endless loop) (`SWS_Os_00608`).

---

## 8. 체크 질문

1. system hook 6종과 app-specific hook 3종을 각각 나열하라.
2. StartupHook의 호출 순서와 2번의 동기화 지점은?
3. ShutdownAllCores에서 app ShutdownHook과 global ShutdownHook의 순서·실행 코어는?
4. ErrorHook과 ProtectionHook은 각각 어떤 상황에서 불리나?
5. ErrorHook_<App>은 system ErrorHook 전인가 후인가?
6. ProtectionHook은 어떤 권한으로 실행되나?
7. PostTaskHook이 호출되지 않는 경우는?
8. AppMode가 코어 간 불일치하면 StartOS는 어떻게 동작하나?
9. StartupHook이 호출되기 전에 OS-App 상태는 무엇인가?
10. `ShutdownHook()`이 반환된 뒤 OS는 무엇을 하나?

---

## 9. 관련 스펙 / 문서

- SWS OS **7.12** (Hook Functions, p119~120), **7.9.4** (Startup, p84~86), **7.9.7** (Shutdown, p88~89)
- SWS OS **8.7** (Hook functions, p188~190), **9.2~9.5** (Error/Protection/Startup/Shutdown 시퀀스, p195~198)
- SWS OS **10.2.10** `OsApplicationHooks`, **10.2.16** `OsHooks`
- [`S3_Protection_ServiceProtection_ErrorHandling.md`](S3_Protection_ServiceProtection_ErrorHandling.md) · [`S6_API_OS_Generation_Consistency.md`](S6_API_OS_Generation_Consistency.md)
- [`S4_MultiCore_Core_and_Partition.md`](../01_Concept/S4_MultiCore_Core_and_Partition.md) §3.2 · [`S4_MultiCore_multicore_ioc.md`](../06_Diagrams/S4_MultiCore_multicore_ioc.md) §1
- [`06_Diagrams/S3_Protection_protection.md`](../06_Diagrams/S3_Protection_protection.md) · [`99_Cheatsheet/README.md`](../99_Cheatsheet/README.md) §7
- [SWS OS PDF](../../../SWS/OS_RTE/AUTOSAR_SWS_OS.pdf) · [OS 요구사항 요약 xlsx](../03_OS_Spec/AUTOSAR_SWS_OS_Summary.xlsx)
