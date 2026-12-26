# EcuM (ECU State Manager) 스터디 로드맵

> ← [전체 모듈 인덱스](../README.md) | [BswM](../BswM/00_ROADMAP.md) | **EcuM** | [ComM](../ComM/00_ROADMAP.md) | [WdgM](../WdgM/00_ROADMAP.md) | [OS](../OS/00_ROADMAP.md) | [RTE](../RTE/00_ROADMAP.md) | [HWTestManager](../HWTestManager/00_ROADMAP.md)

> 대상 문서: AUTOSAR CP R4.4
> - 개념: `01_Concept/AUTOSAR_EXP_ModeManagementGuide.pdf` — Ch3.3 ECU state management (p33~39)
> - 요구사항: `02_Requirements/AUTOSAR_SRS_ModeManagement.pdf` — 4.1 EcuM (p12~34)
> - 구현 스펙: `03_EcuM_Spec/AUTOSAR_SWS_ECUStateManager.pdf` — 195p
>
> 권장 기간: **5~6일** (하루 2~3시간 기준)

---

## 0. 문서 3종의 역할

| 폴더 | 문서 | 성격 | 읽는 목적 |
|---|---|---|---|
| `01_Concept` | EXP_ModeManagementGuide Ch3.3 | 개념 가이드 | startup / shutdown / sleep / wakeup이 **왜** 이렇게 나뉘는가 |
| `02_Requirements` | SRS_ModeManagement 4.1 | 요구사항 | EcuM이 **무엇을** 보장해야 하는가 (Fixed/Flex, alarm clock, multi-core) |
| `03_EcuM_Spec` | SWS_ECUStateManager | 구현 스펙 | **어떤 phase/sequence/API/callout**으로 구현하는가 |

> **R4.4 읽기 주의**
> SWS R4.4의 본문과 설정은 **EcuM-Flex 기준**으로 쓰여 있습니다(SWS 1.1, 7.1).
> SRS에는 `4.1.2 Fixed`와 `4.1.3 Flex`가 모두 있으므로, Fixed는 레거시 요구사항으로 읽고
> "Flex 설정으로 어떻게 호환되는가"를 SWS 7.1 / 1.1에서 확인하는 방식이 좋습니다.

---

## 1. 한 장 요약 (시작 전에 이것만 기억)

- **EcuM = ECU의 전원·기동·종료·슬립·웨이크업을 책임지는 모듈.**
- R4.4 Flex에서 EcuM은 **phase(단계)** 를 수행하고, "어떤 모드로 언제 갈지"는 **BswM이 결정**한다.
  - EcuM phase: `STARTUP` → `UP` → `SHUTDOWN` → `SLEEP` / `OFF`
  - `RUN`, `POST_RUN` 같은 **mode/state는 integrator가 정의**하고 BswM이 중재한다.
- EcuM이 직접 하는 일:
  1. **STARTUP**: low-level driver init → `StartOS` → `EcuM_StartupTwo` → SchM/BswM init
  2. **SHUTDOWN**: BswM/SchM de-init → `ShutdownOS` → reset 또는 switch off
  3. **SLEEP**: wakeup source arm → MCU sleep(Halt/Poll) → wakeup 시 driver restart
  4. **Wakeup validation**: pending → validated / expired
  5. **Alarm clock**: 상대/절대 시각으로 ECU를 깨우는 타이머
- BswM과의 핵심 계약:
  - EcuM → BswM: `BswM_EcuM_CurrentState()`, `BswM_EcuM_RequestedState()`, `BswM_EcuM_CurrentWakeup()`
  - BswM → EcuM: `EcuM_SetState()`, `EcuM_SelectShutdownTarget()`, `EcuM_GoDownHaltPoll()`,
    BswM action list에서 `EcuM_AL_DriverInitBswM_<x>` 호출
- **EcuM은 "종료 대상(target)"과 "종료 원인(cause)"을 구분**한다.
  - target: `SLEEP` / `RESET` / `OFF`
  - cause: integrator-defined shutdown reason
- **Wakeup event는 곧바로 "진짜 wakeup"이 아니다.** pending 상태로 모아 두고 validation을 거친다.

---

## 2. 학습 순서 (5단계)

