# 02 — Startup test 시퀀스

> 근거: SWS HTMSS 9.1.1~9.1.2 (p26~27), SWS 7.2~7.3 (p15~17), TR 12.1.2 (p12)

---

## 1. 전체 흐름

```mermaid
sequenceDiagram
    autonumber
    participant ECUM as EcuM
    participant HTMSS as HTMSS
    participant WRAP as MSTP wrapper
    participant MSTP as MSTP
    participant MCU as Mcu
    participant HOOK as StartupTestErrorHook

    ECUM->>HTMSS: HTMSS_Init(ConfigPtr)
    HTMSS->>MCU: Mcu_GetResetReason()
    MCU-->>HTMSS: reset reason
    HTMSS->>WRAP: configure startup/shutdown tests
    WRAP->>MSTP: MSTP 설정
    alt 설정 실패
        HTMSS->>HTMSS: state = HTMSS_UNINIT
    else 설정 성공
        HTMSS->>HTMSS: state = HTMSS_INIT
    end

    ECUM->>HTMSS: HTMSS_StartTest(HTMSS_STARTUP)
    HTMSS->>WRAP: startup test trigger
    WRAP->>MSTP: test 실행
    MSTP-->>WRAP: 진행/완료
    WRAP-->>HTMSS: status
    HTMSS->>HTMSS: state = HTMSS_BUSY

    loop 결과 준비될 때까지
        ECUM->>HTMSS: HTMSS_GetTestStatus(HTMSS_STARTUP, &result)
        HTMSS->>WRAP: read status/result
        WRAP-->>HTMSS: HTMSS_STATUS_OK/NOK/INVALID
    end
    HTMSS->>HTMSS: state = HTMSS_IDLE

    alt HTMSS_STATUS_NOK
        ECUM->>HOOK: HTMSS_StartupTestErrorHook()
        HOOK->>HOOK: reset / halt / safe state 결정
    else HTMSS_STATUS_OK
        ECUM->>ECUM: 정상 startup 계속
    end
```

---

## 2. 핵심 포인트

1. `HTMSS_Init()`은 **MSTP 테스트 설정 실패 시 `HTMSS_UNINIT`** 으로 남는다.
2. Startup test는 **같은 startup phase 안에서** trigger하고 결과를 수집한다.
3. `HTMSS_StartTest()` 성공 시 `HTMSS_BUSY`.
4. 결과가 준비되면 `HTMSS_GetTestStatus()`가 결과를 채우고 `HTMSS_IDLE`로 전이한다.
5. `HTMSS_STATUS_NOK`일 때 **EcuM이 hook을 호출**한다. HTMSS가 직접 reset하지 않는다.
6. `HTMSS_STATUS_INVALID`/`UNINIT`도 integrator가 처리 방법을 정해야 한다.

---

## 3. EcuM 통합 요구

| 요구 | 내용 |
|---|---|
| `SWS_EcuM_HTMSS_00001` | Init block 1에서 `HTMSS_Init()` |
| `SWS_EcuM_HTMSS_00002` | reset reason에 따라 `HTMSS_StartTest()` |
| `SWS_EcuM_HTMSS_00003` | reset reason에 따라 `HTMSS_GetTestStatus()` |
| `SWS_EcuM_HTMSS_00004` | `NOK`이면 `HTMSS_StartupTestErrorHook()` |
