# 04_Related_Modules — ComM 주변 모듈

> PDF를 복사하지 않고, 이미 정리된 `../../../SWS`, `../../../SRS` 문서로 링크합니다.
> (VS Code / Obsidian에서 클릭)

---

## 1. ComM이 직접 상호작용하는 모듈

| 모듈 | 문서 | 관계 | 먼저 볼 챕터 |
|---|---|---|---|
| **BswM** | [`AUTOSAR_SWS_BSWModeManager.pdf`](../../../SWS/Services/AUTOSAR_SWS_BSWModeManager.pdf) | ComM → BswM: mode/PNC 통지, reset 요청. BswM → ComM: `ComM_CommunicationAllowed` | Ch5.4 (p18), Ch8.3 (ComM API) |
| **EcuM** | [`AUTOSAR_SWS_ECUStateManager.pdf`](../../../SWS/Services/AUTOSAR_SWS_ECUStateManager.pdf) | EcuM → ComM: wakeup indication. ComM → EcuM: (간접) | Ch5.3 (p17), Ch7.6.4.1 (p60) |
| **Nm Interface** | [`AUTOSAR_SWS_NetworkManagementInterface.pdf`](../../../SWS/COM_Stack/Network_Management/AUTOSAR_SWS_NetworkManagementInterface.pdf) | ComM ↔ Nm: network request/release, mode indication | ComM Ch7.5, Nm Ch7 |
| **CAN NM** | [`AUTOSAR_SWS_CANNetworkManagement.pdf`](../../../SWS/COM_Stack/Network_Management/AUTOSAR_SWS_CANNetworkManagement.pdf) | CAN 네트워크 관리 | ComM Ch9.1~9.3 |
| **LIN NM** | [`AUTOSAR_SWS_LINNetworkManagement.pdf`](../../../SWS/COM_Stack/Network_Management/AUTOSAR_SWS_LINNetworkManagement.pdf) | LIN 네트워크 관리 | ComM Ch7.5 |
| **Fr NM** | [`AUTOSAR_SWS_FlexRayNetworkManagement.pdf`](../../../SWS/COM_Stack/Network_Management/AUTOSAR_SWS_FlexRayNetworkManagement.pdf) | FlexRay 네트워크 관리 | ComM Ch7.5 |
| **UDP NM** | [`AUTOSAR_SWS_UDPNetworkManagement.pdf`](../../../SWS/COM_Stack/Network_Management/AUTOSAR_SWS_UDPNetworkManagement.pdf) | Ethernet 네트워크 관리 | ComM Ch7.5 |

---

## 2. Bus State Manager (ComM이 모드를 요청하는 대상)

| 모듈 | 문서 | 비고 |
|---|---|---|
| **CanSM** | [`AUTOSAR_SWS_CANStateManager.pdf`](../../../SWS/COM_Stack/CAN/AUTOSAR_SWS_CANStateManager.pdf) | CAN channel 상태 |
| **LinSM** | [`AUTOSAR_SWS_LINStateManager.pdf`](../../../SWS/COM_Stack/LIN/AUTOSAR_SWS_LINStateManager.pdf) | LIN channel 상태 |
| **FrSM** | [`AUTOSAR_SWS_FlexRayStateManager.pdf`](../../../SWS/COM_Stack/FlexRay/AUTOSAR_SWS_FlexRayStateManager.pdf) | FlexRay channel 상태 |
| **EthSM** | [`AUTOSAR_SWS_EthernetStateManager.pdf`](../../../SWS/COM_Stack/Ethernet/AUTOSAR_SWS_EthernetStateManager.pdf) | Ethernet channel 상태 |

> ComM은 `XXSM_RequestComMode()`로 요청하고, BusSM은 `ComM_BusSM_ModeIndication()`으로 실제 상태를 알립니다.

---

## 3. ComM의 입력/출력에 관여하는 모듈