| 단계 | 주제 | 볼 문서 / 챕터 | 산출물 |
|---|---|---|---|
| **1** | 큰 그림과 phase | EXP 3.3 (p33~39) → SWS 7.1~7.2 (p27~33) | EcuM phase 그림 + 용어 카드 |
| **2** | STARTUP과 UP | SWS 7.3 (p33~43) → SWS 7.10 (p90~92) → SRS 4.1.1/4.1.3 | startup 시퀀스, RUN/POST_RUN 요청 흐름 |
| **3** | SHUTDOWN과 OFF | SWS 7.4 (p43~46) → SWS 7.7 (p63~65) → SRS 4.1.1.2.2~4.1.1.2.8 | shutdown 시퀀스 + target/cause 표 |
| **4** | SLEEP와 WAKEUP | SWS 7.5 (p46~54) → SWS 7.6 (p54~63) → SWS 7.8 (p65~68) → SWS Ch9 (p152~173) | sleep/wakeup 상태 전이도, validation 시퀀스 |
| **5** | Multi-core + API/설정 | SWS 7.9 (p68~90) → SWS 8 (p96~151) → SWS 10 (p174~194) | core별 startup/shutdown 표, API 치트시트 |

> 2~4단계는 순서를 바꿔도 됩니다. 다만 **phase(1단계)를 먼저** 잡아야 sequence가 읽힙니다.

---

## 3. 단계별 상세

### Stage 1 — 큰 그림과 phase (0.5일)

**읽기**
1. EXP 3.3 (p33~39) — startup / run / shutdown / sleep / wakeup
2. SWS 7.1 Phases of the ECU Manager Module (p27~31)
3. SWS 7.2 Structural Description (p32~33)

**체크 질문**
1. EcuM의 5개 phase는 무엇이고, 각 phase의 경계는 어디인가?
2. R4.4에서 `ECU state`와 `ECU mode`라는 말이 왜 `phase`와 `mode`로 바뀌었나? (SWS 7.1 p28)
3. STARTUP phase가 끝나는 시점은? (BswM_Init / SchM start 기준)
4. UP phase에서 EcuM은 왜 "passive"라고 불리나?
5. SLEEP phase와 OFF phase의 차이는? (wakeup 가능 여부, power)
6. BswM이 없으면 EcuM만으로 ECU 상태 전이가 가능한가?

**산출물:** `06_Diagrams/README.md`의 phase 그림을 직접 다시 그리기

---

### Stage 2 — STARTUP과 UP (1~1.5일)

**읽기**
1. SWS 7.3 STARTUP Phase (p33~43)
   - 7.3.2 StartPreOS / 7.3.3 StartPostOS / 7.3.5 Driver Initialization / 7.3.7 BSW Initialization
2. SWS 7.10 EcuM Mode Handling (p90~92)
3. SRS 4.1.1 Common (p12~21), 4.1.3 Flex (p28~34)
4. EXP 3.3 중 startup 부분

**체크 질문**
1. `EcuM_Init()`는 어디까지 하고, 왜 return하지 않나?
2. `EcuM_StartupTwo()`는 누가, 언제 호출하나? (autostart task 조건)
3. StartPreOS에서 호출되는 callout 3개는? (`EcuM_AL_SetProgrammableInterrupts`, `EcuM_AL_DriverInitZero`, `EcuM_AL_DriverInitOne`)
4. `EcuM_DeterminePbConfiguration()`과 configuration consistency check는 왜 필요한가?
5. BSW 초기화는 누가 수행하나? (`EcuMDriverInitListBswM` / BswM action)
6. `EcuM_RequestRUN()` / `EcuM_ReleaseRUN()`은 누가 호출하나? 중첩 요청은 허용되나?
7. 마지막 RUN request가 release되면 EcuM은 BswM에 무엇을 요청하나? (`POST_RUN`)
8. `POST_RUN` 요청을 RUN release **전에** 해야 하는 이유는?
9. `EcuM_SetState()`는 누가 호출하나? (BswM)
10. RTE는 언제 시작되고, SWC는 누가 시작하나?

**산출물:** `06_Diagrams/S2_Startup_startup_sequence.md`를 보고 빈 종이에 다시 그리기 +
"누가 → 누구에게 → 어떤 API" 표 만들기

---

### Stage 3 — SHUTDOWN과 OFF (0.5~1일)

**읽기**
1. SWS 7.4 SHUTDOWN Phase (p43~46) — OffPreOS / OffPostOS
2. SWS 7.7 Shutdown Targets (p63~65)
3. SRS 4.1.1.1.2.2~4.1.1.1.2.8 (p14~16)
4. EXP 3.3 중 shutdown 부분

