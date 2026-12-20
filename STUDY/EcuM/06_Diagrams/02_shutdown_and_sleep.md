# 02 — SHUTDOWN & SLEEP sequence

> 근거: SWS EcuM 7.4 (p43~46), 7.5 (p46~54), 7.7 (p63~65), Figure 7~14

---

## 1. SHUTDOWN (target = OFF / RESET)

```mermaid
sequenceDiagram
    autonumber
    participant BSWM as BswM
    participant ECUM as EcuM
    participant OS as OS
    participant INT as Integrator callouts

    BSWM->>ECUM: EcuM_SelectShutdownTarget(OFF or RESET, resetMode)
    BSWM->>ECUM: EcuM_GoDownHaltPoll(caller)
    Note over ECUM: SHUTDOWN Phase / OffPreOS
    ECUM->>BSWM: BswM_Deinit()
    ECUM->>OS: SchM_Deinit() (via BswM/SchM)
    ECUM->>ECUM: EcuM_GetPendingWakeupEvents()
    alt pending wakeup event
        ECUM->>ECUM: target을 RESET으로 변경
    end
    ECUM->>INT: EcuM_OnGoOffOne()
    ECUM->>OS: ShutdownOS()
    OS-->>ECUM: ShutdownHook → EcuM_Shutdown()
    Note over ECUM: OffPostOS
    ECUM->>INT: EcuM_OnGoOffTwo()
    alt target = RESET
        ECUM->>INT: EcuM_AL_Reset(resetMode)
    else target = OFF
        ECUM->>INT: EcuM_AL_SwitchOff()
    end
```

## 2. SLEEP (target = SLEEP)

```mermaid
sequenceDiagram
    autonumber
    participant BSWM as BswM
    participant ECUM as EcuM
    participant INT as Integrator callouts
    participant MCU as Mcu
    participant DRV as Wakeup source driver

    BSWM->>ECUM: EcuM_SelectShutdownTarget(SLEEP, sleepMode)
    BSWM->>ECUM: EcuM_GoDownHaltPoll(caller)
    Note over ECUM: GoSleep Sequence
    ECUM->>INT: EcuM_EnableWakeupSources(mask)
    ECUM->>INT: EcuM_GenerateRamHash() (opt)
    ECUM->>BSWM: BswM_EcuM_CurrentWakeup(NONE)
    loop while no pending/validated wakeup
        ECUM->>INT: EcuM_SleepActivity()
        ECUM->>DRV: EcuM_CheckWakeup(source)
        DRV-->>ECUM: EcuM_SetWakeupEvent(source)
    end
    Note over ECUM: WakeupRestart Sequence
    ECUM->>MCU: Mcu_SetMode(normal)
    ECUM->>INT: EcuM_DisableWakeupSources(mask)
    ECUM->>INT: EcuM_AL_DriverRestart()
    ECUM->>INT: EcuM_CheckRamHash() (opt)
    ECUM-->>BSWM: BswM_EcuM_CurrentWakeup(pending)
```

## 읽는 포인트

1. `EcuM_GoDownHaltPoll()` 하나가 **target에 따라 SHUTDOWN 또는 SLEEP**을 시작한다.
2. SLEEP에서는 **OS를 shutdown하지 않는다.** OS는 살아 있고 scheduler만 멈춘다.
3. GoSleep에서 wakeup source를 **arm**하고, WakeupRestart에서 **disarm + driver restart** 한다.
4. Halt mode는 코드를 실행하지 않고, Poll mode는 `EcuM_SleepActivity()` / `EcuM_CheckWakeup()`을 반복한다.
5. Poll loop는 pending/validated wakeup이 없을 때 계속 돈다. alarm clock만 pending이면 만료 전까지 loop가 유지된다.
6. SHUTDOWN 도중 wakeup이 오면 **shutdown을 끝까지 수행한 뒤 즉시 restart** 한다 (SWS 7.4 p43).
