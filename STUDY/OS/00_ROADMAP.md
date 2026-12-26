# OS (AUTOSAR Operating System) 스터디 로드맵

> ← [전체 모듈 인덱스](../README.md) | [BswM](../BswM/00_ROADMAP.md) | [EcuM](../EcuM/00_ROADMAP.md) | [ComM](../ComM/00_ROADMAP.md) | [WdgM](../WdgM/00_ROADMAP.md) | **OS** | [RTE](../RTE/00_ROADMAP.md) | [HWTestManager](../HWTestManager/00_ROADMAP.md)

> 대상 문서: AUTOSAR CP R4.4
> - 개념: `01_Concept/AUTOSAR_EXP_LayeredSoftwareArchitecture.pdf`, `AUTOSAR_EXP_InterruptHandlingExplanation.pdf`
> - 요구사항: `02_Requirements/AUTOSAR_SRS_OS.pdf` — Ch4 (p11~34)
> - 구현 스펙: `03_OS_Spec/AUTOSAR_SWS_OS.pdf` — 276p
>
> 권장 기간: **2주** (하루 2~3시간 기준)

---

## 0. 문서 3종의 역할

| 폴더 | 문서 | 성격 | 읽는 목적 |
|---|---|---|---|
| `01_Concept` | EXP Layered Architecture / Interrupt Handling | 개념 가이드 | OS가 BSW/RTE/SWC 사이에서 **왜** 필요한가 |
| `02_Requirements` | SRS_OS | 요구사항 | OS가 **무엇을** 보장해야 하는가 |
| `03_OS_Spec` | SWS_OS | 구현 스펙 | **Task/ISR/ScheduleTable/보호/멀티코어/API/설정**을 어떻게 구현하는가 |

> AUTOSAR OS는 **OSEK/VDX OS(ISO 17356-3) 기반**에 AUTOSAR 확장을 더한 정적 RTOS입니다.
> "동적 생성/동적 메모리"가 없다는 전제를 먼저 잡아야 전체가 읽힙니다.

### 0.1 RTE 연계 읽기 (companion)

> OS 스터디가 주력이고, RTE는 **OS와 직접 맞닿는 부분만** 같이 읽습니다.
> RTE 전체는 OS 스터디가 끝난 뒤 [`../RTE/00_ROADMAP.md`](../RTE/00_ROADMAP.md)에서 다룹니다.
> 상세 정리: [`04_Related_Modules/Sx_연계_RTE_Companion.md`](04_Related_Modules/Sx_연계_RTE_Companion.md)

| OS 단계 | 함께 볼 RTE / SchM | 핵심 포인트 |
|---|---|---|
| **Stage 1** | SWS RTE 4.1.8 (p113~115), 4.2.2 (p119~131), 4.2.4 (p153~156), 6.5.1~6.5.2 (p714~716) | SchM = BSW Scheduler, BswEvent/RunnableEntity↔OS Task, ISR→RTE callback→OS service, `SchM_Enter/Exit` |
| **Stage 2** | SWS RTE 4.2.2.8~4.2.2.10 (p137~140), 4.6.1 (p365~369), 6.7 (p741~744), 8.9.2.2 (p937) | RTE event→task mapping, RTE/SchM nested lifecycle |
| **Stage 3** | SWS RTE 4.2.5.5 (p161~165), 8.9.2.1 (p933) | Exclusive Area와 `RteExclusiveAreaImplMechanism`(OS Resource/Spinlock/interrupt block) |
| **Stage 4** | SWS RTE 4.3.4 (p301), 4.2.5.5 `OS_SPINLOCK` (p163) | Partition 경계 IOC 위임, multicore spinlock |
| **Stage 5** | (직접 연계 적음) | OS Hook/Peripheral에 집중 |
| **Stage 6** | SWS RTE Ch6.5 (p714~734), Ch6.7 (p741~744), Ch8.9.2 (p930~960) | SchM API 전체, lifecycle, BSW module instance config |

---

## 1. 한 장 요약 (시작 전에 이것만 기억)

