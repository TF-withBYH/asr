# 03_WdgM_Spec — SWS WdgM 읽기 지도

> 원본: [`AUTOSAR_SWS_WatchdogManager.pdf`](AUTOSAR_SWS_WatchdogManager.pdf) (R4.4, 125p)
> 요구사항/설정 요약: [`AUTOSAR_SWS_WatchdogManager_Summary.xlsx`](AUTOSAR_SWS_WatchdogManager_Summary.xlsx)
> 문서 ID 080

---

## 1. 챕터 지도

| 장 | 페이지 | 내용 | 우선순위 |
|---|---|---|---|
| 1 | p10~13 | 개요: SE/CP, 감시 상호작용, watchdog, error handling | ★★★ |
| 5 | p19~20 | 의존성 (WdgIf, Dem, OS, Mcu, BswM) | ★★ |
| 6 | p21~28 | 요구사항 추적성 | ★ |
| **7.1.1** | **p29~31** | **Overview / local status 개요** | ★★★ |
| 7.1.2 | p31 | Core configurable parameters (SE) | ★★ |
| **7.1.3** | **p31~35** | **Local Supervision Status 상태 머신** | ★★★ |
| **7.1.4** | **p35~39** | **Global Supervision Status 상태 머신** | ★★★ |
| **7.1.5** | **p39~42** | **Alive Supervision (설정 + 알고리즘)** | ★★★ |
| **7.1.6** | **p42~46** | **Deadline Supervision** | ★★★ |
| **7.1.7** | **p46~52** | **Logical Supervision (internal/external graph)** | ★★★ |
| 7.2 | p52~53 | Error handling / failure recovery | ★★★ |
| 7.3 | p54~56 | Watchdog handling / trigger condition | ★★★ |
| 7.4 | p56~58 | Switching modes / sleep | ★★ |
| 7.5 | p58~64 | Configuration (mode-independent/dependent) | ★★★ |
| 7.6 | p64~65 | Error classification | ★ |
| 8 | p66~96 | API / service interface | ★★★ |
| 9 | p97 | Sequence diagram (initialization) | ★ |
| 10 | p98~120 | Configuration containers | ★★ |
| 11 | p121~124 | Annex A: Alive Supervision algorithm 예제 | ★★★ |

---

## 2. 먼저 읽을 순서

```
1 → 7.1.1 → 7.1.2
  → 7.1.5 Alive + Annex A
  → 7.1.6 Deadline
  → 7.1.7 Logical
  → 7.1.3 Local Status
  → 7.1.4 Global Status
  → 7.2 Error handling
  → 7.3 Watchdog handling
  → 7.4 Mode switching
  → 8 API
  → 10 Configuration
```

> 상태 머신(7.1.3/7.1.4)을 알고리즘보다 **나중에** 읽으면,
> "왜 FAILED/EXPIRED/STOPPED로 가는가"가 자연스럽게 연결됩니다.

---

## 3. 감시 3종 요약

| 감시 | 무엇을 보나 | 계산 시점 | 핵심 파라미터 | tolerance |
|---|---|---|---|---|
| **Alive** | reference cycle 안의 CP 도달 **횟수** | `WdgM_MainFunction` | `WdgMExpectedAliveIndications`, `WdgMMinMargin`, `WdgMMaxMargin`, `WdgMSupervisionReferenceCycle` | `WdgMFailedAliveSupervisionRefCycleTol` |
| **Deadline** | start CP → end CP **경과 시간** | `WdgM_CheckpointReached` | `WdgMDeadlineMin`, `WdgMDeadlineMax`, `WdgMDeadlineStartRef`, `WdgMDeadlineStopRef` | 없음 |
| **Logical** | CP 도달 **순서** (graph) | `WdgM_CheckpointReached` | `WdgMInternalTransition`, `WdgMExternalTransition`, initial/final CP | 없음 |

### Alive 계산

```
허용 범위 = EAI - MinMargin  ~  EAI + MaxMargin
reference cycle = WdgMSupervisionReferenceCycle × supervision cycle
```

- `WdgM_CheckpointReached()`가 alive counter를 증가시킨다.
- `WdgM_MainFunction()`이 reference cycle마다 counter를 검사한다.
- 실패가 `WdgMFailedAliveSupervisionRefCycleTol`을 넘으면 `EXPIRED`로 간다.

### Deadline 계산

- start CP 도달 시 timestamp 기록 (OS tick).
- end CP 도달 시 `now - timestamp`가 `[Min, Max]` 안인지 검사.
- start/end CP가 active mode에 없으면 검사하지 않는다.

### Logical 계산

- graph의 **Activity Flag**로 시작 여부를 관리한다.
- Activity Flag=false: 도달한 CP가 initial CP이면 correct, 아니면 incorrect.
- Activity Flag=true: 도달한 CP가 현재 CP의 successor이면 correct, 아니면 incorrect.
- final CP 도달 시 Activity Flag=false.
- Internal Graph: 같은 SE 안, **mode-independent**.
- External Graph: 여러 SE에 걸침, **mode-dependent**.

---

## 4. 상태 머신

### 4.1 Local Supervision Status (SE별)

| 상태 | 의미 |
|---|---|
| `WDGM_LOCAL_STATUS_OK` | 모든 감시 결과 correct |
| `WDGM_LOCAL_STATUS_FAILED` | Alive 감시 실패했지만 tolerance 남음 (회복 가능) |
| `WDGM_LOCAL_STATUS_EXPIRED` | Deadline/Logical 실패, 또는 Alive tolerance 초과 |
| `WDGM_LOCAL_STATUS_DEACTIVATED` | 현재 mode에서 감시 비활성 |

