# 03_EcuM_Spec — SWS EcuM 읽기 지도

> 원본: [`AUTOSAR_SWS_ECUStateManager.pdf`](AUTOSAR_SWS_ECUStateManager.pdf) (R4.4, 195p)
> 요구사항/설정 요약: [`AUTOSAR_SWS_ECUStateManager_Summary.xlsx`](AUTOSAR_SWS_ECUStateManager_Summary.xlsx)
> 문서 ID 078

---

## 1. 챕터 지도

| 장 | 페이지 | 내용 | 우선순위 |
|---|---|---|---|
| 1 | p11~12 | 소개, Fixed/Flex 호환 | ★★ |
| 5 | p17~19 | OS / SchM / BswM / SWC 의존성 | ★★ |
| 6 | p21~26 | 요구사항 추적성 | ★ |
| **7.1** | **p27~31** | **phase 개요 (STARTUP/UP/SHUTDOWN/SLEEP/OFF)** | ★★★ |
| 7.2 | p32~33 | 모듈 구조/관계 | ★★ |
| **7.3** | **p33~43** | **STARTUP: StartPreOS / StartPostOS / driver init / BSW init** | ★★★ |
| **7.4** | **p43~46** | **SHUTDOWN: OffPreOS / OffPostOS** | ★★★ |
| **7.5** | **p46~54** | **SLEEP: GoSleep / Halt / Poll / WakeupRestart** | ★★★ |
| **7.6** | **p54~63** | **UP: alarm clock / wakeup source / WakeupValidation** | ★★★ |
| 7.7 | p63~65 | Shutdown Targets (SLEEP/RESET/OFF) | ★★★ |
| 7.8 | p65~68 | Alarm Clock | ★★ |
| 7.9 | p68~90 | MultiCore (master/slave, core별 sequence) | ★★ |
| 7.10 | p90~92 | EcuM Mode Handling (RUN/POST_RUN) | ★★★ |
| 7.11 | p92~93 | Bootloader / CDD / startup·shutdown 오류 | ★ |
| 7.12~7.14 | p93~95 | Error classification / detection / notification | ★ |
| 8 | p96~151 | API / callback / callout / expected interface | ★★★ |
| 9 | p152~173 | Sequence charts (state / wakeup) | ★★★ |
| 10 | p174~194 | Configuration containers | ★★ |

---

## 2. 먼저 읽을 순서

```
7.1 phase
  → 7.3 STARTUP
  → 7.10 Mode Handling
  → 7.4 SHUTDOWN + 7.7 Shutdown Targets
  → 7.5 SLEEP
  → 7.6 UP (WakeupValidation)
  → 7.8 Alarm Clock
  → 9 Sequence Charts
  → 8 API
  → 7.9 MultiCore
  → 10 Configuration
```

> 7.9 MultiCore는 마지막에 읽는 것이 좋습니다. 7.1~7.8의 single-core 흐름을 먼저 이해해야
> master/slave 동기화가 읽힙니다.

---

## 3. API 지도

### 3.1 초기화 / 종료

| API | 호출자 | 역할 | 페이지 |
|---|---|---|---|
| `EcuM_Init()` | startup code | Pre-OS startup 수행, `StartOS()` 호출, **return 안 함** | p103 |
| `EcuM_StartupTwo()` | autostart task | Post-OS startup (SchM/BswM init) | p103~104 |
| `EcuM_Shutdown()` | shutdown hook | OffPostOS 수행 (reset 또는 switch off) | p104 |
| `EcuM_GoDownHaltPoll(caller)` | BswM/SW-C | target에 따라 SLEEP/RESET/OFF 진입 | p102~103 |
| `EcuM_MainFunction()` | SchM | wakeup 검사 / validation / alarm 처리 | p118 |
| `EcuM_GetVersionInfo()` | - | 버전 | p102 |

### 3.2 상태 / RUN·POST_RUN

