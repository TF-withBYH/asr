# 관련 모듈 문서 (Mode Management 주변)

이 폴더에는 PDF를 복사하지 않고, 이미 정리된 `../../../SWS`, `../../../SRS` 문서로 링크만 걸었습니다.
(링크는 VS Code / Obsidian 등에서 클릭하면 열립니다. 안 열리면 경로를 직접 여세요.)

---

## 1. 모드 관리의 3축

| 모듈 | 문서 | 역할 | 먼저 볼 챕터 |
|---|---|---|---|
| **BswM** | [`../../../SWS/Services/AUTOSAR_SWS_BSWModeManager.pdf`](../../../SWS/Services/AUTOSAR_SWS_BSWModeManager.pdf) | 모드 중재(rule) + 제어(action list) | Ch7.1~7.2, Ch9, Ch10 |
| **EcuM** | [`../../../SWS/Services/AUTOSAR_SWS_ECUStateManager.pdf`](../../../SWS/Services/AUTOSAR_SWS_ECUStateManager.pdf) | ECU 시작/종료/슬립/웨이크업 | Ch7.1~7.8, Ch9 |
| **ComM** | [`../../../SWS/COM_Stack/AUTOSAR_SWS_COMManager.pdf`](../../../SWS/COM_Stack/AUTOSAR_SWS_COMManager.pdf) | 통신 모드(NO/SILENT/FULL), PNC | Ch7.1~7.5, Ch9 |

## 2. 모드를 사용/전달하는 모듈

| 모듈 | 문서 | 모드 관점에서의 역할 | 볼 챕터 |
|---|---|---|---|
| **RTE** | [`../../../SWS/OS_RTE/AUTOSAR_SWS_RTE.pdf`](../../../SWS/OS_RTE/AUTOSAR_SWS_RTE.pdf) | SWC ↔ BswM mode switch/request, `Rte_Switch` | Ch4.4 Modes (p325~353) |
| **OS** | [`../../../SWS/OS_RTE/AUTOSAR_SWS_OS.pdf`](../../../SWS/OS_RTE/AUTOSAR_SWS_OS.pdf) | partition/OS-Application 상태, protection | Application state 관련 장 |
| **WdgM** | [`../../../SWS/Services/AUTOSAR_SWS_WatchdogManager.pdf`](../../../SWS/Services/AUTOSAR_SWS_WatchdogManager.pdf) | supervision mode, partition reset 요청 | Functional spec |
| **Dcm** | [`../../../SWS/Diagnostics_Stack/AUTOSAR_SWS_DiagnosticCommunicationManager.pdf`](../../../SWS/Diagnostics_Stack/AUTOSAR_SWS_DiagnosticCommunicationManager.pdf) | 진단 세션/통신 제어 → BswM rule 입력 | Session / CommunicationControl |
| **SchM** | RTE 문서 Ch6 | BSW Scheduler 모드 (BSW 모듈용) | Ch6 |

## 3. BswM이 지시를 내리는 하위 모듈

| 모듈 | 문서 |
|---|---|
| COM | [`../../../SWS/COM_Stack/AUTOSAR_SWS_COM.pdf`](../../../SWS/COM_Stack/AUTOSAR_SWS_COM.pdf) |
| PduR | [`../../../SWS/COM_Stack/AUTOSAR_SWS_PDURouter.pdf`](../../../SWS/COM_Stack/AUTOSAR_SWS_PDURouter.pdf) |
| CanSM | [`../../../SWS/COM_Stack/CAN/AUTOSAR_SWS_CANStateManager.pdf`](../../../SWS/COM_Stack/CAN/AUTOSAR_SWS_CANStateManager.pdf) |
| LinSM | [`../../../SWS/COM_Stack/LIN/AUTOSAR_SWS_LINStateManager.pdf`](../../../SWS/COM_Stack/LIN/AUTOSAR_SWS_LINStateManager.pdf) |
| FrSM | [`../../../SWS/COM_Stack/FlexRay/AUTOSAR_SWS_FlexRayStateManager.pdf`](../../../SWS/COM_Stack/FlexRay/AUTOSAR_SWS_FlexRayStateManager.pdf) |
| EthSM | [`../../../SWS/COM_Stack/Ethernet/AUTOSAR_SWS_EthernetStateManager.pdf`](../../../SWS/COM_Stack/Ethernet/AUTOSAR_SWS_EthernetStateManager.pdf) |
| Nm Interface | [`../../../SWS/COM_Stack/Network_Management/AUTOSAR_SWS_NetworkManagementInterface.pdf`](../../../SWS/COM_Stack/Network_Management/AUTOSAR_SWS_NetworkManagementInterface.pdf) |
| CAN NM | [`../../../SWS/COM_Stack/Network_Management/AUTOSAR_SWS_CANNetworkManagement.pdf`](../../../SWS/COM_Stack/Network_Management/AUTOSAR_SWS_CANNetworkManagement.pdf) |
| Service Discovery | [`../../../SWS/COM_Stack/Ethernet/AUTOSAR_SWS_ServiceDiscovery.pdf`](../../../SWS/COM_Stack/Ethernet/AUTOSAR_SWS_ServiceDiscovery.pdf) |

## 4. 요구사항 원문이 따로 있는 경우

| 문서 | 위치 |
|---|---|
| SRS OS | [`../../../SRS/AUTOSAR_SRS_OS.pdf`](../../../SRS/AUTOSAR_SRS_OS.pdf) |
| SRS RTE | [`../../../SRS/AUTOSAR_SRS_RTE.pdf`](../../../SRS/AUTOSAR_SRS_RTE.pdf) |
| SRS Mode Management (사본) | [`../02_Requirements/AUTOSAR_SRS_ModeManagement.pdf`](../02_Requirements/AUTOSAR_SRS_ModeManagement.pdf) |
