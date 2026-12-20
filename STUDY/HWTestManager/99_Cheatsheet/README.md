# HWTestManager (HTMSS) 치트시트

> 공부하면서 계속 갱신하는 요약본. (근거: AUTOSAR CP R4.4 SRS / SWS / TR)
> 상세: [`../00_ROADMAP.md`](../00_ROADMAP.md) · [`../03_HWTestManager_Spec/README.md`](../03_HWTestManager_Spec/README.md)

---

## 1. 핵심 용어

| 용어 | 의미 |
|---|---|
| HTMSS | Hardware Test Management startup/shutdown. BSW 서비스 계층 모듈 |
| MSTP | Microcontroller Specific Test Package. 반도체 벤더의 실제 HW 테스트 라이브러리 |
| MSTP wrapper | MSTP를 AUTOSAR 모듈에서 호출 가능하게 감싼 구현체 |
| BIST | Built-In Self Test |
| Startup test | ECU startup phase에서 실행되는 테스트 |
| Shutdown test | ECU shutdown phase에서 실행되는 테스트. reset 후 결과 수집 가능 |
| Destructive test | 실행 후 재초기화 없이는 원상 복구 불가 |
| Non-destructive test | 실행 후 원상 복구 가능 |
| Test Group | `STARTUP` / `SHUTDOWN` / `STARTUP_SHUTDOWN` |
| Test Signature | 테스트 대상 hardware resource 식별자 |
| Error Hook | 테스트 실패 시 integrator가 구현하는 callout |

---

## 2. 모듈 상태

| 상태 | 의미 |
|---|---|
| `HTMSS_UNINIT` | 초기화 전 |
| `HTMSS_INIT` | 초기화 완료 |
| `HTMSS_BUSY` | 테스트 진행 중/시작되지 않음 |
| `HTMSS_IDLE` | 테스트 완료, 대기 없음 |

```text
UNINIT --Init 성공--> INIT --StartTest 성공--> BUSY --GetTestStatus 완료--> IDLE
UNINIT --MSTP 설정 실패--> UNINIT
INIT/IDLE --StartTest--> BUSY
```

---

## 3. 타입 / 상수

| 이름 | 값 | 의미 |
|---|---|---|
| `HTMSS_STARTUP` | - | startup 전용 |
| `HTMSS_SHUTDOWN` | - | shutdown 전용 |
| `HTMSS_STARTUP_SHUTDOWN` | - | 양쪽 모두 |
| `HTMSS_STATUS_OK` | - | PASS |
| `HTMSS_STATUS_NOK` | - | FAIL |
| `HTMSS_STATUS_INVALID` | - | invalid |
| `HTMSS_STATUS_UNINIT` | - | uninitialized |
| `HTMSS_E_NOT_INIT` | `0x01` | 초기화 전 호출 |
| `HTMSS_E_NULL_POINTER` | `0x02` | NULL pointer |
| `HTMSS_E_PARAM_INVALID` | `0x03` | 잘못된 parameter |
| `HTMSS_E_BUSY` | `0x04` | 테스트 진행 중 재요청 |

---

## 4. API 정리

| API | 호출자 | 역할 |
|---|---|---|
| `HTMSS_Init(const HTMSS_TestCfgType *ConfigPtr)` | EcuM | HTMSS/MSTP 초기화, 테스트 설정, reset reason 확인 |
| `HTMSS_StartTest(HTMSS_TestGroupType GrpId)` | EcuM | MSTP 테스트 실행 trigger |
| `HTMSS_GetTestStatus(HTMSS_TestGroupType GrpId, HTMSS_TestResultType *Ptr)` | EcuM / RTE | 결과 수집/반환 |
| `HTMSS_GetVersionInfo(Std_VersionInfoType *Ptr)` | - | 버전 정보 |
| `HTMSS_StartupTestErrorHook(void)` | EcuM | startup 실패 callout |
| `HTMSS_ShutdownTestErrorHook(void)` | EcuM | shutdown 실패 callout |

> `HTMSS_GetTestStatus()`의 OUT pointer가 NULL이면 결과는 쓰지 않고 status만 반환한다.

---

## 5. 설정 컨테이너

| 컨테이너 | 역할 |
|---|---|
| `HTTMS` | 모듈 루트, `VARIANT-PRE-COMPILE` |
| `HTTMSSGeneral` | `HTMSSDevErrorDetect`, `HTMSSVersionInfoApi` |
| `HTTMSSConfigSet` | 테스트 설정 set의 base (구현별 하위 파라미터) |

> SWS 10.1은 예시이며, 실제 테스트/resource 파라미터는 integrator/벤더가 확장한다.

---

## 6. EcuM / BswM / Mcu 확장

| 모듈 | 확장 | 값/API |
|---|---|---|
| EcuM | startup에서 HTMSS 호출 | `HTMSS_Init`, `HTMSS_StartTest`, `HTMSS_GetTestStatus` |
| EcuM | shutdown에서 HTMSS 호출 | `HTMSS_StartTest(SHUTDOWN)` |
| EcuM | 실패 hook 호출 | `HTMSS_StartupTestErrorHook`, `HTMSS_ShutdownTestErrorHook` |
| BswM | shutdown target | `HWTEST_OFF`, `HWTEST_RESET` |
| Mcu | reset type | `MCU_HWTEST_RESET` |
| EcuM | shutdown target type | `ECUM_SHUTDOWN_HWTEST_OFF`, `ECUM_SHUTDOWN_HWTEST_RESET` |

