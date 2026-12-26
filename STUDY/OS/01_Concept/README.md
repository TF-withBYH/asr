# 01_Concept — OS 개념 (EXP)

> 이 폴더의 원본
> - [`AUTOSAR_EXP_LayeredSoftwareArchitecture.pdf`](AUTOSAR_EXP_LayeredSoftwareArchitecture.pdf) — **주 개념 문서**
> - [`AUTOSAR_EXP_InterruptHandlingExplanation.pdf`](AUTOSAR_EXP_InterruptHandlingExplanation.pdf) — **인터럽트/ISR** (22p, Ch1~8)
>
> 심화 개념: [`S4_MultiCore_Core_and_Partition.md`](S4_MultiCore_Core_and_Partition.md) — **Core / OS-Application / Partition** 관계,
> 코어 배치·cross-core 규칙·partition restart·경계별 통신(IOC) 정리
> OS Entity 목록: [`S1_Core_OS_Entities.md`](S1_Core_OS_Entities.md) — Task/ISR/Event/Resource/Counter/Alarm/ScheduleTable/OS-Application/IOC 등 전체 목록
> Trusted/Non-trusted 심화: [`S3_Protection_Trusted_NonTrusted.md`](S3_Protection_Trusted_NonTrusted.md) — 신뢰 등급 비교, TrustedFunction(`CallTrustedFunction`), RTE Trusted Partition

---

## 1. 먼저 읽을 부분

| 순서 | 위치 | 주제 | 왜 읽나 |
|---|---|---|---|
| 1 | **EXP Layered 2 (p10~20)** | BSW 계층 구조 | OS가 어디에 있는가 |
| 2 | **EXP Layered 3~4** | RTE/OS/BSW 관계 | SWC가 OS를 직접 못 보는 이유 |
| 3 | **EXP Interrupt Handling Ch4~8 (p7~22)** | Cat1/Cat2 ISR, interrupt flow, 설정/책임 | OS ISR 모델의 배경 |
| 4 | EXP Layered 5~6 | ECU initialization/shutdown | EcuM/OS/BswM 관계 |
| 5 | SWS OS 7.1 (p36~39) | OSEK core | 실제 스펙과 연결 |

> OS SWS는 API/설정이 방대합니다. 먼저 EXP로 **"계층과 실행 흐름"** 을 잡고,
> SWS 7.1에서 **OSEK core**를 읽으면 길을 잃지 않습니다.

---

## 2. 이 문서에서 가져갈 것

1. AUTOSAR 아키텍처는 **Application SWC → RTE → BSW → MCAL → HW** 계층이다.
2. OS는 **BSW의 최하단 시스템 서비스**로, Task/ISR 스케줄링과 동기화를 담당한다.
3. SWC는 OS API를 직접 호출하지 않는다. RTE가 Runnable을 OS Task에 매핑한다.
4. Interrupt는 **Category 1**(OS bypass)과 **Category 2**(OS managed)로 나뉜다.
   - Cat1: latency는 낮지만 OS 지원/이식성이 없고, **enable/disable all interrupts 외 OS 호출 불가**.
   - Cat2: latency는 높지만 OS가 `ISR()` wrapper/vector table을 지원하고, **대부분의 OS 호출**과
     **보호(RESOURCE 등)** 를 받을 수 있다.
5. Cat2 ISR은 **OS wrapper**를 거쳐 실행되고, 종료 시 OS로 복귀해 **Task activation을 확인·dispatch**한다.
   Cat1은 OS를 거치지 않고 **handler frame(`__interrupt` 등)** 으로 직접 진입/복귀한다.
6. Interrupt 설정은 **OS**(vector/priority/category/name), **BSW Scheduler**(critical section/RESOURCE),
   **Device driver**(handler C 코드)가 나눠 맡는다. 이름·category는 서로 일치해야 한다.
7. Cat1은 **예외적인 경우에만** 사용하고, driver 안에서 **최대한 빨리 decouple** 해야 하며,
   Cat1 handler와 **전체 interrupt를 차단하는 코드**는 **trusted**여야 한다(timing protection 불가).
8. ECU의 startup/shutdown은 **EcuM**이 조정하고, OS는 `StartOS()`/`ShutdownOS()`로
   실행 환경을 시작/종료한다.
9. OS는 **정적 설정**을 전제로 하며, 동적 메모리/객체 생성이 없다.
10. 멀티코어에서는 **코어별 독립 스케줄**과 **코어 간 동기화(spinlock/IOC)** 가 추가된다.

