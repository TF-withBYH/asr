# Fault Containment — 결함 격리·봉쇄 (Fault Containment Region)

> 근거: SRS OS `SRS_Os_11001` (fault isolation/recovery를 위한 partition = Fault Containment Region), SWS OS **7.6~7.8** (OS-Application / Protection / Protection Error Handling, p57~81), **7.9** (Multi-Core), **7.10** (IOC)
> 개념 문서: [`AUTOSAR_EXP_ApplicationLevelErrorHandling.pdf`](../../../EXP/AUTOSAR_EXP_ApplicationLevelErrorHandling.pdf) · [`AUTOSAR_EXP_FunctionalSafetyMeasures.pdf`](../../../EXP/AUTOSAR_EXP_FunctionalSafetyMeasures.pdf)
> 관련 노트: [`S4_MultiCore_Core_and_Partition.md`](../01_Concept/S4_MultiCore_Core_and_Partition.md) · [`S3_Protection_Trusted_NonTrusted.md`](../01_Concept/S3_Protection_Trusted_NonTrusted.md) · [`S1_Core_OS_Entities.md`](../01_Concept/S1_Core_OS_Entities.md) · [`S3_Protection_ServiceProtection_ErrorHandling.md`](S3_Protection_ServiceProtection_ErrorHandling.md) · [`S3_Protection_TimingProtection.md`](S3_Protection_TimingProtection.md) · [`S3_Protection_StackMonitoring.md`](S3_Protection_StackMonitoring.md) · [`S3_Protection_protection.md`](../06_Diagrams/S3_Protection_protection.md)

---

## 0. 한 줄 요약

> **Fault containment = 결함이 생겼을 때 그 영향을 일정 경계 안에 가두는 것**(결함 격리/봉쇄).
> 경계가 **fault containment region**이며, AUTOSAR OS에서는 **OS-Application(= Partition의 OS 구현)** 이 그 단위다.
> 결함을 없애 주는 기능이 아니라, **결함이 다른 구역으로 전파되지 않게 막고, 문제 구획만 격리·종료·재시작할 수 있게 하는 구조**다.

비유: 배의 **방수 격벽**, 건물의 **방화문**. 한 구획에서 문제가 생겨도 다른 구획으로 번지지 않게 막고, 문제 구획만 봉쇄(종료/재기동)하며 나머지는 계속 동작시킨다.

---

## 1. 왜 필요한가 — OSEK OS의 한계

OSEK OS는 원래 "하나의 application"을 가정한다. 그래서 객체 소유 관계가 느슨하다.

- 어떤 Task/ISR이든 다른 컴포넌트의 **Alarm을 취소**하거나 **ScheduleTable을 조작**할 수 있다.
- A가 **B의 메모리를 덮어쓰거나**, A의 Task가 **CPU를 독점**하면 B와 시스템 전체가 영향을 받는다.
- 즉 **한 곳의 오류가 다른 곳으로 전파**된다.

SRS OS `SRS_Os_11001` rationale 요지:
- "OS는 fault isolation과 fault recovery를 제공하는 **partition(Fault Containment Regions)** 을 제공해야 한다."
- AUTOSAR는 OS 객체(Task/ISR/Counter/Alarm/ScheduleTable)를 **OS-Application**으로 묶어, 같은 그룹 안에서만 조작하도록 하고, 나아가 **메모리 보호 도메인**을 줄 수 있게 했다.
- 실패 상황에서 "그 컴포넌트에 속한 모든 객체의 실행을 멈출 수 있어야" 하기 때문이다.

---

## 2. Fault containment를 구성하는 3단계

### 2.1 ① 경계 — "어디까지를 한 덩어리로 볼 것인가"

