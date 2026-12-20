# 04_Related_Modules — WdgM 주변 모듈

> PDF를 복사하지 않고, 이미 정리된 `../../../SWS`, `../../../SRS` 문서로 링크합니다.
> (VS Code / Obsidian에서 클릭)

---

## 1. WdgM이 직접 상호작용하는 모듈

| 모듈 | 문서 | 관계 | 먼저 볼 챕터 |
|---|---|---|---|
| **WdgIf** | [`AUTOSAR_SWS_WatchdogInterface.pdf`](../../../SWS/ECU_Abstraction/AUTOSAR_SWS_WatchdogInterface.pdf) | WdgM → WdgIf: `WdgIf_SetTriggerCondition()`, `WdgIf_SetMode()` | WdgM Ch7.3, WdgIf API |
| **Wdg (driver)** | [`AUTOSAR_SWS_WatchdogDriver.pdf`](../../../SWS/MCAL/AUTOSAR_SWS_WatchdogDriver.pdf) | WdgIf → Wdg: 실제 하드웨어 trigger | WdgIf/Wdg 문서 |
| **EcuM** | [`AUTOSAR_SWS_ECUStateManager.pdf`](../../../SWS/Services/AUTOSAR_SWS_ECUStateManager.pdf) | EcuM이 WdgM 초기화 / SLEEP 진입 시 `WdgM_DeInit()` | Ch7.4.3 (p57), Ch8.3.2 (p69) |
| **BswM** | [`AUTOSAR_SWS_BSWModeManager.pdf`](../../../SWS/Services/AUTOSAR_SWS_BSWModeManager.pdf) | WdgM → BswM: partition reset 요청 | Ch5.3 (p16), `BswM_WdgM_RequestPartitionReset` |
| **DEM** | [`AUTOSAR_SWS_DiagnosticEventManager.pdf`](../../../SWS/Diagnostics_Stack/AUTOSAR_SWS_DiagnosticEventManager.pdf) | WdgM → DEM: `WDGM_E_SUPERVISION`, `WDGM_E_SET_MODE` | WdgM Ch7.2.2, 10.2.9 |
| **OS** | [`AUTOSAR_SWS_OS.pdf`](../../../SWS/OS_RTE/AUTOSAR_SWS_OS.pdf) | OS counter (timestamp), OS-Application/partition | WdgM Ch7.1.6, 7.2.3 |
| **Mcu** | [`AUTOSAR_SWS_MCUDriver.pdf`](../../../SWS/MCAL/AUTOSAR_SWS_MCUDriver.pdf) | `WdgMImmediateReset` → `Mcu_PerformReset()` | WdgM Ch7.2.5 |
| **RTE** | [`AUTOSAR_SWS_RTE.pdf`](../../../SWS/OS_RTE/AUTOSAR_SWS_RTE.pdf) | WdgM → SWC: local/global mode port (status 통지) | WdgM Ch8.7.2 |

---

## 2. WdgM이 감시하는 대상 (예)

| 대상 | 문서 | 비고 |
|---|---|---|
| SWC | - | applicaton checkpoint |
| BSW module | 각 SWS | BSW module ID를 SE ID로 사용 |
| CDD | - | 복잡 드라이버도 SE가 될 수 있음 |
| MainFunction | 각 SWS | periodic function logical supervision |

---

## 3. 인터페이스 방향 정리

```
EcuM ── WdgM_Init() ───────────────────────────────▶ WdgM
EcuM ── WdgM_DeInit() (SLEEP 진입) ────────────────▶ WdgM

WdgM ── WdgIf_SetTriggerCondition() ───────────────▶ WdgIf
WdgM ── WdgIf_SetMode() ──────────────────────────▶ WdgIf
WdgIf ── Wdg_SetTriggerCondition() / Wdg_SetMode() ▶ Wdg
Wdg ── hardware watchdog trigger ──────────────────▶ HW

WdgM ── BswM_WdgM_RequestPartitionReset() ─────────▶ BswM
WdgM ── Dem_SetEventStatus(WDGM_E_SUPERVISION) ────▶ DEM
WdgM ── Dem_SetEventStatus(WDGM_E_SET_MODE) ───────▶ DEM
WdgM ── Mcu_PerformReset() (immediate reset) ──────▶ Mcu
WdgM ── WdgM_PerformReset() ───────────────────────▶ WdgIf / Wdg (watchdog reset)

WdgM ── mode_{SE} / globalmode port ───────────────▶ SWC (RTE)
SWC ── WdgM_CheckpointReached(SEID, CPID) ─────────▶ WdgM
```

> WdgM mode 전환(`WdgM_SetMode`)은 integrator가 RTE/SchM 또는 직접 호출로 연결합니다.
> BswM이 직접 WdgM API를 호출하는 것은 **partition reset 요청**입니다.

---

## 4. 함께 읽으면 좋은 문서

| 주제 | 문서 |
|---|---|
| Functional Safety 개념 | [`../01_Concept/AUTOSAR_EXP_FunctionalSafetyMeasures.pdf`](../01_Concept/AUTOSAR_EXP_FunctionalSafetyMeasures.pdf) |
| Mode Management 개념 | [`../01_Concept/AUTOSAR_EXP_ModeManagementGuide.pdf`](../01_Concept/AUTOSAR_EXP_ModeManagementGuide.pdf) |
| BswM 로드맵 | [`../../BswM/00_ROADMAP.md`](../../BswM/00_ROADMAP.md) |
| EcuM 로드맵 | [`../../EcuM/00_ROADMAP.md`](../../EcuM/00_ROADMAP.md) |
| ComM 로드맵 | [`../../ComM/00_ROADMAP.md`](../../ComM/00_ROADMAP.md) |
| SRS ModeManagement | [`../02_Requirements/AUTOSAR_SRS_ModeManagement.pdf`](../02_Requirements/AUTOSAR_SRS_ModeManagement.pdf) |
| SRS WatchdogDriver | [`../../../SRS/AUTOSAR_SRS_WatchdogDriver.pdf`](../../../SRS/AUTOSAR_SRS_WatchdogDriver.pdf) |

---

## 5. 체크 질문

1. WdgM과 WdgIf, Wdg의 역할 분담은?
2. WdgM이 watchdog에 직접 접근하지 않는 이유는?
3. EcuM은 언제 WdgM을 init/de-init하나?
4. WdgM이 BswM에 요청하는 것은 무엇인가?
5. WdgM은 실패를 DEM에 어떻게 보고하나?
6. `WdgMImmediateReset`은 어떤 모듈 API를 호출하나?
7. WdgM status는 SWC에 어떤 인터페이스로 전달되나?
8. OS는 WdgM에 무엇을 제공하나? (counter, partition)
