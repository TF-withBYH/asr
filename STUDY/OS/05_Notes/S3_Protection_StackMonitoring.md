# Stack Monitoring (SWS OS 7.5)

> 근거: SWS OS **7.5** (p56: 7.5.1 Background & Rationale, 7.5.2 Requirements), **7.7.1** (Memory Protection, p61~64), **8.1.1** (StatusType), **OsOS** (`OsS3_Protection_StackMonitoring`, 10.2.20)
> 관련: [`06_Diagrams/S3_Protection_protection.md`](../06_Diagrams/S3_Protection_protection.md) §5 · [`S3_Protection_Trusted_NonTrusted.md`](../01_Concept/S3_Protection_Trusted_NonTrusted.md) · [`S3_Protection_ServiceProtection_ErrorHandling.md`](S3_Protection_ServiceProtection_ErrorHandling.md) · [`S3_Protection_TimingProtection.md`](S3_Protection_TimingProtection.md)

---

## 0. 한 줄 요약

> **Stack Monitoring**은 Task/Category 2 ISR의 stack overflow(가능성)를 OS가 감지해 **`E_OS_STACKFAULT`** 로 보고하는 기능이다.
> 하드웨어 MPU 없이도 동작하지만 **사후 감지(late detection)** 성격이 강하다. MPU stack protection과는 목적·탐지 시점·오류 코드가 다르다.

---

## 1. 무엇을 하나

- OS는 **Task/Category 2 ISR의 stack fault 가능성을 감지하는 stack monitoring** 기능을 제공해야 한다 (`SWS_Os_00067`).
- 대상: **Task, Category 2 ISR**.
  - Category 1 ISR은 OS가 관리하지 않으므로(stack monitoring 대상 아님) 별도 보호 방법이 필요하다.
- 감지 시 OS 동작:
  - **ProtectionHook이 설정돼 있으면** → `ProtectionHook(E_OS_STACKFAULT)` 호출 (`SWS_Os_00396`)
  - **ProtectionHook이 없으면** → `ShutdownOS(E_OS_STACKFAULT)` 호출 (`SWS_Os_00068`)

> SWS OS 7.5.2의 요구사항은 위 3개(`SWS_Os_00067`, `SWS_Os_00396`, `SWS_Os_00068`)가 핵심이다. stack을 "어떻게" 감지하는지(경계 비교, 패턴 채움, stack pointer 검사 등)는 스펙이 특정 알고리즘을 강제하지 않고 구현에 맡긴다.

### 개념적 감지 방식 (구현 예)

```text
[stack 영역: 낮은 주소 .......... 높은 주소]
   └ stack base 쪽에 여유 공간/패턴을 두고
     context switch·OS 서비스 시점에 stack pointer/한계/패턴 침범 여부 확인
        → 정상 범위면 계속
        → 침범/붕괴 감지 → E_OS_STACKFAULT
```

- Task의 stack은 OS가 관리하는 context(switch) 시점에, ISR stack은 ISR 진입/종료 경로에서 확인하는 식으로 구현된다. 정확한 검사 시점·방식은 구현별로 다르다.
- **Stack Monitoring은 검출(detect)이지 방지(prevent)가 아니다.** 이미 stack이 넘쳐 다른 데이터를 덮어쓴 뒤에 발견될 수 있다.

---

## 2. 설정과 활성화

| 항목 | 내용 |
|---|---|
| 전역 스위치 | `OsOS` 컨테이너의 `OsS3_Protection_StackMonitoring` (활성/비활성) |
| 대상 | Task / Category 2 ISR (stack 크기·배치는 OS/링커 설정과 함께 결정) |
| 관련 컨테이너 | `OsOS` (10.2.20) |
| Scalability Class | Stack Monitoring은 **모든 SC(SC1~SC4)** 기본 기능 표에 포함 |

> Stack Monitoring은 Memory Protection(MPU)과 **독립적**이다. MPU가 없는 SC1/SC2에서도 쓸 수 있고, MPU가 있어도 함께 켤 수 있다.

---

## 3. 오류 처리 흐름

```mermaid
flowchart TB
    A["Task / Cat2 ISR 실행"] --> B["Stack Monitoring<br/>(stack fault 감지)"]
    B -->|정상| C["계속 실행"]
    B -->|"fault 감지: E_OS_STACKFAULT"| D{"ProtectionHook 설정?"}
    D -->|"Yes (SWS_Os_00396)"| E["ProtectionHook(E_OS_STACKFAULT)"]
    D -->|"No (SWS_Os_00068)"| F["ShutdownOS(E_OS_STACKFAULT)"]
    E --> G{"반환값"}
    G -->|PRO_TERMINATETASKISR| H["fault Task/ISR 강제 종료"]
    G -->|PRO_TERMINATEAPPL| I["OS-Application 종료"]
    G -->|PRO_TERMINATEAPPL_RESTART| J["종료 후 restart"]
    G -->|PRO_SHUTDOWN| K["ShutdownOS()"]
    G -.->|"PRO_IGNORE 등<br/>ARRIVAL 외"| K
```

