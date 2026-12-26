# Alarm vs Schedule Table — 주기적 Task 활성화 선택 가이드

> 근거: SWS OS **7.1.2** (Alarm 제약), **7.3** (Schedule Tables, p40~46), **7.4** (Schedule Table Synchronization, p47~56), **8.4.9~8.4.19** (p142~154), **10.2.3~10.2.8** (`OsAlarm*`), **10.2.23~10.2.29** (`OsScheduleTable*`)
> 관련: [`S2_Timing_schedule_table.md`](../06_Diagrams/S2_Timing_schedule_table.md) · [`03_OS_Spec/README.md`](../03_OS_Spec/README.md) §3.3~4 · [`S1_Core_OSEK_vs_AUTOSAR_OS.md`](S1_Core_OSEK_vs_AUTOSAR_OS.md) · [`S3_Protection_TimingProtection.md`](S3_Protection_TimingProtection.md) · [`S6_API_OS_Generation_Consistency.md`](S6_API_OS_Generation_Consistency.md)

---

## 0. 한 줄 요약

> **둘 다 가능하지만 목적이 다르다.**
> **Task 하나를 일정 주기로 깨우는 단순한 경우 → Alarm**, **여러 Task/Event를 정해진 시간표(offset/phase)로 묶거나 시간표 전환·외부 시간 동기화가 필요하면 → Schedule Table**.

---

## 1. 핵심 차이 비교

| 항목 | Alarm | Schedule Table |
|---|---|---|
| 본질 | Counter가 특정 값에 도달했을 때 **action 수행** | 정적 **Expiry Point 집합**을 시간표대로 처리 |
| 주기 설정 | `SetRelAlarm(Alarm, increment, cycle)`의 **`cycle`** (0이면 single-shot) | `OsScheduleTableDuration` + **repeating** 설정 |
| 시간 기준 | 연결된 Counter 하나 | 연결된 Counter **정확히 하나** (`SWS_Os_00409`) |
| 다중 Task/Event | Task마다 Alarm을 각각 둠 (독립 주기/offset) | **하나의 Table에 여러 EP**를 두고 각 EP에서 task activation set + event setting set 수행 (`SWS_Os_00402`, `00403`) |
| 시작 Offset | `increment`(Rel) / `start`(Abs) | 각 EP의 `offset` + `Initial Offset` |
| 처리 순서 | 만료 시 해당 action | EP를 **offset 오름차순**으로 처리, EP에서 **task activation 먼저 → event setting 나중** (`SWS_Os_00002`, `00412`) |
| 시간표 전환 | 없음 | `NextScheduleTable(Cur, Next)`로 현재 Table 종료 후 다음 Table로 전환 |
| 동기화 | 없음 (연결 Counter 기준) | **Implicit Sync / Explicit Sync** (`SWS_Os_00429`~`00463`) |
| 상태 | 단순 시작/취소 (`SetRelAlarm`, `CancelAlarm`) | `STOPPED` / `RUNNING` / `NEXT` / `WAITING` / `RUNNING_AND_SYNCHRONOUS` |
| API | `SetRelAlarm`, `SetAbsAlarm`, `CancelAlarm`, `GetAlarm`, `GetAlarmBase` | `StartScheduleTableAbs/Rel/Synchron`, `StopScheduleTable`, `NextScheduleTable`, `SyncScheduleTable`, `SetScheduleTableAsync`, `GetScheduleTableStatus` |
| Autostart | `OsAlarmAutostart` (`SWS_Os_00476`) | `OsScheduleTableAutostart` — autostart Task/Alarm 다음에 시작 (`SWS_Os_00510`) |
| 설정 복잡도 | 낮음 | 높음 (EP/offset/duration/repeating/sync 고려) |
| 주요 제약 | `SetRelAlarm`의 increment=0 → `E_OS_VALUE` (`SWS_Os_00304`) · Alarm Callback은 **SC1 전용** (`SWS_Os_00242`) | Implicit sync는 Duration = `OsCounterMaxAllowedValue + 1` (`SWS_Os_00429`) · Implicit에 `StartScheduleTableRel` 불가 (`SWS_Os_00430`, `00452`) · Explicit sync는 sync counter modulus와 duration 일치 (`SWS_Os_00462`) |
| 동시 실행 | Alarm 여러 개 독립 동작 | Schedule Table 여러 개 동시 처리 가능 (`SWS_Os_00007`) |
| Cross-core API | 다른 코어 Alarm에 대해 `SetRelAlarm`, `SetAbsAlarm`, `CancelAlarm`, `GetAlarm`, `GetAlarmBase` 가능 (`SWS_Os_00636`~`00640`) | 다른 코어 Schedule Table에 대해 `StartScheduleTableAbs/Rel`, `StopScheduleTable`, `NextScheduleTable`, `GetScheduleTableStatus` 가능 (`SWS_Os_00644`~`00647`) |

