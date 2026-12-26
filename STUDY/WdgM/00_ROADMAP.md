# WdgM (Watchdog Manager) 스터디 로드맵

> ← [전체 모듈 인덱스](../README.md) | [BswM](../BswM/00_ROADMAP.md) | [EcuM](../EcuM/00_ROADMAP.md) | [ComM](../ComM/00_ROADMAP.md) | **WdgM** | [OS](../OS/00_ROADMAP.md) | [RTE](../RTE/00_ROADMAP.md) | [HWTestManager](../HWTestManager/00_ROADMAP.md)

> 대상 문서: AUTOSAR CP R4.4
> - 개념: `01_Concept/AUTOSAR_EXP_FunctionalSafetyMeasures.pdf` — Ch2.2 Timing Monitoring (p24~31), Ch2.3 Logical Supervision (p32~36)
> - 요구사항: `02_Requirements/AUTOSAR_SRS_ModeManagement.pdf` — 4.2 Watchdog Manager (p35~45)
> - 구현 스펙: `03_WdgM_Spec/AUTOSAR_SWS_WatchdogManager.pdf` — 125p
>
> 권장 기간: **5~6일** (하루 2~3시간 기준)

---

## 0. 문서 3종의 역할

| 폴더 | 문서 | 성격 | 읽는 목적 |
|---|---|---|---|
| `01_Concept` | EXP_FunctionalSafetyMeasures Ch2.2~2.3 | 개념 가이드 | Alive/Deadline/Logical 감시가 **왜** 필요한가 |
| `02_Requirements` | SRS_ModeManagement 4.2 | 요구사항 | WdgM이 **무엇을** 감시/보고해야 하는가 |
| `03_WdgM_Spec` | SWS_WatchdogManager | 구현 스펙 | **SE/Checkpoint/상태/알고리즘/API/설정**을 어떻게 구현하는가 |

> WdgM은 "워치독 드라이버"가 아닙니다. **소프트웨어 감시 + 워치독 trigger 조건 설정**을 담당하고,
> 실제 하드웨어 trigger는 `WdgIf` → `Wdg` 드라이버가 수행합니다.

---

## 1. 한 장 요약 (시작 전에 이것만 기억)

- **WdgM = 소프트웨어 감시자.** Supervised Entity(SE)가 Checkpoint를 제때/순서대로/충분히
  도달하는지 확인하고, 결과에 따라 워치독을 trigger하거나 멈춘다.
- 구성 요소:
  - **Supervised Entity (SE)**: 감시 대상 (SWC, BSW, CDD). 고유 ID를 가진다.
  - **Checkpoint (CP)**: SE 코드 안의 감시 지점. `WdgM_CheckpointReached(SEID, CPID)`로 보고.
  - **Transition**: CP 사이의 허용된 전이 (Logical/Deadline).
- 감시 3종:
  1. **Alive Supervision** — 정해진 reference cycle 안에 CP가 **몇 번** 도달했는지 (빈도)
  2. **Deadline Supervision** — start CP → end CP 사이의 **시간**이 min/max 안인지
  3. **Logical Supervision** — CP가 **허용된 순서**로 도달했는지 (graph)
- 상태 2단계:
  - **Local Supervision Status** (SE별): `OK` / `FAILED` / `EXPIRED` / `DEACTIVATED`
  - **Global Supervision Status** (ECU 전체): `OK` / `FAILED` / `EXPIRED` / `STOPPED` / `DEACTIVATED`
- `FAILED`는 아직 회복 가능한 상태(Alive tolerance), `EXPIRED`는 deadline/logical 실패 또는
  Alive tolerance 초과, `STOPPED`는 **워치독 trigger를 멈춘** 상태다.
- 에러 반응:
  - RTE mode notification (SWC/CDD가 복구 가능)
  - DEM `WDGM_E_SUPERVISION`
  - `BswM_WdgM_RequestPartitionReset()` (partition restart)
  - `WdgMImmediateReset` → `Mcu_PerformReset()`
  - STOPPED에서 trigger를 멈춰 **하드웨어 워치독 reset** 유도
- WdgM mode에 따라 감시 파라미터가 달라진다 (`WdgM_SetMode`).
- EcuM이 SLEEP 진입 시 `WdgM_DeInit()`을 호출한다.

---

## 2. 학습 순서 (5단계)