**체크 질문**
1. SHUTDOWN phase는 무엇으로 시작되나? (`EcuM_GoDownHaltPoll`, target=RESET/OFF)
2. OffPreOS에서 BswM/SchM은 어떤 순서로 de-init되나?
3. OffPreOS에서 pending wakeup event를 확인하는 이유는?
4. `ShutdownOS()`와 `EcuM_Shutdown()`의 호출 관계는? (shutdown hook)
5. OffPostOS에서 target에 따라 호출되는 callout은? (`EcuM_AL_Reset` vs `EcuM_AL_SwitchOff`)
6. shutdown target과 shutdown mode의 차이는?
7. shutdown cause는 어디에 쓰나?
8. RESET target에서 reset 종류는 어떻게 결정되나? (`EcuMResetMode`)
9. shutdown 중 wakeup event가 오면 어떻게 되나? (SWS 7.4 p43)

**산출물:** shutdown 시퀀스 + "target/cause/mode" 3단 표

---

### Stage 4 — SLEEP와 WAKEUP (1~1.5일)

**읽기**
1. SWS 7.5 SLEEP Phase (p46~54) — GoSleep / Halt / Poll / WakeupRestart
2. SWS 7.6 UP Phase (p54~63) — alarm clock, wakeup source state, WakeupValidation
3. SWS 7.8 Alarm Clock (p65~68)
4. SWS Ch9 State/Wakeup sequences (p152~173)
5. SRS 4.1.3.1.2 Alarm Clock (p29~32), 4.1.1.1.2.5~6 (p15)

**체크 질문**
1. `EcuM_GoDownHaltPoll()` 하나로 SHUTDOWN과 SLEEP이 모두 시작되는 이유는?
2. GoSleep에서 `EcuM_EnableWakeupSources()`는 누구를 위해 호출하나?
3. Halt sequence와 Poll sequence의 차이는? (`EcuMSleepModeSuspend`)
4. Poll sequence에서 `EcuM_SleepActivity()`와 `EcuM_CheckWakeup()`은 어떤 역할인가?
5. WakeupRestart에서 `EcuM_DisableWakeupSources()`와 `EcuM_AL_DriverRestart()`는 왜 호출하나?
6. wakeup event의 3가지 상태(pending / validated / expired)는 어떻게 전이하나?
7. `EcuM_ValidateWakeupEvent()`는 누가 호출하나? (driver/complex driver)
8. Wakeup validation timeout은 무엇이고, 왜 필요한가?
9. Alarm clock은 wakeup source와 어떻게 다른가?
10. `EcuM_SetRelWakeupAlarm()` / `EcuM_SetAbsWakeupAlarm()` / `EcuM_AbortWakeupAlarm()`의 차이는?
11. Sleep 중 alarm만 pending일 때 poll loop는 언제 끝나나?

**산출물:** `06_Diagrams/S4_SleepWakeup_shutdown_and_sleep.md`, `S4_SleepWakeup_wakeup_validation.md`를 직접 다시 그리기 +
wakeup source 상태 전이표

---

### Stage 5 — Multi-core + API/설정 (1일)

**읽기**
1. SWS 7.9 MultiCore (p68~90) — master/slave, startup/shutdown/sleep 동기화
2. SWS 7.11 Advanced Topics (p92~93) — bootloader, CDD, error handling
3. SWS 8 API (p96~151) — function / callback / callout / expected interface
4. SWS 10 Configuration (p174~194)
5. EXP 3.3 후반, 필요 시 EXP 4 예제 (p61~66)

**체크 질문**
1. multi-core에서 EcuM 인스턴스는 core마다 몇 개인가?
2. master core와 slave core의 startup/shutdown 책임 차이는?
3. `ShutdownAllCores()`는 누가 호출하나?
4. core 간 shutdown 동기화는 어떤 신호로 하나?
5. `EcuM_AL_DriverInitZero/One`과 `EcuM_AL_DriverInitBswM_<x>`의 실행 시점 차이는?
6. `EcuM_ErrorHook()`은 언제 호출되나? 다른 BSW처럼 DEM/DET로 직접 보고하나?
7. EcuM 설정 컨테이너: `EcuMCommonConfiguration`, `EcuMDefaultShutdownTarget`, `EcuMSleepMode`,
   `EcuMWakeupSource`, `EcuMDriverInitListZero/One`, `EcuMFlexConfiguration`, `EcuMAlarmClock`,
   `EcuMDriverInitListBswM`, `EcuMResetMode`, `EcuMShutdownCause`는 각각 무엇을 정하나?