---

### 1.1 공통 주의 — `E_OS_LIMIT`은 두 방식 모두에서 발생

- `E_OS_LIMIT`은 **Task activation 한도 초과**(대상 Task가 아직 RUNNING이거나 queued activation 수가 `OsTaskActivation` 한도에 도달) 시 발생한다.
- **Alarm/Schedule Table의 Expiry Point가 Task를 activation할 때도 동일한 activation 검사가 적용**된다. Schedule Table이 activation 한도를 우회하지 않는다.

| 상황 | 호출자가 받는 반환값 | 만료 시점(비동기) activation 실패 시 |
|---|---|---|
| Task 코드에서 직접 `ActivateTask(Task)` | `E_OS_LIMIT` 직접 반환 | — |
| `SetRelAlarm` / `SetAbsAlarm` | 설정 성공 시 `E_OK` | 만료 action의 activation 한도 초과 → ErrorHook(`E_OS_LIMIT`) |
| `StartScheduleTableAbs/Rel/Synchron` 등 | `E_OK`, `E_OS_ID`, `E_OS_VALUE`, `E_OS_STATE` 등 (API 반환값에 `E_OS_LIMIT` 없음) | 이후 tick의 Expiry Point 처리 중 한도 초과 → ErrorHook(`E_OS_LIMIT`) · 해당 activation 무시 |
| `IncrementCounter()`가 Alarm action 유발 | action이 `E_OS_LIMIT`으로 실패해도 서비스는 `E_OK` 반환 (`SWS_Os_00321`), ErrorHook 호출 | — |

- 요점: Schedule Table API가 `E_OS_LIMIT`을 반환하지 않는 것은 **시작 시점에는 Expiry Point에서 일어날 activation 결과를 알 수 없기 때문**이며, 오류가 없다는 뜻이 아니다. 오류는 **ErrorHook(system → app)** 으로 보고된다.
- 대응: 주기 ≥ WCET + 선점/지연을 고려, 필요 시 `OsTaskActivation` 조정, non-trusted는 Timing Protection(Execution Budget)으로 과실행 감지, `ErrorHook(E_OS_LIMIT)` 로깅/복구 정책 수립.
- 참고: [`S3_Protection_TimingProtection.md`](S3_Protection_TimingProtection.md) · [`S3_Protection_ServiceProtection_ErrorHandling.md`](S3_Protection_ServiceProtection_ErrorHandling.md) §3

---

## 2. Alarm — Counter 만료 시 action

- **action 종류** (`OsAlarmAction` 하위): `OsAlarmActivateTask`, `OsAlarmSetEvent`, `OsAlarmCallback`, `OsAlarmIncrementCounter`.
- 주기 Task 활성화 예:

```text
Counter (1ms tick)
  └ OsAlarm_10ms
       ├ action   : OsAlarmActivateTask → Task_10ms
       ├ increment: 첫 만료까지 지연 (예: 10 ticks)
       ├ cycle    : 10 ticks (0이면 single-shot)
       └ autostart: 선택
```

