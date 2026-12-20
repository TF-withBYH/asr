# 04_Related_Modules — HTMSS 주변 모듈

> PDF를 복사하지 않고, 이미 정리된 `../../../SWS`, `../../../SRS` 문서로 링크합니다.
> (VS Code / Obsidian에서 클릭)

---

## 1. HTMSS가 직접 상호작용하는 모듈

| 모듈 | 문서 | 관계 | 먼저 볼 챕터 |
|---|---|---|---|
| **EcuM** | [`AUTOSAR_SWS_ECUStateManager.pdf`](../../../SWS/Services/AUTOSAR_SWS_ECUStateManager.pdf) | EcuM → HTMSS: `HTMSS_Init`, `HTMSS_StartTest`, `HTMSS_GetTestStatus`, error hook | TR 12.1, SWS HTMSS Ch9 |
| **BswM** | [`AUTOSAR_SWS_BSWModeManager.pdf`](../../../SWS/Services/AUTOSAR_SWS_BSWModeManager.pdf) | BswM → EcuM: shutdown target `HWTEST_OFF` / `HWTEST_RESET` | TR 12.2 |
| **Mcu** | [`AUTOSAR_SWS_MCUDriver.pdf`](../../../SWS/MCAL/AUTOSAR_SWS_MCUDriver.pdf) | HTMSS → Mcu: `Mcu_GetResetReason()`; `Mcu_ResetType`에 `MCU_HWTEST_RESET` | TR 12.3, SWS HTMSS 8.6.1 |
| **RTE** | [`AUTOSAR_SWS_RTE.pdf`](../../../SWS/OS_RTE/AUTOSAR_SWS_RTE.pdf) | HTMSS → SWC: `GetTestStatus` service interface | SWS HTMSS 8.7 |
| **Det** | [`AUTOSAR_SWS_DefaultErrorTracer.pdf`](../../../SWS/Services/AUTOSAR_SWS_DefaultErrorTracer.pdf) | HTMSS → Det: development error report | SWS HTMSS 8.6.2 |
| **MSTP / MSTP wrapper** | (AUTOSAR 밖, 벤더 문서) | HTMSS ↔ MSTP: 테스트 설정/trigger/결과 | TR Ch9~11 |
| **Application SWC** | [`AUTOSAR_SWS_RTE.pdf`](../../../SWS/OS_RTE/AUTOSAR_SWS_RTE.pdf) | SWC → RTE → HTMSS: 결과 조회, safe state 결정 | SWS HTMSS 8.7, SRS 00004 |

> `MSTP`는 Microcontroller Specific Test Package로, 반도체 벤더가 제공하는
> non-AUTOSAR 테스트 라이브러리다. AUTOSAR 표준 인터페이스는 `HTMSS`가 제공하고,
> 실제 연결은 `MSTP wrapper`가 담당한다.

---

## 2. EcuM / BswM / Mcu 확장 포인트

### 2.1 EcuM

| 요구 | 내용 |
|---|---|
| `SWS_EcuM_HTMSS_00001` | Init block 1에서 `HTMSS_Init()` 호출 |
| `SWS_EcuM_HTMSS_00002` | reset reason에 따라 `HTMSS_StartTest()`로 startup test trigger |
| `SWS_EcuM_HTMSS_00003` | reset reason에 따라 startup/shutdown 결과 수집 |
| `SWS_EcuM_HTMSS_00004` | startup 결과 `NOK`이면 `HTMSS_StartupTestErrorHook()` 호출 |
| `SWS_EcuM_HTMSS_00005` | shutdown target에 따라 `HTMSS_StartTest(SHUTDOWN)` 호출 |
| `SWS_EcuM_HTMSS_00006` | `Mcu_ResetType`에 따라 `HTMSS_GetTestStatus()` 호출 |
| `SWS_EcuM_HTMSS_00007` | shutdown 결과 `NOK`이면 `HTMSS_ShutdownTestErrorHook()` 호출 |

