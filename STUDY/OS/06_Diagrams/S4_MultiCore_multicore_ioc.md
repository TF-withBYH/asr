# 04 — Multi-Core 기동 / IOC

> 근거: SWS OS 7.9~7.10 (p82~116), 8.5 IOC API (p173~186), SRS 4.9~4.13 (p28~34)
> 개념/관계 정리: [`S4_MultiCore_Core_and_Partition.md`](../01_Concept/S4_MultiCore_Core_and_Partition.md)
> IOC API/semantic 상세: [`S4_MultiCore_IOC_Detail.md`](../05_Notes/S4_MultiCore_IOC_Detail.md) · 생성/일관성 검사: [`S6_API_OS_Generation_Consistency.md`](../05_Notes/S6_API_OS_Generation_Consistency.md)

---

## 1. Core 기동

```mermaid
sequenceDiagram
    autonumber
    participant M as Master core
    participant S1 as Slave core 1
    participant S2 as Slave core 2

    M->>M: main()
    M->>S1: StartCore(CORE_1, &rv)
    M->>S2: StartCore(CORE_2, &rv)
    S1->>S1: main() → StartOS()
    S2->>S2: main() → StartOS()
    M->>M: StartOS()
    Note over M,S2: StartOS 1차 동기화
    M->>M: global StartupHook()
    S1->>S1: global StartupHook()
    S2->>S2: global StartupHook()
    Note over M,S2: OS-Application별 StartupHook (각 코어)
    Note over M,S2: StartOS 2차 동기화
    Note over M,S2: scheduling 시작
```

| API | 역할 |
|---|---|
| `StartCore(CoreID, &rv)` | AUTOSAR OS가 제어할 코어 활성화 |
| `StartNonAutosarCore(CoreID, &rv)` | AUTOSAR 밖 코어 활성화 |
| `StartOS(AppMode)` | 해당 코어의 OS 시작. 모든 AUTOSAR 코어에서 호출 |
| `GetCoreID()` | 현재 코어 ID |
| `GetNumberOfActivatedCores()` | 기동된 코어 수 |
| `ShutdownAllCores(Status)` | 동기화된 전체 종료 |
| `ShutdownOS(Status)` | 해당 코어만 종료 (R4.x mode management에서는 사용 안 함) |

> `StartOS()`는 **2번 동기화**한다. 하나라도 `StartOS()`를 호출하지 않으면 시스템이 hang할 수 있다.

---

## 2. Task/ISR 배치

```mermaid
flowchart TB
    subgraph C0["Core 0"]
        OA0["OS-App 0"]
        T0["Task A (prio 3)"]
        T1["Task B (prio 1)"]
    end
    subgraph C1["Core 1"]
        OA1["OS-App 1"]
        T2["Task C (prio 2)"]
        T3["Task D (prio 2)"]
    end

    OA0 --> T0
    OA0 --> T1
    OA1 --> T2
    OA1 --> T3
```

- OS-Application은 **하나의 코어에만** 바인딩된다. (`OsApplicationCoreRef`)
- Task/ISR도 소속 OS-Application의 코어에서만 실행된다.
- 코어별 스케줄은 독립적이다. 다른 코어의 우선순위는 영향을 주지 않는다.
- 같은 우선순위라도 코어 간 실행 순서는 보장되지 않는다.

---

## 3. Spinlock vs Resource

| 구분 | Resource | Spinlock |
|---|---|---|
| 보호 범위 | 같은 코어 내 task/ISR | 코어 간 critical section |
| 대기 방식 | priority ceiling, block | busy-wait |
| API | `GetResource`, `ReleaseResource` | `GetSpinlock`, `ReleaseSpinlock`, `TryToGetSpinlock` |
| 중첩 | LIFO | successor chain, deadlock-free 규칙 |

> Multi-core에서 공유 데이터는 spinlock, 같은 코어 내에서는 resource를 사용한다.
> Resource는 코어 간에 사용할 수 없다.

---

## 4. IOC 통신

```mermaid
sequenceDiagram
    autonumber
    participant SWC0 as SWC on Core 0
    participant RTE0 as RTE0
    participant IOC as IOC
    participant RTE1 as RTE1
    participant SWC1 as SWC on Core 1

    SWC0->>RTE0: Rte_Write / Rte_Send
    RTE0->>IOC: IocSend_<Id>(data)
    IOC->>IOC: buffer/queue + consistency
    alt notification
        IOC->>RTE1: callback / ISR
    end
    RTE1->>IOC: IocReceive_<Id>(&data)
    IOC-->>RTE1: data
    RTE1->>SWC1: Rte_Read / Rte_Receive
```

| 항목 | 내용 |
|---|---|
| 통신 형태 | Sender/Receiver만 |
| Multiplicity | 1:1, N:1, N:M (unqueued) |
| Queue | queued / unqueued, length 설정 |
| Notification | callback (ISR/trap) 또는 RTE polling |
| 생성 | RTE generator → IOC config XML → OS generator → `Ioc.h`/code |
| API | `IocSend_<Id>`, `IocReceive_<Id>` |
| Reentrancy | non-reentrant, 동시 호출 금지 |

---

## 5. IOC가 필요한 경우 / 필요 없는 경우

| 상황 | IOC 필요? |
|---|---|
| 같은 OS-Application, 같은 코어 | 불필요 (RTE 직접) |
| 다른 OS-Application, 같은 코어 (memory protection) | 필요 |
| 다른 코어 | 필요 |
| 단일 OS-Application, 단일 코어 | 불필요 |
| Client/Server across boundary | RTE가 S/R로 변환 후 IOC 사용 |
