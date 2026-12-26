# 03 — Shutdown test + reset + 다음 startup 결과 수집

> 근거: SWS HTMSS 9.1.3~9.1.6 (p28~31), TR 12.1.3 (p12~13), TR 12.2~12.3 (p13~14)

---

## 1. 전체 흐름

```mermaid
sequenceDiagram
    autonumber
    participant BSWM as BswM
    participant ECUM as EcuM
    participant HTMSS as HTMSS
    participant WRAP as MSTP wrapper
    participant MSTP as MSTP
    participant MCU as Mcu
    participant HOOK as ShutdownTestErrorHook

    BSWM->>ECUM: shutdown target = HWTEST_OFF / HWTEST_RESET
    ECUM->>HTMSS: HTMSS_StartTest(HTMSS_SHUTDOWN)
    HTMSS->>WRAP: shutdown test trigger
    WRAP->>MSTP: test 실행
    MSTP-->>WRAP: 결과 저장 + reset 요청
    WRAP-->>HTMSS: trigger status
    HTMSS->>HTMSS: state = HTMSS_BUSY

    MSTP->>MCU: reset (MCU_HWTEST_RESET)
    Note over MCU,MSTP: 테스트 결과는 reset 후에도<br/>접근 가능한 위치에 유지

    Note over ECUM,HTMSS: 다음 startup
    ECUM->>MCU: Mcu_GetResetReason()
    MCU-->>ECUM: MCU_HWTEST_RESET
    ECUM->>HTMSS: HTMSS_Init(ConfigPtr)
    HTMSS->>MCU: Mcu_GetResetReason()
    MCU-->>HTMSS: MCU_HWTEST_RESET
    ECUM->>HTMSS: HTMSS_GetTestStatus(HTMSS_SHUTDOWN, &result)
    HTMSS->>WRAP: read last shutdown result
    WRAP-->>HTMSS: HTMSS_STATUS_OK/NOK/INVALID
    HTMSS->>HTMSS: state = HTMSS_IDLE

    alt HTMSS_STATUS_NOK
        ECUM->>HOOK: HTMSS_ShutdownTestErrorHook()
        HOOK->>HOOK: reset / halt / safe state 결정
    else HTMSS_STATUS_OK
        ECUM->>ECUM: 정상 startup 계속
    end
```

---

## 2. 두 가지 shutdown 경로

| 경로 | target | reset | 결과 수집 |
|---|---|---|---|
| **HWTEST_OFF** | `ECUM_SHUTDOWN_HWTEST_OFF` | 없음/별도 | 결과를 즉시 읽거나 다음 startup에서 |
| **HWTEST_RESET** | `ECUM_SHUTDOWN_HWTEST_RESET` | `MCU_HWTEST_RESET` | 다음 startup에서 |

> SWS 9.1.4는 "MSTP가 reset을 일으킨 직후 마지막 shutdown 결과를 처리"하는
> 예를 보여준다. 9.1.5는 reset 후 결과를 수집하는 일반 흐름이다.

---

## 3. 핵심 포인트

1. Shutdown test는 **reset을 전제로** 설계되는 경우가 많다.
2. 결과는 **reset 후에도 유지되는 메모리/레지스터**에 있어야 한다.
3. `MCU_HWTEST_RESET`은 "이 reset이 shutdown test 때문"임을 식별한다.
4. `HTMSS_Init()`은 reset reason을 확인해 **shutdown 결과 수집 경로**로 분기한다.
5. `HTMSS_GetTestStatus()`는 결과가 준비된 뒤에만 유효하다.
6. 실패 시 `HTMSS_ShutdownTestErrorHook()`이 호출된다.
7. `HTMSS_StartTest()`가 성공해도 결과는 아직 없을 수 있다. `HTMSS_BUSY` 상태를 확인한다.

---

## 4. BswM / Mcu 확장

| 모듈 | 확장 | 이유 |
|---|---|---|
| BswM | `BswMEcuMShutdownTarget`에 `HWTEST_OFF`, `HWTEST_RESET` | shutdown test를 정상 shutdown 흐름에 포함 |
| Mcu | `Mcu_ResetType`에 `MCU_HWTEST_RESET` | shutdown test reset 식별 |
| EcuM | `EcuM_ShutdownTargetType`에 `ECUM_SHUTDOWN_HWTEST_OFF/RESET` | target 전달 |