- **장점**: 설정·이해가 단순. Task별로 독립적인 주기/위상을 주기 쉬움. 단발성 지연 실행에도 그대로 사용.
- **단점/주의**:
  - 여러 Task의 시간표를 한 덩어리로 관리하거나 시간표를 통째로 전환하는 기능은 없다.
  - Explicit/Implicit synchronization 같은 외부 시간 기준 보정 기능이 없다.
  - Task가 주기 안에 끝나지 않으면 activation 요청이 누적/거부될 수 있다 → **두 방식 모두 `E_OS_LIMIT` 가능(§1.1)**. 실행 시간·우선순위·Timing Protection(Execution Budget)을 함께 검토. → [`S3_Protection_TimingProtection.md`](S3_Protection_TimingProtection.md)
  - `SetRelAlarm`의 `increment == 0` → `E_OS_VALUE` (`SWS_Os_00304`).
  - **Alarm Callback은 SC1 전용** (`SWS_Os_00242`) — SC2~4에서 설정하면 일관성 검사 Error (`SWS_Os_00461`).

---

## 3. Schedule Table — 정적 시간표

- **구성**: Expiry Point(offset + task activation set + event setting set)의 집합 + `Duration` + `Initial Offset` + `Final Delay`.
- 주기 Task 활성화 예:

```text
Counter (1ms tick)
  └ OsScheduleTable_Main (duration = 100 ticks, repeating)
       EP 0        → Task_10ms
       EP 10       → Task_10ms, Task_20ms
       EP 20       → Task_10ms
       ...
       EP 50       → Task_50ms
       Final Delay : 마지막 EP ~ logical end
```

- **장점**:
  - 여러 Task/Event를 **하나의 시간표에서 offset/phase까지 정적으로 배치** → 시간 결정성↑
  - `NextScheduleTable`로 모드/상황별 시간표 전환
  - Implicit / Explicit synchronization으로 시간 기준에 맞춤 (특히 explicit sync는 sync counter 값으로 deviation을 계산해 adjustable EP를 shorten/lengthen)
- **단점/주의**:
  - Task activation 한도 초과 시 **`E_OS_LIMIT` → ErrorHook** (§1.1). Schedule Table 고유의 예외가 아니다.
  - 단순 주기 Task 하나만 필요할 때는 설정 복잡도가 불필요하게 커진다.
  - **Implicit sync**: Duration = `OsCounterMaxAllowedValue + 1` 필수, `StartScheduleTableRel` 불가, `StartScheduleTableAbs`만 허용.
  - **Explicit sync**: `StartScheduleTableSynchron` → `WAITING` → `SyncScheduleTable(Value)` → deviation/precision 비교, Duration ≤ drive counter modulus 및 = sync counter modulus, drive/sync counter tick resolution 동일.
  - EP는 최소 1개, 각 EP는 task activation 또는 event setting을 최소 1개 포함. Initial Offset/Delay 범위 등 제약이 많다. → [`S2_Timing_schedule_table.md`](../06_Diagrams/S2_Timing_schedule_table.md), SWS OS 7.3~7.4·8.4.9~8.4.16
  - Schedule Table은 반드시 하나의 Counter에만 연결된다 (`SWS_Os_00409`).

---

## 4. 선택 가이드

| 상황 | 추천 |
|---|---|
| 10ms Task 하나만 주기적으로 활성화 | **Alarm** (Counter + `OsAlarmActivateTask`, cycle = 주기) |
| 10ms / 25ms / 100ms Task 여러 개가 각자 독립 주기로 실행 | **Alarm 여러 개** (주기/offset을 각각 관리) |
| 10ms·20ms·50ms Task들을 100ms 주기 안에서 offset까지 정적으로 배치 | **Schedule Table** (다중 EP에 task activation 배치) |
| 모드 전환 시 시간표를 통째로 바꾸고 싶음 | **Schedule Table** + `NextScheduleTable` |
| 통신 버스/global time 기준에 주기를 맞추거나 보정해야 함 | **Schedule Table (Explicit Sync)** |
| 단발성 지연 실행 | Alarm(single-shot) 또는 Schedule Table(single-shot) |
| 시간표가 간단하고 Task 수가 적음 | **Alarm**부터 시작해서 복잡해지면 Schedule Table로 전환 검토 |

### 실무적 판단 기준

