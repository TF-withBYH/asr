# Resource & Priority Ceiling Protocol — OS 동기화 심화

> 근거: SWS OS 7.1 (p36~39), 7.7.2 (p64~69), 7.9.22 (p98), 8.4 (API), 10.2.22 (`OsResource`), 10.2.33/10.2.18 (lock budget)
> OSEK/VDX OS (ISO 17356-3) 기반 API. SWS OS Ch8은 AUTOSAR 확장 API 중심이라 `GetResource`/`ReleaseResource` 자체는 SWS OS 7.1.2의 **OSEK OS API backward compatibility** 요구(`SWS_Os_00001`)로 정의된다.
> 관련: [`S1_Core_OS_Entities.md`](../01_Concept/S1_Core_OS_Entities.md) · [`S4_MultiCore_Core_and_Partition.md`](../01_Concept/S4_MultiCore_Core_and_Partition.md) §3.5 · [`Sx_연계_ExclusiveArea_SchM.md`](Sx_연계_ExclusiveArea_SchM.md) · [`06_Diagrams/S1_Core_task_states.md`](../06_Diagrams/S1_Core_task_states.md) · [`S1_Core_Scheduling_Scenarios.md`](S1_Core_Scheduling_Scenarios.md) §2

---

## 0. 한 줄 요약

> **Resource는 같은 코어의 Task/Cat2 ISR 사이 mutual exclusion을 busy-wait 없이 보장하는 OSEK 메커니즘**이다.
> 핵심은 **Priority Ceiling Protocol(PCP)**: 자원을 점유한 Task의 우선순위를 ceiling까지 올려, 중간 우선순위 Task의 선점을 막고 우선순위 역전을 bounded로 만든다.
> 반면 **Spinlock은 코어 간** 보호, **Interrupt suspend/disable은 같은 코어에서 더 넓은 범위**를 막는다.

---

## 1. 무엇을 해결하나

- 같은 코어에서 Task Low가 공유 데이터를 수정하는 도중 Task High(또는 Cat2 ISR)가 같은 데이터에 접근하면 데이터 불일치가 발생한다.
- 단순히 **인터럽트를 모두 막으면**(`SuspendAllInterrupts`) 해결되지만, high-priority 코드와 타이밍 보호까지 차단해 blocking time이 커진다.
- **Resource + PCP**는 "그 자원에 접근할 수 있는 가장 높은 우선순위(ceiling)"까지만 진입을 제한해, 관련 없는 더 높은 우선순위는 계속 실행되게 한다.

| 수단 | 보호 범위 | 대기 방식 | 대표 용도 |
|---|---|---|---|
| **Resource** | 같은 코어 Task / Cat2 ISR | PCP (block 없음, 우선순위 승격) | 일반 critical section (같은 코어) |
| Interrupt disable/suspend | 같은 코어의 넓은 범위 | 인터럽트 차단 | 아주 짧은 구간, Cat1 ISR 공유 |
| **Spinlock** | **코어 간** Task / Cat2 ISR | busy-wait | 멀티코어/파티션 경계 공유 데이터 |

---

## 2. Priority Ceiling Protocol 동작

### 2.1 우선순위 개념

- 각 Resource에는 **ceiling priority**가 정해진다. = 그 Resource에 접근 권한이 있는 **모든 Task/Cat2 ISR 중 가장 높은 우선순위**.
- **System ceiling** = 현재 다른 주체가 점유 중인 모든 Resource ceiling의 최댓값.
- Task는 **자기 우선순위 > system ceiling**일 때만 `GetResource()`로 Resource를 점유할 수 있다.

### 2.2 Task의 Resource 점유/해제

```text
GetResource(R) 성공
  ├ Task의 유효 우선순위를 R.ceiling까지 상승 (이전 우선순위 기억)
  └ 보유 중에는 ceiling 이하 우선순위의 Task가 실행되지 못함
ReleaseResource(R)
  └ 유효 우선순위를 이전 값으로 복원, 스케줄링 재평가
```

