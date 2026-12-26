# 04_Related_Modules — RTE 주변 모듈

> PDF를 복사하지 않고, 이미 정리된 `../../../SWS`, `../../../SRS` 문서로 링크합니다.
> (VS Code / Obsidian에서 클릭)

---

## 1. RTE가 직접 상호작용하는 모듈

| 모듈 | 문서 | 관계 | 먼저 볼 챕터 |
|---|---|---|---|
| **OS** | [`AUTOSAR_SWS_OS.pdf`](../../../SWS/OS_RTE/AUTOSAR_SWS_OS.pdf) | RTE → OS: task body, ActivateTask/SetEvent/Alarm/ScheduleTable; IOC | SWS RTE 4.2, 4.6; SWS OS 7.9~7.10 |
| **COM** | [`AUTOSAR_SWS_COM.pdf`](../../../SWS/COM_Stack/AUTOSAR_SWS_COM.pdf) | RTE → COM: signal send/receive, callback | SWS RTE 4.1.2, 5.9 |
| **LdCom** | [`AUTOSAR_SWS_LargeDataCOM.pdf`](../../../SWS/COM_Stack/AUTOSAR_SWS_LargeDataCOM.pdf) | RTE → LdCom: large/dynamic data | SWS RTE 4.3, 5.9 |
| **NvM** | [`AUTOSAR_SWS_NVRAMManager.pdf`](../../../SWS/Memory_Stack/AUTOSAR_SWS_NVRAMManager.pdf) | RTE → NvM: NvBlock SWC | SWS RTE 4.1, 8 |
| **IOC (OS)** | [`AUTOSAR_SWS_OS.pdf`](../../../SWS/OS_RTE/AUTOSAR_SWS_OS.pdf) | RTE → IOC: inter-partition/inter-core communication | SWS RTE 4.2, SWS OS 7.10. 상세는 [`OS/01_Concept/S4_MultiCore_Core_and_Partition.md`](../../OS/01_Concept/S4_MultiCore_Core_and_Partition.md) |
| **BswM** | [`AUTOSAR_SWS_BSWModeManager.pdf`](../../../SWS/Services/AUTOSAR_SWS_BSWModeManager.pdf) | BswM → RTE/SchM: mode switch | SWS RTE 4.4 |
| **ComM** | [`AUTOSAR_SWS_COMManager.pdf`](../../../SWS/COM_Stack/AUTOSAR_SWS_COMManager.pdf) | ComM → RTE/SchM: communication mode | SWS RTE 4.4 |
| **EcuM** | [`AUTOSAR_SWS_ECUStateManager.pdf`](../../../SWS/Services/AUTOSAR_SWS_ECUStateManager.pdf) | EcuM → RTE: `SchM_Init`, `Rte_Start`, `Rte_Stop`, `SchM_Deinit` | SWS RTE 4.6 |
| **Transformer** | [`AUTOSAR_SWS_COMBasedTransformer.pdf`](../../../SWS/COM_Stack/Transformer/AUTOSAR_SWS_COMBasedTransformer.pdf), [`AUTOSAR_SWS_E2ETransformer.pdf`](../../../SWS/COM_Stack/Transformer/AUTOSAR_SWS_E2ETransformer.pdf) | RTE → Transformer: serialization/E2E | SWS RTE 4.10 |
| **DET** | [`AUTOSAR_SWS_DefaultErrorTracer.pdf`](../../../SWS/Services/AUTOSAR_SWS_DefaultErrorTracer.pdf) | RTE → Det: development error | SWS RTE 4.8 |
| **SWC Template** | [`AUTOSAR_TPS_SoftwareComponentTemplate.pdf`](../../../TR_TPS/AUTOSAR_TPS_SoftwareComponentTemplate.pdf) | RTE generator 입력 | SWS RTE Ch1, Ch3 |

---

## 2. RTE가 감싸는 BSW 서비스

| 대상 | RTE/SchM API | 문서 |
|---|---|---|
| BSW main function | `SchM_ActMainFunction` | SWS RTE 6.5.12 |
| BSW C/S | `SchM_Call`, `SchM_Result` | 6.5.3~6.5.4 |
| BSW S/R | `SchM_Send`, `SchM_Receive` | 6.5.5~6.5.6 |
| BSW mode | `SchM_Switch`, `SchM_Mode`, `SchM_SwitchAck` | 6.5.7~6.5.10 |
| BSW trigger | `SchM_Trigger` | 6.5.11 |
| exclusive area | `SchM_Enter`, `SchM_Exit` | 6.5.1~6.5.2 |
| calibration | `SchM_CData`, `SchM_Pim` | 6.5.13~6.5.14 |