1. **시간표(여러 Task 간 phase/offset 관계)가 핵심 설계 요소인가?** → Schedule Table
2. **Task별 독립 주기/지연만 필요하고 서로 묶을 이유가 없는가?** → Alarm
3. **외부 시간 기준(sync counter)과의 보정이 필요한가?** → Schedule Table (Explicit Sync)
4. **모드에 따라 다른 스케줄로 통째로 바꿔야 하는가?** → Schedule Table + `NextScheduleTable`
5. **Task 오버런/activation 누적 위험은 없는가?** → 두 방식 모두 동일하게 검토 (실행 시간, 우선순위, Timing Protection)

---

## 5. RTE와의 관계

- SWC Runnable의 주기 실행은 SWC/RTE 관점에서 `RTEEvent`(TimingEvent) → Task 매핑(`RteEventToTaskMapping`)으로 표현된다.
- 실제 **주기적 Task activation**은 OS 설정(Alarm 또는 Schedule Table)이 담당한다.
- RTE는 CPU/OS 설정에 따라 OS Alarm 또는 Schedule Table을 사용한다. 어느 쪽을 쓸지는 OS 설정/통합 설계에서 결정한다.
- 관련: [`Sx_연계_OSAL_RTE_Interaction.md`](Sx_연계_OSAL_RTE_Interaction.md), [`Sx_연계_RTE_Companion.md`](../04_Related_Modules/Sx_연계_RTE_Companion.md)

---

## 6. 체크 질문

1. Task 하나를 주기적으로 활성화할 때 가장 단순한 OS 메커니즘은?
2. Alarm의 `cycle`이 0이면 어떤 동작인가?
3. Schedule Table의 Expiry Point 하나에 담길 수 있는 것은?
4. Schedule Table은 Counter를 몇 개까지 연결할 수 있나?
5. Implicit sync와 Explicit sync의 Duration 조건은 각각?
6. Implicit sync Schedule Table에 `StartScheduleTableRel`을 호출하면?
7. 여러 Task의 offset을 하나의 시간표로 묶고 모드에 따라 전환하려면?
8. Schedule Table로 주기 Task를 활성화할 때 `NextScheduleTable`은 어떤 역할인가?
9. Alarm Callback은 어느 Scalability Class에서만 허용되나?
10. Task가 주기 안에 끝나지 않을 때 두 방식 모두에서 검토해야 할 것은?
11. Schedule Table API가 `E_OS_LIMIT`을 반환하지 않는 이유와, 실제 activation 한도 초과가 보고되는 경로는?
12. `IncrementCounter()`가 Alarm action을 유발했는데 action이 `E_OS_LIMIT`으로 실패하면 `IncrementCounter()`의 반환값은?

---

## 7. 관련 스펙 / 문서

- SWS OS **7.1.2** (OSEK 제한 — Alarm 관련), **7.3** (Schedule Tables, p40~46), **7.4** (Synchronization, p47~56)
- SWS OS **8.4.9~8.4.16** (ScheduleTable API, p142~152), **8.4.17~8.4.19** (Counter API — `SWS_Os_00321`: Alarm action 실패 시 ErrorHook 호출, `IncrementCounter()`는 `E_OK`)
- SWS OS **10.2.3~10.2.8** (`OsAlarm*`), **10.2.23~10.2.29** (`OsScheduleTable*`), **11.2** (일관성 검사)
- [`06_Diagrams/S2_Timing_schedule_table.md`](../06_Diagrams/S2_Timing_schedule_table.md) · [`03_OS_Spec/README.md`](../03_OS_Spec/README.md) §3.3~4
- [`S1_Core_OSEK_vs_AUTOSAR_OS.md`](S1_Core_OSEK_vs_AUTOSAR_OS.md) · [`S3_Protection_TimingProtection.md`](S3_Protection_TimingProtection.md) · [`S6_API_OS_Generation_Consistency.md`](S6_API_OS_Generation_Consistency.md)
- [SWS OS PDF](../../../SWS/OS_RTE/AUTOSAR_SWS_OS.pdf) · [OS 요구사항 요약 xlsx](../03_OS_Spec/AUTOSAR_SWS_OS_Summary.xlsx)
