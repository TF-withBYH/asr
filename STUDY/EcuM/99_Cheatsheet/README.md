# EcuM 치트시트

> 공부하면서 계속 갱신하는 요약본. (근거: AUTOSAR CP R4.4 SRS / SWS / EXP)
> 상세: [`../00_ROADMAP.md`](../00_ROADMAP.md) · [`../03_EcuM_Spec/README.md`](../03_EcuM_Spec/README.md)

---

## 1. 핵심 용어

| 용어 | 의미 |
|---|---|
| Phase | EcuM 내부 실행 단계: `STARTUP`, `UP`, `SHUTDOWN`, `SLEEP`, `OFF` |
| Mode / State | integrator가 정의하는 ECU 상태 (예: `RUN`, `POST_RUN`). Flex에서는 BswM이 전이를 결정 |
| Wakeup Source | ECU를 깨울 수 있는 하드웨어/소프트웨어 이벤트 (CAN, LIN, GPT, ICU, power, reset 등) |
| Wakeup Event | wakeup source가 감지한 사건. `PENDING` → `VALIDATED` / `EXPIRED` |
| Validation | wakeup event가 "진짜"인지 확인하는 절차 |
| Alarm Clock | 절대/상대 시각으로 ECU를 깨우는 타이머 |
| Shutdown Target | 어디로 갈지: `SLEEP` / `RESET` / `OFF` |
| Shutdown Mode | target이 SLEEP이면 sleep mode, RESET이면 reset mode |
| Shutdown Cause | 왜 종료하는지 (integrator-defined) |
| Callout | EcuM이 호출하지만 integrator/MCAL이 구현하는 함수 (`EcuM_AL_*`, `EcuM_OnGoOff*` 등) |
| Halt / Poll | SLEEP 중 MCU를 멈추는 방식(Halt) vs 코드를 돌며 확인하는 방식(Poll) |
| Master / Slave Core | multi-core에서 전체 startup/shutdown을 조정하는 core와 따르는 core |

---

## 2. Phase 한눈에 보기

| Phase | 진입 | 주요 동작 | 이탈 |
|---|---|---|---|
| `STARTUP` | reset / power on | StartPreOS → StartOS → StartPostOS → SchM/BswM init | BswM_Init / SchM start |
| `UP` | startup 완료 | BswM 주도 mode 전이, EcuM은 wakeup/alarm/RUN request 처리 | shutdown/sleep 요청 |
| `SHUTDOWN` | `EcuM_GoDownHaltPoll` (OFF/RESET) | BswM/SchM de-init → `ShutdownOS` → reset/switch off | reset 또는 OFF |
| `SLEEP` | `EcuM_GoDownHaltPoll` (SLEEP) | wakeup source arm → Halt/Poll → WakeupRestart | wakeup validated |
| `OFF` | switch off | 전원 없음 | power on |

> **SHUTDOWN vs SLEEP**
> - SHUTDOWN: OS를 `ShutdownOS()`로 종료한다.
> - SLEEP: OS는 살아 있고 scheduler만 멈춘다. wakeup 후 UP으로 복귀한다.

---

## 3. STARTUP / SHUTDOWN / SLEEP 순서

### STARTUP
1. `EcuM_Init()`
2. `EcuM_AL_SetProgrammableInterrupts()` (opt)
3. `EcuM_AL_DriverInitZero()`
4. `EcuM_DeterminePbConfiguration()`
5. configuration consistency check
6. `EcuM_AL_DriverInitOne()`
7. `Mcu_GetResetReason()` → wakeup source mapping
8. default shutdown target 선택
9. `EcuM_LoopDetection()` (opt)
10. `StartOS()`
11. (autostart task) `EcuM_StartupTwo()`
12. `SchM_Init()` → `SchM_StartTiming()` → `SchM_Start()`
13. `BswM_Init()`
14. 이후 BSW/SWC 초기화는 BswM action list

### SHUTDOWN (OFF/RESET)
1. `EcuM_SelectShutdownTarget(OFF/RESET, mode)`
2. `EcuM_GoDownHaltPoll(caller)`
3. `BswM_Deinit()` / `SchM_Deinit()`
4. `EcuM_GetPendingWakeupEvents()` → pending이면 target을 RESET으로 변경
5. `EcuM_OnGoOffOne()`
6. `ShutdownOS()`
7. ShutdownHook → `EcuM_Shutdown()`
8. `EcuM_OnGoOffTwo()`
9. `EcuM_AL_Reset()` 또는 `EcuM_AL_SwitchOff()`