---

## 3. 읽기 질문

1. OS가 RTE 아래에 있어야 하는 이유는?
2. SWC가 OS API를 직접 호출하면 어떤 문제가 생기나?
3. Cat1 ISR과 Cat2 ISR은 각각 어떤 overhead/보호 특성을 갖나?
4. Cat1/Cat2 interrupt 처리 흐름에서 OS가 개입하는 지점은 어디인가?
5. Interrupt 설정에서 OS / BSW Scheduler / Device driver는 각각 무엇을 책임지나?
6. Cat1 ISR은 언제 허용되고, 왜 trusted여야 하나?
7. BSW Scheduler가 critical section을 보호하는 두 가지 방식과 trade-off는?
8. ECU startup에서 `StartOS()`는 언제 호출되나?
9. Shutdown에서 `ShutdownOS()`와 `ShutdownAllCores()`는 어떻게 다른가?
10. 정적 설정이 safety/realtime에 유리한 이유는?
11. 멀티코어에서 IOC가 필요한 이유는?
12. OSAL은 어떤 경우에 쓰나?

---

## 4. Interrupt Handling EXP 상세 정리

> 원문: `AUTOSAR_EXP_InterruptHandlingExplanation.pdf` (AUTOSAR CP R4.4, 22p)
> Ch1(p4) 목적, Ch2(p5) 용어, Ch4(p7~8) 설정 요약, Ch5(p9~10) 개요/Cat1·Cat2 비교,
> Ch6(p11~14) 동작 단계, Ch7(p15~20) 설정, Ch8(p21~22) Cat1 권장사항

### 4.1 등장 actor와 용어 (Ch2)

| 용어 / actor | 의미 |
|---|---|
| **Device** | interrupt를 발생시킬 수 있는 HW I/O 장치 |
| **Device Interrupt Enable Bit** | 장치 내부의 개별 interrupt source enable bit. **Device driver**가 제어 |
| **Interrupt Logic** | MCU의 전체 interrupt 제어 로직. 보통 **OS**가 제어 |
| **Interrupt Handler / ISR** | user code(보통 BSW module의 일부). Cat2는 OS handler가 먼저 처리한 뒤 user handler 호출 |
| **Interrupt Frame** | compiler/assembler가 생성하는 interrupt routine의 prefix/postfix 코드. MCU-specific |
| **`ISR()` macro** | C에서 **Cat2** ISR임을 선언하는 macro (예: `ISR(Can_tx) { ... }`) |
| **RETI** | Return from Interrupt |
| **Cat1** | OS가 지원하지 않음. **모든 interrupt를 enable/disable 하는 소수의 OS 호출만** 허용 |
| **Cat2** | OS가 지원. **대부분의 OS 호출** 허용(일부는 illegal) |

### 4.2 Cat1 vs Cat2 비교 (Ch5.1, p9~10)

| 속성 | Category 1 | Category 2 |
|---|---|---|
| OS와 상호작용 | OS 데이터 구조와 상호작용 불가. **enable/disable all interrupts만** 가능 | 대부분의 OS call 가능 (일부 illegal) |
| Latency | 일반적으로 **낮음** (주요 장점) | 일반적으로 **높음** |
| OS 지원 | 없음. 진입/복귀 코드를 OS가 생성하지 않음 → compiler/processor별 | 있음. `ISR()` macro로 이식성 있게 선언 (주요 장점) |
| 설정(XML) | 관련 정보 모두 XML에 있으나 target에 따라 사용 여부가 다름 | XML 정보로 **vector table + interrupt 제어 코드** 생성 |
| Interrupt logic 제어 | target 의존 (compiler `interrupt` keyword 등, 지원 편차 큼) | **OS가 제어** |
| 다른 thread와의 통신 | TASK/하위 ISR에서는 **전체 interrupt 차단**으로 보호. Cat1 handler 안에서는 차단 불필요(하위 thread와만 공유 가정) | **OS RESOURCE** 사용이 최선. 우선순위를 알고 최소 수준으로 lock (tool이 offline 계산) |
| Runtime 비용 | 낮음 | Cat2 wrapper로 비용↑, OS RAM/ROM 소비↑ |
| Protection | **불가** → handler는 trusted여야 함 | memory/timing/service protection 대상 |

> Cat1은 "빠르지만 아무것도 모른다", Cat2는 "느리지만 OS가 관리·보호해 준다"로 기억.

### 4.3 모듈별 interrupt 설정 책임 (Ch4, p7~8)