| API | 호출자 | 역할 | 페이지 |
|---|---|---|---|
| `EcuM_SetState(state)` | BswM | ECU state 설정 + RTE mode 통지 | p104~105 |
| `EcuM_RequestRUN(user)` | SWC/BSW | RUN 유지 요청 (중첩 불가) | p105 |
| `EcuM_ReleaseRUN(user)` | SWC/BSW | RUN 요청 해제 | p106 |
| `EcuM_RequestPOST_RUN(user)` | SWC/BSW | POST_RUN 유지 요청 | p106~107 |
| `EcuM_ReleasePOST_RUN(user)` | SWC/BSW | POST_RUN 요청 해제 | p107 |

> R4.4 SWS에는 `EcuM_GetState()`가 **없습니다.** 현재 state는 BswM/RTE 쪽에서 관리한다고 이해하세요.

### 3.3 Shutdown 관리

| API | 역할 | 페이지 |
|---|---|---|
| `EcuM_SelectShutdownTarget(target, mode)` | 다음 shutdown target/mode 선택 | p107~108 |
| `EcuM_GetShutdownTarget(&target, &mode)` | 현재 선택된 target 조회 | p108~109 |
| `EcuM_GetLastShutdownTarget(&target, &mode)` | 마지막 wakeup/power-up 시점의 target | p109~110 |
| `EcuM_SelectShutdownCause(cause)` | shutdown 원인 선택 | p110 |
| `EcuM_GetShutdownCause(&cause)` | shutdown 원인 조회 | p111 |

### 3.4 Wakeup

| API | 호출자 | 역할 | 페이지 |
|---|---|---|---|
| `EcuM_GetPendingWakeupEvents()` | - | pending event 조회 | p111~112 |
| `EcuM_ClearWakeupEvent(source)` | - | pending event clear | p112 |
| `EcuM_GetValidatedWakeupEvents()` | - | validated event 조회 | p112 |
| `EcuM_GetExpiredWakeupEvents()` | - | expired event 조회 | p113 |
| `EcuM_CheckWakeup(source)` | driver callback | wakeup 후보 확인 | p119 |
| `EcuM_SetWakeupEvent(source)` | driver callback | wakeup event 기록 (pending) | p119~120 |
| `EcuM_ValidateWakeupEvent(source)` | driver callback | event validation | p120 |

### 3.5 Alarm clock

| API | 역할 | 페이지 |
|---|---|---|
| `EcuM_SetRelWakeupAlarm(user, time)` | 상대 시간 alarm 설정 | p113~114 |
| `EcuM_SetAbsWakeupAlarm(user, time)` | 절대 시간 alarm 설정 | p114~115 |
| `EcuM_AbortWakeupAlarm(user)` | alarm 취소 | p115 |
| `EcuM_GetCurrentTime(&time)` | 현재 시각 | p115 |
| `EcuM_GetWakeupTime(&time)` | wakeup 시각 | p116 |
| `EcuM_SetClock(time)` | clock 설정 | p116 |

### 3.6 Boot target

| API | 역할 | 페이지 |
|---|---|---|
| `EcuM_SelectBootTarget(target)` | 다음 boot 대상 선택 | p117 |
| `EcuM_GetBootTarget(&target)` | boot 대상 조회 | p117 |

### 3.7 주요 callout (integrator 구현)

