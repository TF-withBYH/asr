# Timing Protection 심화 — Execution Budget / Time Frame / Lock Budget

> 근거: SWS OS **7.7.2** (p64~69: Background p64~66, Requirements p67~68, Implementation Notes p69), **7.7.1** (p61~64, Memory Protection), **7.7.5** (p77~78), **10.2.18/19/33/34** (Timing Protection 설정), **11.2** (일관성 검사)
> 관련: [`S3_Protection_ServiceProtection_ErrorHandling.md`](S3_Protection_ServiceProtection_ErrorHandling.md) · [`S3_Protection_Trusted_NonTrusted.md`](../01_Concept/S3_Protection_Trusted_NonTrusted.md) · [`06_Diagrams/S3_Protection_protection.md`](../06_Diagrams/S3_Protection_protection.md) · [`Sx_연계_ExclusiveArea_SchM.md`](Sx_연계_ExclusiveArea_SchM.md)

---

## 0. 한 줄 요약

> **Timing Protection은 deadline monitoring이 아니다.** Task/Cat2 ISR이 **CPU를 얼마나 오래 쓰는지(Execution Budget)**, **너무 자주 도착하지 않는지(Time Frame)**, **Resource/인터럽트를 얼마나 오래 잠그는지(Lock Budget)**를 OS가 감시해 한계 초과 시 `ProtectionHook()`을 부르는 **temporal protection**이다.
> **Cat1 ISR은 대상이 아니고**, **non-trusted OS-Application의 모든 Task/Cat2 ISR에는 의무 적용**된다.

---

## 1. 보호 대상과 대상 객체

| 대상 | Timing Protection 적용 |
|---|---|
| Task | Execution Budget, Time Frame, Resource Lock Budget, Interrupt Lock Budget |
| Category 2 ISR | Execution Budget, Time Frame, Resource Lock Budget, Interrupt Lock Budget |
| Category 1 ISR | **불가** (OS를 거치지 않음) |
| Hook | 직접 budget은 없음. 단 Pre/PostTaskHook과 함께 쓰면 일관성 검사 경고 |

### 누구에게 의무/선택인가

| OS-Application 종류 | 규칙 | 근거 |
|---|---|---|
| **Non-trusted** | 모든 Task/Cat2 ISR에 timing protection **필수** | `SWS_Os_00028` |
| **Trusted** | timing protection 적용 **가능(선택)** | `SWS_Os_00089` |
| OS-Application 미설정(단일 코어 등) | timing protection 적용 가능 | `SWS_Os_00397` |

> "trusted니까 자동으로 timing protection 제외"가 아니다. trusted OS-App에도 적용할 수 있고, non-trusted는 반드시 적용된다.
> trusted OS-App에서 violation 통지를 지연하는 `OsTrustedApplicationDelayTimingViolationCall`은 [`S3_Protection_Trusted_NonTrusted.md`](../01_Concept/S3_Protection_Trusted_NonTrusted.md) §3 참조.

---

## 2. 3요소(Budget) 상세

### 2.1 Execution Budget — CPU 실행 시간 제한

| 항목 | 내용 | 근거 |
|---|---|---|
| 파라미터 | `OsTaskExecutionBudget`, `OsIsrExecutionBudget` (설정 컨테이너 `OsTaskS3_Protection_TimingProtection` / `OsIsrS3_Protection_TimingProtection`) | SWS OS 10.2.19/34 |
| 의미 | Task/Cat2 ISR이 실행 상태(RUNNING)에서 소비할 수 있는 최대 실행 시간 | `SWS_Os_00064`, `SWS_Os_00210` |
| 초과 시 | `ProtectionHook(E_OS_PROTECTION_TIME)` | `SWS_Os_00064` (Task), `SWS_Os_00210` (ISR) |
| 초기화 시점 | Task: 상태가 **SUSPENDED 또는 WAITING**으로 전이할 때 예산 reset | `SWS_Os_00473` |
| | ISR: 제어를 OS로 반환하거나 종료할 때 예산 reset | `SWS_Os_00474` |

