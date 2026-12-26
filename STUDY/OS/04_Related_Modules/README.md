# 04_Related_Modules — OS 주변 모듈

> PDF를 복사하지 않고, 이미 정리된 `../../../SWS`, `../../../SRS` 문서로 링크합니다.
> (VS Code / Obsidian에서 클릭)

---

## 1. OS가 직접 상호작용하는 모듈

| 모듈 | 문서 | 관계 | 먼저 볼 챕터 |
|---|---|---|---|
| **RTE** (BSW Scheduler 포함) | [`AUTOSAR_SWS_RTE.pdf`](../../../SWS/OS_RTE/AUTOSAR_SWS_RTE.pdf) | RTE → OS: task body, event, alarm, schedule table; OS → RTE: IOC. BSW Scheduler → OS: critical section enter/exit 코드, interrupt OS object/RESOURCE 참조 (EXP Ch4/7.3) | SWS OS 4.3, 7.9~7.10; SWS RTE 4.2 |
| **COM** | [`AUTOSAR_SWS_COM.pdf`](../../../SWS/COM_Stack/AUTOSAR_SWS_COM.pdf) | RTE → COM (간접), OS와 직접 인터페이스 없음 | SWS OS 4.3 |
| **BswM** | [`AUTOSAR_SWS_BSWModeManager.pdf`](../../../SWS/Services/AUTOSAR_SWS_BSWModeManager.pdf) | 모드 전환 시 RTE/SchM을 통해 OS task/schedule table 제어 | BswM Ch7, SWS OS 7.3 |
| **EcuM** | [`AUTOSAR_SWS_ECUStateManager.pdf`](../../../SWS/Services/AUTOSAR_SWS_ECUStateManager.pdf) | EcuM → OS: `StartOS`, `ShutdownOS`, `ShutdownAllCores` | SWS OS 7.9.4, 7.9.7 |
| **WdgM** | [`AUTOSAR_SWS_WatchdogManager.pdf`](../../../SWS/Services/AUTOSAR_SWS_WatchdogManager.pdf) | WdgM → OS: counter/timestamp, partition/OS-Application | WdgM 7.1.6, 7.2.3 |
| **Mcu** | [`AUTOSAR_SWS_MCUDriver.pdf`](../../../SWS/MCAL/AUTOSAR_SWS_MCUDriver.pdf) | OS → Mcu: clock/reset, core start (impl-specific) | SWS OS 4.5, 7.9 |
| **GPT** | [`AUTOSAR_SWS_GPTDriver.pdf`](../../../SWS/MCAL/AUTOSAR_SWS_GPTDriver.pdf) | OS가 직접 timer를 쓰지 않을 때 GPT 사용 | SWS OS 7.2 |
| **Det** | [`AUTOSAR_SWS_DefaultErrorTracer.pdf`](../../../SWS/Services/AUTOSAR_SWS_DefaultErrorTracer.pdf) | OS → Det: development error | SWS OS 7.15 |
| **Dem** | [`AUTOSAR_SWS_DiagnosticEventManager.pdf`](../../../SWS/Diagnostics_Stack/AUTOSAR_SWS_DiagnosticEventManager.pdf) | (간접) protection error 진단 연동 | - |
| **Debugger / Tracer** | ARTI (draft) | OS → tracer: ARTI hook | SWS OS 7.16 |

---

## 2. OS-Application과 파티션

| 개념 | 설명 | 관련 문서 |
|---|---|---|
| OS-Application | Task/ISR/Alarm/Counter/ScheduleTable/Hook의 묶음. fault containment 단위. **Partition의 OS 표현** | SWS OS 7.6, SWS RTE 4.3.4.4 |
| Partition | ECU를 나눈 기능/격리 단위(EcuC `EcucPartition`). SW-C·BSW module을 담고, memory protection 경계(코어가 다르면 core 경계)를 이룸. OS에서는 `OsApplication`으로 구현 | SWS OS 7.6, 7.7.1, 7.10.1; SWS RTE App. E.3.1 |
| 연결 설정 | `OsAppEcucPartitionRef`(OsApplication → EcucPartition), `OsApplicationCoreRef`(OsApplication → Core) | SWS OS 10.2.9 |
| Trusted / Non-trusted | privileged/non-privileged 실행 권한. 상세: [`S3_Protection_Trusted_NonTrusted.md`](../01_Concept/S3_Protection_Trusted_NonTrusted.md) | SWS OS 7.6 |
| IOC | OS-Application 경계를 넘는 통신 | SWS OS 7.10 |
| Spinlock | 코어 간 mutual exclusion | SWS OS 7.9 |