- `E_OS_STACKFAULT`는 보호 오류 status이므로 ProtectionHook 반환 규칙(`PRO_IGNORE`는 `E_OS_PROTECTION_ARRIVAL`에서만 유효)을 따른다. → [`S3_Protection_ServiceProtection_ErrorHandling.md`](S3_Protection_ServiceProtection_ErrorHandling.md) §4
- ProtectionHook에서 `PRO_TERMINATEAPPL_RESTART`를 택하려면 해당 OS-App에 `OsRestartTask`가 설정돼 있어야 한다(`SWS_Os_00557`).

---

## 4. Stack Monitoring vs MPU Stack Protection

| 구분 | Stack Monitoring | MPU Stack Protection |
|---|---|---|
| 원리 | OS가 stack 사용량/경계를 감시(소프트웨어) | MPU로 stack 영역 접근(주로 write) 하드웨어 차단 |
| 하드웨어 요구 | MPU 불필요 | MPU 필요 |
| 탐지 시점 | context switch/서비스 시점 → **지연될 수 있음** | 접근 즉시 예외 → **즉시 탐지** |
| 방지 여부 | 감지 위주 (이미 덮어썼을 수 있음) | 쓰기 자체를 차단 |
| 오류 status | `E_OS_STACKFAULT` | `E_OS_PROTECTION_MEMORY` |
| 사용 SC | SC1~SC4 (설정으로 on/off) | SC3/SC4 (Memory Protection) |
| 보호 대상 | Task/Cat2 ISR의 stack | OS-Application의 stack(메모리 보호 경계) |

> 두 기능은 경쟁 관계가 아니라 **보완 관계**다. 안전 한계가 높은 시스템에서는 MPU stack protection을 우선 고려하고, MPU가 없는 시스템/추가 안전망으로 Stack Monitoring을 사용한다.

---

## 5. Stack Overflow가 발생하면 생기는 일

| 관점 | 내용 |
|---|---|
| 데이터 손상 | stack이 인접 데이터(다른 Task stack, 전역 데이터, OS 데이터 구조)를 덮어쓸 수 있음 → Stack Monitoring이 감지하기 전에 이미 손상 가능 |
| 보호 경계 | non-trusted OS-App끼리는 MPU로 다른 OS-App의 stack write를 차단하지만(`SWS_Os_00355`), 같은 OS-App 내부 stack/데이터는 MPU만으로 막히지 않을 수 있음 |
| trusted OS-App | trusted OS-App은 원칙적으로 memory fault를 내지 않는다고 가정되므로 stack overflow 시 시스템 신뢰성 자체가 위험 |
| 대응 | ProtectionHook에서 `PRO_TERMINATETASKISR`/`PRO_TERMINATEAPPL(_RESTART)`로 격리하거나 시스템 정책상 `PRO_SHUTDOWN` |

---

## 6. 체크 질문

1. Stack Monitoring의 감지 대상은 무엇이고 Cat1 ISR은 왜 대상이 아닌가?
2. Stack fault 감지 시 ProtectionHook이 있으면/없으면 각각 어떤 status로 무엇이 호출되나?
3. Stack Monitoring과 MPU stack protection의 탐지 시점·오류 코드 차이는?
4. Stack Monitoring이 "방지"가 아니라 "감지"라는 말의 의미는?
5. 스펙이 Stack Monitoring의 구체적 감지 알고리즘을 규정하는가?
6. 어떤 Scalability Class에서 Stack Monitoring을 쓸 수 있나?
7. ProtectionHook에서 받은 `E_OS_STACKFAULT`에 대해 `PRO_IGNORE`를 반환하면 어떻게 되나?

---

## 7. 관련 스펙 / 문서

- SWS OS **7.5** (Stack Monitoring Facilities, p56), **7.7.1** (Memory Protection, p61~64), **7.8** (Protection Error Handling)
- SWS OS **10.2.20** `OsOS` (`OsS3_Protection_StackMonitoring`)
- [`06_Diagrams/S3_Protection_protection.md`](../06_Diagrams/S3_Protection_protection.md) §5 — Stack Monitoring vs MPU 표
- [`S3_Protection_Trusted_NonTrusted.md`](../01_Concept/S3_Protection_Trusted_NonTrusted.md) §2.1 — stack 접근 보호 규칙
- [`S3_Protection_ServiceProtection_ErrorHandling.md`](S3_Protection_ServiceProtection_ErrorHandling.md) §4 — ProtectionHook 반환/기본 동작
- [SWS OS PDF](../../../SWS/OS_RTE/AUTOSAR_SWS_OS.pdf) · [OS 요구사항 요약 xlsx](../03_OS_Spec/AUTOSAR_SWS_OS_Summary.xlsx)
