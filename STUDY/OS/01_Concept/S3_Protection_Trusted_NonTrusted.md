# Trusted & Non-Trusted — OS-Application 신뢰 등급과 Trusted Function

> **한 줄 요약:** Trusted/Non-trusted는 OS-Application의 **integrity level**이다.
> Non-trusted는 비특권·보호 적용·제한된 API로 **fault containment** 대상이고,
> Trusted는 특권 실행·보호 비활성 가능·다른 OS-App 종료·TrustedFunction 제공이 가능한 **신뢰 코드**다.
>
> 근거: SWS OS 7.6.1 (p57~60), 7.7.1~7.7.5 (p61~78), 7.8 (p78~81), 7.9.20 (p98),
> 8.4.4 `CallTrustedFunction` (p137~139), 9.1 (p194), 10.2.9~10.2.11 (p208~213), 12.2 (p265~266)
> SWS RTE 4.3.4.3~4.3.4.6 (p304~306), 4.6.1.3 (p367), 5.8.3~5.8.5 (p645~649)
> 원본: [`AUTOSAR_SWS_OS.pdf`](../03_OS_Spec/AUTOSAR_SWS_OS.pdf) · [`AUTOSAR_SWS_RTE.pdf`](../../RTE/03_RTE_Spec/AUTOSAR_SWS_RTE.pdf)
> 관련: [`S4_MultiCore_Core_and_Partition.md`](S4_MultiCore_Core_and_Partition.md) · [`S1_Core_OS_Entities.md`](S1_Core_OS_Entities.md)

---

## 1. 한 장 요약

| 구분 | Trusted OS-Application | Non-Trusted OS-Application |
|---|---|---|
| **integrity level** | Trusted | Non-Trusted |
| **실행 모드** | privileged mode 가능 (HW 지원 시) | **non-privileged mode** (HW 지원 시) |
| **memory** | unrestricted. 단 `OsTrustedApplicationWithProtection=TRUE`면 write 보호 | MPU로 보호. 다른 OS-App의 data/stack/code write 차단 |
| **timing protection** | 적용 가능(선택). `OsTrustedApplicationDelayTimingViolationCall`로 위반 통지 지연 가능 | **모든 Task/Cat2 ISR에 반드시 적용** |
| **OS service/API** | unrestricted. 다른 OS-App 종료 가능 | 제한. 자기 OS-App만 종료 가능. `ShutdownOS()` 무시됨 |
| **control register** | 접근 가능 | 접근 불가 (OS만 접근) |
| **peripheral** | `OsTrustedApplicationWithProtection=FALSE`면 직접 R/W 가능 | 할당된 peripheral만 `Read/Write/ModifyPeripheralX`로 접근 |
| **fault 가정** | memory protection fault를 내지 않는다고 가정. fault 시 system shutdown 가능성 | fault 격리·복구 대상 (`ProtectionHook`) |
| **TrustedFunction** | **제공 가능**(export) + 호출 가능 | 호출만 가능 (권한 필요) |
| **Cat1 ISR** | 소속 가능 (Cat1 ISR은 trusted OS-App에만 소속) | 소속 불가 |
| **설정** | `OsTrusted=TRUE`, `OsTrustedApplicationWithProtection`, `OsTrustedApplicationDelayTimingViolationCall`, `OsRestartTask`, `OsApplicationHooks`, `OsApplicationTrustedFunction` | `OsTrusted=FALSE`(기본값), `OsRestartTask`, `OsApplicationHooks` |

> OS 모듈 자체(OS code)는 trusted라고 가정한다. `ProtectionHook`도 OS와 같은 권한으로 실행되므로 trusted code여야 한다.
> Single-core에서 OS-Application은 SC3/SC4에서만 사용 가능하고, Multi-core에서는 SC1/SC2 포함 OS-Application이 필수다.
> `CallTrustedFunction`/TrustedFunction은 SC3/SC4에서 사용 가능하다.

---

## 2. 상세 비교

### 2.1 실행 모드 · memory · control register

