# WdgM 치트시트

> 공부하면서 계속 갱신하는 요약본. (근거: AUTOSAR CP R4.4 SRS / SWS / EXP)
> 상세: [`../00_ROADMAP.md`](../00_ROADMAP.md) · [`../03_WdgM_Spec/README.md`](../03_WdgM_Spec/README.md)

---

## 1. 핵심 용어

| 용어 | 의미 |
|---|---|
| Supervised Entity (SE) | 감시 대상 (SWC, BSW, CDD). 고유 `WdgMSupervisedEntityId` |
| Checkpoint (CP) | SE 코드 안의 감시 지점. `WdgM_CheckpointReached(SEID, CPID)` |
| Transition | CP 사이의 허용된 전이 (Logical) 또는 시간 구간 (Deadline) |
| Alive Supervision | reference cycle 안의 CP 도달 **횟수** 감시 |
| Deadline Supervision | start CP → end CP **경과 시간** 감시 |
| Logical Supervision | CP 도달 **순서** 감시 (graph) |
| Internal Graph | 같은 SE 안의 graph. mode-independent |
| External Graph | 여러 SE에 걸친 graph. mode-dependent |
| Activity Flag | Logical graph가 시작되었는지 나타내는 flag |
| Reference Cycle | Alive 감시의 기준 주기 (`WdgMSupervisionReferenceCycle` × supervision cycle) |
| Local Status | SE별 감시 상태 |
| Global Status | ECU 전체 감시 상태 |
| Expired Tolerance | `EXPIRED → STOPPED` 전환을 지연시키는 cycle 수 |
| Trigger Condition | WdgIf/Wdg가 하드웨어 워치독을 trigger하기 위한 조건 값 |
| Off / Slow / Fast Mode | WdgIf watchdog mode (`WDGIF_OFF_MODE` 등) |

---

## 2. 감시 3종

| | Alive | Deadline | Logical |
|---|---|---|---|
| 질문 | 충분히 자주? | 제시간? | 올바른 순서? |
| 입력 | CP 횟수 | timestamp 차이 | CP 순서 |
| 계산 | `WdgM_MainFunction` | `WdgM_CheckpointReached` | `WdgM_CheckpointReached` |
| 설정 | EAI, Min/MaxMargin, reference cycle | Min/Max, start/stop ref | transition, initial/final |
| tolerance | `WdgMFailedAliveSupervisionRefCycleTol` | 없음 | 없음 |

### Alive 공식

```
허용 범위 = (EAI - MinMargin) ~ (EAI + MaxMargin)
reference cycle = WdgMSupervisionReferenceCycle × supervision cycle
```

### Deadline

```
DeadlineMin ≤ (t_end - t_start) ≤ DeadlineMax
```

### Logical

```
ActivityFlag=false + initial CP     → correct, flag=true
ActivityFlag=true  + successor CP   → correct
ActivityFlag=true  + final CP       → correct, flag=false
그 외                               → incorrect
```

---

## 3. 상태

### 3.1 Local (`WdgM_LocalStatusType`)

| 상태 | 의미 |
|---|---|
| `WDGM_LOCAL_STATUS_OK` | 모든 감시 correct |
| `WDGM_LOCAL_STATUS_FAILED` | Alive 실패, tolerance 남음 (회복 가능) |
| `WDGM_LOCAL_STATUS_EXPIRED` | Deadline/Logical 실패 또는 Alive tolerance 초과 |
| `WDGM_LOCAL_STATUS_DEACTIVATED` | mode에서 감시 비활성 |

### 3.2 Global (`WdgM_GlobalStatusType`)

| 상태 | 의미 |
|---|---|
| `WDGM_GLOBAL_STATUS_OK` | 모든 SE OK/DEACTIVATED |
| `WDGM_GLOBAL_STATUS_FAILED` | 하나 이상 FAILED, EXPIRED 없음 |
| `WDGM_GLOBAL_STATUS_EXPIRED` | 하나 이상 EXPIRED, tolerance 남음 |
| `WDGM_GLOBAL_STATUS_STOPPED` | trigger 중단. watchdog reset 예정 |
| `WDGM_GLOBAL_STATUS_DEACTIVATED` | WdgM de-init |

