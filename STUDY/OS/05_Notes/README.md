# 05_Notes — OS 심화 노트 인덱스

> 큰 줄기 정리는 [`../03_OS_Spec/README.md`](../03_OS_Spec/README.md) · [`../99_Cheatsheet/README.md`](../99_Cheatsheet/README.md) · [`../01_Concept/`](../01_Concept/README.md) 에 있고,
> 이 폴더는 **메커니즘 디테일과 횡단 규칙(에러/생성/훅/순서)** 을 주제별로 깊게 정리한 노트다.
> 새 노트를 쓸 때는 [`_TEMPLATE.md`](_TEMPLATE.md)를 복사해서 사용한다.

---

## 1. 노트 목록

### OS ↔ RTE/BSW 연계

| 노트 | 핵심 내용 | 근거 |
|---|---|---|
| [`Sx_연계_ExclusiveArea_SchM.md`](Sx_연계_ExclusiveArea_SchM.md) | Exclusive Area 추상화, `SchM_Enter/Exit`·`Rte_Enter/Exit`, `RteExclusiveAreaImplMechanism`별 OS 메커니즘, 제약 | SWS RTE 4.2.5.5, 6.5.1~2, 8.9.2.1, SWS OS |
| [`Sx_연계_OSAL_RTE_Interaction.md`](Sx_연계_OSAL_RTE_Interaction.md) | OSAL 정의/목적, SWS OS 4.3 RTE 상호작용, SWC–RTE–OS 경계, RTE 개념→OS 메커니즘 매핑, SchM lifecycle | SWS OS 4.3~4.4, SWS RTE 4.1.8/4.2.2/4.2.4/4.6.1 |

### API / 레퍼런스

| 노트 | 핵심 내용 | 근거 |
|---|---|---|
| [`S6_API_OS_API_Reference.md`](S6_API_OS_API_Reference.md) | 호출 문맥 매트릭스(Tab.1), 그룹별 API 상세(Syntax·S/A·Reentrancy·Context·Returns), OSEK vs Ch8 확장 구분, 공통 규칙, SC별 가용성, 목적별 빠른 참고 | SWS OS Ch8 (p128~193), 7.7.3.2 Tab.1 (p71~72), 8.7, OSEK/VDX OS |

### 스케줄링 시나리오 (시각화)

| 노트 | 핵심 내용 | 근거 |
|---|---|---|
| [`S1_Core_Scheduling_Scenarios.md`](S1_Core_Scheduling_Scenarios.md) | 43개 스케줄링 시나리오: Task 기본, Resource/PCP, Event, ISR, Alarm/ScheduleTable, Timing Protection, MultiCore/Spinlock. decision flow + **케이스별 CPU 실행 타임라인(Gantt) SVG/PNG** · [통합 HTML 뷰어](../06_Diagrams/scheduling/S1_Core_scheduling_scenarios.html) | SWS OS 7.1~7.12, 8.4, 10.2 |

### 시간 / 스케줄링

| 노트 | 핵심 내용 | 근거 |
|---|---|---|
| [`S2_Timing_Alarm_vs_ScheduleTable.md`](S2_Timing_Alarm_vs_ScheduleTable.md) | 주기 Task 활성화를 Alarm vs Schedule Table 중 무엇으로 할지 비교, 동작·제약·선택 가이드, RTE 연계 | SWS OS 7.1.2, 7.3~7.4, 8.4.9~8.4.19, 10.2 |

### 동기화 / 보호

| 노트 | 핵심 내용 | 근거 |
|---|---|---|
| [`S3_Protection_FaultContainment.md`](S3_Protection_FaultContainment.md) | Fault containment(결함 격리/봉쇄) 정의, OSEK 한계, 경계·탐지·복구 3단계, 시나리오, 오해 포인트, Partition restart 범위 | `SRS_Os_11001`, SWS OS 7.6~7.8, EXP ApplicationLevelErrorHandling |
| [`S1_Core_Resource_PriorityCeiling.md`](S1_Core_Resource_PriorityCeiling.md) | Priority Ceiling Protocol, ceiling/system ceiling, 우선순위 승격·복원, `STANDARD`/`LINKED`/`INTERNAL`, `RES_SCHEDULER`, LIFO·오류, Lock Budget 연결 | SWS OS 7.1, 7.7.2, 7.9.22, 10.2.22 |
| [`S3_Protection_TimingProtection.md`](S3_Protection_TimingProtection.md) | Execution Budget / Time Frame / Lock Budget의 측정·리셋·위반 조건, 설정 컨테이너, trusted 예외, 일관성 경고, 인터럽트 차단 연계 | SWS OS 7.7.2, 10.2.18/19/33/34, 11.2 |
| [`S3_Protection_ServiceProtection_ErrorHandling.md`](S3_Protection_ServiceProtection_ErrorHandling.md) | Service Protection 5개 범주, `StatusType`/`E_OS_*` 표, ErrorHook vs ProtectionHook, hook 순서, ProtectionHook 반환 규칙, OS-App 강제 종료 | SWS OS 7.7.3, 7.8, 8.1~8.4, 9.2~9.3 |
| [`S3_Protection_StackMonitoring.md`](S3_Protection_StackMonitoring.md) | stack fault 감지(`E_OS_STACKFAULT`), ProtectionHook/ShutdownOS, MPU stack protection 비교, 설정·한계 | SWS OS 7.5, 7.7.1, 10.2.20 |

### 구조 / 실행 / 생성