> **OS-Application vs Partition:** Partition은 ECU 설정(EcuC) 관점의 기능/격리 단위이고,
> OS에서의 표현이 OS-Application이다. RTE SWS 4.3.4.4 원문: "The OS representation of a
> partition is an OS Application." 상세 정리: [`Core & Partition`](../01_Concept/S4_MultiCore_Core_and_Partition.md)

---

## 3. 인터페이스 방향 정리

```text
EcuM ── StartOS(AppMode) ──────────────────────────────▶ OS
EcuM ── ShutdownOS(Status) / ShutdownAllCores(Status) ─▶ OS
EcuM ── SchM_Init / Rte_Start (간접) ──────────────────▶ RTE/OS

RTE ── ActivateTask / SetEvent / SetRelAlarm ───────────▶ OS
RTE ── StartScheduleTable... / NextScheduleTable ──────▶ OS
RTE ── IOC send/receive (OS-Application 경계) ─────────▶ OS(IOC)
OS(IOC) ── IocSend_<Id> / IocReceive_<Id> ─────────────▶ RTE

OS ── StartupHook / ShutdownHook / ErrorHook ──────────▶ integrator
OS ── ProtectionHook(E_OS_PROTECTION_*) ──────────────▶ integrator
OS ── Det_ReportError() ──────────────────────────────▶ Det
OS ── Read/Write/ModifyPeripheralX ───────────────────▶ peripheral (non-trusted)
OS ── StartCore / StartNonAutosarCore ────────────────▶ other cores
```

> SWC는 OS API를 직접 호출하지 않는다. RTE가 Runnable을 Task/Event/Alarm에 매핑한다.
> 예외적으로 OS service interface(예: `GetApplicationID`)는 RTE를 통해 제공될 수 있다.

---

## 4. 함께 읽으면 좋은 문서

| 주제 | 문서 |
|---|---|
| 계층 구조 | [`../01_Concept/AUTOSAR_EXP_LayeredSoftwareArchitecture.pdf`](../01_Concept/AUTOSAR_EXP_LayeredSoftwareArchitecture.pdf) |
| **Core & Partition 개념** | [`../01_Concept/S4_MultiCore_Core_and_Partition.md`](../01_Concept/S4_MultiCore_Core_and_Partition.md) — Core/OS-Application/Partition 관계, cross-core 규칙, partition restart |
| **Trusted / Non-trusted** | [`../01_Concept/S3_Protection_Trusted_NonTrusted.md`](../01_Concept/S3_Protection_Trusted_NonTrusted.md) — 신뢰 등급, `CallTrustedFunction`, RTE Trusted Partition |
| Interrupt | [`../01_Concept/AUTOSAR_EXP_InterruptHandlingExplanation.pdf`](../01_Concept/AUTOSAR_EXP_InterruptHandlingExplanation.pdf) · [개념 요약 §4](../01_Concept/README.md) · [흐름도](../06_Diagrams/S1_Core_interrupt_flow.md) |
| **RTE 연계 읽기 (OS companion)** | [`Sx_연계_RTE_Companion.md`](Sx_연계_RTE_Companion.md) — OS 단계별 RTE/SchM 읽기 범위, OS↔RTE 연결점, SchM(BSW Scheduler) 최소 요약 |
| **Exclusive Area: OS ↔ SchM** | [`../05_Notes/Sx_연계_ExclusiveArea_SchM.md`](../05_Notes/Sx_연계_ExclusiveArea_SchM.md) — Exclusive Area 추상화, `SchM_Enter/Exit` 생성, `RteExclusiveAreaImplMechanism`별 OS 메커니즘·제약 |
| RTE 로드맵 | [`../../RTE/00_ROADMAP.md`](../../RTE/00_ROADMAP.md) |
| EcuM 로드맵 | [`../../EcuM/00_ROADMAP.md`](../../EcuM/00_ROADMAP.md) |
| BswM 로드맵 | [`../../BswM/00_ROADMAP.md`](../../BswM/00_ROADMAP.md) |
| WdgM 로드맵 | [`../../WdgM/00_ROADMAP.md`](../../WdgM/00_ROADMAP.md) |
| SRS OS | [`../02_Requirements/AUTOSAR_SRS_OS.pdf`](../02_Requirements/AUTOSAR_SRS_OS.pdf) |
| SWS RTE | [`../../../SWS/OS_RTE/AUTOSAR_SWS_RTE.pdf`](../../../SWS/OS_RTE/AUTOSAR_SWS_RTE.pdf) |
| SWS BSW General | [`../../../SWS/General/AUTOSAR_SWS_BSWGeneral.pdf`](../../../SWS/General/AUTOSAR_SWS_BSWGeneral.pdf) |