### 3.3 전이 요약

```
Local:
  OK → FAILED: Alive 실패 + tolerance > 0
  OK → EXPIRED: Alive 실패(tolerance=0) or Deadline/Logical 실패
  FAILED → OK: Alive 회복 (counter=1)
  FAILED → EXPIRED: tolerance 초과 or Deadline/Logical 실패

Global:
  OK → FAILED: local FAILED 존재, EXPIRED 없음
  OK/FAILED → EXPIRED: local EXPIRED + tolerance > 0
  OK/FAILED → STOPPED: local EXPIRED + tolerance = 0
  EXPIRED → STOPPED: expired cycle > tolerance
  FAILED → OK: 모든 SE OK/DEACTIVATED
```

---

## 4. API 정리

| API | 호출자 | 역할 |
|---|---|---|
| `WdgM_Init(const WdgM_ConfigType*)` | EcuM/BSW init | 초기화, initial mode 적용 |
| `WdgM_DeInit()` | EcuM (SLEEP 진입) | trigger 조건 갱신 + de-init |
| `WdgM_GetVersionInfo()` | - | 버전 |
| `WdgM_SetMode(Mode)` | integrator/RTE/SchM | WdgM mode 전환 |
| `WdgM_GetMode(&Mode)` | - | 현재 mode |
| `WdgM_CheckpointReached(SEID, CPID)` | SE (SWC/BSW/CDD) | CP 도달 보고 |
| `WdgM_GetLocalStatus(SEID, &Status)` | - | SE local status |
| `WdgM_GetGlobalStatus(&Status)` | - | global status |
| `WdgM_PerformReset()` | Dcm 등 | 감시 상태와 무관하게 watchdog reset 유발 |
| `WdgM_GetFirstExpiredSEID(&SEID)` | - | 처음 expired된 SEID |
| `WdgM_MainFunction()` | SchM | Alive 검사 + 상태 계산 + trigger |

> `WdgM_CheckpointReached()`는 **Alive counter 증가 + Deadline + Logical**을 한 번에 처리한다.

---

## 5. 설정 컨테이너

| 컨테이너 | 역할 |
|---|---|
| `WdgMGeneral` | DevErrorDetect, immediate reset, DEM report, `WdgMSupervisedEntity`, `WdgMWatchdog` |
| `WdgMSupervisedEntity` | SE ID, partition ref, OS counter, checkpoint, internal transition |
| `WdgMCheckpoint` | checkpoint ID |
| `WdgMInternalTransition` | internal graph transition (source/dest) |
| `WdgMWatchdog` | watchdog instance, WdgIf device ref |
| `WdgMConfigSet` | initial mode, mode list, DEM refs |
| `WdgMDemEventParameterRefs` | `WDGM_E_SET_MODE`, `WDGM_E_SUPERVISION` |
| `WdgMMode` | supervision cycle, expired tolerance, mode별 감시 |
| `WdgMAliveSupervision` | EAI, min/max margin, reference cycle, CP ref |
| `WdgMDeadlineSupervision` | start/stop CP ref, min/max |
| `WdgMExternalLogicalSupervision` | external graph |
| `WdgMExternalTransition` | external transition |
| `WdgMTrigger` | watchdog device ref, trigger condition |
| `WdgMLocalStatusParams` | SE ref, failed alive tolerance |

---

## 6. 주요 파라미터

| 파라미터 | 의미 |
|---|---|
| `WdgMSupervisedEntityId` | SE 고유 ID (0~65535) |
| `WdgMCheckpointId` | SE 안의 CP ID |
| `WdgMExpectedAliveIndications` | reference cycle당 기대 CP 횟수 |
| `WdgMMinMargin` / `WdgMMaxMargin` | 허용 마이너스/플러스 편차 |
| `WdgMSupervisionReferenceCycle` | Alive 기준 cycle 수 |
| `WdgMFailedAliveSupervisionRefCycleTol` | Alive 실패 허용 cycle 수 |
| `WdgMDeadlineMin` / `WdgMDeadlineMax` | Deadline 허용 시간 (s) |
| `WdgMSupervisionCycle` | `WdgM_MainFunction` 주기 (s) |
| `WdgMExpiredSupervisionCycleTol` | EXPIRED 유지 cycle 수 |
| `WdgMImmediateReset` | STOPPED 시 즉시 MCU reset |
| `WdgMDemStoppedSupervisionReport` | STOPPED 시 DEM 보고 |
| `WdgMOffModeEnabled` | watchdog Off mode 허용 |
| `WdgMTriggerCondition` | WdgIf에 설정할 trigger 값 |