| 항목 | Trusted | Non-Trusted | 근거 |
|---|---|---|---|
| privileged mode | 허용 (HW 지원 시) | 금지 → non-privileged에서 실행 | SWS OS 7.6.1, `SWS_Os_00058` |
| OS control register (MPU, timer, interrupt controller 등) | 접근 가능 | 접근 불가 | `SWS_Os_00096` |
| OS-private data/stack write | 기본 허용 | 차단 | `SWS_Os_00198` |
| 다른 non-trusted OS-App의 private data write | (trusted는 차단 대상 아님) | 차단 | `SWS_Os_00207` |
| 다른 non-trusted OS-App의 private stack write | - | 차단 | `SWS_Os_00355` |
| 다른 non-trusted OS-App의 data read | - | (선택) 차단 가능 | `SWS_Os_00026` |
| 자기 OS-App private data/stack | 허용 | 허용 | `SWS_Os_00086`, `SWS_Os_00196`, `SWS_Os_00087` |
| shared library code | 실행 가능 | 실행 가능 | `SWS_Os_00081` |
| peripheral | 직접 R/W (단 `OsTrustedApplicationWithProtection=TRUE`면 제한) | 할당된 peripheral만, `Read/Write/ModifyPeripheralX` API로 | `SWS_Os_00209`, `SWS_Os_00083`, 7.13 |
| HW exception (div0, illegal instruction 등) | ProtectionHook(`E_OS_PROTECTION_EXCEPTION`) 호출 | 동일 | `SWS_Os_00245` |

> **Trusted + Protection**: `OsTrustedApplicationWithProtection=TRUE`이면 trusted OS-App도 non-trusted처럼
> write access가 제한된다. trusted OS-App도 protection 대상이 될 수 있다는 점이 중요하다 (`SWS_Os_00795`).

### 2.2 Timing / Service Protection

| 항목 | Trusted | Non-Trusted | 근거 |
|---|---|---|---|
| timing protection | 적용 **가능** (OS가 기능 제공, 선택) | Task/Cat2 ISR **전부 의무 적용** | `SWS_Os_00089`, `SWS_Os_00028` |
| `ShutdownOS()` 호출 | 허용 | **무시됨** | `SWS_Os_00054` |
| `TerminateApplication(다른 OS-App)` | 허용 (trusted만) | 무시/거부 (`E_OS_ACCESS` if 다른 OS-App) | `SWS_Os_00494`, `SWS_Os_00535` |
| 다른 OS-App 객체 접근 (권한 없음) | `E_OS_ACCESS` | `E_OS_ACCESS` | `SWS_Os_00056` |
| `CheckObjectAccess`/`CheckObjectOwnership`/`Check*MemoryAccess` | 모든 OS-App에서 호출 가능 (권한 불필요) | 동일 | `SWS_Os_00449`, `SWS_Os_00450` |
| 잘못된 context 호출 | `E_OS_CALLEVEL` | `E_OS_CALLEVEL` | `SWS_Os_00088` |
| out-param으로 쓸 수 없는 address | `E_OS_ILLEGAL_ADDRESS` | `E_OS_ILLEGAL_ADDRESS` | `SWS_Os_00051` |

### 2.3 Fault 처리 · ProtectionHook

- Protection error 발생 시 OS가 **ProtectionHook**을 호출한다. ProtectionHook은 **OS와 같은 권한**으로 실행되고 trusted code여야 한다 (`SWS_Os_00211`, 7.8.1).
- ProtectionHook 반환값: `PRO_IGNORE`(arrival error만), `PRO_TERMINATETASKISR`, `PRO_TERMINATEAPPL`, `PRO_TERMINATEAPPL_RESTART`, `PRO_SHUTDOWN`(→ `ShutdownOS()`).
- `PRO_TERMINATEAPPL_RESTART`인데 `OsRestartTask`가 없으면 `ShutdownOS()`. ProtectionHook이 없어도 `ShutdownOS()`.
- Trusted OS-App이 memory protection fault를 내면 OS는 시스템 안정성이 이미 깨졌다고 보고 **shutdown이 유일한 선택지일 수 있다**고 가정한다 (7.6.1).
- Non-trusted OS-App은 fault 격리/복구 대상이다. → `ProtectionHook`에서 task/OS-App 종료 또는 restart 선택.
- `Cat1` ISR은 protected context가 아니고, OS-Application과 함께 쓰이면 **trusted OS-App 소속**이어야 한다.

---

## 3. Trusted Function (`CallTrustedFunction`)

### 3.1 무엇인가

- **TrustedFunction**: trusted OS-Application이 export하는 service. trusted/non-trusted OS-App 모두 호출 가능 (`SWS_Os_00464`, `SWS_Os_00451`).
- 신뢰 경계를 넘을 때 OS가 privileged mode로 전환(예: trap/software interrupt)해서 실행한다.
- "non-trusted service"에 대한 OS 지원은 없다 (7.7.5.1).
- Availability: **SC3/SC4** (`SWS_Os_00516`).

### 3.2 호출 흐름

