# Exclusive Area — OS ↔ SchM(BSW Scheduler) 관계 정리

> 대상 문서: AUTOSAR CP R4.4 `AUTOSAR_SWS_RTE.pdf` (Doc ID 084), `AUTOSAR_SWS_OS.pdf`
> 관련 정리: [Sx_연계_RTE_Companion.md](../04_Related_Modules/Sx_연계_RTE_Companion.md) §2~3 · [OS 개념 요약](../01_Concept/README.md) §4.6 · [RTE 스펙 요약](../../RTE/03_RTE_Spec/README.md) §9.2

---

## 0. 한 줄 요약

> **Exclusive Area는 OS의 객체가 아니라 RTE/BSW가 정의하는 "보호 구간" 추상화**이고,
> **그 구간을 실제로 보호하는 primitive(Resource / Spinlock / Interrupt suspend)는 OS가 제공**한다.
> **SchM(BSW Scheduler)** 은 BSW 모듈 쪽 Exclusive Area용 API(`SchM_Enter/Exit`)를 RTE Generator가 생성하는 계층이라서,
> **SchM 본문이 OS 서비스 호출로 채워지는 관계**다.

```text
BSW 개발자                  Integrator                        OS 설정
BswInternalBehavior         RteExclusiveAreaImplementation    OsResource / OsSpinlock
  └ ExclusiveArea 선언  →     └ RteExclusiveAreaImplMechanism → (ceiling, lock method, successor)
  └ canEnterExclusiveArea
        │
        ▼
RTE Generator (SchM)  ── 생성 ──▶  SchM_Enter_<bsnp>_<name>() / SchM_Exit_<bsnp>_<name>()
                                      └ 본문: SuspendAllInterrupts / GetResource / GetSpinlock ...
```

- OS는 "Exclusive Area"라는 이름 자체를 모른다. OS가 아는 것은 `OsResource`, `OsSpinlock`, 인터럽트 suspend 서비스뿐이다.
- SchM은 OS를 대체하는 별도 스케줄러가 아니라, **RTE Generator가 BSW 모듈을 OS 문맥에 통합하면서 생성하는 얇은 보호/통합 계층**이다.

---

## 1. 누가 무엇을 담당하나

| 주체 | 담당 | 설정/산출물 |
|---|---|---|
| **BSW 개발자** | `BswInternalBehavior`에 `ExclusiveArea` 선언, `BswModuleEntity`에 `canEnterExclusiveArea` 연결, 코드에서 `SchM_Enter/Exit` 호출 | BSWMD (BSW Module Description) |
| **SWC 개발자** | `SwcInternalBehavior`에 `ExclusiveArea` 선언, `RunnableEntity`에 `canEnterExclusiveArea` / `runsInsideExclusiveArea` 연결 | SWC description |
| **Integrator** | Exclusive Area마다 구현 메커니즘(`RteExclusiveAreaImplMechanism`) 선택, `OS_RESOURCE`/`OS_SPINLOCK`이면 `OsResource`/`OsSpinlock` 참조 지정 | RTE ECU config (`RteExclusiveAreaImplementation` 컨테이너) |
| **RTE Generator (SchM)** | `SchM_Enter/Exit` 함수 본문 생성 (SWC 쪽은 `Rte_Enter/Exit`) | `SchM_<bsnp>.c/h` |
| **OS** | `GetResource/ReleaseResource`, `GetSpinlock/ReleaseSpinlock`, `SuspendAllInterrupts/ResumeAllInterrupts`, `SuspendOSInterrupts/ResumeOSInterrupts` 제공 및 검증 | `OsResource`, `OsSpinlock`, Task/ISR 우선순위·자원 설정 |

### API 이름 규칙

| 구분 | API | 스펙 |
|---|---|---|
| SWC | `Rte_Enter_[<re>_]<name>()` / `Rte_Exit_[<re>_]<name>()` | SWS_Rte_01120, SWS_Rte_01123, SWS_Rte_01307 |
| BSW (SchM) | `SchM_Enter_<bsnp>[_<vi>_<ai>]_[<me>_]<name>()` / `SchM_Exit_...()` | SWS_Rte_07250, SWS_Rte_07253, SWS_Rte_07251 |