- **정적 설정**: Task, ISR, Alarm, Counter, Schedule Table, Resource, Spinlock, OS-Application을
  빌드 타임에 모두 정의한다. 런타임 동적 생성은 없다.
- **고정 우선순위 선점 스케줄링**: 우선순위가 높은 Task가 낮은 Task를 선점한다.
  같은 우선순위는 FIFO/activation order.
- **Task 2종**: Basic Task(스스로 block 불가), Extended Task(`WaitEvent()` 가능).
- **ISR 2종**: Category 1(OS를 거치지 않음, 보호/타이밍 대상 아님), Category 2(OS가 관리).
  - Cat1: latency 장점, 전체 interrupt enable/disable만 가능, handler는 driver 안·trusted 필수.
  - Cat2: `ISR()`/vector table/OS wrapper 자동 생성, 종료 시 OS 재진입해 Task dispatch.
  - 설정 책임: OS(vector/priority/category/name) / BSW Scheduler(critical section·RESOURCE) / driver(handler C 코드).
- **Counter / Alarm**: Counter는 tick, Alarm은 counter 만료 시 Task activate/Event set/Callback/IncrementCounter.
- **Schedule Table**: 정적 expiry point 집합. Task activation/Event setting을 시간표로 실행.
  - 상태: `STOPPED`, `RUNNING`, `NEXT` (+ 동기화 시 `WAITING`, `RUNNING_AND_SYNCHRONOUS`)
  - `StartScheduleTableAbs/Rel`, `StopScheduleTable`, `NextScheduleTable`, `SyncScheduleTable`
- **OS-Application**: Task/ISR/Alarm/Counter/ScheduleTable/Hook의 묶음. Fault containment 단위.
  - 상태: `APPLICATION_ACCESSIBLE`, `APPLICATION_RESTARTING`, `APPLICATION_TERMINATED`
  - Trusted(privileged) / Non-trusted(non-privileged)
- **보호 3종**:
  1. **Memory Protection** — MPU, OS-Application/Task private data/stack/code
  2. **Timing Protection** — Execution Budget, Lock Budget, Time Frame
  3. **Service Protection** — 잘못된 context/parameter/object 접근 차단
- **ProtectionHook 반환값**: `PRO_IGNORE`, `PRO_TERMINATETASKISR`, `PRO_TERMINATEAPPL`,
  `PRO_TERMINATEAPPL_RESTART`, `PRO_SHUTDOWN`
- **Multi-Core**: master/slave 기동, `StartCore()`, `StartNonAutosarCore()`, 코어별 독립 스케줄,
  `ShutdownAllCores()` vs `ShutdownOS()`, spinlock, cross-core service.
- **IOC**: OS-Application 간(코어/메모리 파티션 경계) 통신. RTE가 생성한 설정을 기반으로 OS가 생성.
  Sender/Receiver만 지원, queued/unqueued, 1:1/N:1/N:M(unquued).
- **Scalability Class**: SC1(OSEK+ScheduleTable), SC2(+Timing Protection),
  SC3(+Memory/Service Protection), SC4(SC2+SC3).
- **Hook**: Startup, Shutdown, Error, PreTask, PostTask, Protection. 시스템/OS-Application별.
- **ARTI**: 디버깅/트레이싱 hook (draft).

---

## 2. 학습 순서 (6단계)

| 단계 | 주제 | 볼 문서 / 챕터 | 산출물 |
|---|---|---|---|
| **1** | OSEK core / 용어 / 스케줄링 | SWS Ch1~4 (p12~24) → SWS 7.1 (p36~39) → SRS 4.2 (p12~14) | Task 상태도 + 용어 카드 |
| **2** | Counter / Alarm / Schedule Table | SWS 7.2~7.4 (p39~56) → SWS 8.4 (p134~173) → SRS 4.3 (p15~16) | Schedule Table 시간축 예제 |
| **3** | OS-Application / Protection | SWS 7.6~7.8 (p57~81) → SRS 4.5 (p18~23) | OS-App 상태도 + 보호 오류표 |
| **4** | Multi-Core / IOC | SWS 7.9~7.10 (p82~116) → SRS 4.9~4.13 (p28~34) | 코어 기동/IOC 시퀀스 |
| **5** | Scalability / Hook / 주변 API | SWS 7.11~7.15 (p116~127) → Ch12~14 (p265~275) | Hook/SC 표 |
| **6** | API / 설정 / 생성 | SWS Ch8 (p128~193) → Ch10 (p202~261) → Ch11 (p262~264) | API/설정 치트시트 |