### SLEEP
1. `EcuM_SelectShutdownTarget(SLEEP, sleepMode)`
2. `EcuM_GoDownHaltPoll(caller)`
3. `EcuM_EnableWakeupSources(mask)`
4. `EcuM_GenerateRamHash()` (opt)
5. `BswM_EcuM_CurrentWakeup(NONE)`
6. Halt 또는 Poll loop
7. wakeup 감지 → `EcuM_SetWakeupEvent()`
8. `Mcu_SetMode(normal)`
9. `EcuM_DisableWakeupSources(mask)`
10. `EcuM_AL_DriverRestart()`
11. `EcuM_CheckRamHash()` (opt)
12. `BswM_EcuM_CurrentWakeup(pending)`

---

## 4. API 정리

### 4.1 초기화 / 종료

| API | 호출자 | 역할 |
|---|---|---|
| `EcuM_Init()` | startup code | Pre-OS startup, `StartOS()` 호출, **return 안 함** |
| `EcuM_StartupTwo()` | autostart task | Post-OS startup (SchM/BswM init) |
| `EcuM_Shutdown()` | shutdown hook | OffPostOS 수행 (reset/switch off) |
| `EcuM_GoDownHaltPoll(caller)` | BswM/SW-C | target에 따라 SLEEP/RESET/OFF 진입 |
| `EcuM_MainFunction()` | SchM | wakeup/alarm/validation 주기 처리 |
| `EcuM_GetVersionInfo()` | - | 버전 |

### 4.2 상태 / RUN·POST_RUN

| API | 호출자 | 역할 |
|---|---|---|
| `EcuM_SetState(state)` | BswM | ECU state 설정 + RTE mode 통지 |
| `EcuM_RequestRUN(user)` | SWC/BSW | RUN 유지 요청 (중첩 불가) |
| `EcuM_ReleaseRUN(user)` | SWC/BSW | RUN 요청 해제 |
| `EcuM_RequestPOST_RUN(user)` | SWC/BSW | POST_RUN 유지 요청 |
| `EcuM_ReleasePOST_RUN(user)` | SWC/BSW | POST_RUN 요청 해제 |

> R4.4 SWS에는 `EcuM_GetState()`가 없습니다.

### 4.3 Shutdown

| API | 역할 |
|---|---|
| `EcuM_SelectShutdownTarget(target, mode)` | 다음 shutdown target/mode 선택 |
| `EcuM_GetShutdownTarget(&target, &mode)` | 현재 target 조회 |
| `EcuM_GetLastShutdownTarget(&target, &mode)` | 마지막 wakeup/power-up 시점 target |
| `EcuM_SelectShutdownCause(cause)` | shutdown 원인 선택 |
| `EcuM_GetShutdownCause(&cause)` | shutdown 원인 조회 |

### 4.4 Wakeup

| API | 호출자 | 역할 |
|---|---|---|
| `EcuM_GetPendingWakeupEvents()` | - | pending event 조회 |
| `EcuM_ClearWakeupEvent(source)` | - | pending clear |
| `EcuM_GetValidatedWakeupEvents()` | - | validated 조회 |
| `EcuM_GetExpiredWakeupEvents()` | - | expired 조회 |
| `EcuM_CheckWakeup(source)` | driver callback | wakeup 후보 확인 |
| `EcuM_SetWakeupEvent(source)` | driver callback | pending event 기록 |
| `EcuM_ValidateWakeupEvent(source)` | driver callback | validation 통과 통지 |

### 4.5 Alarm Clock

| API | 역할 |
|---|---|
| `EcuM_SetRelWakeupAlarm(user, time)` | 상대 시간 alarm |
| `EcuM_SetAbsWakeupAlarm(user, time)` | 절대 시간 alarm |
| `EcuM_AbortWakeupAlarm(user)` | alarm 취소 |
| `EcuM_GetCurrentTime(&time)` | 현재 시각 |
| `EcuM_GetWakeupTime(&time)` | wakeup 시각 |
| `EcuM_SetClock(time)` | clock 설정 |

### 4.6 Boot Target

| API | 역할 |
|---|---|
| `EcuM_SelectBootTarget(target)` | 다음 boot 대상 선택 |
| `EcuM_GetBootTarget(&target)` | boot 대상 조회 |

---

## 5. 주요 타입 / 상수