- 예: `SchM_Enter_WdgM_AliveSupervision()` — `<bsnp>`=WdgM, `<name>`=AliveSupervision
- `<me>_`(BswModuleEntity 이름)는 `BswExclusiveAreaPolicy.apiPrinciple`이 `"perExecutable"`일 때 붙는다. 마찬가지로 SWC 쪽 `Rte_*`는 `SwcExclusiveAreaPolicy.apiPrinciple`이 `"perExecutable"`일 때 `<re>_`가 붙는다.
- **`canEnterExclusiveArea`**: 모듈 코드가 `SchM_Enter/Exit`를 명시적으로 호출하는 방식.
- **`runsInsideExclusiveArea`**: 코드 호출 없이 RTE가 함수(Entity) 앞뒤에 Enter/Exit를 자동 삽입하는 방식.
  - BSW에서는 `BswSchedulableEntity`만 `runsInsideExclusiveArea`를 쓸 수 있다 (아니면 RTE generator가 설정 거부, **SWS_Rte_07524**).
  - 해당 Runnable에 WaitPoint가 있으면 설정 거부 (**SWS_Rte_07005**).

---

## 2. 핵심 연결 고리: `RteExclusiveAreaImplMechanism`

Exclusive Area의 실체는 이 파라미터가 결정한다 (SWS RTE **4.2.5.5**, p161~165).

| 값 | 실제 OS 동작 | 보호 범위 / 특징 | 스펙 |
|---|---|---|---|
| `ALL_INTERRUPT_BLOCKING` | `SuspendAllInterrupts` / `ResumeAllInterrupts` | 같은 코어의 **모든 인터럽트(Cat1 포함)** 차단. Cat1 ISR 문맥에서도 사용 가능. 짧은 구간에 적합. 우선순위 높은 코드·타이밍 보호 타이머까지 막을 수 있음 | SWS_Rte_03504 |
| `OS_INTERRUPT_BLOCKING` | `SuspendOSInterrupts` / `ResumeOSInterrupts` | **Cat2 ISR만** 차단(Cat1은 못 막음). 영향 범위는 작지만 Cat1 ISR과의 경합은 보호 못 함 | SWS_Rte_05164 |
| `OS_RESOURCE` | `GetResource` / `ReleaseResource` | OSEK **Priority Ceiling Protocol**. 같은 코어 내 Task/Cat2 ISR 간 보호. 높은 우선순위 선점을 최소화, busy-wait 없음. Cat1 ISR에서는 OS 서비스라 호출 불가 | SWS_Rte_03595 |
| `OS_SPINLOCK` | `GetSpinlock` / `ReleaseSpinlock` | **코어 간** 상호배제(busy-wait). 멀티코어/파티션 경계에서 사용 | SWS_Rte_08419 |
| `NONE` | 빈 구현 (함수/매크로) | 동시 접근 가능성이 없는 경우(같은 Task 내 순차 실행 등)만 | SWS_Rte_03999 |

> 참고: `OS_RESOURCE`/`OS_SPINLOCK`을 선택하면 ECU config에서 각각 `OsResource` / `OsSpinlock`을 참조해야 한다
> (예: `RteExclusiveAreaOsResourceRef`, `RteExclusiveAreaOsSpinlockRef`). `RTE_PLUGIN` 같은 플러그인 구현은 스펙/도구 버전에 따라 언급된다.

### 왜 BSW에서도 같은 메커니즘을 쓰나

- RTE는 SWC의 Exclusive Area에 대해 **"같은 Exclusive Area로 표시된 접근끼리 데이터 일관성을 보장"** 하고 API를 제공해야 한다 (SWS_Rte_03500, SWS_Rte_03515).
- BSW Scheduler(SchM)도 **"같은 Exclusive Area로 표시된 BswModuleEntity의 접근끼리 데이터 일관성을 보장"** 하고 API를 제공해야 한다 (SWS_Rte_07522, SWS_Rte_07523).
- 두 요구를 만족시키는 구현 수단이 OS primitive이므로, SWC(`Rte_Enter/Exit`)와 BSW(`SchM_Enter/Exit`)가 **동일한 `RteExclusiveAreaImplMechanism` 값 집합**으로 설정된다.

---

## 3. 생성 코드 느낌 (개념 예시)