- **OS-Application**: Task/ISR/Counter/Alarm/ScheduleTable/Hook/TrustedFunction을 담는 그룹 = **fault containment 단위**
- 같은 OS-Application 객체는 서로 접근 가능, **다른 OS-Application의 객체는 설정된 권한 없이 접근 불가** (`E_OS_ACCESS`)
- OS-Application 경계를 넘는 통신은 **IOC** (RTE 직접 통신 아님)
- **Partition(`EcucPartition`)** = ECU 설정·배포 관점의 논리 그룹이자 **error containment region**. OS-Application이 그것을 구현 (1:1, `OsAppEcucPartitionRef`)
- Multi-Core: OS-Application은 **하나의 코어에만 바인딩**(`OsApplicationCoreRef`)
- 상태: `APPLICATION_ACCESSIBLE` / `APPLICATION_RESTARTING` / `APPLICATION_TERMINATED`

### 2.2 ② 탐지·차단 — "결함이 경계를 넘지 못하게 막는 장치"

| 장치 | 막는 것 | 위반 시 status | 관련 노트 |
|---|---|---|---|
| **Memory Protection** (MPU) | 다른 OS-Application의 data/stack/code write, 권한 없는 peripheral 접근 | `E_OS_PROTECTION_MEMORY` | [`S3_Protection_Trusted_NonTrusted.md`](../01_Concept/S3_Protection_Trusted_NonTrusted.md) §2.1 |
| **Timing Protection** | CPU 독점(Execution Budget), 잦은 도착(Time Frame), Resource/Interrupt 과도한 잠금(Lock Budget) | `E_OS_PROTECTION_TIME` / `_ARRIVAL` / `_LOCKED` | [`S3_Protection_TimingProtection.md`](S3_Protection_TimingProtection.md) |
| **Service Protection** | 잘못된 API/문맥/파라미터/객체, 권한 없는 OS-App 객체 조작 | `E_OS_ACCESS`, `E_OS_CALLEVEL`, `E_OS_ID` 등 | [`S3_Protection_ServiceProtection_ErrorHandling.md`](S3_Protection_ServiceProtection_ErrorHandling.md) |
| **Stack Monitoring** | Task/Cat2 ISR의 stack fault | `E_OS_STACKFAULT` | [`S3_Protection_StackMonitoring.md`](S3_Protection_StackMonitoring.md) |
| **HW exception** | div0, illegal instruction 등 | `E_OS_PROTECTION_EXCEPTION` | SWS OS 7.7.5 (`SWS_Os_00245`) |

### 2.3 ③ 격리·복구 — "결함이 난 구획을 어떻게 처리할 것인가"

탐지되면 OS가 **`ProtectionHook(status)`** 를 호출하고 integrator가 반환값으로 정책을 정한다.

| 반환값 | 동작 |
|---|---|
| `PRO_TERMINATETASKISR` | 오류 Task/Cat2 ISR만 강제 종료 |
| `PRO_TERMINATEAPPL` | **해당 OS-Application 전체 강제 종료** |
| `PRO_TERMINATEAPPL_RESTART` | 종료 후 재시작 (`OsRestartTask` 활성화 → `AllowAccess()`), `OsRestartTask` 없으면 `ShutdownOS()` |
| `PRO_SHUTDOWN` | `ShutdownOS()` |
| `PRO_IGNORE` | `E_OS_PROTECTION_ARRIVAL`에서만 유효, 나머지는 `ShutdownOS()` |

**OS-Application 강제 종료 시 OS가 하는 일**
- 소속 모든 Task/ISR 강제 종료
- 소속 모든 Alarm 취소
- 소속 모든 ScheduleTable 중지
- 소속 Cat2 ISR의 interrupt source 비활성화
- 점유 중 Spinlock 해제
- 상태 → `APPLICATION_RESTARTING`(재시작 요청) 또는 `APPLICATION_TERMINATED`

**재시작 흐름(RTE 연계)**
`ProtectionHook` 문맥에서 `Rte_PartitionTerminated`/`Rte_PartitionRestarting` 통지 → `OsRestartTask` 활성화 → `Rte_RestartPartition`(RestartTask 문맥) → `AllowAccess()` → `APPLICATION_ACCESSIBLE`.
→ [`S4_MultiCore_Core_and_Partition.md`](../01_Concept/S4_MultiCore_Core_and_Partition.md) §4.4, [`Sx_연계_RTE_Companion.md`](../04_Related_Modules/Sx_연계_RTE_Companion.md)