> SchM은 **AUTOSAR OS만 사용**한다. 별도의 스케줄러가 아니다.

---

## 3. 인터페이스 방향 정리

```text
SWC ── Rte_Write / Rte_Send / Rte_Call / Rte_Switch / Rte_Trigger ──▶ RTE
RTE ── Rte_Read / Rte_Receive / Rte_Result / Rte_Mode ─────────────▶ SWC

RTE ── ActivateTask / SetEvent / SetRelAlarm / ScheduleTable ──────▶ OS
RTE ── IocSend / IocReceive (inter-partition/core) ────────────────▶ OS(IOC)
RTE ── Com_SendSignal / Com_ReceiveSignal ────────────────────────▶ COM
RTE ── LdCom_* (large data) ──────────────────────────────────────▶ LdCom
RTE ── NvM_* (NvBlock) ───────────────────────────────────────────▶ NvM
RTE ── Transformer_* ─────────────────────────────────────────────▶ Transformer

EcuM ── SchM_Init / Rte_Start / Rte_Stop / SchM_Deinit ────────────▶ RTE
BswM/ComM ── Rte_Switch / SchM_Switch ────────────────────────────▶ RTE

BSW ── SchM_Call / SchM_Send / SchM_Receive / SchM_Trigger ────────▶ SchM
SchM ── BswSchedulableEntity / BswEvent ──────────────────────────▶ BSW
```

> SWC는 OS/COM을 직접 보지 않는다. RTE가 유일한 창구다.
> BSW module은 SchM을 통해 OS context에 통합된다.

---

## 4. 함께 읽으면 좋은 문서

| 주제 | 문서 |
|---|---|
| **심화 노트 인덱스** | [`../05_Notes/README.md`](../05_Notes/README.md) |
| **OS ↔ RTE 상호작용** | [`../05_Notes/Sx_연계_OS_RTE_Interaction.md`](../05_Notes/Sx_연계_OS_RTE_Interaction.md) |
| **BSW 서비스·포트 연계** | [`../05_Notes/Sx_연계_BSW_Service_Ports.md`](../05_Notes/Sx_연계_BSW_Service_Ports.md) |
| VFB 개념 | [`../01_Concept/AUTOSAR_EXP_VFB.pdf`](../01_Concept/AUTOSAR_EXP_VFB.pdf) |
| 계층 구조 | [`../01_Concept/AUTOSAR_EXP_LayeredSoftwareArchitecture.pdf`](../01_Concept/AUTOSAR_EXP_LayeredSoftwareArchitecture.pdf) |
| OS 로드맵 | [`../../OS/00_ROADMAP.md`](../../OS/00_ROADMAP.md) |
| **Core & Partition 개념** | [`../../OS/01_Concept/S4_MultiCore_Core_and_Partition.md`](../../OS/01_Concept/S4_MultiCore_Core_and_Partition.md) |
| **Trusted / Non-trusted** | [`../../OS/01_Concept/S3_Protection_Trusted_NonTrusted.md`](../../OS/01_Concept/S3_Protection_Trusted_NonTrusted.md) |
| BswM 로드맵 | [`../../BswM/00_ROADMAP.md`](../../BswM/00_ROADMAP.md) |
| ComM 로드맵 | [`../../ComM/00_ROADMAP.md`](../../ComM/00_ROADMAP.md) |
| EcuM 로드맵 | [`../../EcuM/00_ROADMAP.md`](../../EcuM/00_ROADMAP.md) |
| SRS RTE | [`../02_Requirements/AUTOSAR_SRS_RTE.pdf`](../02_Requirements/AUTOSAR_SRS_RTE.pdf) |
| SWS OS | [`../../../SWS/OS_RTE/AUTOSAR_SWS_OS.pdf`](../../../SWS/OS_RTE/AUTOSAR_SWS_OS.pdf) |
| SWS COM | [`../../../SWS/COM_Stack/AUTOSAR_SWS_COM.pdf`](../../../SWS/COM_Stack/AUTOSAR_SWS_COM.pdf) |

---

## 5. 체크 질문

1. RTE는 OS의 어떤 기능을 사용하나?
2. RTE는 COM/LdCom을 언제 사용하나?
3. RTE는 NvM을 언제 사용하나?
4. IOC는 RTE가 직접 처리하나, OS에 위임하나?
5. BswM/ComM은 RTE에 어떻게 mode를 전달하나?
6. EcuM은 RTE lifecycle을 어떻게 호출하나?
7. Transformer는 어느 통신 경로에 끼어들나?
8. SchM은 OS와 어떻게 다른가?