| 단계 | 주제 | 볼 문서 / 챕터 | 산출물 |
|---|---|---|---|
| **1** | 전체 그림과 용어 | SWS 1 (p10~13) → EXP FS Ch2.2~2.3 (p24~36) → SRS 4.2.1 (p35) | SE/CP/Watchdog 관계도 + 용어 카드 |
| **2** | SE / CP / mode / 설정 | SWS 7.1.1~7.1.2 (p29~31) → SWS 7.5 (p58~64) | SE-CP-Transition 표 |
| **3** | Alive Supervision | SWS 7.1.5 (p39~42) → SWS Annex A (p121~124) | Alive 계산 예제 |
| **4** | Deadline / Logical | SWS 7.1.6 (p42~46) → SWS 7.1.7 (p46~52) → EXP FS Ch2.3 | Deadline/Logical 시퀀스 |
| **5** | 상태 / 에러 / 워치독 / API | SWS 7.1.3~7.1.4 (p31~39) → 7.2~7.4 (p52~58) → 8 (p66~96) → 10 (p98~120) | 상태 전이도 + 에러 반응표 + 치트시트 |

> 3~4단계는 순서를 바꿔도 됩니다. 다만 **SE/CP/mode(2단계)를 먼저** 잡아야 알고리즘이 읽힙니다.

---

## 3. 단계별 상세

### Stage 1 — 전체 그림과 용어 (0.5~1일)

**읽기**
1. SWS 1 Introduction and Functional Overview (p10~13)
   - 1.1 Supervised Entities and Checkpoints
   - 1.2 Interaction of Supervision Mechanisms
   - 1.3 Supervision Functions
   - 1.4 Watchdog Handling
   - 1.5 Error Handling
2. EXP FunctionalSafetyMeasures 2.2 Timing Monitoring (p24~31), 2.3 Logical Supervision (p32~36)
3. SRS 4.2.1 Functional Overview (p35)

**체크 질문**
1. WdgM과 Wdg(드라이버)의 역할 차이는?
2. Supervised Entity와 Checkpoint는 각각 무엇인가?
3. Alive / Deadline / Logical 감시는 각각 무엇을 보나?
4. Local Status와 Global Status는 각각 누구를 위한 것인가?
5. WdgM은 어떤 경로로 하드웨어 워치독을 제어하나? (WdgIf → Wdg)
6. WdgM이 감시 실패를 알리는 4가지 경로는?
7. WdgM mode는 왜 필요한가?
8. EcuM과 WdgM은 어디서 만나나? (SLEEP 진입 시 DeInit)

**산출물:** `06_Diagrams/README.md`의 구조도 직접 그리기

---

### Stage 2 — SE / CP / mode / 설정 (1일)

**읽기**
1. SWS 7.1.1 Overview (p29~31)
2. SWS 7.1.2 Core Configurable Parameters (p31)
3. SWS 7.5 Watchdog Manager Configuration (p58~64)
   - 7.5.1 mode-independent (SE, OS-Application, internal graph)
   - 7.5.2 mode-dependent (mode, external graph, Alive, Deadline)
4. SRS 4.2.2.3 Configuration (p43~44)

**체크 질문**
1. SE ID는 어떤 규칙으로 정하나? (BSW는 module ID, SWC는 BSW ID 금지)
2. Checkpoint ID는 SE 안에서 유일해야 하나?
3. Internal Graph와 External Graph의 차이는?
4. Internal Transition은 mode-dependent인가?
5. External Transition은 어디에 설정되나?
6. `WdgMMode`에는 어떤 감시 파라미터가 들어가나?
7. `WdgMSupervisionCycle`은 무엇의 주기인가?
8. `WdgMInitialMode`는 언제 사용되나?
9. `WdgMEcucPartitionRef`는 왜 필요한가?
10. `WdgMOSCounter`는 무엇에 쓰나?
11. SE가 mode에서 deactivated되면 Local Status는?
12. 감시 파라미터를 post-build로 바꿀 수 있나?

**산출물:** `SE | CP | Internal Transition | Mode별 Alive/Deadline/External` 표

---

### Stage 3 — Alive Supervision (1~1.5일)

**읽기**
1. SWS 7.1.5 Alive Supervision (p39~42)
2. SWS Annex A Example Implementation of Alive Supervision Algorithm (p121~124)
3. SRS 4.2.2.2.1~4.2.2.2.2 (p36~37)