> **Core & Partition 개념 정리:** [`01_Concept/S4_MultiCore_Core_and_Partition.md`](01_Concept/S4_MultiCore_Core_and_Partition.md)
> — Core ↔ OS-Application ↔ Partition 관계, `OsApplicationCoreRef`/`OsAppEcucPartitionRef`,
> cross-core 제약, partition restart(`Rte_Partition*`), 경계별 통신(IOC) 표.
>
> **OS Entity 전체 목록:** [`01_Concept/S1_Core_OS_Entities.md`](01_Concept/S1_Core_OS_Entities.md)
> — Task/ISR/Event/Resource/Spinlock/Counter/Alarm/ScheduleTable/OS-Application/TrustedFunction/Hook/PeripheralArea/IOC와 설정 컨테이너 카탈로그.
>
> **Trusted / Non-trusted 정리:** [`01_Concept/S3_Protection_Trusted_NonTrusted.md`](01_Concept/S3_Protection_Trusted_NonTrusted.md)
> — 신뢰 등급 비교표, `CallTrustedFunction` 흐름·스케줄링/타이밍 규칙, RTE Trusted Partition, 설정 매핑.

> 1~2단계가 OS의 80%입니다. 3~4단계는 **보호와 멀티코어**라는 AUTOSAR 확장입니다.
> 6단계는 API/설정을 실제 프로젝트 관점에서 정리합니다.

---

## 3. 단계별 상세

### Stage 1 — OSEK core / 용어 / 스케줄링 (2~3일)

**읽기**
1. EXP Interrupt Handling Explanation Ch4~8 (p7~22) → [`01_Concept/README.md`](01_Concept/README.md) §4 요약
2. SWS 1 Introduction and functional overview (p12)
3. SWS 2 Acronyms / Glossary (p13~17)
4. SWS 4 Constraints (p20~24)
5. SWS 7.1 Core OS (p36~39)
6. SRS 4.2 Real-Time Operating System (p12~14)

> **RTE 연계 (companion):** SWS RTE 4.1.8 (p113~115), 4.2.2 (p119~131), 4.2.4 (p153~156),
> 6.5.1~6.5.2 (p714~716) → [`04_Related_Modules/Sx_연계_RTE_Companion.md`](04_Related_Modules/Sx_연계_RTE_Companion.md) §1~3

**체크 질문**
1. AUTOSAR OS와 OSEK OS의 관계는?
2. 정적 설정이란 무엇이고 왜 동적 생성이 없나?
3. 고정 우선순위 선점 스케줄링은 어떻게 동작하나?
4. Basic Task와 Extended Task의 차이는?
5. Task 상태 4개(SUSPENDED/READY/RUNNING/WAITING)의 전이는?
6. Category 1 ISR과 Category 2 ISR의 차이는?
7. Resource와 Event는 각각 무엇을 해결하나?
8. Priority inversion / priority ceiling은 어떻게 처리하나?
9. OS가 동적 메모리 관리를 제공하지 않는 이유는?
10. `StartOS()`/`ShutdownOS()`의 동작은?
11. OSEK와 다른 AUTOSAR 제약(Alarm callback, RES_SCHEDULER 등)은?
12. OSAL은 무엇인가?
13. Cat1/Cat2 처리 흐름에서 OS가 개입하는 지점은 어디인가?
14. Interrupt 설정에서 OS / BSW Scheduler / Device driver는 각각 무엇을 책임지나?
15. Cat1 ISR은 언제 허용되고, 왜 trusted여야 하나?
16. BSW Scheduler의 critical section 보호 방식 2가지와 trade-off는?

