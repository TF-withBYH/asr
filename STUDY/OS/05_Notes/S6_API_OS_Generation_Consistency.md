# OS Generation & Consistency Check (Ch11)

> 근거: SWS OS **Ch11** (p262~264: 11.1 Read in configuration, 11.2 Consistency check, 11.3 Generating operating system), **7.9.30~31** (offline checks, p106~108), **7.10.6** (IOC configuration and generation, p112)
> 관련: [`S1_Core_Resource_PriorityCeiling.md`](S1_Core_Resource_PriorityCeiling.md) · [`S3_Protection_TimingProtection.md`](S3_Protection_TimingProtection.md) · [`S5_Scalability_Hook_Functions.md`](S5_Scalability_Hook_Functions.md) · [`S1_Core_OSEK_vs_AUTOSAR_OS.md`](S1_Core_OSEK_vs_AUTOSAR_OS.md) · [`S4_MultiCore_IOC_Detail.md`](S4_MultiCore_IOC_Detail.md) · [`03_OS_Spec/README.md`](../03_OS_Spec/README.md)

---

## 0. 한 줄 요약

> OS generator(= OS 설정 도구)는 **설정을 읽고(11.1) → 일관성 검사(11.2) → 코드 생성(11.3)** 순서로 동작한다.
> **Error가 하나라도 있으면 OS를 생성하지 않는다**(`SWS_Os_00179`). Warning은 생성은 진행하되 조합이 위험함을 알려준다.
> 즉 Ch11은 "OS 설정이 실제로 빌드 가능한지"를 결정하는 **게이트**이자, 생성 산출물(벡터 테이블, wrapper, 매크로, 메모리 섹션) 목록이다.

---

## 1. 전체 흐름

```mermaid
flowchart LR
    A["OS 설정 파일<br/>(ECUC XML)"] --> R["11.1 설정 읽기<br/>SWS_Os_00172"]
    B["RTE IOC configuration<br/>HW description"] --> R
    R --> C{"11.2 일관성 검사<br/>SWS_Os_00173"}
    C -->|Error| X["생성 중단<br/>SWS_Os_00179"]
    C -->|OK / Warning만| G["11.3 OS 코드 생성<br/>SWS_Os_00179 외"]
    G --> O1["Os.c / Os.h<br/>Os_Externals.h"]
    G --> O2["Interrupt vector table<br/>relocatable section"]
    G --> O3["Cat2 ISR wrapper /<br/>Task·hook body 연결"]
    G --> O4["OS_TICKS2&lt;Unit&gt;_&lt;Counter&gt; macro"]
    G --> O5["Task/ISR/Hook 선언<br/>MemMap section wrapping"]
    G --> O6["Ioc.h / IOC 코드<br/>(IOC 설정 시)"]
```

- 생성기는 사용자가 선택한 설정 파일을 읽을 수 있어야 하고 (`SWS_Os_00172`), 현재 설정에 대한 일관성 검사를 수행할 수 있어야 한다 (`SWS_Os_00173`).
- 일관성 검사가 오류 없이 끝나지 않으면 생성기가 OS를 생성/설정하지 않는다 (`SWS_Os_00179`).
- IOC가 설정돼 있으면 RTE generator가 만든 **IOC configuration description**을 입력으로 OS generator가 IOC 코드와 `Ioc.h`를 생성한다 (SWS OS 7.10.6). → [`S4_MultiCore_IOC_Detail.md`](S4_MultiCore_IOC_Detail.md)

---

## 2. 일관성 검사(11.2) — Error 항목