```c
/* ALL_INTERRUPT_BLOCKING 선택 시 */
void SchM_Enter_WdgM_AliveSupervision(void) { SuspendAllInterrupts(); }
void SchM_Exit_WdgM_AliveSupervision(void)  { ResumeAllInterrupts(); }

/* OS_RESOURCE 선택 시 (OsResource는 OS 설정에 존재) */
void SchM_Enter_WdgM_AliveSupervision(void) {
    (void)GetResource(OsResource_WdgM_AliveSupervision);
}
void SchM_Exit_WdgM_AliveSupervision(void) {
    (void)ReleaseResource(OsResource_WdgM_AliveSupervision);
}

/* OS_SPINLOCK 선택 시 */
void SchM_Enter_... (void) { (void)GetSpinlock(OsSpinlock_...); }
void SchM_Exit_...  (void) { (void)ReleaseSpinlock(OsSpinlock_...); }
```

> 실제 함수 시그니처·에러 처리·오브젝트 이름은 설정(`apiPrinciple`, vendorApiInfix 등)과 생성 도구에 따라 달라진다.

사용 예 (WdgM):

```c
SchM_Enter_WdgM_AliveSupervision();
/* AliveSupervision 관련 데이터 조작 */
SchM_Exit_WdgM_AliveSupervision();
```

---

## 4. OS 규칙이 SchM 사용에 거는 제약

| 제약 | 내용 | 근거 |
|---|---|---|
| **중첩 순서** | 서로 다른 Exclusive Area는 중첩 가능하지만 **LIFO(역순)로 Exit**해야 한다. OS Resource/Spinlock도 strict LIFO라서 순서가 틀리면 `ReleaseResource`가 `E_OS_NOFUNC` 반환 | SWS_Rte_07252, SWS_Rte_01122, SWS_Os_00801 |
| **같은 Area 재진입 금지** | 같은 Exclusive Area를 중첩하면 DET `RTE_E_DET_ILLEGAL_NESTED_EXCLUSIVE_AREA` | SWS_Rte_07675 |
| **대기(blocking) 불가** | Exclusive Area 안에서는 blocking RTE API가 `RTE_E_IN_EXCLUSIVE_AREA` 반환. SchM에는 blocking API 자체가 없다(`SCHM_E_IN_EXCLUSIVE_AREA`는 RTE와 값 135만 맞춘 예약 값) | SWS_Rte_02739, SWS_Rte_02747 |
| **호출 문맥** | `SchM_Enter/Exit`는 Task, **Cat1 ISR**, Cat2 ISR에서 호출 가능. OS 초기화 후~SchM 초기화 전에도 허용 | SWS_Rte_07579, SWS_Rte_07578 |
| **Cat1과 조합 제약** | Cat1 ISR은 OS 서비스를 거치지 않으므로 `OS_RESOURCE`/`OS_SPINLOCK`을 쓸 수 없다. Cat1이 접근하는 Area는 `ALL_INTERRUPT_BLOCKING` 계열이어야 한다 | SWS OS Cat1 규칙 + SWS_Rte_07579 |
| **멀티코어** | `OS_RESOURCE`는 같은 코어 전용. 코어를 넘으면 `OS_SPINLOCK`. 스핀락이 같은 코어 내 Task/ISR에 할당되면 OS가 오류로 잡는다 | SWS_Os_00658, SWS_Os_00659 |
| **스핀락 보유 중 제약** | `WaitEvent`/`Schedule`/`TerminateTask` 호출 시 `E_OS_SPINLOCK`. 교착 회피용 `OsSpinlockSuccessor` 순서 설정 필요 | SWS_Os_00622, SWS_Os_00624, SWS_Os_00660 |
| **인터럽트 차단 범위** | `SuspendAllInterrupts`/`SuspendOSInterrupts`는 호출한 **코어에만** 영향 | SWS_Os_00592, SWS_Os_00594 |
| **Timing Protection** | Resource/Spinlock 보유 시간은 Lock Budget(`OsTaskResourceLockBudget`) 검사 대상 → Exclusive Area가 길면 `E_OS_PROTECTION_LOCKED`로 이어질 수 있음 | SWS_Os_00033 |
| **종료 시 자동 해제** | Task/ISR이 중간에 종료되면(서비스 보호) OS가 보유 Resource/Spinlock을 자동 해제 | SWS_Os_00070, SWS_Os_00369, SWS_Os_00613 |