### 2.2 BswM

- `BswMEcuMShutdownTarget`에 `HWTEST_OFF`, `HWTEST_RESET` 추가.
- `HWTEST_OFF`: shutdown test 실행 후 OFF.
- `HWTEST_RESET`: shutdown test 실행 후 reset.

### 2.3 Mcu

- `Mcu_ResetType`에 `MCU_HWTEST_RESET` 추가.
- shutdown test가 유발한 reset임을 다음 startup에서 식별하는 데 사용.

---

## 3. 인터페이스 방향 정리

```text
EcuM ── HTMSS_Init(ConfigPtr) ────────────────────────▶ HTMSS
EcuM ── HTMSS_StartTest(HTMSS_STARTUP) ───────────────▶ HTMSS
EcuM ── HTMSS_GetTestStatus(STARTUP, &result) ────────▶ HTMSS
EcuM ── HTMSS_StartupTestErrorHook() ─────────────────▶ integrator code
EcuM ── HTMSS_StartTest(HTMSS_SHUTDOWN) ──────────────▶ HTMSS
EcuM ── HTMSS_ShutdownTestErrorHook() ────────────────▶ integrator code

HTMSS ── MSTP configure/start/read ────────────────────▶ MSTP wrapper
HTMSS ── Mcu_GetResetReason() ────────────────────────▶ Mcu
HTMSS ── Det_ReportError() ───────────────────────────▶ Det
HTMSS ── GetTestStatus service interface ─────────────▶ RTE ──▶ SWC

BswM ── EcuM shutdown target (HWTEST_OFF/RESET) ──────▶ EcuM
Mcu ── MCU_HWTEST_RESET reset reason ─────────────────▶ EcuM/HTMSS
```

> HTMSS는 **능동적으로 reset을 실행하지 않는다.** shutdown test/reset은 MSTP 또는
> integrator callout이 수행하고, HTMSS는 결과를 수집·제공한다.

---

## 4. 함께 읽으면 좋은 문서

| 주제 | 문서 |
|---|---|
| 통합 가이드 | [`../01_Concept/AUTOSAR_TR_HWTestManagementIntegrationGuide.pdf`](../01_Concept/AUTOSAR_TR_HWTestManagementIntegrationGuide.pdf) |
| Functional Safety | [`../01_Concept/AUTOSAR_EXP_FunctionalSafetyMeasures.pdf`](../01_Concept/AUTOSAR_EXP_FunctionalSafetyMeasures.pdf) |
| EcuM 로드맵 | [`../../EcuM/00_ROADMAP.md`](../../EcuM/00_ROADMAP.md) |
| BswM 로드맵 | [`../../BswM/00_ROADMAP.md`](../../BswM/00_ROADMAP.md) |
| SRS HTMSS | [`../02_Requirements/AUTOSAR_SRS_HWTestManager.pdf`](../02_Requirements/AUTOSAR_SRS_HWTestManager.pdf) |
| SWS HTMSS | [`../03_HWTestManager_Spec/AUTOSAR_SWS_HWTestManager.pdf`](../03_HWTestManager_Spec/AUTOSAR_SWS_HWTestManager.pdf) |
| SWS RTE | [`../../../SWS/OS_RTE/AUTOSAR_SWS_RTE.pdf`](../../../SWS/OS_RTE/AUTOSAR_SWS_RTE.pdf) |

---

## 5. 체크 질문

1. EcuM이 HTMSS를 호출하는 4개 지점은?
2. BswM이 확장하는 shutdown target 2개는?
3. Mcu가 확장하는 reset type은?
4. HTMSS가 Mcu에 요구하는 API는?
5. HTMSS가 Det에 보고하는 것은?
6. HTMSS 결과를 SWC가 읽는 경로는?
7. MSTP wrapper가 필요한 이유는?
8. HTMSS가 직접 reset을 수행하지 않는 이유는?