주요 전이:
- `OK → FAILED`: Alive incorrect + tolerance > 0
- `OK → EXPIRED`: Alive incorrect + tolerance = 0, 또는 Deadline/Logical incorrect
- `FAILED → OK`: Alive correct + tolerance counter가 1
- `FAILED → EXPIRED`: tolerance 초과, 또는 Deadline/Logical incorrect
- `* → DEACTIVATED`: mode에서 SE deactivated
- `DEACTIVATED → OK`: mode에서 SE activated

### 4.2 Global Supervision Status (ECU 전체)

| 상태 | 의미 |
|---|---|
| `WDGM_GLOBAL_STATUS_OK` | 모든 SE가 OK/DEACTIVATED |
| `WDGM_GLOBAL_STATUS_FAILED` | 하나 이상 FAILED, EXPIRED 없음 |
| `WDGM_GLOBAL_STATUS_EXPIRED` | 하나 이상 EXPIRED, `WdgMExpiredSupervisionCycleTol` 남음 |
| `WDGM_GLOBAL_STATUS_STOPPED` | trigger 중단. watchdog reset 예정 |
| `WDGM_GLOBAL_STATUS_DEACTIVATED` | WdgM de-init 상태 |

주요 전이:
- `OK → FAILED`: local FAILED 존재, EXPIRED 없음
- `OK → EXPIRED`: local EXPIRED 존재 + `WdgMExpiredSupervisionCycleTol` > 0
- `OK → STOPPED`: local EXPIRED 존재 + tolerance = 0
- `FAILED → OK`: 모든 SE가 OK/DEACTIVATED
- `EXPIRED → STOPPED`: expired cycle counter > tolerance
- `STOPPED`는 유지된다.

---

## 5. API 지도

| API | 역할 | 페이지 |
|---|---|---|
| `WdgM_Init(const WdgM_ConfigType*)` | 초기화, initial mode 적용 | p67~68 |
| `WdgM_DeInit()` | de-init + watchdog trigger 조건 갱신 | p68~69 |
| `WdgM_GetVersionInfo()` | 버전 | p69~70 |
| `WdgM_SetMode(Mode)` | WdgM mode 전환 | p70~71 |
| `WdgM_GetMode(&Mode)` | 현재 mode 조회 | p71~72 |
| `WdgM_CheckpointReached(SEID, CPID)` | CP 도달 보고 (Alive counter, Deadline, Logical) | p72~74 |
| `WdgM_GetLocalStatus(SEID, &Status)` | SE local status 조회 | p74~75 |
| `WdgM_GetGlobalStatus(&Status)` | global status 조회 | p75~76 |
| `WdgM_PerformReset()` | watchdog reset 유발 | p76~77 |
| `WdgM_GetFirstExpiredSEID(&SEID)` | 처음 expired된 SEID 조회 | p77~78 |
| `WdgM_MainFunction()` | Alive 검사 + local/global status + trigger | p78~79 |

---

## 6. 설정 컨테이너 지도 (Ch10)

| 컨테이너 | 페이지 | 역할 |
|---|---|---|
| `WdgM` | p99 | 모듈 루트 |
| `WdgMGeneral` | p99~101 | DevErrorDetect, immediate reset, DEM report, watchdog container |
| `WdgMSupervisedEntity` | p102~104 | SE ID, partition ref, OS counter, checkpoint |
| `WdgMCheckpoint` | p104~105 | checkpoint ID |
| `WdgMInternalTransition` | p105~106 | internal graph transition |
| `WdgMWatchdog` | p106~107 | watchdog instance, WdgIf device ref |
| `WdgMConfigSet` | p107~108 | initial mode, mode 묶음, DEM refs |
| `WdgMDemEventParameterRefs` | p108~109 | `WDGM_E_SET_MODE`, `WDGM_E_SUPERVISION` |
| `WdgMMode` | p109~111 | supervision cycle, expired tolerance, mode별 감시 |
| `WdgMAliveSupervision` | p111~113 | EAI, margins, reference cycle, CP ref |
| `WdgMDeadlineSupervision` | p113~115 | start/stop CP ref, min/max |
| `WdgMExternalLogicalSupervision` | p115~116 | external graph |
| `WdgMExternalTransition` | p116~117 | external transition |
| `WdgMTrigger` | p117~119 | watchdog device ref, trigger condition |
| `WdgMLocalStatusParams` | p119~120 | SE ref, failed alive tolerance |

---

## 7. 이 챕터에서 답할 것

- [ ] SE/CP/mode/transition의 관계
- [ ] Alive counter의 증가/검사 시점
- [ ] Deadline timestamp 기록/검사 시점
- [ ] Logical graph의 activity flag 동작
- [ ] Local/Global status 전이 조건
- [ ] FAILED / EXPIRED / STOPPED의 차이
- [ ] watchdog trigger condition이 0이 되는 시점
- [ ] mode switch가 감시/워치독에 미치는 영향
- [ ] `WdgM_DeInit()`이 필요한 이유
- [ ] error reaction 5경로 (RTE / DEM / BswM / Mcu / WdgIf)
- [ ] Annex A의 Alive 계산 예제

---

## 8. 연결 문서

- 개념: [`../01_Concept/README.md`](../01_Concept/README.md)
- 요구사항: [`../02_Requirements/README.md`](../02_Requirements/README.md)
- 다이어그램: [`../06_Diagrams/README.md`](../06_Diagrams/README.md)
- 치트시트: [`../99_Cheatsheet/README.md`](../99_Cheatsheet/README.md)