---

## 7. 타입 / 상수 / 에러

| 이름 | 의미 |
|---|---|
| `WdgM_LocalStatusType` | OK / FAILED / EXPIRED / DEACTIVATED |
| `WdgM_GlobalStatusType` | OK / FAILED / EXPIRED / STOPPED / DEACTIVATED |
| `WDGIF_OFF_MODE` / `WDGIF_SLOW_MODE` / `WDGIF_FAST_MODE` | watchdog driver mode |
| `WDGM_E_SUPERVISION` | 감시 실패 (DEM event) |
| `WDGM_E_SET_MODE` | `WdgIf_SetMode` 실패 (DEM event) |
| `WDGM_E_UNINIT` | 초기화 전 호출 |
| `WDGM_E_PARAM_CONFIG` | 잘못된 config |
| `WDGM_E_PARAM_MODE` | 잘못된 mode |
| `WDGM_E_PARAM_SEID` | 잘못된 SEID |
| `WDGM_E_CPID` | 잘못된 CPID |
| `WDGM_E_SEDEACTIVATED` | deactivated SE에 CP 보고 |
| `WDGM_E_DISABLE_NOT_ALLOWED` | watchdog disable 불가 |
| `WDGM_E_INV_POINTER` | NULL pointer |
| `WDGM_E_AMBIGIOUS` | 중복/모호한 설정 |

---

## 8. 에러 반응

| 반응 | 상대 | API / 동작 | 조건 |
|---|---|---|---|
| SWC 통지 | RTE | local/global mode port | status 변경 |
| 진단 | DEM | `Dem_SetEventStatus(WDGM_E_SUPERVISION)` | global STOPPED + 설정 |
| partition reset | BswM | `BswM_WdgM_RequestPartitionReset()` | local FAILED + partition ref |
| 즉시 reset | Mcu | `Mcu_PerformReset()` | global STOPPED + `WdgMImmediateReset` |
| watchdog reset | WdgIf/Wdg | trigger condition = 0 | global STOPPED |
| mode 실패 | DEM | `Dem_SetEventStatus(WDGM_E_SET_MODE)` | `WdgIf_SetMode` 실패 |

---

## 9. 헷갈리기 쉬운 포인트

1. **WdgM은 Wdg 드라이버가 아니다.** `WdgIf`를 통해 trigger condition만 설정한다.
2. **Checkpoint는 정상 흐름 보고**다. 에러를 직접 보고하는 API가 아니다.
3. **Alive=빈도, Deadline=시간, Logical=순서**다.
4. **Deadline/Logical은 `WdgM_CheckpointReached`에서**, Alive는 `WdgM_MainFunction`에서 계산한다.
5. **Alive만 tolerance가 있다.** Deadline/Logical 실패는 즉시 EXPIRED다.
6. **FAILED는 회복 가능, EXPIRED는 감시 실패, STOPPED는 trigger 중단**이다.
7. **STOPPED = reset 예정.** trigger를 0으로 설정한다.
8. **`WdgMExpiredSupervisionCycleTol`은 STOPPED를 지연**시킨다.
9. **`WdgMImmediateReset=TRUE`이면 RTE 통지 없이 즉시 reset**한다.
10. **partition reset은 BswM을 통해** 요청한다.
11. **Internal graph는 mode-independent, External graph는 mode-dependent**다.
12. **`WdgM_DeInit()`은 watchdog을 끄는 게 아니라** shutdown용 trigger 조건으로 바꾼다.
13. **EcuM이 SLEEP 진입 시 WdgM을 DeInit**한다.
14. **SE ID는 BSW module ID 규칙**을 따른다. SWC는 BSW module ID를 쓰면 안 된다.
15. **`WdgM_MainFunction` task는 SE task와 분리**해야 deadlock을 감지할 수 있다.