### 2.3 중간 우선순위 Task 선점 방지 (bounded priority inversion)

```mermaid
sequenceDiagram
    autonumber
    participant L as Task Low (prio 1)
    participant M as Task Med (prio 2)
    participant OS as OS Scheduler
    participant H as Task High (prio 4)

    L->>OS: GetResource(R)  (R ceiling = 3)
    Note over L,OS: L의 우선순위 1 → 3
    M->>OS: READY (prio 2)
    Note over M,OS: prio 2 < 3 이므로 L을 선점하지 못함
    H->>OS: READY (prio 4) → L 선점 (R 미사용)
    H->>OS: 작업 후 block/종료
    L->>OS: ReleaseResource(R)
    Note over L,OS: L 우선순위 3 → 1 복원
    M->>OS: 이제 실행 가능
```

- 우선순위 4 Task는 ceiling 3보다 높으므로 자유롭게 선점한다. **불필요한 high-priority 지연이 생기지 않는다.**
- ceiling을 잘못 낮게/높게 잡으면 오류(아래) 또는 blocking time 악화로 이어진다.

### 2.4 Cat2 ISR과의 관계

- Cat2 ISR도 Resource를 점유할 수 있다(OS 서비스 호출 가능). Task↔Cat2, Cat2↔Cat2 경합을 Resource로 보호할 수 있다.
- **Cat1 ISR은 OS를 거치지 않으므로 Resource API를 사용할 수 없다.** Cat1 ISR과 공유하는 데이터는 Task 쪽에서 `SuspendAllInterrupts`/`ResumeAllInterrupts`로 보호해야 한다.
  → 관련: [`06_Diagrams/S1_Core_interrupt_flow.md`](../06_Diagrams/S1_Core_interrupt_flow.md) §5

---

## 3. 설정 (`OsResource`, SWS OS Ch10)

| 파라미터/컨테이너 | 의미 |
|---|---|
| `OsResource` | Resource 정의 (10.2.22) |
| `OsResourceProperty` | Resource 성질 (`STANDARD` / `LINKED` / `INTERNAL`) |
| `OsResourceAccessingApplication` | 이 Resource에 접근할 수 있는 OS-Application 목록 |
| `OsResourceLinkedResourceRef` | linked resource 연결 |

### 소유/권한 모델

- **Resource는 OS-Application에 소유되지 않는다.** 대신 `OsResourceAccessingApplication`으로 접근 권한만 부여한다 (SWS OS 7.6.1).
- Task/Cat2 ISR이 접근 권한이 없는 Resource API를 호출하면 `E_OS_ACCESS` (SWS_Os_00056).
- Multi-core에서 Resource는 **같은 코어 전용**이다. 다른 코어 Task/ISR이 같은 Resource를 참조하도록 설정하면 OS generator가 오프라인 거부한다.

### `INTERNAL` / `LINKED` / `STANDARD` (개념 요약)

| 종류 | 의미(개념) | 주의 |
|---|---|---|
| `STANDARD` | 일반 Resource. 명시적 `GetResource`/`ReleaseResource` | ceiling은 접근 Task/ISR에서 결정 |
| `LINKED` | 다른 Resource에 연결되어 함께 ceiling/점유가 관리되는 Resource | `OsResourceLinkedResourceRef`로 연결. LIFO 규칙을 깨지 않도록 주의 |
| `INTERNAL` | 외부에서 직접 점유하지 않고 내부 용도로만 쓰이는 Resource | 코드에서 직접 사용하지 않음 |

> 세부 속성 의미/제약은 SWS OS 7.1 / 10.2.22 원문과 OSEK 명세를 함께 확인.

### `RES_SCHEDULER`

- OSEK의 **시스템 Resource**: 점유 시 Task switching을 억제하는 특수 목적 Resource. OSEK 기반 BSW가 scheduler lock 용도로 사용한다.
- AUTOSAR OS에서는 `OsOS`의 `OsUseResScheduler` 설정과 함께 다뤄지며, 마이그레이션 지침은 SWS OS **12.7 Migrating RES_SCHEDULER in AUTOSAR OS** (p270)에 별도로 정리돼 있다.
- AUTOSAR의 Resource 접근 권한/Spinlock 모델과 혼용하지 말 것. → 상세는 [`S1_Core_OSEK_vs_AUTOSAR_OS.md`](S1_Core_OSEK_vs_AUTOSAR_OS.md) 참조.