| BSW Module | 코드 | XML 설정 | 핵심 규칙 |
|---|---|---|---|
| **OS** | 관련 코드 전부 **OS code generator**가 자동 생성 | Interrupt **Priority, Category, Vector, name** | priority/vector/category의 **허용 조합**을 보장해야 함 |
| **BSW Scheduler** (현재 RTE에 통합) | critical region enter/exit 코드 자동 생성 | 정의된 interrupt OS object ref, critical region을 쓰는 다른 TASK/ISR ref. 필요 시 **RESOURCE**를 생성해 OS config로 전달 | OS object의 priority/type을 알아야 적절한 코드 생성 |
| **Device driver** | **Interrupt handler 선언/C 코드** (작성자가 직접, 자동 생성 아님) | 정의된 interrupt OS object ref | C handler의 **name/category가 OS XML과 일치**해야 함. Cat1은 vector address가 필요할 수 있음 |

> EXP 작성 당시 **timing model이 없어서** BSW Scheduler는 interrupt enable/disable 외의
> timing 기반 critical section 설정을 하기 어렵다고 언급한다.
>
> 여기서 말하는 **BSW Scheduler가 SWS RTE의 SchM**이다. SWS RTE 기준 연계 읽기는
> [`../04_Related_Modules/Sx_연계_RTE_Companion.md`](../04_Related_Modules/Sx_연계_RTE_Companion.md) 참고.

### 4.4 Cat1 동작 흐름 (Ch6.1, p11~12)

**초기 상태 (누가 준비하나)**
- Vector table entry → interrupt handler: **target-specific** (OS가 지원할 수도, compiler directive/vector table 수정이 필요할 수도)
- Handler 선언: compiler 지원 예 `__interrupt Can_tx() { ... }` (문법/의미는 compiler마다 다름)
- Processor interrupt logic 설정: Cat1은 보통 **OS 지원 없음** → target별 처리
- Interrupting device 설정: **Device driver** (Cat1/Cat2 공통)

**하드웨어 요청 → 복귀**

| 단계 | 담당 |
|---|---|
| 1. Device가 interrupt 요청 | Device |
| 2. Prioritization (processor priority가 충분히 낮아질 때까지 대기) | Interrupt Logic (CPU 일부인 경우도) |
| 3. Interrupt 인식 | CPU |
| 4. Interrupt state 저장 | CPU |
| 5. Vector table을 따라 **handler로 진입** | CPU |
| 6. Handler preamble (compiler-specific register 저장 등) | `__interrupt` 등으로 생성된 frame 코드 |
| 7. Interrupt 처리 (대부분의 OS call 불가) | Handler user code |
| 8. Device interrupt dismiss (재발생 방지) | Handler user code |
| 9. Interrupt controller 재허용 상태 설정 | `__interrupt` post-amble 또는 user code (compiler 의존) |
| 10. Compiler register 복원 | 생성된 frame 코드 |
| 11. `RETI` | 생성된 frame 코드 |
| 12. Interrupted thread 상태 복원 | CPU |

> 핵심: **OS가 개입하는 지점이 없다.** `Interrupt Frame Entry → User Code → Interrupt Frame Exit`.

### 4.5 Cat2 동작 흐름 (Ch6.2, p13~14)

> Cat1보다 높은 추상화를 제공하지만 **runtime 비용↑, OS RAM/ROM 사용↑**

**초기 상태**
- Vector table entry → **OS** (OS code generator가 설정)
- Handler 선언: `ISR(Can_tx) { ... }`. macro 확장은 구현 결정(OS 진입을 유발할 수도/안 할 수도)
- Processor interrupt logic 설정: **OS가 처리**
- Interrupting device 설정: **Device driver** (Cat1/Cat2 공통)

**하드웨어 요청 → 복귀**

| 단계 | 담당 |
|---|---|
| 1. Device가 interrupt 요청 | Device |
| 2. Prioritization | Interrupt Logic |
| 3. Interrupt 인식 | CPU |
| 4. Interrupt state 저장 | CPU |
| 5. Vector table을 따라 **OS로 진입** | CPU |
| 6. OS preamble (register 저장 등) + **ISR 주위 OS wrapper 구성** | OS generated code + OS library |
| 7. Interrupt 처리 (**OS call 가능**) | ISR user code |
| 8. Device interrupt dismiss (OS call 가능) | ISR user code |
| 9. Handler 종료 후 **OS로 재진입** → OS가 **TASK activation 확인 후 user priority로 task dispatch** | OS |
| 10. Interrupt logic 재허용 상태 설정 | OS generated code + library |
| 11. Compiler register 복원 | OS generated code + library |
| 12. `RETI` | OS generated code + library |
| 13. Interrupted thread 상태 복원 | CPU |