| 검사 항목 | 결과 | 요구사항 |
|---|---|---|
| Service Protection이 필요한데 `OsStatus != EXTENDED` | **Error** | `SWS_Os_00050` |
| `OsStatus = STANDARD`인데 `OsScalabilityClass`가 SC3/SC4 | **Error** | `SWS_Os_00328` |
| SC3/SC4인데 Task·Cat2 ISR·Counter·Alarm·ScheduleTable 중 정확히 하나의 OS-Application에 속하지 않는 객체가 있음 | **Error** | `SWS_Os_00311` |
| SC3/SC4인데 Cat1 ISR이 정확히 하나의 **trusted** OS-Application에 속하지 않음 | **Error** | `SWS_Os_00361` |
| SC3/SC4인데 OS가 사용하는 interrupt source가 OS-Application에 할당됨 | **Error** | `SWS_Os_00177` |
| SC3/SC4인데 ScheduleTable이 참조하는 Task에 대해 ScheduleTable의 OS-App이 접근 권한이 없음 | **Error** | `SWS_Os_00343` |
| SC3/SC4인데 Alarm이 참조하는 Task에 대해 Alarm의 OS-App이 접근 권한이 없음 | **Error** | `SWS_Os_00344` |
| ScheduleTable의 `OsScheduleTblSyncStrategy = IMPLICIT`인데 duration ≠ `OsCounterMaxAllowedValue + 1` | **Error** | `SWS_Os_00440` |
| SC2/SC3/SC4인데 **Alarm Callback**이 설정됨 | **Error** | `SWS_Os_00461` (11.3) |
| OS-Application이 존재하지 않는 코어에 할당됨(포함된 Task 포함) | **Error** | `SWS_Os_00667` |
| Alarm이 다른 코어의 Counter에 할당됨 | **Error** | `SWS_Os_00663` |
| Alarm action으로 다른 코어의 Counter를 증가시키도록 설정됨 | **Error** | `SWS_Os_00664` |
| ScheduleTable이 다른 코어의 Counter에 할당됨 | **Error** | `SWS_Os_00665` |
| Spinlock linked list(`OsSpinlockSuccessor`)에 cycle이 있음 | **Error** | `SWS_Os_00666` |
| 같은 코어 Task/ISR에 할당된 Spinlock을 점유하려 함 / 같은 코어 중복 할당 | **Error** | `SWS_Os_00658`, `SWS_Os_00659` |
| Spinlock successor 순서를 어기는 점유 (직·간접 successor가 아니거나 successor 미설정) | **Error** | `SWS_Os_00661` |
| 접근 권한 없는 객체 참조 / `Os*AccessingApplication` 누락 | 검사 대상 | `SWS_Os_00056` |
| 잘못된 Interrupt 우선순위/vector/category 조합 | 검사 대상 | SWS OS 7.1 / 7.9 |

---

## 3. 일관성 검사(11.2) — Warning 항목

| 검사 항목 | 결과 | 요구사항 |
|---|---|---|
| Timing Protection이 설정됐는데 **Cat1 interrupt**도 설정됨 | **Warning** (Cat1은 보호 불가) | `SWS_Os_00045` |
| Timing Protection + **PreTaskHook/PostTaskHook** | **Warning** | `SWS_Os_00562` |
| 설정된 속성이 선택한 **Scalability Class와 불일치** (예: SC1인데 Execution Budget 정의) | **Warning** | `SWS_Os_00320` |
| `OsAlarmIncrementCounter`가 alarm action인데 그 alarm이 (직·간접) 그 Counter에 의해 구동됨(순환 증가 chain) | **Warning** | `SWS_Os_00303` |
| Alarm Callback이 SC1이 아닌데 설정됨 | Error (위 표 참조) | `SWS_Os_00461`, `SWS_Os_00242` |

> "warning인지 error인지"는 통합자에게 중요하다. Warning은 빌드를 막지 않지만 시스템이 의도대로 보호되지 않을 수 있음을 뜻한다.

---

## 4. 오프라인 검사(7.9.30~31) — 멀티코어/Spinlock/자동시작 관련

| 검사 | 결과 | 요구사항 |
|---|---|---|
| 같은 코어 Task/ISR에 할당된 Spinlock 점유 시도 | Error | `SWS_Os_00658`, `SWS_Os_00659` |
| `OsSpinlockSuccessor`에 cycle | Error | `SWS_Os_00666` |
| successor로 정의되지 않은 Spinlock 점유 시도 | Error | `SWS_Os_00661` |
| Spinlock 중첩 순서 설정(`OsSpinlockSuccessor`) | 가능해야 함 | `SWS_Os_00660` |
| Alarm ↔ 다른 코어 Counter / Alarm action의 다른 코어 Counter increment / ScheduleTable ↔ 다른 코어 Counter | Error | `SWS_Os_00663` ~ `00665` |
| OS-Application(및 소속 Task)이 존재하지 않는 코어에 할당 | Error | `SWS_Os_00667` |
| Counter는 소속 OS-App의 코어에서만 증가해야 함 | 요구사항 | `SWS_Os_00629` |
| ScheduleTable을 다른 코어 Counter로 구동 불가 | 요구사항 | `SWS_Os_00630` |
| Alarm을 다른 코어 Counter로 구동 불가 | 요구사항 | `SWS_Os_00631` |

> 같은 멀티코어/Spinlock 규칙은 [`S1_Core_Resource_PriorityCeiling.md`](S1_Core_Resource_PriorityCeiling.md) §3·§7, [`S4_MultiCore_Core_and_Partition.md`](../01_Concept/S4_MultiCore_Core_and_Partition.md) §3.4~3.5 참조.

---

## 5. 생성 산출물(11.3)