| 이름 | 값 / 의미 |
|---|---|
| `EcuM_WakeupSourceType` | uint32 bitfield. bit0 power, bit1 reset, bit2 internal reset, bit3 internal WDG, bit4 external WDG, bit5~31 config |
| `EcuM_WakeupStatusType` | `ECUM_WKSTATUS_NONE` / `PENDING` / `VALIDATED` / `EXPIRED` |
| `EcuM_ShutdownTargetType` | `ECUM_SHUTDOWN_TARGET_SLEEP` / `RESET` / `OFF` |
| `EcuM_ResetType` | `ECUM_RESET_MCU` / `ECUM_RESET_WDG` / ... |
| `EcuM_BootTargetType` | `ECUM_BOOT_TARGET_APP` / `OEM_BOOTLOADER` / `SYS_BOOTLOADER` |
| `EcuM_UserType` | 설정 시 정의되는 user ID |

---

## 6. 설정 컨테이너

| 컨테이너 | 역할 |
|---|---|
| `EcuMGeneral` | 일반 설정 (DevErrorDetect 등) |
| `EcuMCommonConfiguration` | sleep mode / reset mode / shutdown target 공통 |
| `EcuMDefaultShutdownTarget` | 기본 shutdown target |
| `EcuMDriverInitListZero` | StartPreOS init block 0 |
| `EcuMDriverInitListOne` | StartPreOS init block I |
| `EcuMDriverRestartList` | WakeupRestart 시 재초기화 목록 |
| `EcuMSleepMode` | sleep mode별 wakeup source/sequence |
| `EcuMWakeupSource` | wakeup source |
| `EcuMFlexGeneral` / `EcuMFlexConfiguration` | Flex 구성 |
| `EcuMAlarmClock` | alarm clock |
| `EcuMDriverInitListBswM` | BswM이 호출할 BSW init 목록 |
| `EcuMFlexUserConfig` / `EcuMGoDownAllowedUsers` | user별 권한 |
| `EcuMResetMode` | reset 종류 |
| `EcuMSetClockAllowedUsers` | clock 설정 허용 user |
| `EcuMShutdownCause` | shutdown cause |

---

## 7. BswM / ComM / WdgM 연결

| 상대 | 방향 | API / action | 언제 |
|---|---|---|---|
| BswM | EcuM → BswM | `BswM_EcuM_CurrentState()` | ECU state 변경 시 |
| BswM | EcuM → BswM | `BswM_EcuM_RequestedState()` | RUN/POST_RUN 중재 결과 |
| BswM | EcuM → BswM | `BswM_EcuM_CurrentWakeup()` | wakeup 상태 변경 시 |
| BswM | BswM → EcuM | `EcuM_SetState()` | BswM이 mode 전이를 확정 |
| BswM | BswM → EcuM | `EcuM_SelectShutdownTarget()` | shutdown target 결정 |
| BswM | BswM → EcuM | `EcuM_GoDownHaltPoll()` | 실제 종료/슬립 시작 |
| BswM | BswM → EcuM | `EcuM_AL_DriverInitBswM_<x>()` | BSW init action |
| ComM | EcuM → ComM | `ComM_EcuM_WakeUpIndication()` | 채널 wakeup |
| ComM | EcuM → ComM | `ComM_EcuM_PNCWakeUpIndication()` | PNC wakeup |
| ComM | BswM → ComM | `ComM_CommunicationAllowed()` | 통신 허용 |
| WdgM | EcuM → WdgM | `WdgM_DeInit()` | SLEEP 진입 |
| WdgM | WdgM → BswM | `BswM_WdgM_RequestPartitionReset()` | 감시 실패 |
| OS | EcuM → OS | `StartOS()`, `ShutdownOS()`, `ShutdownAllCores()` | startup/shutdown |
| Mcu | EcuM → Mcu | `Mcu_GetResetReason()`, `Mcu_SetMode()`, `Mcu_PerformReset()` | reset/sleep |

---

## 8. 헷갈리기 쉬운 포인트