> 핵심: **Vector → OS wrapper → ISR → OS 재진입(Task dispatch) → wrapper exit**.
> ISR 종료 시점에 더 높은 우선순위 Task가 활성화돼 있으면 여기서 스케줄링된다.

### 4.6 설정과 critical section (Ch7, p15~20)

**7.1 Device driver 코드/배치**
- Driver 작성자가 handler 코드를 직접 작성. Cat2는 `ISR(<name>) { <handle> <dismiss> }` template,
  `<name>`은 OS 설정과 일치해야 함.
- Cat1은 target-specific preamble + `name() { handle; interrupt controller 설정; dismiss; }`.
  이식성은 없지만 device driver 자체가 보통 이식성을 크게 신경 쓰지 않음.
  EXP는 interrupt controller 상호작용이 **버그의 주요 원인**이 될 수 있다고 경고.
- **배치 규칙**: Cat1/Cat2 handler 모두 **해당 device driver 안**에 둔다.
  BSW Scheduler나 다른 곳에 호출만 넘기는 **thunk를 두지 않는다**.
  (Cat1은 응답 시간이 생명, Cat2도 다른 곳에 두면 복잡성만 증가)

**7.2 OS 설정**
- Cat1/Cat2 공통으로 알아야 하는 것: **vector, priority, handler name, category**
- Target 의존성 존재: 예) TriCore는 vector가 priority를 함축 → vector/priority/category 조합이 모두 legal하지는 않음
- Category는 driver/interface의 구현 전략과 **일치**해야 함
  (validator 2 스타일 수동 설정에서는 사람이 일치시켜야 하며, 장기적으로는 도구가 보장해야 함)
- OS가 제공할 **RESOURCE**도 지정해야 하고, OS는 각 RESOURCE를 참조하는 **모든 TASK/ISR**을 알아야 함
- Suspend/Resume all interrupts 호출 자체에는 추가 OS 설정이 없음
- 참고: 많은 구현이 **Cat1 priority > 최고 Cat2 priority**를 요구함

**7.3 BSW Scheduler 설정**
- 두 가지 역할:
  1. BSW **main function들을 순서대로 호출하는 TASK** 제공 (예: `Run_com_stack()` → `canif_main_rx()`, ... → `TerminateTask()`)
  2. **Critical section lock/unlock 코드** 제공 (critical section은 BSW Scheduler를 통해서만 구현)
- Main function TASK 외에 **RTE TASK 등 BSW로 들어오는 모든 흐름**을 식별해 RESOURCE 참조 목록에 넣어야 함
- **Cat1 critical section**: 하위 우선순위 thread(TASK 등) 쪽에서
  `SuspendAllInterrupts`/`ResumeAllInterrupts`로 감쌈. (수동: overhead 낮음·실수 가능성↑ /
  자동: BSW Scheduler 경유·overhead 높음·실수 가능성↓ → EXP는 자동 방식을 권장)
- **Cat2 critical section**: TASK↔Cat2, Cat2↔Cat2 모두 **OS RESOURCE**로 보호 가능.
  Interrupt disable도 가능하지만, **같은 우선순위 ISR끼리는 동시 실행이 안 되므로 보호 불필요**.
- **BSW Scheduler 구현 선택지**

| 방식 | 장점 | 단점 |
|---|---|---|
| Suspend/Resume all interrupts | 설정이 단순. app 동작 지식 거의 불필요 | critical section이 길면 **high priority blocking time이 매우 길어짐** |
| OS RESOURCE | high priority에서 보내는 시간↓ | TASK/ISR/RESOURCE 정보가 많이 필요하고 OS에 전달해야 함 |
| 전부 Cat2 ISR/TASK로 만들고 Suspend/Resume OS Interrupts | RESOURCE 지식 불필요 | 모든 critical section에서 **모든 TASK/Cat2 ISR을 차단** |

> 어떤 방식이 맞는지는 BSW 각 부분의 **timing 수치와 timing model**이 있어야 판단 가능하지만
> EXP 작성 당시 둘 다 없었다고 언급. Cat1 decouple에 BSW Scheduler를 쓰는 경우엔
> **Suspend/Resume all interrupts만 허용**된다.