| 산출물/동작 | 내용 | 요구사항 |
|---|---|---|
| **조건부 생성** | 일관성 검사가 error 없이 끝나지 않으면 생성하지 않음 | `SWS_Os_00179` |
| **Interrupt vector table** | relocatable memory section에 interrupt vector table을 생성 | `SWS_Os_00336` |
| **내부 타이머 정보 출력** | OS가 내부적으로 사용하는 timer 정보를 생성 시 출력 (console, list file 등) | `SWS_Os_00370` |
| **Tick ↔ 시간 변환 macro** | `OS_TICKS2<Unit>_<Counter>(ticks)` 형태. `<Unit>`은 `NS`/`US`/`MS`/`SEC`, `<Counter>`는 counter 이름. 예: `OS_TICKS2MS_MyCounter(ticks)` | `SWS_Os_00393` |
| **MemMap wrapping** | Task, ISR, Hook 함수 선언을 `OS_START_SEC_<sadm>`/`OS_STOP_SEC_<sadm>` + `#include "Os_MemMap.h"`로 감쌈 (`<sadm>` = `OsMemoryMappingCodeLocationRef`에 설정된 `SwAddrMethod` shortName) | `SWS_Os_00815` |
| **IOC 코드** | IOC 설정 시 `Ioc.h` 및 IOC 통신 코드 생성 (7.10.6) | `SWS_Os_00671`, 7.10.6 |
| **일반 코드** | Os.c / Os.h, Cat2 ISR wrapper, Task body 호출 코드, startup/shutdown 코드 등 (구현/도구별) | SWS OS 7.9.4, 7.12, 8.7 |

---

## 6. 통합자 관점 체크리스트

- [ ] `OsScalabilityClass`와 `OsStatus`가 일관적인가? (SC3/4는 EXTENDED 필수, `SWS_Os_00328`)
- [ ] SC3/4에서 모든 Task·Cat2 ISR·Counter·Alarm·ScheduleTable이 **정확히 하나**의 OS-Application에 속하는가?
- [ ] Cat1 ISR이 trusted OS-Application 소속인가?
- [ ] SC3/4에서 OS가 쓰는 interrupt source를 OS-Application에 할당하지 않았는가?
- [ ] Alarm Callback을 SC2~4에서 쓰지 않았는가? (SC1 전용)
- [ ] Implicit sync schedule table의 duration이 `OsCounterMaxAllowedValue + 1`인가?
- [ ] OS-Application/Task가 실제 존재하는 코어에 바인딩됐는가?
- [ ] Spinlock successor chain에 cycle이 없고, 같은 코어 할당/순서 위반이 없는가?
- [ ] Timing Protection을 켰다면 Cat1 ISR·Pre/PostTaskHook과 함께 쓰지 않았는가? (경고 확인)
- [ ] 생성 로그에서 내부 timer 정보와 warning을 확인했는가?
- [ ] MemMap/링커 스크립트가 생성된 section 이름(`OS_START_SEC_<sadm>` 등)과 맞는가?

---

## 7. 체크 질문

1. OS generator의 3단계(11.1~11.3)는 무엇인가?
2. 일관성 검사에서 Error가 있으면 생성기는 어떻게 동작하나?
3. SC3/SC4에서 `OsStatus = STANDARD`이면 왜 Error인가?
4. SC1~SC4별 Alarm Callback 허용 여부는?
5. Implicit synchronization schedule table에 요구되는 duration 조건은?
6. 일관성 검사가 **Warning**만 내는 대표 조합 3가지는?
7. `OS_TICKS2<Unit>_<Counter>` macro의 목적과 형식은?
8. Task/ISR/Hook 선언을 감싸는 `OS_START_SEC_<sadm>`/`Os_MemMap.h`는 어떤 설정과 연결되나?
9. Spinlock successor 검사에서 어떤 경우 Error가 나는가?
10. IOC 코드 생성 시 OS generator의 입력은 무엇인가?

---

## 8. 관련 스펙 / 문서

- SWS OS **11.1** (p262), **11.2** (p262~263), **11.3** (p264)
- SWS OS **7.9.30** (Offline checks, p106~107), **7.9.31** (p107~108), **7.10.6** (IOC config/generation, p112)
- [`03_OS_Spec/README.md`](../03_OS_Spec/README.md) §7~9, [`00_ROADMAP.md`](../00_ROADMAP.md) Stage 6
- [`S1_Core_Resource_PriorityCeiling.md`](S1_Core_Resource_PriorityCeiling.md) · [`S3_Protection_TimingProtection.md`](S3_Protection_TimingProtection.md) · [`S5_Scalability_Hook_Functions.md`](S5_Scalability_Hook_Functions.md) · [`S4_MultiCore_IOC_Detail.md`](S4_MultiCore_IOC_Detail.md)
- [SWS OS PDF](../../../SWS/OS_RTE/AUTOSAR_SWS_OS.pdf) · [OS 요구사항 요약 xlsx](../03_OS_Spec/AUTOSAR_SWS_OS_Summary.xlsx)