---

## 4. 중첩 / LIFO / 오류 규칙

| 규칙 | 내용 | 근거 |
|---|---|---|
| **LIFO** | Resource(와 Spinlock)는 점유한 순서의 **역순**으로만 해제해야 한다. 순서를 어기면 `ReleaseResource()`가 `E_OS_NOFUNC`를 반환하고 아무 동작도 하지 않는다 | SWS_Os_00801 |
| **ceiling 위반** | 현재 system ceiling 이하 우선순위에서 `GetResource()` 호출 → 점유 불가 | OSEK PCP |
| **중첩** | 서로 다른 Resource 중첩은 가능하지만 LIFO. 같은 Resource 재진입은 허용되지 않는다 | OSEK |
| **인터럽트 금지 중 호출** | 인터럽트가 disable/suspend된 상태에서 `GetResource()` 같은 OS 서비스를 호출하면 무시되고 `E_OS_DISABLEDINT` 반환 | SWS_Os_00093 |
| **잘못된 ID** | `E_OS_ID` (extended) | SWS OS 8.2 |
| **권한 없음** | `E_OS_ACCESS` | SWS_Os_00056 |
| **미보유 해제** | `E_OS_NOFUNC` | OSEK |

### Task/ISR이 Resource를 누수한 채 끝나면

- **Task가 `TerminateTask()`/`ChainTask()` 없이 반환**: OS가 해당 Task를 종료하고, 보유 중인 OSEK Resource를 자동 해제한다 (`SWS_Os_00070`). ErrorHook이 설정돼 있으면 `E_OS_MISSINGEND`를 통지한다 (`SWS_Os_00069`).
- **Cat2 ISR이 `ReleaseResource()` 없이 종료**: OS가 누락된 `ReleaseResource()`를 대신 수행하고, ErrorHook(설정 시)에 `E_OS_RESOURCE`를 통지한다 (`SWS_Os_00369`).

---

## 5. Timing Protection — Lock Budget

- Task/Cat2 ISR이 OSEK Resource를 보유한 시간이 `Os[Task|Isr]ResourceLockBudget`을 초과하면 ProtectionHook을 `E_OS_PROTECTION_LOCKED`로 호출한다 (`SWS_Os_00033`).
- 인터럽트 disable/suspend 시간이 `Os[Task|Isr][All|OS]InterruptLockBudget`을 초과해도 `E_OS_PROTECTION_LOCKED` (`SWS_Os_00037`).
- 강제 종료(ProtectionHook 결과 등) 시 OS는 보유 Resource를 해제하고, 인터럽트가 막혀 있으면 원복한다 (`SWS_Os_00108`, `SWS_Os_00109`).
- 상세: [`S3_Protection_TimingProtection.md`](S3_Protection_TimingProtection.md)

---

## 6. Exclusive Area(OS_RESOURCE)와의 연결

- RTE Generator가 `RteExclusiveAreaImplMechanism = OS_RESOURCE`로 설정된 Exclusive Area에 대해
  `Rte_Enter/Exit` 또는 `SchM_Enter/Exit` 본문을 `GetResource()`/`ReleaseResource()` 호출로 생성한다 (SWS RTE 4.2.5.5, `SWS_Rte_03595`).
- 따라서 **Exclusive Area의 ceiling/nesting이 곧 OS Resource의 ceiling/nesting**이다.
  - 다른 Exclusive Area(=`OS_RESOURCE`)를 중첩했다면 LIFO로 Exit해야 하고, 아니면 OS `E_OS_NOFUNC` / RTE DET 오류로 드러난다.
  - Exclusive Area가 길면 Lock Budget(`E_OS_PROTECTION_LOCKED`) 위험도 커진다.