```text
[OS-App A: non-trusted]                [OS-App B: non-trusted]
 SWC A-1이 B의 메모리에 write 시도
        │
        ▼
 MPU가 차단 → E_OS_PROTECTION_MEMORY
        │
        ▼
 ProtectionHook(E_OS_PROTECTION_MEMORY)
        │ PRO_TERMINATEAPPL_RESTART
        ▼
 A의 Task/ISR/Alarm/ScheduleTable 정지·정리 → A 상태 RESTARTING
 → OsRestartTask 활성화 → AllowAccess() → A 재시작
        │
        ▼
 B는 아무 영향 없이 계속 실행   ← fault containment
```

---

## 3. 시나리오 예시

| 사례 | 탐지·차단 | 결과 |
|---|---|---|
| A가 B의 data에 write | MPU가 차단 → `E_OS_PROTECTION_MEMORY` | ProtectionHook → A 종료/재시작, B 계속 동작 |
| A의 Task가 무한 루프 | Execution Budget 초과 → `E_OS_PROTECTION_TIME` | ProtectionHook → A 종료, 다른 Task 실행 |
| A가 권한 없는 B의 Alarm을 취소 시도 | Service Protection이 거부 (`E_OS_ACCESS`) | B의 Alarm은 그대로 |
| A가 할당받지 않은 peripheral 접근 | PeripheralArea 권한 검사/차단 | 오류 반환 + ErrorHook 또는 `E_OS_PROTECTION_MEMORY` |
| A가 CPU를 오래 잠금(Resource/Interrupt) | Lock Budget 초과 → `E_OS_PROTECTION_LOCKED` | ProtectionHook → A 종료/재시작 |

---

## 4. 헷갈리기 쉬운 포인트

1. **Fault containment ≠ fault tolerance**
   결함을 없애 주거나 "재시작하면 무조건 정상 복구된다"는 보장이 아니다. **영향을 경계 안에 가두고 격리·종료·재시작으로 시스템 전체 붕괴를 막는 것**이다. 정상 복구는 추가 설계(청소, 상태 복원, RTE restart 처리)가 필요하다.

2. **단순 ErrorHook 로깅과 다르다**
   ErrorHook은 "서비스 호출 오류 통지"이고, fault containment는 **경계 강제(MPU/시간/서비스 보호) + 격리·종료·재시작**을 포함한다. 복구 정책은 ProtectionHook이 결정한다.

3. **Partition과 OS-Application은 같은 말이 아니다**
   Partition은 EcuC 관점의 논리 그룹(error containment region), OS-Application은 그것을 구현하는 OS 실행/보호 단위다. 1:1 매핑이지만 서로 다른 계층의 개념이다.

4. **Trusted / Non-trusted와의 관계**
   - **Non-trusted OS-Application**이 fault containment의 주 대상: non-privileged 실행, MPU 보호, Timing Protection 의무, API 제한.
   - **Trusted OS-Application**은 monitoring/protection을 끌 수 있는 신뢰 코드로, memory fault가 나면 시스템 안정성이 이미 깨졌다고 보고 shutdown이 유일한 선택지일 수 있다 (`SWS OS 7.6.1`). 단 `OsTrustedApplicationWithProtection=TRUE`로 보호를 켤 수는 있다.
   - OS 자체와 `ProtectionHook`은 trusted로 가정/실행된다.

5. **같은 OS-Application 안의 SWC끼리는 MPU로 격리되지 않는다**
   Memory Protection은 **OS-Application 경계 사이**를 막는다. EXP Functional Safety Measures 요지: ASIL이 다른 SWC는 같은 OS-Application에 넣지 말아야 하며, Memory Partitioning은 같은 OS-Application 내 SWC 간 freedom from interference를 제공하지 않는다. 격리가 필요하면 OS-Application(=Partition)을 나눠야 한다.