| Callout | 시점 | 역할 | 페이지 |
|---|---|---|---|
| `EcuM_AL_SetProgrammableInterrupts` | StartPreOS | 인터럽트 우선순위 설정 | p122 |
| `EcuM_AL_DriverInitZero` | StartPreOS | init block 0 | p122 |
| `EcuM_DeterminePbConfiguration` | StartPreOS | post-build config pointer 반환 | p123 |
| `EcuM_AL_DriverInitOne` | StartPreOS | init block I | p123 |
| `EcuM_LoopDetection` | StartPreOS | reset loop 감지 | p124 |
| `EcuM_OnGoOffOne` | OffPreOS | shutdown 전처리 | p125 |
| `EcuM_OnGoOffTwo` | OffPostOS | shutdown 후처리 | p125 |
| `EcuM_AL_SwitchOff` | OffPostOS | 전원 차단 | p125 |
| `EcuM_AL_Reset` | OffPostOS | reset 수행 | p126 |
| `EcuM_EnableWakeupSources` | GoSleep | wakeup source arm | p126 |
| `EcuM_GenerateRamHash` | GoSleep | RAM 무결성 hash 생성 | p127 |
| `EcuM_SleepActivity` | Poll | sleep 중 주기 작업 | p128 |
| `EcuM_StartCheckWakeup` | Sleep | wakeup 확인 시작 | p128 |
| `EcuM_CheckWakeup` | Poll | wakeup source polling | p129 |
| `EcuM_EndCheckWakeup` | Sleep | wakeup 확인 종료 | p129 |
| `EcuM_CheckRamHash` | WakeupRestart | RAM 무결성 검사 | p130 |
| `EcuM_DisableWakeupSources` | WakeupRestart | wakeup source 해제 | p131 |
| `EcuM_AL_DriverRestart` | WakeupRestart | driver 재초기화 | p131 |
| `EcuM_StartWakeupSources` | UP | wakeup source 시작 | p133 |
| `EcuM_CheckValidation` | UP | validation 시작 | p133 |
| `EcuM_StopWakeupSources` | UP | wakeup source 중지 | p134 |
| `EcuM_ErrorHook` | error | 사용자 오류 처리 | p121 |

---

## 4. 설정 컨테이너 지도 (Ch10)

### 4.1 Common

| 컨테이너 | 페이지 | 역할 |
|---|---|---|
| `EcuM` | p174 | 모듈 루트 |
| `EcuMGeneral` | p174~176 | 일반 설정 (DevErrorDetect 등) |
| `EcuMConfiguration` | p176 | 설정 묶음 |
| `EcuMCommonConfiguration` | p176~178 | sleep mode / reset mode / shutdown target 공통 |
| `EcuMDefaultShutdownTarget` | p178~179 | 기본 shutdown target |
| `EcuMDriverInitListZero` | p180 | StartPreOS init block 0 |
| `EcuMDriverInitListOne` | p179 | StartPreOS init block I |
| `EcuMDriverRestartList` | p180~181 | WakeupRestart 시 재초기화 |
| `EcuMDriverInitItem` | p181~182 | init 함수 1개 |
| `EcuMSleepMode` | p182~184 | sleep mode별 wakeup source/sequence |
| `EcuMWakeupSource` | p184~186 | wakeup source 설정 |

### 4.2 Flex

| 컨테이너 | 페이지 | 역할 |
|---|---|---|
| `EcuMFlexGeneral` | p186~188 | Flex 일반 설정 |
| `EcuMFlexConfiguration` | p188~190 | Flex 구성 |
| `EcuMAlarmClock` | p190~191 | alarm clock |
| `EcuMDriverInitListBswM` | p191 | BswM이 호출할 BSW init 목록 |
| `EcuMFlexUserConfig` | p191~192 | user별 RUN/POST_RUN 허용 |
| `EcuMGoDownAllowedUsers` | p192 | GoDown 허용 user |
| `EcuMResetMode` | p192~193 | reset 종류 |
| `EcuMSetClockAllowedUsers` | p193 | clock 설정 허용 user |
| `EcuMShutdownCause` | p194 | shutdown cause |

---

## 5. 이 챕터에서 답할 것

- [ ] STARTUP/UP/SHUTDOWN/SLEEP/OFF 각 phase의 진입/이탈 조건
- [ ] `EcuM_Init` → `StartOS` → `EcuM_StartupTwo` 흐름
- [ ] BswM/SchM/RTE init 순서
- [ ] `EcuM_GoDownHaltPoll` 하나로 SLEEP/SHUTDOWN이 갈리는 조건
- [ ] wakeup source의 pending/validated/expired 상태 전이
- [ ] alarm clock이 sleep loop를 깨우는 조건
- [ ] master/slave core의 startup/shutdown 동기화
- [ ] BswM action과 EcuM API의 대응 관계

---

## 6. 연결 문서

- 개념: [`../01_Concept/README.md`](../01_Concept/README.md)
- 요구사항: [`../02_Requirements/README.md`](../02_Requirements/README.md)
- 다이어그램: [`../06_Diagrams/README.md`](../06_Diagrams/README.md)
- 치트시트: [`../99_Cheatsheet/README.md`](../99_Cheatsheet/README.md)