**산출물:** `06_Diagrams/S1_Core_task_states.md` 직접 그리기 + `06_Diagrams/S1_Core_interrupt_flow.md` 흐름 정리

> **스케줄링 시나리오 전체:** [`05_Notes/S1_Core_Scheduling_Scenarios.md`](05_Notes/S1_Core_Scheduling_Scenarios.md) — Task/Resource/PCP/Event/ISR/시간/보호/멀티코어 43개 케이스 CPU 실행 타임라인(Gantt)
> · 통합 뷰어: [`06_Diagrams/scheduling/S1_Core_scheduling_scenarios.html`](06_Diagrams/scheduling/S1_Core_scheduling_scenarios.html)

---

### Stage 2 — Counter / Alarm / Schedule Table (2~3일)

**읽기**
1. SWS 7.2 Software Free Running Timer (p39)
2. SWS 7.3 Schedule Tables (p40~46)
3. SWS 7.4 Schedule Table Synchronization (p47~56)
4. SWS 8.4 Counter/Alarm/ScheduleTable API (p134~173)
5. SRS 4.3 Statically Defined Scheduling (p15~16)
6. SRS 4.6 Timer Services (p24)

> **RTE 연계 (companion):** SWS RTE 4.2.2.8~4.2.2.10 (p137~140), 4.6.1 (p365~369),
> 6.7 (p741~744), 8.9.2.2 (p937) → [`04_Related_Modules/Sx_연계_RTE_Companion.md`](04_Related_Modules/Sx_연계_RTE_Companion.md) §1~3

**체크 질문**
1. Counter의 modulus, max allowed value, min cycle은?
2. Hardware counter와 software counter의 차이는?
3. `IncrementCounter()`는 언제 쓰나?
4. Alarm action 4가지는?
5. Relative alarm과 absolute alarm의 차이는?
6. Schedule Table의 expiry point, offset, duration, delay는?
7. `StartScheduleTableAbs()`와 `Rel()`의 차이는?
8. `NextScheduleTable()`은 언제 전환되나?
9. Single-shot과 repeating의 차이는?
10. Implicit synchronization과 explicit synchronization의 차이는?
11. Implicit sync에서 duration = counter max+1이어야 하는 이유는?
12. Explicit sync에서 drive counter와 sync counter의 관계는?
13. `StartScheduleTableSynchron()`, `SyncScheduleTable()`, `SetScheduleTableAsync()`의 역할은?
14. `MaxShorten`/`MaxLengthen`/precision은 무엇인가?
15. Schedule table state 4~5가지는?

**산출물:** `06_Diagrams/S2_Timing_schedule_table.md` + 직접 시간축 계산

---

### Stage 3 — OS-Application / Protection (2~3일)

**읽기**
1. SWS 7.5 Stack Monitoring (p56)
2. SWS 7.6 OS-Application (p57~60)
3. SWS 7.7 Protection Facilities (p61~77)
4. SWS 7.8 Protection Error Handling (p78~81)
5. SRS 4.4 Monitoring (p17)
6. SRS 4.5 Protection Facilities (p18~23)

> **RTE 연계 (companion):** SWS RTE 4.2.5.5 (p161~165) Exclusive Areas,
> 8.9.2.1 (p933) BSW ExclusiveArea → [`04_Related_Modules/Sx_연계_RTE_Companion.md`](04_Related_Modules/Sx_연계_RTE_Companion.md) §1~3

**체크 질문**
1. OS-Application이란 무엇이고 왜 필요한가?
2. Trusted / Non-trusted OS-Application의 차이는?
3. OS-Application 상태 3가지는?
4. `TerminateApplication()`과 `AllowAccess()`의 역할은?
5. `OsRestartTask`는 언제 활성화되나?
6. Memory protection의 대상(data/code/stack/peripheral)은?
7. Stack monitoring과 MPU stack protection의 차이는?
8. Timing protection 3요소(Execution Budget, Lock Budget, Time Frame)는?
9. Timing fault 3종은?
10. Service protection이 막는 5가지 경우는?
11. ProtectionHook 반환값 5가지와 의미는?
12. `E_OS_PROTECTION_MEMORY/TIME/ARRIVAL/LOCKED`는 각각 언제 쓰나?
13. `PRO_IGNORE`가 허용되는 경우는?
14. ProtectionHook이 없으면 어떻게 되나?
15. OS-Application restart 시 어떤 객체가 정리되나?