**체크 질문**
1. `WdgMExpectedAliveIndications`(EAI)의 의미는?
2. `WdgMSupervisionReferenceCycle`은 몇 개의 supervision cycle인가?
3. 허용 범위는 어떻게 계산하나? (EAI - MinMargin ~ EAI + MaxMargin)
4. Alive counter는 언제 증가하나? (`WdgM_CheckpointReached`)
5. Alive 검사는 어디서 수행하나? (`WdgM_MainFunction`)
6. Alive 실패 시 바로 EXPIRED인가? (`WdgMFailedAliveSupervisionRefCycleTol`)
7. `FAILED` 상태에서 counter는 어떻게 변하나?
8. 여러 CP가 하나의 SE에 있을 때 Alive 결과는 어떻게 합쳐지나?
9. mode에서 Alive 감시가 정의되지 않은 CP는?
10. Annex A Scenario A/B의 차이는?

**산출물:** `06_Diagrams/S3_Alive_supervision_cycle.md` + 직접 계산 예제 2개

---

### Stage 4 — Deadline / Logical (1~1.5일)

**읽기**
1. SWS 7.1.6 Deadline Supervision (p42~46)
2. SWS 7.1.7 Logical Supervision (p46~52)
3. EXP FunctionalSafetyMeasures 2.2~2.3 (p24~36)
4. SRS 4.2.2.2.3~4.2.2.2.8 (p37~39)

**체크 질문**
1. Deadline Supervision은 무엇과 무엇 사이의 시간을 보나?
2. `WdgMDeadlineMin` / `WdgMDeadlineMax`의 단위는?
3. start CP timestamp는 언제 기록되나?
4. end CP가 여러 번 도달하면?
5. Deadline 검사는 어디서 수행하나? (`WdgM_CheckpointReached`)
6. Logical Supervision의 graph에서 initial/final CP의 역할은?
7. Activity Flag는 무엇이고 언제 set/clear되나?
8. Internal Graph와 External Graph 중 어느 것이 mode-dependent인가?
9. CP가 어떤 graph에도 속하지 않으면?
10. Logical 실패는 Local Status를 바로 EXPIRED로 만드나?
11. Deadline/Logical 실패에 Alive 같은 tolerance가 있나?
12. `WdgM_CheckpointReached` 한 번에 어떤 감시가 수행되나?

**산출물:** `06_Diagrams/S4_DeadlineLogical_alive_deadline_logical.md` + graph 예제 직접 그리기

---

### Stage 5 — 상태 / 에러 / 워치독 / API (1~1.5일)

**읽기**
1. SWS 7.1.3 Local Supervision Status (p31~35)
2. SWS 7.1.4 Global Supervision Status (p35~39)
3. SWS 7.2 Error Handling / Failure Recovery (p52~53)
4. SWS 7.3 Watchdog Handling (p54~56)
5. SWS 7.4 Switching Modes (p56~58)
6. SWS Ch8 API (p66~96)
7. SWS Ch10 Configuration (p98~120)
8. SRS 4.2.2.1~4.2.2.2, 4.2.3 (p35~45)

**체크 질문**
1. Local Status 4개와 Global Status 5개의 차이는?
2. `FAILED`와 `EXPIRED`의 결정적 차이는?
3. `WDGM_GLOBAL_STATUS_STOPPED`가 되면 워치독 trigger는?
4. `WdgMExpiredSupervisionCycleTol`은 무엇을 늦추나?
5. `WdgMImmediateReset=TRUE`이면 어떤 API를 호출하나?
6. `WdgMDemStoppedSupervisionReport`는 무엇을 하나?
7. partition reset은 어떤 조건에서 요청되나? (`BswM_WdgM_RequestPartitionReset`)
8. `WdgM_SetMode`는 어떤 상태에서만 동작하나?
9. mode switch가 watchdog에 미치는 영향은? (`WdgIf_SetMode`)
10. `WdgM_DeInit()`은 왜 watchdog trigger를 먼저 바꾸나?
11. `WdgM_GetFirstExpiredSEID()`는 어디서 값을 읽나? (non-initialized RAM)
12. `WdgM_PerformReset()`과 `WdgMImmediateReset`의 차이는?
13. `WdgM_MainFunction`과 `WdgM_CheckpointReached`의 역할 분담은?
14. `WdgM` 설정 컨테이너: `WdgMGeneral`, `WdgMSupervisedEntity`, `WdgMCheckpoint`,
    `WdgMInternalTransition`, `WdgMWatchdog`, `WdgMConfigSet`, `WdgMMode`,
    `WdgMAliveSupervision`, `WdgMDeadlineSupervision`, `WdgMExternalLogicalSupervision`,
    `WdgMTrigger`, `WdgMLocalStatusParams`는 각각 무엇을 정하나?