---

## 5. Integrator 선택 가이드

| 상황 | 권장 메커니즘 |
|---|---|
| 같은 코어 Task ↔ Task/Cat2 ISR, 구간이 어느 정도 길거나 고우선순위 blocking을 줄여야 함 | `OS_RESOURCE` |
| Cat1 ISR과 공유해야 함 / 매우 짧은 구간 | `ALL_INTERRUPT_BLOCKING` |
| Cat1은 보호 대상이 아니고 Cat2만 막으면 됨 | `OS_INTERRUPT_BLOCKING` |
| 다른 코어·파티션과 공유 | `OS_SPINLOCK` |
| 동시 접근 가능성 없음(같은 Task 내 직렬 실행 등) | `NONE` |

> `ALL_INTERRUPT_BLOCKING`을 남용하면 시스템 전체 인터럽트 지연/타이밍 모니터링에 영향이 크므로,
> 가능하면 `OS_RESOURCE`로 우선순위 기반 보호를 하고, 정말 짧은 구간이나 Cat1 공유 시에만 인터럽트 차단을 고른다.

---

## 6. 체크 질문

1. Exclusive Area는 OS 객체인가, RTE/BSW 개념인가?
2. `SchM_Enter/Exit`와 `Rte_Enter/Exit`는 각각 어느 개발자가 선언/호출하고, 누가 본문을 생성하나?
3. `RteExclusiveAreaImplMechanism` 5가지 값은 각각 어떤 OS 서비스로 구현되나?
4. `canEnterExclusiveArea`와 `runsInsideExclusiveArea`의 차이는?
5. Cat1 ISR이 사용하는 Exclusive Area에 `OS_RESOURCE`를 고르면 왜 안 되나?
6. 멀티코어에서 `OS_RESOURCE` 대신 `OS_SPINLOCK`을 써야 하는 이유는?
7. Exclusive Area를 LIFO로 Exit해야 하는 이유와, 위반 시 OS/RTE 반환값은?
8. `SchM_Enter/Exit`가 Task, Cat1, Cat2 문맥에서 모두 호출 가능하다는 요구(SWS_Rte_07579)가 메커니즘 선택에 주는 제약은?

---

## 7. 관련 스펙 위치

| 주제 | 문서 / 위치 |
|---|---|
| Exclusive Areas 개요·메커니즘 | SWS RTE **4.2.5.5** (p161~165) |
| DET 오류 (`RTE_E_DET_ILLEGAL_NESTED_EXCLUSIVE_AREA`, `0x05`) | SWS RTE **4.8.2** |
| `Rte_Enter/Exit` API | SWS RTE **5.6.28~5.6.30** |
| `SchM_Enter/Exit` API | SWS RTE **6.5.1~6.5.2** (p714~716) |
| `SCHM_E_IN_EXCLUSIVE_AREA` | SWS RTE **6.4.1** |
| BSW ExclusiveArea 설정 | SWS RTE **8.9.2.1** (p933) |
| Resource (priority ceiling) / Spinlock / Interrupt suspend / SuspendOSInterrupts | SWS OS Ch7~8 (Resource, Spinlock, Interrupt Handling) |

### 로컬 문서

- [Sx_연계_RTE_Companion.md](../04_Related_Modules/Sx_연계_RTE_Companion.md) — OS↔RTE/SchM 연결점, SchM 요약
- [OS 개념 요약 §4.6](../01_Concept/README.md) — BSW Scheduler critical section과 OS Resource/Interrupt 선택
- [S1_Core_OS_Entities.md](../01_Concept/S1_Core_OS_Entities.md) — Resource / Spinlock / Task / ISR 엔티티 정의
- [RTE 스펙 요약 §9.2](../../RTE/03_RTE_Spec/README.md) — SchM API 목록
- [SWS RTE PDF](../../../SWS/OS_RTE/AUTOSAR_SWS_RTE.pdf) · [SWS OS PDF](../../../SWS/OS_RTE/AUTOSAR_SWS_OS.pdf)
- [RTE 요구사항/설정 요약 xlsx](../../RTE/03_RTE_Spec/AUTOSAR_SWS_RTE_Summary.xlsx)