1. **EcuM은 스스로 ECU mode를 결정하지 않는다.** Flex에서는 BswM이 결정한다.
2. **phase와 mode/state는 다르다.** phase는 EcuM 내부 단계, mode/state는 integrator 정의 값.
3. **`EcuM_Init()`는 return하지 않는다.** `StartOS()`까지 수행한다.
4. **`EcuM_StartupTwo()`는 autostart task**에서 호출해야 한다.
5. **RUN request는 중첩되지 않는다.** 같은 user의 중복 request는 error.
6. **POST_RUN은 RUN release 전에 요청**해야 post-run code가 보장된다.
7. **target과 cause는 다르다.** target=어디로, cause=왜.
8. **SLEEP은 OS를 shutdown하지 않는다.** scheduler만 멈춘다.
9. **wakeup event ≠ validated wakeup.** pending → validation을 거쳐야 한다.
10. **alarm clock은 wakeup source 중 하나**지만 시간 기반 API/처리가 별도다.
11. **EcuM은 DEM/DET로 직접 오류를 보고하지 않는다.** `EcuM_ErrorHook()`에서 처리.
12. **multi-core에서는 core마다 EcuM 인스턴스**가 있고, master가 전체를 조정한다.
13. **SHUTDOWN 중 wakeup이 와도 shutdown을 끝낸 뒤 restart** 한다.
14. **Halt는 코드를 실행하지 않고, Poll은 코드를 실행**한다.

---

## 9. Self-test (답을 가리고 풀어보기)

1. EcuM의 5개 phase를 순서대로 쓰시오.
2. `EcuM_Init()`와 `EcuM_StartupTwo()`의 차이는?
3. `EcuM_GoDownHaltPoll()` 하나로 SHUTDOWN과 SLEEP이 모두 시작되는 이유는?
4. wakeup event의 4가지 상태는?
5. `EcuM_SetWakeupEvent()`와 `EcuM_ValidateWakeupEvent()`의 차이는?
6. `EcuM_RequestRUN()`을 두 번 호출하면?
7. POST_RUN을 RUN release 전에 요청해야 하는 이유는?
8. shutdown target 3가지와 각각의 callout은?
9. SLEEP에서 OS는 어떻게 되나?
10. BswM이 EcuM에 지시할 수 있는 API 3개는?
11. EcuM이 ComM에 wakeup을 알리는 API 2개는?
12. SLEEP 진입 시 WdgM은 어떻게 되나?

<details>
<summary>정답 보기</summary>

1. `STARTUP` → `UP` → `SHUTDOWN` → `SLEEP` / `OFF`
2. `EcuM_Init()`는 Pre-OS startup 후 `StartOS()`를 호출하고 return하지 않는다. `EcuM_StartupTwo()`는 OS 시작 후 autostart task에서 Post-OS startup(SchM/BswM init)을 수행한다.
3. `EcuM_GoDownHaltPoll()`은 미리 선택된 shutdown target을 보고 SLEEP/RESET/OFF 중 하나로 분기한다.
4. `NONE`, `PENDING`, `VALIDATED`, `EXPIRED`
5. `SetWakeupEvent`는 wakeup 후보를 pending으로 기록하고, `ValidateWakeupEvent`는 validation을 통과했음을 알린다.
6. error (`ECUM_E_MULTIPLE_RUN_REQUESTS`)
7. RUN을 먼저 release하면 해당 SWC가 POST_RUN code를 실행할 기회를 잃을 수 있다.
8. `SLEEP` → (sleep sequence, wakeup source arm), `RESET` → `EcuM_AL_Reset`, `OFF` → `EcuM_AL_SwitchOff`
9. OS는 shutdown되지 않고 살아 있으며 scheduler만 멈춘다.
10. `EcuM_SetState()`, `EcuM_SelectShutdownTarget()`, `EcuM_GoDownHaltPoll()`
11. `ComM_EcuM_WakeUpIndication()`, `ComM_EcuM_PNCWakeUpIndication()`
12. EcuM이 `WdgM_DeInit()`을 호출해 watchdog trigger condition을 shutdown용으로 바꾸고 WdgM을 정지한다.

</details>

---

## 10. 문서 페이지 지도

| 주제 | EXP | SRS | SWS |
|---|---|---|---|
| phase 개요 | p33~39 | - | 7.1 (p27~31) |
| STARTUP | p33~39 | 4.1.1, 4.1.3 | 7.3 (p33~43) |
| Mode Handling | p33~39 | 4.1.1.2 | 7.10 (p90~92) |
| SHUTDOWN | p33~39 | 4.1.1.2 | 7.4 (p43~46), 7.7 (p63~65) |
| SLEEP/WAKEUP | p33~39 | 4.1.1.1.2.5~6, 4.1.3.1.2 | 7.5 (p46~54), 7.6 (p54~63) |
| Alarm Clock | - | 4.1.3.1.2 | 7.8 (p65~68) |
| Multi-core | - | 4.1.3.1.3 | 7.9 (p68~90) |
| API | - | - | Ch8 (p96~151) |
| Sequence | - | - | Ch9 (p152~173) |
| Config | - | - | Ch10 (p174~194) |
