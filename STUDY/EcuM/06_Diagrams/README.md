# 06_Diagrams — EcuM 다이어그램

Mermaid 문법이라 VS Code의 *Mermaid Chart* 확장이나 [mermaid.live](https://mermaid.live)에서 바로 렌더링됩니다.
**읽기만 하지 말고, 빈 종이에 직접 다시 그려보세요.**

---

## 1. Phase 개요

```mermaid
stateDiagram-v2
    [*] --> STARTUP: reset / power on
    STARTUP --> UP: EcuM_Init → StartOS → EcuM_StartupTwo
    UP --> SHUTDOWN: EcuM_GoDownHaltPoll (target OFF/RESET)
    SHUTDOWN --> OFF: EcuM_AL_SwitchOff
    SHUTDOWN --> RESET: EcuM_AL_Reset
    RESET --> STARTUP: reset
    UP --> SLEEP: EcuM_GoDownHaltPoll (target SLEEP)
    SLEEP --> UP: wakeup validated / WakeupRestart
    OFF --> [*]
```

> 핵심: SHUTDOWN은 **OS를 종료**하고, SLEEP은 **OS를 살린 채 scheduler만 멈춘다.**
> 정상 wakeup이면 SLEEP에서 STARTUP을 다시 하지 않고 UP으로 복귀한다.
> 단, wakeup이 아니라 reset/power cycle이면 STARTUP부터 다시 시작한다.

| Phase | 진입 | 이탈 | OS 상태 |
|---|---|---|---|
| STARTUP | reset / power on | BswM_Init / SchM start | Pre-OS → OS 시작 |
| UP | startup 완료 | shutdown/sleep 요청 | OS running |
| SHUTDOWN | `EcuM_GoDownHaltPoll` (OFF/RESET) | reset 또는 switch off | OS shutdown |
| SLEEP | `EcuM_GoDownHaltPoll` (SLEEP) | wakeup + validation | OS 유지, scheduler 정지 |
| OFF | switch off | power on | 전원 없음 |

---

## 2. 상세 시퀀스

| 파일 | 흐름 | 한 줄 요약 |
|---|---|---|
| [`S2_Startup_startup_sequence.md`](S2_Startup_startup_sequence.md) | reset → EcuM_Init → StartOS → EcuM_StartupTwo → BswM | 기동 |
| [`S4_SleepWakeup_shutdown_and_sleep.md`](S4_SleepWakeup_shutdown_and_sleep.md) | RUN release → POST_RUN → target → Off/Sleep | 종료와 슬립 |
| [`S4_SleepWakeup_wakeup_validation.md`](S4_SleepWakeup_wakeup_validation.md) | wakeup event → pending → validation → restart | 깨어남 검증 |

---

## 3. 직접 그려볼 것 (연습)

1. IGN ON → STARTUP → RUN까지의 EcuM API 호출 순서
2. IGN OFF → POST_RUN → SLEEP까지의 target/cause/sequence
3. CAN wakeup 1건이 pending → validated로 바뀌는 경로
4. alarm clock만 pending일 때 Poll loop가 도는 조건
5. multi-core에서 master/slave의 shutdown 동기화