**산출물:** `06_Diagrams/S3_Protection_protection.md` + 보호 오류 → 반응표

---

### Stage 4 — Multi-Core / IOC (2~3일)

**읽기**
1. SWS 7.9 Operating System for Multi-Core (p82~108)
2. SWS 7.10 Inter-OS-Application Communicator (p108~116)
3. SWS 8.5 IOC API (p173~186)
4. SRS 4.9~4.13 (p28~34)
5. EXP Layered Software Architecture (RTE/OS/IOC 위치)

> **RTE 연계 (companion):** SWS RTE 4.3.4 (p301) Inter-Partition communication,
> 4.2.5.5 `OS_SPINLOCK` (p163) → [`04_Related_Modules/Sx_연계_RTE_Companion.md`](04_Related_Modules/Sx_연계_RTE_Companion.md) §1~3

**체크 질문**
1. Master core와 slave core는 어떻게 기동하나?
2. `StartCore()`와 `StartNonAutosarCore()`의 차이는?
3. `StartOS()`는 코어 간 synchronization을 몇 번 하나?
4. Global StartupHook과 OS-Application별 StartupHook의 순서는?
5. Multi-core에서 ID는 어떻게 유일성을 보장하나?
6. OS-Application은 왜 multi-core의 locatable entity인가?
7. 코어별 스케줄링은 서로 어떻게 독립적인가?
8. Cross-core service 호출 시 주의점은?
9. Spinlock과 Resource의 차이는?
10. `ShutdownAllCores()`와 `ShutdownOS()`의 차이는?
11. IOC는 왜 OS의 일부인가?
12. IOC가 지원하는 통신 형태는?
13. IOC queued/unqueued와 notification은?
14. RTE와 IOC의 생성 순서는? (`Ioc.h`)
15. IOC가 지원하지 않는 것은? (client/server 직접, n:1 trigger 등)
16. OS-Application과 partition은 어떻게 연결되나? (`EcucPartition`, `OsAppEcucPartitionRef`)
17. Multi-core에서 OS-Application이 SC1/SC2에서도 필수인 이유는?
18. partition restart 시 `Rte_PartitionTerminated` / `Rte_PartitionRestarting` / `Rte_RestartPartition`은 각각 언제 호출되나?

**산출물:** `06_Diagrams/S4_MultiCore_multicore_ioc.md` + 코어 기동 시퀀스 + [`01_Concept/S4_MultiCore_Core_and_Partition.md`](01_Concept/S4_MultiCore_Core_and_Partition.md) 읽기

---

### Stage 5 — Scalability / Hook / 주변 API (1~2일)

**읽기**
1. SWS 7.11 System Scalability (p116~118)
2. SWS 7.12 Hook Functions (p119~120)
3. SWS 7.13 Hardware peripheral access (p120~121)
4. SWS 7.14 Interrupt source API (p121~123)
5. SWS 7.15 Error classification (p123)
6. SWS 7.16 ARTI (p124~127)
7. SWS 12 Application Notes (p265~273)
8. SWS 13~14 (p274~275)

**체크 질문**
1. SC1~SC4의 기능 차이는?
2. SC3/SC4에서 extended status가 강제되는 이유는?
3. Hook 6종과 호출 시점은?
4. System-specific vs OS-Application-specific hook 순서는?
5. Non-trusted OS-Application에서 peripheral access는 어떻게 하나?
6. `ReadPeripheralX`/`WritePeripheralX`/`ModifyPeripheralX`는 왜 필요한가?
7. Interrupt source API(`EnableInterruptSource` 등)는 언제 쓰나?
8. ARTI는 무엇이고 왜 draft인가?
9. OS 생성 절차(Ch11)의 입력/검증/출력은?
10. OIL → XML migration 시 주의점은?

**산출물:** Hook/SC 표 + peripheral access 예제

---

