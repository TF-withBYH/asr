# 01 — STARTUP sequence

> 근거: SWS EcuM 7.3 (p33~43), 7.10 (p90~92), Figure 3/4/5

```mermaid
sequenceDiagram
    autonumber
    participant RESET as "Reset Vector / Boot"
    participant ECUM as EcuM
    participant MCU as Mcu
    participant OS as OS
    participant SCHM as SchM
    participant BSWM as BswM
    participant INT as Integrator callouts

    RESET->>ECUM: EcuM_Init()
    Note over ECUM: StartPreOS Sequence
    ECUM->>INT: EcuM_AL_SetProgrammableInterrupts() (opt)
    ECUM->>INT: EcuM_AL_DriverInitZero()
    ECUM->>INT: EcuM_DeterminePbConfiguration()
    ECUM->>ECUM: configuration consistency check
    ECUM->>INT: EcuM_AL_DriverInitOne()
    ECUM->>MCU: Mcu_GetResetReason()
    ECUM->>ECUM: reset reason → wakeup source mapping
    ECUM->>ECUM: EcuM_SelectShutdownTarget(default)
    ECUM->>INT: EcuM_LoopDetection() (opt)
    ECUM->>OS: StartOS(ECUM_DEFAULT_APP_MODE)
    Note over ECUM,OS: EcuM_Init does not return

    OS-->>ECUM: autostart task
    Note over ECUM: StartPostOS Sequence
    ECUM->>ECUM: EcuM_StartupTwo()
    ECUM->>SCHM: SchM_Init()
    ECUM->>SCHM: SchM_StartTiming()
    ECUM->>SCHM: SchM_Start()
    ECUM->>BSWM: BswM_Init()
    Note over BSWM: 이후 BSW/SWC 초기화는<br/>BswM action list가 주도
```

## 읽는 포인트

1. `EcuM_Init()`는 **return하지 않는다.** 내부에서 `StartOS()`를 호출한다.
2. `EcuM_StartupTwo()`는 **autostart task**에서 호출되어야 한다 (SWS 8.3.2.3 caveat).
3. StartPreOS는 **최소한의 low-level init**만 한다. 가능한 많은 driver는 UP phase/BswM action에서 초기화한다.
4. `EcuM_AL_DriverInitZero`는 post-build parameter를 쓰지 않는 모듈만 초기화할 수 있다.
5. BSW 초기화는 `EcuMDriverInitListBswM` 설정을 통해 BswM이 호출한다 (SWS 7.3.7).
6. BswM_Init 이후의 RTE start / SWC start / NvM_ReadAll 등은 **integrator가 action list로 설계**한다.