```mermaid
sequenceDiagram
    autonumber
    participant C as Caller Task / Cat2 ISR (OS-App A)
    participant OS as OS (trusted)
    participant T as TrustedFunction (OS-App B, trusted)

    C->>OS: CallTrustedFunction(FunctionIndex, FunctionParams)
    OS->>OS: FunctionIndex 검사<br/>미정의 → E_OS_SERVICEID (ErrorHook)
    Note over OS: OS-App B의 processor mode / memory protection /<br/>service protection 설정으로 전환 (구현: trap/SWI 등)
    OS->>T: TRUSTED_<name>(FunctionIndex, FunctionParams)
    T->>T: 파라미터 주소·권한 검사 후 처리
    T-->>OS: return
    OS-->>C: E_OK (caller context 복원)
    Note over C: "current application"은 호출한 OS-App A 유지
```

- 함수 시그니처: `void TRUSTED_<name>(TrustedFunctionIndexType, TrustedFunctionParameterRefType)` (`SWS_Os_00312`).
- 호출 가능 문맥: **Task / Cat2 ISR** (7.7.3.2 표). Cat1 ISR은 불가.
- API 특성: Reentrant, Sync/Async는 호출된 함수에 따름, rescheduling 가능 (`SWS_Os_00097`).
- 실행 권한/경계 (`SWS_Os_00265`, `SWS_Os_00266`):
  - 제공하는 OS-App(trusted)의 **processor mode, memory protection boundary, service protection 설정**으로 실행
  - `GetCurrentApplicationID()` 등이 보는 "current application"은 **호출한 Task/ISR의 OS-App**
- 반환값: `E_OK`, `E_OS_SERVICEID` (정의되지 않은 index). `CallTrustedFunction`이 미설정 trusted function을 호출하면 ErrorHook에 `E_OS_SERVICEID`.
- **Cross-core 불가**: 대상 trusted function이 다른 코어의 OS-App에 속하면 `E_OS_ACCESS` (`SWS_Os_00623`). RTE SWS 4.3.4.5도 "between cores 사용 불가" 명시.

### 3.3 실행 중 스케줄링/타이밍 규칙

| 규칙 | 내용 | 근거 |
|---|---|---|
| non-trusted caller 보호 | 서비스 실행 중 호출한 **non-trusted OS-App과 같은 OS-App의 다른 Task는 스케줄하지 않음**(priority ceiling). 같은 OS-App의 Cat2 ISR도 비활성화 | `SWS_Os_00563` |
| Task 문맥 | 같은 우선순위로 계속 실행, Task에 허용된 OS 서비스 호출 가능 | `SWS_Os_00365` |
| Cat2 ISR 문맥 | 같은 interrupt priority로 계속 실행, Cat2 ISR에 허용된 OS 서비스 호출 가능 | `SWS_Os_00364` |
| caller timing protection | `CallTrustedFunction`은 호출한 Task의 timing protection을 **비활성화하지 않는다** | `SWS_Os_00312` |
| timing violation 지연 | timing error가 caller OS-App의 `OsTrustedApplicationDelayTimingViolationCall=FALSE` OS-App으로 반환될 때까지 지연 | `SWS_Os_00565`, `SWS_Os_00564` |
| 사용 권장 | internal state가 없는 **stateless function**에만 사용 권장 (timing fault/재스케줄 영향 회피) | `SWS_Os_00312` |

### 3.4 파라미터/주소 검증 책임

- 호출자는 parameter를 구조체로 묶어 `FunctionParams` 포인터로 전달한다. stub interface가 packing/unpacking을 담당(구현/툴 생성) (12.2).
- **trusted function의 의무**: 전달받은 파라미터의 rights/주소를 사용 전에 검사해야 한다. 특히 out-param은 호출자 OS-App의 메모리인지 확인해야 한다. 호출자 Task/ISR의 stack을 가리키는 포인터는 사용 시점에 이미 그 stack이 아닐 수 있다 (12.2).
- **RTE 경유 시**: untrusted partition의 SW-C가 composite/OUT 파라미터 포인터를 trusted partition에 넘기면, RTE가 **해당 메모리 객체 전체가 호출자 partition 소유인지** 검사한 뒤 전달한다 (`SWS_Rte_02752`, `SWS_Rte_02753`). 참조 대상이 memory section 경계를 넘지 않는지는 BSW 책임.

---

## 4. RTE 관점 — Trusted Partition / Trusted Function