### OS 심화 노트 (`05_Notes/`)

> 목록·읽는 순서: [`../05_Notes/README.md`](../05_Notes/README.md)

- **연계**: [`Sx_연계_ExclusiveArea_SchM.md`](../05_Notes/Sx_연계_ExclusiveArea_SchM.md) · [`Sx_연계_OSAL_RTE_Interaction.md`](../05_Notes/Sx_연계_OSAL_RTE_Interaction.md) · [`S4_MultiCore_IOC_Detail.md`](../05_Notes/S4_MultiCore_IOC_Detail.md)
- **동기화/보호**: [`S1_Core_Resource_PriorityCeiling.md`](../05_Notes/S1_Core_Resource_PriorityCeiling.md) · [`S3_Protection_TimingProtection.md`](../05_Notes/S3_Protection_TimingProtection.md) · [`S3_Protection_ServiceProtection_ErrorHandling.md`](../05_Notes/S3_Protection_ServiceProtection_ErrorHandling.md) · [`S3_Protection_StackMonitoring.md`](../05_Notes/S3_Protection_StackMonitoring.md)
- **시간/스케줄링**: [`S2_Timing_Alarm_vs_ScheduleTable.md`](../05_Notes/S2_Timing_Alarm_vs_ScheduleTable.md) — 주기 Task 활성화를 Alarm vs ScheduleTable 중 무엇으로?
- **개념/보호**: [`S3_Protection_FaultContainment.md`](../05_Notes/S3_Protection_FaultContainment.md) — Fault containment(결함 격리·봉쇄)란 무엇이고 왜 OS-Application/Partition으로 나누는가?
- **API 레퍼런스**: [`S6_API_OS_API_Reference.md`](../05_Notes/S6_API_OS_API_Reference.md) — OS API 호출 문맥 매트릭스(SWS OS Tab.1)와 API별 상세
- **구조/생성**: [`S5_Scalability_Hook_Functions.md`](../05_Notes/S5_Scalability_Hook_Functions.md) · [`S6_API_OS_Generation_Consistency.md`](../05_Notes/S6_API_OS_Generation_Consistency.md) · [`S1_Core_OSEK_vs_AUTOSAR_OS.md`](../05_Notes/S1_Core_OSEK_vs_AUTOSAR_OS.md)

---

## 5. 체크 질문

1. RTE는 OS의 어떤 기능을 사용해 Runnable을 실행하나?
2. OS는 RTE에 어떤 서비스를 제공하나? (IOC)
3. EcuM은 OS를 언제 start/shutdown하나?
4. BswM은 OS에 직접 접근하나, RTE/SchM을 통해 접근하나?
5. WdgM은 OS에서 무엇을 얻나? (counter, OS-Application)
6. GPT와 OS timer의 역할 분담은?
7. OS-Application과 partition은 같은 개념인가? → [`S4_MultiCore_Core_and_Partition.md`](../01_Concept/S4_MultiCore_Core_and_Partition.md) §1~2
   (Partition = EcuC `EcucPartition`, OS 표현 = `OsApplication`; `OsAppEcucPartitionRef`로 연결)
8. Spinlock과 Resource는 각각 어느 경계를 보호하나?