8. `EcuM_GoDownHaltPoll()`의 `caller` 파라미터는 왜 필요한가?
9. boot target(`EcuM_SelectBootTarget`)은 shutdown target과 어떻게 다른가?

**산출물:** core별 startup/shutdown 표 + API/설정 치트시트 채우기

---

## 4. 스터디 방법 (효율 팁)

1. **phase → sequence → API 순서**로 읽는다. API부터 외우면 흐름을 잃는다.
2. **모든 sequence를 "호출자 / 피호출자 / 조건" 3열 표**로 정리한다.
3. **callout은 "누가 구현하나"** 를 항상 적는다. (integrator / MCAL / CDD)
4. 그림은 Mermaid로 직접 그린다 (`06_Diagrams` 참고).
5. 마지막에 **"IGN ON → RUN → 통신 → IGN OFF → POST_RUN → SLEEP"** 시나리오를
   EcuM API 호출 순서로 손으로 써본다.
6. Fixed/Flex, target/cause, state/mode처럼 **비슷한 용어를 표로 비교**한다.

---

## 5. 산출물 체크리스트

- [ ] EcuM phase 그림 (STARTUP/UP/SHUTDOWN/SLEEP/OFF)
- [ ] StartPreOS / StartPostOS 시퀀스
- [ ] OffPreOS / OffPostOS 시퀀스
- [ ] GoSleep / Halt / Poll / WakeupRestart 시퀀스
- [ ] wakeup source 상태 전이표 (pending/validated/expired)
- [ ] shutdown target / cause / mode 비교표
- [ ] RUN / POST_RUN request-release 흐름도
- [ ] multi-core master/slave startup·shutdown 표
- [ ] EcuM API + callout 치트시트
- [ ] BswM/ComM/WdgM과의 인터페이스 표

---

## 6. 미리 알아두면 덜 헷갈리는 포인트

1. **EcuM은 "ECU 상태를 스스로 결정하는 모듈"이 아니다.**
   R4.4 Flex에서는 BswM이 모드 전이를 결정하고, EcuM은 phase/sequence와 primitive를 제공한다.
2. **phase ≠ mode ≠ state.**
   phase는 EcuM 내부 실행 단계, mode/state는 integrator가 정의하고 RTE/BswM이 중재하는 값이다.
3. **STARTUP은 두 번에 나뉜다.** `EcuM_Init()`(Pre-OS) → `StartOS()` → `EcuM_StartupTwo()`(Post-OS).
4. **`EcuM_Init()`는 return하지 않는다.** 내부에서 `StartOS()`를 호출한다.
5. **`EcuM_StartupTwo()`는 autostart task에서 호출**되어야 한다.
6. **RUN request는 중첩되지 않는다.** 같은 user가 두 번 request하면 error.
7. **POST_RUN은 RUN release 전에 요청**해야 post-run code를 보장받는다.
8. **shutdown target은 "어디로 갈까"**, shutdown cause는 "왜 갔나"이다.
9. **wakeup event ≠ wakeup validation.** event는 pending으로 기록되고, validation을 통과해야 진짜 wakeup이다.
10. **alarm clock은 wakeup source 중 하나**지만, 시간 기반이라 별도 API와 sleep mode 처리가 있다.
11. **SLEEP에서는 OS를 shutdown하지 않는다.** SHUTDOWN과 달리 OS는 살아 있고 scheduler만 멈춘다.
12. **multi-core에서는 core마다 EcuM 인스턴스**가 있고, master가 전체 shutdown을 조정한다.
13. **EcuM은 오류를 DEM/DET로 직접 보고하지 않는다.** 필요하면 `EcuM_ErrorHook()`에서 처리한다.
14. **BswM action이 EcuM driver init을 호출할 수 있다.** (`EcuMDriverInitListBswM`)

---

## 7. 폴더 구조

```
EcuM/
├── 00_ROADMAP.md              ← 이 문서
├── 01_Concept/                ← EXP (개념) + 읽기 가이드
├── 02_Requirements/           ← SRS 4.1 (요구사항) + 요구사항 ID 표
├── 03_EcuM_Spec/              ← SWS EcuM + 요구사항/설정 Summary.xlsx
├── 04_Related_Modules/        ← BswM/ComM/WdgM/OS/Mcu/NvM 링크 + 인터페이스
├── 05_Notes/                  ← 노트 템플릿
├── 06_Diagrams/               ← Mermaid 시퀀스/상태도
└── 99_Cheatsheet/             ← API/설정/용어 요약
```