### Stage 6 — API / 설정 / 생성 (2~3일)

**읽기**
1. SWS Ch8 API specification (p128~193)
   - 8.1~8.3 constants/macros/types
   - 8.4 function definitions
   - 8.5 IOC
   - 8.6 expected interfaces
   - 8.7 hooks
2. SWS Ch10 Configuration Specification (p202~261)
3. SWS Ch11 Generation of the OS (p262~264)
4. RTE 연계: SWS RTE Ch6.5 (p714~734) SchM API, Ch6.7 (p741~744) lifecycle,
   Ch8.9.2 (p930~960) BSW module instance config
   → [`04_Related_Modules/Sx_연계_RTE_Companion.md`](04_Related_Modules/Sx_연계_RTE_Companion.md) §3~5

**체크 질문**
1. Task API 10개 이상을 나열할 수 있나?
2. Event API와 Resource API의 차이는?
3. Alarm/Counter/ScheduleTable API를 각각 설명할 수 있나?
4. Application API(`GetApplicationID`, `TerminateApplication`, `AllowAccess`)는?
5. Spinlock API 3종은?
6. IOC API는 어떤 형태로 생성되나?
7. `OsOS`, `OsTask`, `OsIsr`, `OsCounter`, `OsAlarm`, `OsScheduleTable`, `OsApplication`,
   `OsResource`, `OsSpinlock`, `OsIoc`, `OsPeripheralArea`의 역할은?
8. `OsTaskPriority`, `OsTaskSchedule`, `OsTaskActivation`은?
9. `OsIsrCategory`, `OsIsrVector`, `OsIsrPriority`는?
10. `OsApplicationCoreRef`, `OsApplicationTrusted`는?
11. Timing protection 파라미터는 어디에 있나?
12. OS generator가 하는 일은?

**산출물:** `99_Cheatsheet/README.md` + API/설정 치트시트

---

## 4. 스터디 방법 (효율 팁)

1. **"정적 설정 → 우선순위 스케줄 → 통신/동기화 → 보호 → 멀티코어"** 순서로 큰 그림을 잡는다.
2. Task 상태도와 Schedule Table 시간축은 **반드시 손으로** 그린다.
3. Protection은 **"무엇을 막나 → 어떻게 탐지하나 → ProtectionHook이 무엇을 받나 → 어떤 반응을 선택하나"**
   4단계로 정리한다.
4. Multi-core는 **"코어 기동 → StartOS 동기화 → 코어별 스케줄 → 종료"** 흐름으로 정리한다.
5. IOC는 **"누가 생성하나(RTE config → OS), 어떤 경계를 넘나, 어떤 semantic인가"** 로 정리한다.
6. API는 **호출 문맥(Task/ISR/Hook)** 과 함께 외운다. 표를 만들어 "어디서 호출 가능한가"를 표시한다.
7. 마지막에 Task 3개 + ISR 1개 + Alarm 1개 + ScheduleTable 1개 + OS-Application 2개짜리
   미니 설정을 손으로 만들어 본다.

---

## 5. 산출물 체크리스트

- [ ] Task 상태 전이도
- [ ] Basic/Extended Task, Cat1/Cat2 ISR 비교표
- [ ] Cat1/Cat2 interrupt 흐름과 모듈별 설정 책임
- [ ] Cat1 사용 조건 / decoupling / trust 정리
- [ ] 스케줄링 시나리오 43개 타임라인 이해 (`S1_Core_Scheduling_Scenarios.md`)
- [ ] Counter/Alarm 동작 표
- [ ] Schedule Table 구조(offset/duration/expiry point) 그림
- [ ] Implicit/Explicit synchronization 비교표
- [ ] OS-Application 상태 전이도
- [ ] Memory/Timing/Service protection 비교표
- [ ] Trusted / Non-trusted 비교표 + TrustedFunction(`CallTrustedFunction`) 흐름
- [ ] ProtectionHook 반환값/반응표
- [ ] Multi-core 기동/종료 시퀀스
- [ ] Core / OS-Application / Partition 관계와 partition restart 흐름
- [ ] IOC 통신 구조와 생성 순서
- [ ] Scalability Class 1~4 비교표
- [ ] Hook 6종 호출 순서
- [ ] OS API + 설정 컨테이너 치트시트
- [ ] SchM(BSW Scheduler) ↔ OS 연결점 정리 (Sx_연계_RTE_Companion.md)

