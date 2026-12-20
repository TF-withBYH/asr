# 04_Related_Modules — EcuM 주변 모듈

> PDF를 복사하지 않고, 이미 정리된 `../../../SWS`, `../../../SRS` 문서로 링크합니다.
> (VS Code / Obsidian에서 클릭)

---

## 1. EcuM이 직접 상호작용하는 모듈

| 모듈 | 문서 | 관계 | 먼저 볼 챕터 |
|---|---|---|---|
| **BswM** | [`AUTOSAR_SWS_BSWModeManager.pdf`](../../../SWS/Services/AUTOSAR_SWS_BSWModeManager.pdf) | EcuM ↔ BswM: state/request/wakeup 통지, BswM이 EcuM API 호출 | Ch5.2 (p18), Ch8.3 (EcuM API), Ch9 (p72~73) |
| **ComM** | [`AUTOSAR_SWS_COMManager.pdf`](../../../SWS/COM_Stack/AUTOSAR_SWS_COMManager.pdf) | EcuM → ComM: wakeup indication / communication allowed | Ch5.3 (p17), Ch8.4.3~8.4.4 (p85~86) |
| **WdgM** | [`AUTOSAR_SWS_WatchdogManager.pdf`](../../../SWS/Services/AUTOSAR_SWS_WatchdogManager.pdf) | SLEEP 진입 시 EcuM이 `WdgM_DeInit()` 호출 | Ch7.4.3 (p57), Ch8.3.2 (p69) |
| **OS** | [`AUTOSAR_SWS_OS.pdf`](../../../SWS/OS_RTE/AUTOSAR_SWS_OS.pdf) | `StartOS` / `ShutdownOS` / `ShutdownAllCores` / resource | Startup/Shutdown/Resource 관련 장 |
| **SchM/RTE** | [`AUTOSAR_SWS_RTE.pdf`](../../../SWS/OS_RTE/AUTOSAR_SWS_RTE.pdf) | `SchM_Init/Deinit`, `Rte_Start`, mode 통지 | RTE Ch4.4 Modes (p325~353) |
| **Mcu** | [`AUTOSAR_SWS_MCUDriver.pdf`](../../../SWS/MCAL/AUTOSAR_SWS_MCUDriver.pdf) | reset reason, `Mcu_SetMode`, `Mcu_PerformReset` | reset / mode 관련 장 |
| **Wdg / WdgIf** | [`AUTOSAR_SWS_WatchdogDriver.pdf`](../../../SWS/MCAL/AUTOSAR_SWS_WatchdogDriver.pdf), [`AUTOSAR_SWS_WatchdogInterface.pdf`](../../../SWS/ECU_Abstraction/AUTOSAR_SWS_WatchdogInterface.pdf) | WdgM을 통해 간접 연결, sleep 중 watchdog 처리 | WdgM 문서 우선 |

---

## 2. EcuM이 초기화/재초기화하는 모듈 (대표)

| 모듈 | 문서 | 비고 |
|---|---|---|
| Can / CanTrcv | [`AUTOSAR_SWS_CANDriver.pdf`](../../../SWS/MCAL/AUTOSAR_SWS_CANDriver.pdf) | StartPreOS 또는 BswM init list |
| Lin / LinTrcv | [`AUTOSAR_SWS_LINDriver.pdf`](../../../SWS/MCAL/AUTOSAR_SWS_LINDriver.pdf) | 동일 |
| Fr / FrTrcv | [`AUTOSAR_SWS_FlexRayDriver.pdf`](../../../SWS/MCAL/AUTOSAR_SWS_FlexRayDriver.pdf) | 동일 |
| Eth / EthTrcv / EthSwt | [`AUTOSAR_SWS_EthernetDriver.pdf`](../../../SWS/MCAL/AUTOSAR_SWS_EthernetDriver.pdf) | 동일 |
| Adc / Dio / Port / Pwm / Gpt / Icu / Spi | `../../../SWS/MCAL/` | init block 0/I 또는 BswM init list |
| NvM | [`AUTOSAR_SWS_NVRAMManager.pdf`](../../../SWS/Memory_Stack/AUTOSAR_SWS_NVRAMManager.pdf) | `NvM_ReadAll`는 BswM action에서 trigger되는 경우가 많음 |
| Dem | [`AUTOSAR_SWS_DiagnosticEventManager.pdf`](../../../SWS/Diagnostics_Stack/AUTOSAR_SWS_DiagnosticEventManager.pdf) | `Dem_PreInit` / `Dem_Init` |
| Dcm | [`AUTOSAR_SWS_DiagnosticCommunicationManager.pdf`](../../../SWS/Diagnostics_Stack/AUTOSAR_SWS_DiagnosticCommunicationManager.pdf) | 진단 세션과 shutdown 연계 |

---

## 3. 인터페이스 방향 정리

```
EcuM ── BswM_EcuM_CurrentState() ──────────────▶ BswM
EcuM ── BswM_EcuM_RequestedState() ────────────▶ BswM
EcuM ── BswM_EcuM_CurrentWakeup() ─────────────▶ BswM

BswM ── EcuM_SetState() ───────────────────────▶ EcuM
BswM ── EcuM_SelectShutdownTarget() ───────────▶ EcuM
BswM ── EcuM_GoDownHaltPoll() ─────────────────▶ EcuM
BswM ── EcuM_AL_DriverInitBswM_<x>() ──────────▶ EcuM (callout)

EcuM ── ComM_EcuM_WakeUpIndication() ──────────▶ ComM
EcuM ── ComM_EcuM_PNCWakeUpIndication() ───────▶ ComM
BswM ── ComM_CommunicationAllowed() ───────────▶ ComM

EcuM ── WdgM_DeInit() (SLEEP 진입) ────────────▶ WdgM
WdgM ── BswM_WdgM_RequestPartitionReset() ─────▶ BswM

EcuM ── StartOS() / ShutdownOS() / ShutdownAllCores() ─▶ OS
EcuM ── Mcu_GetResetReason() / Mcu_PerformReset() ─────▶ Mcu
```

> `EcuM_AL_DriverInitBswM_<x>`는 설정 이름에 따라 달라지는 **생성 callout**입니다.
> 실제 이름은 `EcuMDriverInitListBswM` 설정을 확인하세요.

---

## 4. 함께 읽으면 좋은 문서

| 주제 | 문서 |
|---|---|
| Mode Management 개념 | [`../01_Concept/AUTOSAR_EXP_ModeManagementGuide.pdf`](../01_Concept/AUTOSAR_EXP_ModeManagementGuide.pdf) |
| BswM 로드맵 | [`../../BswM/00_ROADMAP.md`](../../BswM/00_ROADMAP.md) |
| ComM 로드맵 | [`../../ComM/00_ROADMAP.md`](../../ComM/00_ROADMAP.md) |
| WdgM 로드맵 | [`../../WdgM/00_ROADMAP.md`](../../WdgM/00_ROADMAP.md) |
| SRS ModeManagement | [`../02_Requirements/AUTOSAR_SRS_ModeManagement.pdf`](../02_Requirements/AUTOSAR_SRS_ModeManagement.pdf) |

---

## 5. 체크 질문

1. EcuM이 BswM에 보내는 3가지 통지는 무엇인가?
2. BswM이 EcuM에 지시할 수 있는 action은 무엇인가?
3. SLEEP 진입 시 WdgM은 누가, 왜 de-init하나?
4. EcuM이 ComM에 wakeup을 알리는 API는?
5. `ComM_CommunicationAllowed()`는 EcuM이 직접 부르나, BswM이 부르나?
6. multi-core shutdown에서 OS와 EcuM의 역할 분담은?