| 항목 | 내용 | 근거 |
|---|---|---|
| Trusted Partition | 다른 partition의 OS object에 full access 가능한 partition. **BSW가 trusted partition에 있다고 가정** | RTE SWS 4.3.4.5 |
| 수명 가정 | trusted partition은 **terminate/restart 되지 않는다**고 가정. RTE/mode management도 이를 전제 | RTE SWS 4.3.4.5, 4.6.1.3 |
| 전형적 용도 | AUTOSAR 서비스(BSW)를 trusted partition에 두고, untrusted SW-C의 C/S 호출을 `CallTrustedFunction`으로 전달 | RTE SWS 4.3.4.5 |
| 사용 금지 | **untrusted ↔ untrusted** 사이, **다른 코어** 사이에는 사용 불가 | RTE SWS 4.3.4.5 |
| 직접 호출 금지 | partition stop/restart를 지원하는 시스템에서 untrusted partition → 다른 partition의 BSW/SW-C는 **pure function이 아니면 direct call 금지** (`CallTrustedFunction` 사용). memory protection이 없어도 적용 | `SWS_Rte_02761` |
| 호출자 partition 보호 | trusted function 실행 중 호출자 partition은 terminate/restart되지 않음. 다른 trusted partition이 원인인 경우에만 반환 후 지연 | RTE SWS 4.3.4.5 |
| 포인터 검증 | untrusted partition이 넘긴 composite/OUT/IN reference 파라미터의 소유권을 RTE가 검사 | `SWS_Rte_02752`, `SWS_Rte_02753` |
| Ld(Com)/Det 접근 | (1) 모든 partition에서 shared buffer로 직접 호출, (2) untrusted→trusted `CallTrustedFunction`, (3) Ld(Com) partition의 task context로 전달 — 3가지 패턴 | RTE SWS 4.3.4.3 |

> **OS는 "partition"이라는 말 대신 OS-Application을 쓴다.** RTE/모드관리 관점에서 partition의 OS 표현이 OS-Application이고
> (`OsAppEcucPartitionRef`), RTE는 trusted partition을 "terminate/restart되지 않는 trusted OS-Application"으로 가정한다.
> 상세: [`S4_MultiCore_Core_and_Partition.md`](S4_MultiCore_Core_and_Partition.md) · [`../../RTE/03_RTE_Spec/README.md`](../../RTE/03_RTE_Spec/README.md)

---

## 5. 설정 매핑

| 파라미터 | 컨테이너 | 기본값 | 의미 |
|---|---|---|---|
| `OsTrusted` | `OsApplication` | `FALSE` | TRUE면 trusted OS-Application. SC3/SC4에서 사용 |
| `OsTrustedApplicationWithProtection` | `OsApplication` | `FALSE` | TRUE면 trusted도 protected 환경(write 제한). FALSE면 full write access |
| `OsTrustedApplicationDelayTimingViolationCall` | `OsApplication` | `TRUE` | TRUE: trusted OS-App 내 timing violation/ProtectionHook 호출을 `CallTrustedFunction` 반환까지 지연. FALSE: 즉시 호출 |
| `OsRestartTask` | `OsApplication` | 0..1 | restart 시 OS가 활성화하는 Task. 없으면 `PRO_TERMINATEAPPL_RESTART` → `ShutdownOS()` |
| `OsApplicationHooks` | `OsApplication` | - | `OsAppStartupHook`, `OsAppShutdownHook`, `OsAppErrorHook` |
| `OsApplicationTrustedFunction` | `OsApplication` | 0..* | `OsTrustedFunctionName`: 다른 OS-App에 export할 trusted function (trusted OS-App만) |
| `Os*AccessingApplication` | 대상 객체 | - | 예: `OsTaskAccessingApplication`, `OsResourceAccessingApplication`, `OsSpinlockAccessingApplication`, `OsPeripheralAreaAccessingApplication` — 접근할 수 있는 OS-App 목록. 미부여 시 `E_OS_ACCESS` |

> **Non-trusted에만 있는 설정은 없다.** Non-trusted는 `OsTrusted=FALSE`(기본값)일 뿐이고,
> 보호 기능(MPU, timing protection, service protection)은 SC3/SC4(또는 SC2)에서 OS 전체에 적용된다.
> `OsTrusted`/`OsRestartTask` 등은 SC3/SC4에서 요구된다 (SWS OS 10.2.9).

---

## 6. 자주 헷갈리는 포인트