---

## 10. Self-test (답을 가리고 풀어보기)

1. SE와 Checkpoint의 차이는?
2. Alive / Deadline / Logical은 각각 무엇을 감시하나?
3. 각 감시는 어느 함수에서 계산되나?
4. Alive 허용 범위 공식은?
5. Alive 실패에만 있는 tolerance 파라미터는?
6. Local Status 4개와 Global Status 5개는?
7. FAILED와 EXPIRED의 차이는?
8. Global STOPPED가 되면 WdgIf에 어떤 값을 쓰나?
9. `WdgMImmediateReset=TRUE`이면 어떤 API를 호출하나?
10. partition reset은 어떤 API로 요청하나?
11. Internal Graph와 External Graph의 차이는?
12. `WdgM_DeInit()`은 언제, 왜 호출되나?
13. `WdgM_GetFirstExpiredSEID()`는 어디서 값을 읽나?
14. `WdgM_PerformReset()`과 `WdgMImmediateReset`의 차이는?

<details>
<summary>정답 보기</summary>

1. SE는 감시 대상 단위, Checkpoint는 SE 코드 안의 감시 지점이다.
2. Alive=CP 도달 빈도, Deadline=CP 사이 시간, Logical=CP 도달 순서.
3. Alive는 `WdgM_MainFunction`, Deadline/Logical은 `WdgM_CheckpointReached`.
4. `EAI - MinMargin` ~ `EAI + MaxMargin`.
5. `WdgMFailedAliveSupervisionRefCycleTol`.
6. Local: OK/FAILED/EXPIRED/DEACTIVATED. Global: OK/FAILED/EXPIRED/STOPPED/DEACTIVATED.
7. FAILED는 Alive 실패지만 tolerance가 남아 회복 가능, EXPIRED는 Deadline/Logical 실패 또는 tolerance 초과.
8. trigger condition = 0.
9. `Mcu_PerformReset()`.
10. `BswM_WdgM_RequestPartitionReset()`.
11. Internal은 같은 SE 안/mode-independent, External은 여러 SE/mode-dependent.
12. EcuM이 SLEEP 진입 시 호출해 shutdown용 trigger 조건으로 바꾸고 WdgM을 정지한다.
13. non-initialized RAM (double-inverse value).
14. `WdgM_PerformReset()`은 감시 상태와 무관하게 reset을 유발하는 서비스, `WdgMImmediateReset`은 STOPPED 시 자동으로 `Mcu_PerformReset()`을 호출하는 설정이다.

</details>

---

## 11. 문서 페이지 지도

| 주제 | EXP FS | SRS | SWS |
|---|---|---|---|
| 개요/용어 | p24~36 | 4.2.1 (p35) | Ch1 (p10~13) |
| SE/CP/config | - | 4.2.2.3 (p43~44) | 7.1.1~7.1.2 (p29~31), 7.5 (p58~64) |
| Alive | 2.2 (p24~31) | 4.2.2.2.1, 09125 | 7.1.5 (p39~42), Annex A (p121~124) |
| Deadline | 2.2 (p24~31) | 4.2.2.2 | 7.1.6 (p42~46) |
| Logical | 2.3 (p32~36) | 4.2.2.2.2, 09221 | 7.1.7 (p46~52) |
| Local status | - | 4.2.2.2.5 | 7.1.3 (p31~35) |
| Global status | - | 4.2.2.2.6 | 7.1.4 (p35~39) |
| Error/recovery | 2.2.3, 2.3.3 | 4.2.3 (p44~45) | 7.2 (p52~53) |
| Watchdog | - | 4.2.2.2.7~13 | 7.3 (p54~56) |
| Mode switch | - | 4.2.2.2.14 | 7.4 (p56~58) |
| API | - | - | Ch8 (p66~96) |
| Config | - | 4.2.2.3 | Ch10 (p98~120) |