- 선점(preemption)으로 READY로 갔다가 다시 RUNNING이 되면 **남은 예산에서 이어서** 소비한다(실행 중일 때만 차감).
- Task가 `TerminateTask()`로 끝나거나 event를 기다리며 WAITING으로 가면 다음 activation을 위해 예산이 새로 시작된다.

### 2.2 Time Frame — 최소 도착 간격(inter-arrival) 제한

| 항목 | 내용 | 근거 |
|---|---|---|
| 파라미터 | `OsTaskTimeFrame`, `OsIsrTimeFrame` | — |
| 의미 | Task는 `OsTaskTimeFrame`당 1회 초과로 **activate**될 수 없고, Cat2 ISR은 `OsIsrTimeFrame`당 1회 초과로 **발생**할 수 없다 | `SWS_Os_00465`, `SWS_Os_00470` |
| 타이머 시작 | Task: **activation이 성공**했을 때 (`SWS_Os_00469`) / release(이벤트 설정으로 WAITING→READY)가 성공했을 때 (`SWS_Os_00472`) | |
| | Cat2 ISR: OS interrupt wrapper가 interrupt를 **인식한 시점** (`SWS_Os_00471`) | |
| 위반(Task activate) | 조건 불충족 시 **activation을 수행하지 않고** `ProtectionHook(E_OS_PROTECTION_ARRIVAL)` | `SWS_Os_00466` |
| 위반(Task release=SetEvent) | **release를 수행하지 않고** `ProtectionHook(E_OS_PROTECTION_ARRIVAL)` + 이벤트는 설정됨 | `SWS_Os_00467` |
| 위반(Cat2 ISR) | **user ISR을 실행하지 않고** `ProtectionHook(E_OS_PROTECTION_ARRIVAL)` | `SWS_Os_00048` |

> `E_OS_PROTECTION_ARRIVAL`은 ProtectionHook에서 **`PRO_IGNORE` 또는 `PRO_SHUTDOWN`만 유효**하다. 다른 값을 반환하면 `ShutdownOS()` (`SWS_Os_00506`).
> 관련: [`S3_Protection_ServiceProtection_ErrorHandling.md`](S3_Protection_ServiceProtection_ErrorHandling.md) §4.2

### 2.3 Lock Budget — 자원/인터럽트 잠금 시간 제한

| 종류 | 파라미터(개념) | 위반 시 | 근거 |
|---|---|---|---|
| **Resource Lock Budget** | `Os[Task|Isr]ResourceLockBudget` (컨테이너 `OsTaskResourceLock`/`OsIsrResourceLock`) | OSEK Resource 보유 시간 > budget → `ProtectionHook(E_OS_PROTECTION_LOCKED)` | `SWS_Os_00033` |
| **Interrupt Lock Budget** | `Os[Task|Isr][All|OS]InterruptLockBudget` | `DisableAllInterrupts`/`SuspendAllInterrupts`/`SuspendOSInterrupts` 등으로 인터럽트를 막은 시간 > budget → `ProtectionHook(E_OS_PROTECTION_LOCKED)` | `SWS_Os_00037` |

- Resource 보유 시간은 [`S1_Core_Resource_PriorityCeiling.md`](S1_Core_Resource_PriorityCeiling.md), ExclusiveArea `OS_RESOURCE`의 critical section 길이와 직결된다.
- 인터럽트 차단은 [`06_Diagrams/S1_Core_interrupt_flow.md`](../06_Diagrams/S1_Core_interrupt_flow.md) §5의 `SuspendAllInterrupts` / `SuspendOSInterrupts` 패턴과 연결된다.

---

## 3. 설정 컨테이너 매핑