| 노트 | 핵심 내용 | 근거 |
|---|---|---|
| [`S5_Scalability_Hook_Functions.md`](S5_Scalability_Hook_Functions.md) | system hook 6종 vs app-specific hook 3종, Startup/Shutdown/Error 순서, multicore hook 순서, Ch9 시퀀스, 설정 `OsHooks`/`OsApplicationHooks` | SWS OS 7.12, 8.7, 9.2~9.5, 10.2.10/16 |
| [`S6_API_OS_Generation_Consistency.md`](S6_API_OS_Generation_Consistency.md) | Ch11 흐름(읽기→일관성 검사→생성), 일관성 검사 Error/Warning 전체 표, 오프라인 검사, 생성 산출물(vector table, `OS_TICKS2`, MemMap, IOC 코드) | SWS OS Ch11, 7.9.30~31, 7.10.6 |
| [`S1_Core_OSEK_vs_AUTOSAR_OS.md`](S1_Core_OSEK_vs_AUTOSAR_OS.md) | OSEK OS와의 backward compatibility, Ch8에 없는 OSEK API, 7.1.2 제한/미정의 동작/확장, OIL→XML·`RES_SCHEDULER` 마이그레이션 | SWS OS 7.1.2, 12.6~12.7 |
| [`S4_MultiCore_IOC_Detail.md`](S4_MultiCore_IOC_Detail.md) | IOC semantic(data vs event), `IocSend/Write/Receive/Read/Group/EmptyQueue` API·반환값, queue full/empty, `ReceiverPullCB`, reentrancy, 설정·생성 | SWS OS 7.10, 8.5, 8.6.2, 9.6, 10.3 |

---

## 2. 읽는 순서 제안

1. [`Sx_연계_ExclusiveArea_SchM.md`](Sx_연계_ExclusiveArea_SchM.md) — OS와 SchM이 만나는 지점부터
2. [`S3_Protection_FaultContainment.md`](S3_Protection_FaultContainment.md) — "왜 OS-Application/Partition으로 나누는가" 큰 그림
3. [`S1_Core_Resource_PriorityCeiling.md`](S1_Core_Resource_PriorityCeiling.md) → [`S3_Protection_TimingProtection.md`](S3_Protection_TimingProtection.md) → [`S3_Protection_ServiceProtection_ErrorHandling.md`](S3_Protection_ServiceProtection_ErrorHandling.md)
4. [`S3_Protection_StackMonitoring.md`](S3_Protection_StackMonitoring.md) → [`S5_Scalability_Hook_Functions.md`](S5_Scalability_Hook_Functions.md)
5. [`S6_API_OS_Generation_Consistency.md`](S6_API_OS_Generation_Consistency.md) → [`S1_Core_OSEK_vs_AUTOSAR_OS.md`](S1_Core_OSEK_vs_AUTOSAR_OS.md) → [`S4_MultiCore_IOC_Detail.md`](S4_MultiCore_IOC_Detail.md) → [`Sx_연계_OSAL_RTE_Interaction.md`](Sx_연계_OSAL_RTE_Interaction.md)
6. [`S6_API_OS_API_Reference.md`](S6_API_OS_API_Reference.md) — OS API 문맥 매트릭스·API별 레퍼런스
7. [`S2_Timing_Alarm_vs_ScheduleTable.md`](S2_Timing_Alarm_vs_ScheduleTable.md) — 시간/스케줄링 선택 가이드
8. [`S1_Core_Scheduling_Scenarios.md`](S1_Core_Scheduling_Scenarios.md) — Task/Resource/ISR/시간/보호/멀티코어 스케줄링을 시나리오 타임라인으로 한 번에 복습

---

## 3. 아직 심화 노트가 없는 주제 (후보)

- Schedule Table 제약·동기화 계산 상세 (7.3.2, 7.4.2 — expiry point 제약, deviation/shorten/lengthen 공식)
- Multi-Core 심화 (spinlock lock method 4종 의미, ControlIdle 활용, Counter 동기화/Global Time Sync, autostart)
- Task activation queue/overrun 동작과 non-preemptive 스케줄링 심화
- Ch10 파라미터 단위 상세, Ch12 Application Notes, ARTI(draft)

---

## 4. 관련 문서

- **발표용 PPT**: [`../07_PPT/AUTOSAR_OS_정리.pptx`](../07_PPT/AUTOSAR_OS_정리.pptx) (54장, [`07_PPT/README.md`](../07_PPT/README.md))
- [`../00_ROADMAP.md`](../00_ROADMAP.md) · [`../03_OS_Spec/README.md`](../03_OS_Spec/README.md) · [`../99_Cheatsheet/README.md`](../99_Cheatsheet/README.md)
- [`../01_Concept/S1_Core_OS_Entities.md`](../01_Concept/S1_Core_OS_Entities.md) · [`../01_Concept/S4_MultiCore_Core_and_Partition.md`](../01_Concept/S4_MultiCore_Core_and_Partition.md) · [`../01_Concept/S3_Protection_Trusted_NonTrusted.md`](../01_Concept/S3_Protection_Trusted_NonTrusted.md)
- [`../04_Related_Modules/Sx_연계_RTE_Companion.md`](../04_Related_Modules/Sx_연계_RTE_Companion.md) · [`../04_Related_Modules/README.md`](../04_Related_Modules/README.md)
- [SWS OS PDF](../../../SWS/OS_RTE/AUTOSAR_SWS_OS.pdf) · [OS 요구사항 요약 xlsx](../03_OS_Spec/AUTOSAR_SWS_OS_Summary.xlsx)
