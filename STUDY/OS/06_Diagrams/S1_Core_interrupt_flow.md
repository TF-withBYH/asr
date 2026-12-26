# 05 — Interrupt 흐름 (Cat1 / Cat2)

> 근거: EXP Interrupt Handling Explanation Ch4~8 (p7~22)
> 상세 설명: [`../01_Concept/README.md`](../01_Concept/README.md) §4
> 스케줄링 시나리오 타임라인: [`S1_Core_Scheduling_Scenarios.md`](../05_Notes/S1_Core_Scheduling_Scenarios.md) §4

---

## 1. 전체 분기

```mermaid
flowchart TB
    IRQ["Device IRQ"] --> LOGIC["Interrupt Logic<br/>prioritization"]
    LOGIC --> CPU["CPU<br/>recognize / save state"]
    CPU --> VEC{"Vector table entry"}
    VEC -->|"Cat1: handler 주소"| C1["Interrupt Frame Entry<br/>(__interrupt 등)"]
    VEC -->|"Cat2: OS 주소"| OS1["OS preamble<br/>ISR wrapper"]
    C1 --> C1U["User handler<br/>• 처리 / dismiss<br/>• 대부분 OS call 불가"]
    C1U --> C1X["Interrupt Frame Exit<br/>register 복원 + RETI"]
    C1X --> R1["CPU: 이전 thread 상태 복원"]

    OS1 --> C2["ISR(Can_tx)<br/>• 처리 / dismiss<br/>• OS call 가능"]
    C2 --> OS2["OS 재진입<br/>Task activation 확인<br/>→ Task Dispatch"]
    OS2 --> C2X["OS exit 코드<br/>interrupt logic 복원<br/>register 복원 + RETI"]
    C2X --> R2["CPU: 이전/새 thread 상태 복원"]
```

---

## 2. Cat1 처리 흐름 (p11~12)

```mermaid
sequenceDiagram
    autonumber
    participant DEV as Device
    participant IL as Interrupt Logic
    participant CPU as CPU/MCU
    participant C1 as Cat1 Handler (driver)

    DEV->>IL: IRQ request
    IL->>CPU: priority 조건 충족 시 dispatch
    CPU->>CPU: interrupt state 저장
    CPU->>C1: vector table → handler 진입
    Note over C1: Interrupt Frame Entry<br/>(__interrupt preamble)
    C1->>C1: user code (처리 + device dismiss)
    Note over C1: interrupt controller 재허용 (compiler 의존)
    C1-->>CPU: frame exit (register 복원) + RETI
    CPU->>CPU: interrupted thread 상태 복원
```

| 특징 | 내용 |
|---|---|
| OS 개입 | **없음** (OS 데이터 구조 접근 불가, all-interrupt enable/disable만 가능) |
| 준비 주체 | vector/선언/interrupt logic 모두 target·compiler 의존, device 설정만 driver |
| 장점 | 낮은 latency |
| 주의 | 모든 Cat1 handler는 **trusted**여야 함 |

---

## 3. Cat2 처리 흐름 (p13~14)

```mermaid
sequenceDiagram
    autonumber
    participant DEV as Device
    participant IL as Interrupt Logic
    participant CPU as CPU/MCU
    participant OS as OS (wrapper/library)
    participant ISR as Cat2 ISR (driver)

    DEV->>IL: IRQ request
    IL->>CPU: priority 조건 충족 시 dispatch
    CPU->>CPU: interrupt state 저장
    CPU->>OS: vector table → OS 진입
    Note over OS: OS preamble<br/>register 저장 + ISR wrapper 구성
    OS->>ISR: user ISR 호출
    ISR->>ISR: user code (처리 + dismiss, OS call 가능)
    ISR-->>OS: ISR 종료 → OS 재진입
    OS->>OS: TASK activation 확인
    opt 더 높은 우선순위 Task가 READY
        OS->>OS: Task Dispatch (user priority)
    end
    Note over OS: interrupt logic 재허용<br/>register 복원 + RETI
    OS-->>CPU: 복귀
    CPU->>CPU: thread 상태 복원
```

| 특징 | 내용 |
|---|---|
| OS 개입 | vector table → OS, wrapper 진입/복귀, 종료 시 task dispatch |
| 준비 주체 | vector table·interrupt logic은 **OS generator**, handler 코드는 driver (`ISR(name)`) |
| 장점 | `ISR()` macro 이식성, OS call 가능, protection/RESOURCE 사용 가능 |
| 단점 | wrapper로 latency↑, runtime 비용↑, OS RAM/ROM 사용↑ |

---

## 4. 모듈별 책임 / 설정 (Ch4, p7~8)