1. **Trusted = "보호를 항상 끈다"가 아니다.** trusted OS-App도 `OsTrustedApplicationWithProtection=TRUE`로 memory protection을 받을 수 있고, timing protection도 적용 가능하다.
2. **"privileged mode"는 HW 지원 시** 가능하다. HW가 privileged/non-privileged 구분을 지원하지 않으면 non-trusted도 non-privileged로 강제할 수 없다 (`SWS_Os_00058`).
3. **TrustedFunction은 trusted OS-App만 제공**한다. non-trusted는 호출만 가능. "non-trusted service" 개념은 OS 스펙에 없다.
4. **TrustedFunction은 같은 코어만.** 다른 코어 대상이면 `E_OS_ACCESS`, 다른 코어로 직접 실행되지 않는다.
5. **TrustedFunction 실행 중에도 "current application"은 호출자 OS-App**이다. 실행 권한/경계만 제공 OS-App의 것을 따른다.
6. **`CallTrustedFunction`은 timing protection을 꺼주지 않는다.** 그래서 stateless function에만 쓰는 게 권장된다. trusted OS-App은 `OsTrustedApplicationDelayTimingViolationCall`로 위반 통지 시점을 조절한다.
7. **`ShutdownOS()`는 non-trusted에서 무시**된다. non-trusted는 자기 OS-App만 `TerminateApplication` 가능.
8. **ProtectionHook은 trusted code**다. non-trusted가 fault를 내도 ProtectionHook 자체는 OS와 같은 권한으로 실행된다.
9. **`TerminateApplication` / `OsRestartTask` / `CallTrustedFunction`은 SC3/SC4** 기능이다. Multi-core에서는 SC1/SC2에서도 OS-Application 자체는 필수지만, 이 기능들은 SC에 따라 제공 여부가 다르다.
10. **RTE의 trusted partition**은 "terminate/restart되지 않는다"는 가정이 있다. OS 스펙상 trusted OS-App도 restart 설정은 가능하지만, RTE가 BSW를 trusted partition에 두고 그 가정을 한다.
11. **non-trusted에서 다른 OS-App 객체 접근은 권한(`Os*AccessingApplication`)이 있어야 가능**하고, 없으면 `E_OS_ACCESS`. trusted도 권한 없이 다른 OS-App 객체 접근 시 `E_OS_ACCESS`다.
12. **Cat1 ISR은 trusted OS-App 소속**이어야 한다. (OS-Application을 쓰는 경우)

---

## 7. 체크 질문

1. Trusted / Non-trusted OS-Application의 차이를 실행 모드·memory·timing·service 관점에서 설명하시오.
2. `OsTrustedApplicationWithProtection=TRUE`의 의미는?
3. `OsTrustedApplicationDelayTimingViolationCall`의 TRUE/FALSE 차이는?
4. Non-trusted OS-App에서 `ShutdownOS()`를 호출하면?
5. Non-trusted OS-App이 다른 OS-App을 `TerminateApplication`하면?
6. Timing protection은 trusted/non-trusted에 각각 어떻게 적용되나?
7. Control register 접근과 peripheral 접근은 각각 어떻게 제한되나?
8. ProtectionHook은 왜 trusted code여야 하나?
9. Trusted OS-App이 memory protection fault를 내면 OS는 어떻게 가정하나?
10. TrustedFunction을 제공할 수 있는 OS-Application은?
11. TrustedFunction 호출 시 "current application"은 어느 OS-App인가?
12. `CallTrustedFunction` 중 timing protection은 어떻게 동작하나?
13. TrustedFunction의 파라미터 주소 검증은 누가 하나? RTE 경유 시 RTE는 무엇을 검사하나?
14. RTE가 trusted partition에 대해 가지는 가정 2가지는?

---

## 8. 연결 문서

- 개념: [`README.md`](README.md) · [`S4_MultiCore_Core_and_Partition.md`](S4_MultiCore_Core_and_Partition.md) · [`S1_Core_OS_Entities.md`](S1_Core_OS_Entities.md)
- SWS OS: [`../03_OS_Spec/README.md`](../03_OS_Spec/README.md) §5 (OS-Application/Protection), §9 (설정)
- 다이어그램: [`../06_Diagrams/S3_Protection_protection.md`](../06_Diagrams/S3_Protection_protection.md)
- 치트시트: [`../99_Cheatsheet/README.md`](../99_Cheatsheet/README.md) §4
- RTE: [`../../RTE/03_RTE_Spec/README.md`](../../RTE/03_RTE_Spec/README.md) §8.2
- 요구사항: [`../02_Requirements/README.md`](../02_Requirements/README.md) §2.1, §2.4 (`SRS_Os_11001`, `SRS_Os_11005`~`11014`)