---

## 7. 시퀀스 요약

### Startup

```text
EcuM: HTMSS_Init()
  → Mcu_GetResetReason()
  → MSTP configure(startup/shutdown)
  → state=INIT
EcuM: HTMSS_StartTest(STARTUP)
  → state=BUSY
EcuM: HTMSS_GetTestStatus(STARTUP, &r)
  → state=IDLE
  → r==NOK ? HTMSS_StartupTestErrorHook() : continue
```

### Shutdown

```text
BswM: shutdown target=HWTEST_OFF/RESET
EcuM: HTMSS_StartTest(SHUTDOWN)
  → state=BUSY
MSTP: test + reset (MCU_HWTEST_RESET)
-- next startup --
EcuM: Mcu_GetResetReason()==MCU_HWTEST_RESET
EcuM: HTMSS_Init()
EcuM: HTMSS_GetTestStatus(SHUTDOWN, &r)
  → r==NOK ? HTMSS_ShutdownTestErrorHook() : continue
```

---

## 8. 헷갈리기 쉬운 포인트

1. **HTMSS는 테스트를 구현하지 않는다.** MSTP orchestration만 한다.
2. **MSTP는 AUTOSAR 모듈이 아닐 수 있다.** wrapper가 경계다.
3. **Startup 결과는 즉시, shutdown 결과는 reset 후** 수집한다.
4. **Shutdown test는 reset을 전제로 하는 경우가 많다.**
5. **HTMSS는 reset/halt를 결정하지 않는다.** Hook(integrator)이 결정한다.
6. **NVM/DEM은 HTMSS 범위 밖**이다.
7. **`HTMSS_STATUS_INVALID`와 `UNINIT`을 구분**해야 한다.
8. **`TestSignature`의 의미는 integrator가 정의**한다.
9. **BswM shutdown target 확장**이 shutdown test 통합의 핵심이다.
10. **EcuM이 orchestration의 중심**이다.

---

## 9. Self-test (답을 가리고 풀어보기)

1. HTMSS와 MSTP의 역할 차이는?
2. HTMSS의 4가지 기능 그룹은?
3. Test Group 3가지는?
4. Test Status 4가지는?
5. HTMSS 상태 4가지는?
6. `HTMSS_Init()`이 `Mcu_GetResetReason()`을 호출하는 이유는?
7. `HTMSS_StartTest()` 성공 후 상태는?
8. `HTMSS_GetTestStatus()`의 OUT pointer가 NULL이면?
9. Startup 실패 시 어떤 hook이 호출되나?
10. Shutdown 실패 결과는 언제 수집하나?
11. BswM이 추가하는 shutdown target 2개는?
12. Mcu가 추가하는 reset type은?
13. DET error 4가지는?
14. NVM/DEM 책임은 누구에게 있나?
15. `HTMSS_STATUS_NOK`일 때 reset을 결정하는 주체는?

<details>
<summary>정답 보기</summary>

1. MSTP가 실제 테스트를 실행하고, HTMSS는 설정/trigger/결과 수집을 담당한다.
2. 초기화, 테스트 설정, 실행 trigger, 결과 제공.
3. `HTMSS_STARTUP`, `HTMSS_SHUTDOWN`, `HTMSS_STARTUP_SHUTDOWN`.
4. `HTMSS_STATUS_OK`, `NOK`, `INVALID`, `UNINIT`.
5. `HTMSS_UNINIT`, `HTMSS_INIT`, `HTMSS_BUSY`, `HTMSS_IDLE`.
6. 마지막 reset이 shutdown test(`MCU_HWTEST_RESET`) 때문인지 확인해 결과 수집 경로로 분기하기 위해.
7. `HTMSS_BUSY`.
8. OUT parameter를 갱신하지 않고 status만 반환한다.
9. `HTMSS_StartupTestErrorHook()`.
10. 다음 startup에서 `MCU_HWTEST_RESET`을 확인한 뒤.
11. `HWTEST_OFF`, `HWTEST_RESET`.
12. `MCU_HWTEST_RESET`.
13. `HTMSS_E_NOT_INIT`, `HTMSS_E_NULL_POINTER`, `HTMSS_E_PARAM_INVALID`, `HTMSS_E_BUSY`.
14. Application SWC / integrator.
15. Integrator가 구현한 error hook(과 시스템 safety concept).

</details>

---

## 10. 문서 페이지 지도

| 주제 | TR | SRS | SWS |
|---|---|---|---|
| 개요/목적 | Ch1~5 (p4~6) | 4 (p7) | Ch1 (p5~7) |
| 제약/범위 | Ch6 (p7) | - | Ch4 (p10) |
| 의존성 | Ch9~12 (p8~14) | - | Ch5 (p11~12) |
| 설정 | - | 4.1.1 (p8) | 7.2 (p15~16), Ch10 (p33~36) |
| 상태/오류 | - | - | 7.2.3 (p16), 7.3 (p16~17) |
| API | - | 4.1.2~4.1.4 (p8~10) | 8.2~8.8 (p18~25) |
| 시퀀스 | 12.1 (p11~13) | - | Ch9 (p26~32) |
| BswM 확장 | 12.2 (p13~14) | - | - |
| Mcu 확장 | 12.3 (p14) | - | 8.6.1 (p23) |