6. **기능은 Optional·조건부**
   Memory/Service Protection은 SC3/SC4(+MPU HW), Timing Protection은 SC2/SC4가 필요하다. SC1에는 Protection이 없다. Multi-Core에서는 SC1/SC2에서도 OS-Application 자체는 필수지만 보호 기능과는 별개다.

7. **Partition restart의 범위(EXP Application Level Error Handling 요지)**
   - Partition은 ECU 하나에 완전히 매핑(여러 ECU에 걸칠 수 없음)
   - OS-Application은 OS 내부 개념으로 SWC/BSW module은 그 존재를 모른다
   - 종료/재시작 기능은 **기본 지원(basic support)** 이며, 제대로 동작하려면 integrator의 설정·정리 코드·복구 절차가 필요하다
   - 이 접근은 **non-trusted OS-Application(SWC 포함)** 을 대상으로 하며, BSW가 들어간 partition은 종료/재시작 대상이 아니다
   - `PartitionCanBeRestarted` 설정과 RTE의 partition 종료/재시작 통지가 연계된다

---

## 5. 어디서 더 볼까 (스펙·로컬 문서)

- **SRS OS**: `SRS_Os_11001` — [`02_Requirements/README.md`](../02_Requirements/README.md) §1~2
- **SWS OS**: 7.6 OS-Application (p57~60), 7.7 Protection 3종 (p61~77), 7.8 Protection Error Handling (p78~81), 7.9 Multi-Core, 7.10 IOC
- **EXP**:
  - [`AUTOSAR_EXP_ApplicationLevelErrorHandling.pdf`](../../../EXP/AUTOSAR_EXP_ApplicationLevelErrorHandling.pdf) — partition = error containment region, termination/restart 개념
  - [`AUTOSAR_EXP_FunctionalSafetyMeasures.pdf`](../../../EXP/AUTOSAR_EXP_FunctionalSafetyMeasures.pdf) — ASIL/OS-Application/안전 메커니즘
- **로컬 정리**:
  - [`S4_MultiCore_Core_and_Partition.md`](../01_Concept/S4_MultiCore_Core_and_Partition.md) §1, §4
  - [`S3_Protection_Trusted_NonTrusted.md`](../01_Concept/S3_Protection_Trusted_NonTrusted.md) §2~3
  - [`S3_Protection_ServiceProtection_ErrorHandling.md`](S3_Protection_ServiceProtection_ErrorHandling.md) §4 (ProtectionHook/OS-App 종료)
  - [`S3_Protection_TimingProtection.md`](S3_Protection_TimingProtection.md) · [`S3_Protection_StackMonitoring.md`](S3_Protection_StackMonitoring.md)
  - [`06_Diagrams/S3_Protection_protection.md`](../06_Diagrams/S3_Protection_protection.md) · [`S4_MultiCore_multicore_ioc.md`](../06_Diagrams/S4_MultiCore_multicore_ioc.md)
  - [`99_Cheatsheet/README.md`](../99_Cheatsheet/README.md) §4, §10

---

## 6. 체크 질문

1. Fault containment를 한 문장으로 정의하면?
2. OSEK OS에서 fault containment가 어려운 이유는? (객체 소유 관계 관점)
3. Fault containment region이란 무엇이고, AUTOSAR OS에서 그 단위는?
4. Fault containment를 구성하는 3단계(경계 / 탐지·차단 / 격리·복구)를 각각 설명하라.
5. 결함 탐지 수단 5가지와 각각의 대표 status 코드는?
6. ProtectionHook 반환값 중 OS-Application 전체를 종료·재시작하는 것은?
7. OS-Application 강제 종료 시 OS가 정리하는 객체/자원은?
8. Fault containment와 fault tolerance의 차이는?
9. Trusted OS-Application이 fault containment 관점에서 특별한 이유는?
10. 같은 OS-Application 안의 서로 다른 ASIL SWC가 문제가 되는 이유는?
11. Partition restart 기능이 "기본 지원"이라는 말의 의미와, 제대로 동작시키기 위해 필요한 것은?
12. Multi-Core에서 OS-Application이 SC1/SC2에도 필수인 것과 fault containment 기능(Protection)은 어떤 관계인가?