| 컨테이너 (SWS OS 10.2) | 연결 대상 | 주요 설정(개념) |
|---|---|---|
| `OsTaskS3_Protection_TimingProtection` (10.2.34) | Task | Execution Budget, Time Frame, Interrupt Lock Budget |
| `OsTaskResourceLock` (10.2.33) | Task | Resource Lock Budget |
| `OsIsrS3_Protection_TimingProtection` (10.2.19) | Cat2 ISR | Execution Budget, Time Frame, Interrupt Lock Budget |
| `OsIsrResourceLock` (10.2.18) | Cat2 ISR | Resource Lock Budget |
| `OsTimeConstant` (10.2.35) | OS 전체 | 시간 값 ↔ timer tick 변환 상수 |

상세 컨테이너 구조는 [`S1_Core_OS_Entities.md`](../01_Concept/S1_Core_OS_Entities.md) §5 및 SWS OS Ch10 참조.

---

## 4. 위반 시나리오 3종

```mermaid
flowchart TB
    A["Task/Cat2 ISR 실행 중"] --> B{"어떤 한계 초과?"}
    B -->|"실행 시간 > Execution Budget"| T["ProtectionHook<br/>E_OS_PROTECTION_TIME"]
    B -->|"Time Frame 안에 재 activate/재 발생"| AR["ProtectionHook<br/>E_OS_PROTECTION_ARRIVAL"]
    B -->|"Resource 또는 Interrupt Lock 시간 > Lock Budget"| L["ProtectionHook<br/>E_OS_PROTECTION_LOCKED"]

    T --> PH{"ProtectionHook 반환"}
    AR --> PH
    L --> PH
    PH -->|PRO_IGNORE (ARRIVAL만)| IGN["계속 실행"]
    PH -->|PRO_TERMINATETASKISR| TT["fault Task/ISR 종료"]
    PH -->|PRO_TERMINATEAPPL| TA["OS-Application 종료"]
    PH -->|PRO_TERMINATEAPPL_RESTART| TR["종료 후 OsRestartTask로 restart"]
    PH -->|PRO_SHUTDOWN| SD["ShutdownOS()"]
    PH -.->|"hook 미설정"| SD
```

| 사례 | 예 | 결과 |
|---|---|---|
| Execution Budget 초과 | Task가 10ms 예산인데 루프에서 빠져나오지 못함 | `E_OS_PROTECTION_TIME` |
| Time Frame 위반 | `OsTaskTimeFrame`이 5ms인데 3ms 만에 다시 `ActivateTask` / Cat2 ISR이 다시 발생 | activation/ISR 미수행 + `E_OS_PROTECTION_ARRIVAL` |
| Lock Budget 초과 | Resource를 잡은 채 오래 작업 / `SuspendAllInterrupts` 장시간 유지 | `E_OS_PROTECTION_LOCKED` |

---

## 5. 일관성 검사(Ch11)와 주의사항

| 조합 | 결과 | 근거 |
|---|---|---|
| Timing Protection + **Cat1 interrupt** | 일관성 검사 **warning** (Cat1은 보호 불가) | `SWS_Os_00045` |
| Timing Protection + **PreTaskHook/PostTaskHook** | 일관성 검사 **warning** | `SWS_Os_00562` |
| 선택한 Scalability Class에 맞지 않는 timing 속성 (예: SC1인데 Execution Budget 설정) | 일관성 검사 **warning** | `SWS_Os_00320` |
| Timing Protection이 없는 SC1/SC3 | timing 속성은 허용되지 않음(속성 불일치 경고) | SWS OS 11.2 / SC 표 |

### 인터럽트 차단과의 관계

- `SuspendAllInterrupts`/`SuspendOSInterrupts`는 타이밍 보호용 monitoring timer/interrupt까지 막을 수 있다.
  → 그래서 전체 인터럽트 차단을 쓰는 코드는 trusted여야 한다는 배경이 된다([`06_Diagrams/S1_Core_interrupt_flow.md`](../06_Diagrams/S1_Core_interrupt_flow.md) §6).