- 상세: [`Sx_연계_ExclusiveArea_SchM.md`](Sx_연계_ExclusiveArea_SchM.md)

---

## 7. Resource vs Spinlock vs Interrupt 차단 (비교)

| 항목 | Resource | Spinlock | Interrupt suspend/disable |
|---|---|---|---|
| 보호 범위 | 같은 코어 Task/Cat2 ISR | 코어 간 Task/Cat2 ISR | 같은 코어 전체/일부 |
| 방식 | Priority Ceiling Protocol | busy-wait polling | 인터럽트 차단 |
| 우선순위 역전 | bounded (ceiling) | busy-wait, lock 순서로 교착 회피 | 차단 중 high-prio 지연 |
| Cat1 ISR 보호 | 불가 (Cat1은 OS 서비스 불가) | 불가 | `SuspendAllInterrupts`로 가능 |
| 멀티코어 | 불가 (같은 코어 전용) | 필수 (코어 간) | 자기 코어에만 영향 |
| 설정 | `OsResource`, `OsResourceProperty`, `OsResourceAccessingApplication` | `OsSpinlock`, `OsSpinlockSuccessor`, `OsSpinlockAccessingApplication`, `OsSpinlockLockMethod` | 별도 설정 없음(인터럽트 controller 설정은 OS) |
| timing lock budget | Resource lock budget | Spinlock lock budget(구현/설정) | Interrupt lock budget |

---

## 8. 체크 질문

1. Resource는 왜 busy-wait 없이 mutual exclusion을 보장하나?
2. ceiling priority와 system ceiling은 각각 어떻게 결정되나?
3. Task Low가 ceiling 3짜리 Resource를 점유했을 때 prio 2 Task Med와 prio 4 Task High는 각각 어떻게 되나?
4. Task가 Resource와 Spinlock을 섞어 중첩할 때 지켜야 할 순서는? 위반 시 반환값은?
5. Cat1 ISR이 Resource로 보호돼야 하는 데이터를 공유할 때 대안은?
6. `Resource`는 OS-Application 소유인가? 접근 권한은 어디에 설정하나?
7. Task가 Resource를 해제하지 않고 종료하면 OS는 무엇을 하나?
8. Resource 보유 시간이 Lock Budget을 넘으면 어떤 status로 어떤 hook이 불리나?
9. RTE Exclusive Area `OS_RESOURCE`와 Resource 설정은 어떻게 대응되나?

---

## 9. 관련 스펙 / 문서

- SWS OS **7.1** (Core OS, p36~39), **7.7.2** (Timing Protection, p64~69), **7.9.22** (RESOURCE occupation, p98)
- SWS OS **12.7** (RES_SCHEDULER migration, p270)
- SWS OS **8.4** API, **10.2.22** `OsResource`, **10.2.18/33** lock budget containers
- [`S1_Core_OS_Entities.md`](../01_Concept/S1_Core_OS_Entities.md) — Resource/Spinlock 속성·접근권한 모델
- [`S4_MultiCore_Core_and_Partition.md`](../01_Concept/S4_MultiCore_Core_and_Partition.md) §3.5 — Resource vs Spinlock, cross-core 규칙
- [`06_Diagrams/S1_Core_task_states.md`](../06_Diagrams/S1_Core_task_states.md) §4, [`S1_Core_interrupt_flow.md`](../06_Diagrams/S1_Core_interrupt_flow.md) §5
- [`Sx_연계_ExclusiveArea_SchM.md`](Sx_연계_ExclusiveArea_SchM.md) — SchM/RTE exclusive area → OS resource 매핑
- [`S3_Protection_TimingProtection.md`](S3_Protection_TimingProtection.md) — Lock Budget/E_OS_PROTECTION_LOCKED
- [SWS OS PDF](../../../SWS/OS_RTE/AUTOSAR_SWS_OS.pdf) · [OS 요구사항 요약 xlsx](../03_OS_Spec/AUTOSAR_SWS_OS_Summary.xlsx)