| 모듈 | 문서 | 관계 |
|---|---|---|
| **Dcm** | [`AUTOSAR_SWS_DiagnosticCommunicationManager.pdf`](../../../SWS/Diagnostics_Stack/AUTOSAR_SWS_DiagnosticCommunicationManager.pdf) | `ComM_DCM_ActiveDiagnostic` / `InactiveDiagnostic` |
| **RTE** | [`AUTOSAR_SWS_RTE.pdf`](../../../SWS/OS_RTE/AUTOSAR_SWS_RTE.pdf) | user mode port (`ComM_CurrentMode`), SWC 요청 |
| **COM** | [`AUTOSAR_SWS_COM.pdf`](../../../SWS/COM_Stack/AUTOSAR_SWS_COM.pdf) | PNC EIRA/ERA signal, `Com_ReceiveSignal` / `Com_SendSignal` |
| **PduR** | [`AUTOSAR_SWS_PDURouter.pdf`](../../../SWS/COM_Stack/AUTOSAR_SWS_PDURouter.pdf) | PNC 관련 PDU 라우팅 (BswM action과 함께) |
| **NvM** | [`AUTOSAR_SWS_NVRAMManager.pdf`](../../../SWS/Memory_Stack/AUTOSAR_SWS_NVRAMManager.pdf) | `ComMNoWakeup`, `ComMEcuGroupClassification`, inhibit counter 저장 |
| **Dem** | [`AUTOSAR_SWS_DiagnosticEventManager.pdf`](../../../SWS/Diagnostics_Stack/AUTOSAR_SWS_DiagnosticEventManager.pdf) | ComM 관련 이벤트 (간접) |
| **Sd** | [`AUTOSAR_SWS_ServiceDiscovery.pdf`](../../../SWS/COM_Stack/Ethernet/AUTOSAR_SWS_ServiceDiscovery.pdf) | Ethernet service discovery와 PNC 연계 (해당 시) |

---

## 4. 인터페이스 방향 정리

```
User(SWC/BSW) ── ComM_RequestComMode() ─────────────▶ ComM
ComM ── Rte_Switch(ComM_CurrentMode) ───────────────▶ User(SWC)
ComM ── BswM_ComM_CurrentMode() ────────────────────▶ BswM
ComM ── BswM_ComM_CurrentPNCMode() ─────────────────▶ BswM
ComM ── BswM_ComM_InitiateReset() ──────────────────▶ BswM

BswM(EcuM/Flex) ── ComM_CommunicationAllowed() ────▶ ComM

ComM ── XXSM_RequestComMode() ──────────────────────▶ BusSM
BusSM ── ComM_BusSM_ModeIndication() ──────────────▶ ComM
BusSM ── ComM_BusSM_BusSleepMode() ────────────────▶ ComM

ComM ── Nm_NetworkRequest() / Nm_NetworkRelease() ──▶ Nm
ComM ── Nm_PassiveStartUp() ───────────────────────▶ Nm
Nm ── ComM_Nm_NetworkMode() / PrepareBusSleepMode() ▶ ComM
Nm ── ComM_Nm_BusSleepMode() / RestartIndication() ─▶ ComM

Dcm ── ComM_DCM_ActiveDiagnostic() / Inactive ──────▶ ComM
EcuM ── ComM_EcuM_WakeUpIndication() ──────────────▶ ComM
EcuM ── ComM_EcuM_PNCWakeUpIndication() ────────────▶ ComM

ComM ── Com_ReceiveSignal() / Com_SendSignal() ─────▶ COM (PNC bit vector)
ComM ── NvM_ReadBlock() / NvM_WriteBlock() ─────────▶ NvM
```

---

## 5. 함께 읽으면 좋은 문서

| 주제 | 문서 |
|---|---|
| Mode Management 개념 | [`../01_Concept/AUTOSAR_EXP_ModeManagementGuide.pdf`](../01_Concept/AUTOSAR_EXP_ModeManagementGuide.pdf) |
| BswM 로드맵 | [`../../BswM/00_ROADMAP.md`](../../BswM/00_ROADMAP.md) |
| EcuM 로드맵 | [`../../EcuM/00_ROADMAP.md`](../../EcuM/00_ROADMAP.md) |
| WdgM 로드맵 | [`../../WdgM/00_ROADMAP.md`](../../WdgM/00_ROADMAP.md) |
| SRS ModeManagement | [`../02_Requirements/AUTOSAR_SRS_ModeManagement.pdf`](../02_Requirements/AUTOSAR_SRS_ModeManagement.pdf) |
| SRS NetworkManagement | [`../../../SRS/AUTOSAR_SRS_NetworkManagement.pdf`](../../../SRS/AUTOSAR_SRS_NetworkManagement.pdf) |

---

## 6. 체크 질문

1. ComM이 BswM에 보내는 3가지 통지는?
2. `ComM_CommunicationAllowed()`는 왜 ComM이 아니라 EcuM/BswM이 호출하나?
3. ComM과 Nm은 누가 먼저 누구를 호출하나? (request와 indication 방향)
4. BusSM은 ComM의 요청을 어떻게 확인해 주나?
5. Dcm이 진단을 시작하면 ComM 상태는 어떻게 바뀌나?
6. PNC bit vector는 어느 모듈을 통해 오가나? (COM)