### 4.7 Cat1 사용 권장사항과 trust (Ch8, p21~22)

- **대부분의 device driver는 Cat2 ISR을 사용**해야 하며, Cat2가 **선호 방식**.
- Cat1은 다음의 **제한된 경우에만** 사용:
  1. Interrupt 도착률이 높아 **Cat2 wrapper overhead가 과도**할 때
  2. Interrupt latency가 너무 낮아야 해서 **Cat2로는 충분히 빠르지 않을 때**
  3. 정의된 interrupt handler가 **낮은 jitter**를 요구할 때
- Cat1을 쓰면 **최대한 빨리 decouple**해야 함. 늦어도 **driver 바로 위 layer(interface)** 에서.
  - Interface: 하위로 보낼 때 BSW Scheduler로 전체 interrupt를 잠시 막고 buffer에 복사 후 재개.
  - Driver: interrupt 수신 시 interface에 buffer만 맡기고 빠르게 종료 → **Cat1 우선순위에서 보내는 시간 최소화**.
  - 이후 main function에서 Cat1을 막고 buffer 데이터를 상위 layer로 복사.
  - Main function을 **큰 critical section 하나**로 하면 가장 빠르지만 blocking time이 가장 길고,
    **작은 critical section 여러 개**로 나누면 덜 효율적이지만 blocking time이 짧아 Cat1 지연을 줄임.
- **Trust 요구사항**
  - Cat1 handler에는 temporal/spatial protection을 구현할 수 없음 → **모든 Cat1 handler는 trusted**여야 함.
  - 더 나아가 **전체 interrupt를 차단(SuspendAllInterrupts)하는 코드**는 execution time monitoring timer의
    interrupt까지 막으므로, 그런 코드를 포함하는 module 역시 **trusted**여야 함.
  - 결과: BSW Scheduler가 interrupt disable만으로 mutual exclusion을 구현하면
    그 ECU에서는 **모든 BSW module이 trusted**여야 한다.

---

## 5. 그림으로 정리

- `../06_Diagrams/README.md` — 전체 구조
- `../06_Diagrams/S1_Core_task_states.md` — Task 상태/스케줄링, ISR 개요
- `../06_Diagrams/S2_Timing_schedule_table.md` — Schedule Table
- `../06_Diagrams/S3_Protection_protection.md` — OS-Application/보호
- `../06_Diagrams/S4_MultiCore_multicore_ioc.md` — 멀티코어/IOC
- `../06_Diagrams/S1_Core_interrupt_flow.md` — Cat1/Cat2 interrupt 흐름, 모듈별 책임, critical section
- [`S4_MultiCore_Core_and_Partition.md`](S4_MultiCore_Core_and_Partition.md) — Core ↔ OS-Application ↔ Partition 관계, cross-core 규칙, partition restart, IOC 경계
- [`S1_Core_OS_Entities.md`](S1_Core_OS_Entities.md) — OS Entity 전체 목록(객체/구조/설정 컨테이너), 소유·권한·설정·API 매핑
- [`S3_Protection_Trusted_NonTrusted.md`](S3_Protection_Trusted_NonTrusted.md) — Trusted/Non-trusted OS-Application, `CallTrustedFunction`, RTE Trusted Partition

---

## 6. 연결 문서

- 요구사항: [`../02_Requirements/README.md`](../02_Requirements/README.md) → SRS Ch4 (p11~34)
- 구현 스펙: [`../03_OS_Spec/README.md`](../03_OS_Spec/README.md) → SWS Ch7~11
- 관련 모듈: [`../04_Related_Modules/README.md`](../04_Related_Modules/README.md)
- RTE 연계 읽기: [`../04_Related_Modules/Sx_연계_RTE_Companion.md`](../04_Related_Modules/Sx_연계_RTE_Companion.md)
- Core & Partition: [`S4_MultiCore_Core_and_Partition.md`](S4_MultiCore_Core_and_Partition.md)
- OS Entity 목록: [`S1_Core_OS_Entities.md`](S1_Core_OS_Entities.md)
- Trusted / Non-trusted: [`S3_Protection_Trusted_NonTrusted.md`](S3_Protection_Trusted_NonTrusted.md)
- 치트시트: [`../99_Cheatsheet/README.md`](../99_Cheatsheet/README.md)
- RTE 로드맵: [`../../RTE/00_ROADMAP.md`](../../RTE/00_ROADMAP.md)
- EcuM 로드맵: [`../../EcuM/00_ROADMAP.md`](../../EcuM/00_ROADMAP.md)