---

## 6. 미리 알아두면 덜 헷갈리는 포인트

1. **AUTOSAR OS는 OSEK OS의 superset**이지만, 일부 OSEK 기능은 제한/금지된다.
2. **동적 객체 생성은 없다.** 모든 Task/ISR/Alarm/ScheduleTable은 설정 파일에 있다.
3. **ISR Category 1은 OS를 거치지 않는다.** 그래서 보호/타이밍 보호 대상이 아니다.
4. **Schedule Table은 Alarm의 상위 개념**이다. 여러 expiry point를 한 번에 관리한다.
5. **Schedule Table은 counter 하나에만 연결**된다.
6. **Implicit sync는 counter 자체가 sync source**이고, explicit sync는 별도 sync counter를 쓴다.
7. **OS-Application은 fault containment region**이다. Task/ISR/Alarm/Counter/ScheduleTable이 소속된다.
8. **Trusted OS-Application은 privileged mode**에서 실행될 수 있고, 보호를 우회할 수 있다.
9. **Timing protection은 deadline monitoring이 아니다.** 실행 시간/도착률/락 시간을 제한한다.
10. **ProtectionHook이 없으면 protection error는 ShutdownOS()** 로 이어진다.
11. **Multi-core에서 OS-Application은 반드시 필요**하다. Task/ISR은 하나의 코어에만 묶인다.
    OS-Application이 곧 partition의 OS 표현(`OsAppEcucPartitionRef`)이며 locatable entity다.
    상세: [`01_Concept/S4_MultiCore_Core_and_Partition.md`](01_Concept/S4_MultiCore_Core_and_Partition.md)
12. **Spinlock은 코어 간 mutual exclusion**, Resource는 같은 코어 내 mutual exclusion이다.
13. **IOC는 OS-Application 경계를 넘는 통신**이다. 같은 OS-Application 안에서는 RTE가 직접 처리한다.
14. **IOC는 sender/receiver만** 지원한다. Client/server는 RTE가 S/R로 변환한다.
15. **SC3/SC4는 extended status가 강제**된다.
16. **ARTI는 디버거/트레이서 연동용**이며 draft 상태다.
17. **Cat2 ISR 종료 시 OS로 재진입**해 Task activation을 확인하고, 필요하면 Task를 dispatch한다.
18. **전체 interrupt 차단(SuspendAllInterrupts) 코드는 timing monitoring timer도 막는다.**
    그래서 Cat1 handler와 그런 코드는 trusted여야 한다.
19. **Interrupt handler는 device driver 안에 둔다.** BSW Scheduler thunk를 두지 않는다.
20. **Interrupt EXP의 "BSW Scheduler" = SWS RTE의 SchM**이다. 스펙은 SWS RTE Ch6 (p690~745).
21. **SWC Runnable은 interrupt context에서 실행되지 않는다.** ISR → RTE callback → `ActivateTask`/`SetEvent`로
    task context 전환. **Cat1 ISR은 RTE에 접근할 수 없다.** (SWS RTE 4.2.4)

---

## 7. 폴더 구조

```text
OS/
├── 00_ROADMAP.md              ← 이 문서
├── 01_Concept/                ← EXP Layered Architecture + Interrupt Handling + Core & Partition
├── 02_Requirements/           ← SRS OS + 요구사항 ID 표
├── 03_OS_Spec/                ← SWS OS + Requirements/Config Summary.xlsx
├── 04_Related_Modules/        ← RTE/COM/BswM/EcuM/WdgM/IOC/MCAL 링크 + Sx_연계_RTE_Companion.md
├── 05_Notes/                  ← 노트 템플릿
├── 06_Diagrams/               ← Mermaid 상태도/시퀀스
└── 99_Cheatsheet/             ← API/설정/용어 요약
```