```mermaid
flowchart LR
    subgraph DRV["Device driver"]
        H["C handler 선언/구현<br/>Cat1: __interrupt / target-specific<br/>Cat2: ISR(name)"]
        DEVCFG["Device interrupt 설정"]
    end
    subgraph SCHED["BSW Scheduler / RTE"]
        CS["critical section enter/exit 코드"]
        RES["RESOURCE 정의 생성"]
    end
    subgraph OSC["OS configuration XML"]
        ISRC["Interrupt: priority, category,<br/>vector, name"]
        OSCFG["RESOURCE / TASK / ISR refs"]
    end
    subgraph GEN["OS code generator"]
        VEC["Vector table"]
        WRAP["Cat2 OS wrapper / interrupt logic 코드"]
        LIB["OS library"]
    end

    H -->|"name / category 일치"| ISRC
    DRV --> DEVCFG
    CS -->|"참조하는 TASK/ISR/RESOURCE"| OSCFG
    RES --> OSCFG
    ISRC --> GEN
    OSCFG --> GEN
    GEN --> VEC
    GEN --> WRAP
    WRAP --> LIB
```

| 모듈 | 코드 책임 | XML/설정 책임 |
|---|---|---|
| **OS** | 코드 자동 생성 (vector table, Cat2 wrapper, interrupt logic 제어) | priority, category, vector, name |
| **BSW Scheduler** | critical region enter/exit 코드 생성 | interrupt OS object ref, critical region 참조 TASK/ISR ref, 필요 시 RESOURCE |
| **Device driver** | handler C 코드 직접 작성 (Cat1/Cat2 문법 다름) | interrupt OS object ref (name/category 일치) |

---

## 5. Critical section / Mutual exclusion (Ch7.3, p18~20)

```mermaid
flowchart TB
    CS["Critical section 진입"]
    CS --> CAT{"어느 handler와<br/>공유하나?"}
    CAT -->|"Cat1"| C1["하위 우선순위 thread(TASK 등)에서<br/>SuspendAllInterrupts / ResumeAllInterrupts"]
    CAT -->|"Cat2"| C2["OS RESOURCE lock/unlock<br/>또는 interrupt disable"]
    C1 --> IMPL{"BSW Scheduler 구현"}
    C2 --> IMPL
    IMPL -->|"Suspend/Resume all interrupts"| S1["설정 단순<br/>blocking time 길어질 수 있음"]
    IMPL -->|"OS RESOURCE"| S2["high-priority 시간↓<br/>많은 설정 정보 필요"]
    IMPL -->|"전부 Cat2/TASK + Suspend OS Interrupts"| S3["RESOURCE 불필요<br/>모든 TASK/Cat2 차단"]
```

| 구분 | 보호 방법 | 비고 |
|---|---|---|
| Cat1 vs TASK/하위 ISR | TASK 쪽에서 전체 interrupt 차단 | Cat1 handler 안에서는 차단 불필요 |
| Cat2 vs TASK/다른 Cat2 | **OS RESOURCE** (최선) 또는 interrupt disable | tool이 offline으로 priority ceiling 계산 |
| 같은 우선순위 Cat2 ISR끼리 | 불필요 | 동시에 실행될 수 없음 |
| Cat1 decouple용 BSW Scheduler | **Suspend/Resume all interrupts만 허용** | p20 |

> 전체 interrupt 차단은 timing monitoring timer까지 막는다 → 해당 코드·module 모두 **trusted** 필요 (p22).

---

## 6. Cat1 decoupling (Ch8, p21~22)

```mermaid
flowchart LR
    subgraph UP["Upper layer"]
        U["상위 계층"]
    end
    subgraph IF["Interface (driver 바로 위)"]
        BUF["buffer"]
        CS["BSW Scheduler로<br/>all-interrupt suspend/resume"]
    end
    subgraph DR["Driver"]
        MAIN["main function<br/>(later, buffer drain)"]
        ISR["Cat1 handler<br/>buffer에만 전달 후 종료"]
    end
    HW["Hardware"]

    U -->|"send"| CS --> BUF --> DR
    HW -->|"Cat1 IRQ"| ISR --> BUF
    ISR -.->|"최소 시간만 Cat1 우선순위"| ISR
    BUF -->|"main function에서<br/>상위로 복사"| MAIN
    MAIN --> U
```

**Cat1 허용 조건 (p21)**
1. 도착률이 높아 Cat2 wrapper overhead가 과도할 때
2. Cat2로는 latency가 충분히 낮지 않을 때
3. 낮은 jitter가 필요할 때

**원칙**: 대부분은 Cat2를 사용하고, Cat1은 driver 안에서 **최대한 빨리 decouple**하며, Cat1 handler와
전체 interrupt를 차단하는 코드는 **trusted**여야 한다.

---

## 7. 직접 그려볼 것 (연습)

1. Cat1/Cat2 각각의 ladder를 보고 "OS가 개입하는 지점"을 표시해 보기
2. Cat2 ISR 종료 시 더 높은 우선순위 Task가 깨어난 경우의 task dispatch 시점 표시
3. Cat1 handler + TASK가 같은 buffer를 쓸 때 critical section을 어느 쪽에 두는지 그리기
4. Cat2 ISR 2개(우선순위 다름/같음)와 TASK 사이의 RESOURCE ceiling 계산해 보기
5. Cat1 ISR → interface buffer → main function drain 흐름에서 blocking time을 줄이는 방법 비교