**산출물:** `06_Diagrams/S5_FailureAPI_failure_to_reset.md` + 에러 반응표 + API/설정 치트시트

---

## 4. 스터디 방법 (효율 팁)

1. **"SE → CP → 감시 함수 → 결과 → 상태"** 5단 파이프라인으로 항상 정리한다.
2. Alive는 **숫자 예제**를 직접 계산한다. (EAI, margin, reference cycle, tolerance)
3. Deadline/Logical은 **작은 graph**를 직접 그리고, 어떤 CP가 initial/final인지 표시한다.
4. 상태 전이는 **Local 4개 / Global 5개**를 따로 그린다.
5. 에러 반응은 **"누가 받나"** (RTE / DEM / BswM / Mcu / WdgIf)로 분류한다.
6. 마지막에 **"SWC 하나를 SE로 등록하고 CP 3개를 넣어 Alive+Deadline+Logical을 설정"** 하는
   미니 설정을 손으로 만들어 본다.

---

## 5. 산출물 체크리스트

- [ ] WdgM / WdgIf / Wdg / HW watchdog 관계도
- [ ] SE-CP-Transition 구조도
- [ ] Alive Supervision 계산 예제 2개
- [ ] Deadline Supervision 시퀀스
- [ ] Logical Supervision internal/external graph
- [ ] Local Status 전이도
- [ ] Global Status 전이도
- [ ] 에러 반응 4경로 표 (RTE / DEM / BswM / Mcu / WdgIf)
- [ ] mode switch와 watchdog trigger 관계
- [ ] WdgM API + 설정 치트시트
- [ ] EcuM SLEEP → `WdgM_DeInit()` 흐름

---

## 6. 미리 알아두면 덜 헷갈리는 포인트

1. **WdgM은 하드웨어 워치독을 직접 치지 않는다.** `WdgIf_SetTriggerCondition()`으로 조건만 설정한다.
2. **Checkpoint는 "감시 지점"이지 "에러 지점"이 아니다.** 정상 흐름을 보고하는 것이다.
3. **Alive는 빈도, Deadline은 시간, Logical은 순서**다. 셋은 독립적으로 설정/평가된다.
4. **Deadline과 Logical은 `WdgM_CheckpointReached`에서**, Alive와 상태 계산은 `WdgM_MainFunction`에서 한다.
5. **Alive만 failure tolerance가 있다.** Deadline/Logical 실패는 즉시 EXPIRED로 간다.
6. **`FAILED`는 "아직 살아 있지만 이상 징후"**, `EXPIRED`는 "감시 실패", `STOPPED`는 "trigger 중단"이다.
7. **Global `STOPPED`는 곧 reset을 의미한다.** trigger를 0으로 설정해 HW watchdog이 reset하게 한다.
8. **`WdgMExpiredSupervisionCycleTol`은 STOPPED 전환을 지연**시킨다. (오탐 완화)
9. **partition reset은 BswM을 통해** 요청된다. WdgM이 직접 partition을 재시작하지 않는다.
10. **mode switch는 감시 파라미터와 watchdog mode를 동시에 바꾼다.**
11. **Internal graph는 mode-independent, External graph는 mode-dependent**다.
12. **`WdgM_DeInit()`은 watchdog을 끄는 게 아니라**, shutdown이 끝날 때까지 trigger 조건을 바꾼다.
13. **EcuM이 SLEEP 진입 시 WdgM을 DeInit**한다. sleep 중에는 WdgM이 돌지 않는다.
14. **SE ID는 BSW module ID 규칙**을 따른다. SWC는 BSW module ID를 쓰면 안 된다.

---

## 7. 폴더 구조

```
WdgM/
├── 00_ROADMAP.md              ← 이 문서
├── 01_Concept/                ← EXP FunctionalSafetyMeasures + ModeManagementGuide
├── 02_Requirements/           ← SRS 4.2 (요구사항) + 요구사항 ID 표
├── 03_WdgM_Spec/              ← SWS WdgM + 요구사항/설정 Summary.xlsx
├── 04_Related_Modules/        ← WdgIf/Wdg/EcuM/BswM/Dem/OS 링크 + 인터페이스
├── 05_Notes/                  ← 노트 템플릿
├── 06_Diagrams/               ← Mermaid 시퀀스/상태도
└── 99_Cheatsheet/             ← API/설정/용어 요약
```