- 반대로, 인터럽트 차단 시간 자체가 Interrupt Lock Budget 위반으로 `E_OS_PROTECTION_LOCKED`가 될 수 있다.
- ExclusiveArea를 `ALL_INTERRUPT_BLOCKING`/`OS_INTERRUPT_BLOCKING`으로 구현하면 그 구간이 인터럽트 lock budget에 영향을 준다. → [`Sx_연계_ExclusiveArea_SchM.md`](Sx_연계_ExclusiveArea_SchM.md)

---

## 6. 자주 헷갈리는 포인트

1. **Timing protection은 deadline monitoring이 아니다.** deadline monitoring은 WdgM(Supervision)의 영역이고, OS Timing Protection은 CPU 실행/도착 간격/락 시간의 상한을 강제한다.
2. **Cat1 ISR은 보호 대상이 아니다.** Cat1은 OS wrapper를 거치지 않으므로 실행 시간을 계산할 수 없다.
3. **Execution Budget은 RUNNING일 때만 줄어든다.** 선점돼 READY가 된 시간은 budget을 소모하지 않는다.
4. **Time Frame 위반 시 요청 자체가 수행되지 않는다.** `ActivateTask`는 실패하고, `SetEvent` release는 이벤트만 설정된다.
5. **ARRIVAL만 `PRO_IGNORE` 가능.** 다른 status/time/locked에서 `PRO_IGNORE`를 반환하면 shutdown.
6. **non-trusted는 전부 의무.** trusted도 선택적으로 적용 가능하며, "trusted라서 자동 제외"가 아니다.
7. **Lock Budget은 Resource와 Interrupt 둘 다** 감시한다.

---

## 7. 체크 질문

1. Timing Protection의 3요소와 각각의 파라미터 이름은?
2. Task의 Execution Budget은 언제 reset되나? 선점된 시간은 budget에 포함되나?
3. Task가 Time Frame 안에 다시 activate되면 어떤 일이 벌어지나? Cat2 ISR은?
4. Resource Lock Budget을 초과하면 어떤 status로 ProtectionHook이 불리나?
5. `SuspendOSInterrupts`를 너무 오래 유지하면 어떤 보호 위반이 발생할 수 있나?
6. Timing Protection과 Cat1 ISR / Pre·PostTaskHook을 함께 쓰면 어떤 경고가 나오나?
7. non-trusted OS-App과 trusted OS-App에 대한 Timing Protection 적용 규칙은?
8. `E_OS_PROTECTION_ARRIVAL`에 대해 ProtectionHook이 반환할 수 있는 값은?
9. Timing Protection과 WdgM의 deadline monitoring은 무엇이 다른가?
10. Exclusive Area의 인터럽트 차단 구현이 Timing Protection에 어떤 영향을 주나?

---

## 8. 관련 스펙 / 문서

- SWS OS **7.7.2** (Timing Protection, p64~69), **7.7.1** (Memory Protection), **7.7.5** (Trusted Functions)
- SWS OS **10.2.18/19/33/34/35**, **11.2** (일관성 검사), **7.8** (Protection Error Handling)
- [`S3_Protection_ServiceProtection_ErrorHandling.md`](S3_Protection_ServiceProtection_ErrorHandling.md) — ProtectionHook 반환 규칙/오류 코드
- [`S3_Protection_Trusted_NonTrusted.md`](../01_Concept/S3_Protection_Trusted_NonTrusted.md) — trusted 예외, 위반 통지 지연
- [`S1_Core_Resource_PriorityCeiling.md`](S1_Core_Resource_PriorityCeiling.md) · [`Sx_연계_ExclusiveArea_SchM.md`](Sx_연계_ExclusiveArea_SchM.md)
- [`06_Diagrams/S3_Protection_protection.md`](../06_Diagrams/S3_Protection_protection.md) · [`S1_Core_interrupt_flow.md`](../06_Diagrams/S1_Core_interrupt_flow.md)
- [SWS OS PDF](../../../SWS/OS_RTE/AUTOSAR_SWS_OS.pdf) · [OS 요구사항 요약 xlsx](../03_OS_Spec/AUTOSAR_SWS_OS_Summary.xlsx)
