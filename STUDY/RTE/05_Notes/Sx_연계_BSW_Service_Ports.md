# BSW 서비스·포트 연계 — COM/LdCom/NvM/Transformer · BswM/ComM/EcuM · Service Port

> 근거: SWS RTE **4.1.5~4.1.8** (p111~115), **4.3.5~4.3.6** (p307~311), **4.8** (p388~392), **4.10** (p429~440), **5.9~5.10** (p653~675), **6.6** (p735~741)
> 관련: [`Sx_연계_OS_RTE_Interaction.md`](Sx_연계_OS_RTE_Interaction.md) · [`S6_API_SchM_API_Reference.md`](S6_API_SchM_API_Reference.md) · [`S5_ModeTrigger_Lifecycle.md`](S5_ModeTrigger_Lifecycle.md) · [`../04_Related_Modules/README.md`](../04_Related_Modules/README.md)

---

## 0. 한 줄 요약

> RTE는 SWC뿐 아니라 **AUTOSAR service / ECU Abstraction / CDD(= AUTOSAR interface를 가진 BSW)** 와도 port 기반으로 통신하고, **COM/LdCom/NvM/Transformer/OS** 같은 BSW 모듈을 **직접 호출**한다.
> BSW 세계(모듈 API, `SchM_*`, `BswModuleEntry`)와 SWC 세계(`Rte_*`, port)를 잇는 접착제가 **`SwcBswMapping`** 과 **port-defined argument values**, 그리고 **RTE callback**이다.

---

## 1. RTE가 상호작용하는 모듈 지도

```mermaid
flowchart TB
    SWC["Application SWC"] -->|Port / Rte_*| RTE["RTE + SchM"]
    RTE -->|"Com_* / LdCom_Transmit"| COM["COM / LdCom"]
    RTE -->|"NvM_* / Rte_SetMirror 등 callback"| NVM["NvM"]
    RTE -->|"Transformer API"| XF["Transformer (E2E 등)"]
    RTE -->|"ActivateTask / SetEvent / Alarm / IOC"| OS["OS"]
    RTE -->|"Det_ReportError"| DET["Det"]
    SWC_SVC["Service / ECU Abstraction / CDD<br/>(ServiceSwComponent, ...)"] -->|Port| RTE
    BSW["일반 BSW 모듈"] -->|"SchM_*"| RTE
    BSWM["BswM / ComM"] -->|"Rte_Switch / SchM_Switch"| RTE
    ECUM["EcuM"] -->|"SchM_Init / Rte_Start / Rte_Stop / SchM_Deinit"| RTE
```

| 모듈 | RTE가 쓰는 인터페이스 | 스펙 절 |
|---|---|---|
| **OS** | OS API(임의), IOC. 상세는 [`Sx_연계_OS_RTE_Interaction.md`](Sx_연계_OS_RTE_Interaction.md) | 4.2.2, 5.10.3 |
| **COM** | `Com_SendSignal`, `Com_ReceiveSignal`, `Com_SendDynSignal`, `Com_ReceiveDynSignal`, `Com_SendSignalGroup`, `Com_ReceiveSignalGroup`, `Com_InvalidateSignal`, `Com_InvalidateSignalGroup`, `Com_SendSignalGroupArray`, `Com_ReceiveSignalGroupArray` | 5.10.1 |
| **LdCom** | `LdCom_Transmit` | 5.10.2 |
| **NvM** | `NvM_SetBlockProtection`, `NvM_EraseBlock`, `NvM_GetDataIndex`, `NvM_GetErrorStatus`, `NvM_InvalidateNvBlock` + NvM callback | 5.10.5, 5.9.3 |
| **Transformer** | `<Mip>_<transformerId>`, `<Mip>_Inv_<transformerId>` | 5.10.4 |
| **Det** | Development Error Tracer 보고 (`RteDevErrorDetect`) | 4.8 |
| **BswM / ComM** | mode switch(`Rte_Switch`/`SchM_Switch`)의 mode manager | 4.4.2 |
| **EcuM** | lifecycle API 호출자 (`SchM_Init`/`Rte_Start`/`Rte_Stop`/`SchM_Deinit`) | 4.6 |

- `SWS_Rte_02761`: partition 시스템에서 COM/LdCom 접근은 `CallTrustedFunction`을 거칠 수 있다.
- RTE Generator는 **COM/OS 등 다른 BSW 모듈 설정을 참조**하고, 일관성이 없으면 invalid configuration (`SWS_Rte_05149`).

---

## 2. AUTOSAR Service · ECU Abstraction · CDD (4.1.5~4.1.7)

- **AUTOSAR Service** = 표준 AUTOSAR interface를 제공하는 BSW. SWC와 **port 기반(RTE API)** 으로 통신한다.
  - `ServiceSwComponentType`, `EcuAbstractionSwComponentType`, `ComplexDeviceDriverSwComponentType`은 **AUTOSAR interface를 가진 BSW**다.
  - RTE는 SWC→service 호출을 BSW runnable의 symbol로 매핑한다.
  - **port-defined argument values**(4.3.2.4)로 NvM block ID 같은 ECU 의존 식별자를 service runnable에 전달한다. (현재 C/S에만 지원)
  - RTE는 **service의 C API에 instance handle을 넘기지 않는다** — single-instantiable이기 때문 (`SWS_Rte_03806`).
- **ECU Abstraction**:
  - SWC와 ECU Abstraction의 포트도 일반 SWC 간처럼 통신 생성 (`SWS_Rte_02050`).
  - 단, ECU Abstraction port는 **같은 ECU의 sensor/actuator SWC에만** 연결 가능. **원격 ECU의 ECU Abstraction으로 연결하는 구성은 reject** (`SWS_Rte_02051`).
- **CDD**:
  - AUTOSAR interface를 가지므로 port 통신을 RTE가 처리.
  - RTE가 제어하지 않는 code entity(ISR2, BSW main function 등)도 **RTE API를 사용 가능**하다.
- **BSW 모듈의 다중 instance**는 SWC와 다르게 **name space를 늘려 코드 자체를 instance별 생성**한다. `vendorApiInfix`가 그 확장자 (4.1.8.5). `vendorId`/`vendorApiInfix`가 API 이름에 붙는다.
- **BSW 내부 구조**(4.1.8.1): interfaces(BswModuleEntry, **SCHEDULED call type**이 SchM에 중요) / internal behavior(BswSchedulableEntity) / implementation.

---

## 3. `SwcBswMapping` — SWC와 BSW를 잇는 다리 (4.1.8.6)

AUTOSAR Service/ECU Abstraction/CDD는 **SWC template과 BSW module description 양쪽에 기술**된다. 이중 기술로 생기는 연결·동기화를 **`SwcBswMapping`** 이 담는다.

### 3.1 RunnableEntity ↔ BswModuleEntity mapping

- 어떤 `RunnableEntity`가 `BswModuleEntity`에 mapped되면 **하나의 공통 entity로 취급**한다.
  - port 기반 RTE API와 SchM API를 **한 C 함수에서** 쓸 수 있다.
  - 예: BSW main function이 port를 통해 데이터를 주고받으면서 SchM으로 스케줄된다.
- mapped된 BswSchedulableEntity는 그 runnable의 category를 따른다(category 2면 WaitPoint 사용 가능). (4.2.2.3)

### 3.2 Synchronized ModeDeclarationGroupPrototype

- SWC의 mode group과 BSW의 `providedModeGroup`이 **synchronized**되면 → **공통 mode machine instance 1개**만 생성되고 **SchM 소유** (`SWS_Rte_07535`).
- `Rte_Switch`와 `SchM_Switch` 호출이 같은 효과. `Rte_Switch`가 `SchM_Switch`를 부를 수도 있다(최적화).
- **`CONSTR_09014`**: synchronized mode group 쌍은 `ModeSwitchPoint`(RTE)와 `managedModeGroup`(SchM) 중 한쪽으로만 참조해야 한다.

### 3.3 Synchronized Trigger

- `SwcBswSynchronizedTrigger`: SWC trigger와 BSW `releasedTrigger`가 **하나의 공통 trigger**처럼 동작 (`SWS_Rte_07218`).
- `Rte_Trigger`와 `SchM_Trigger` 호출이 같은 효과.

> Mode/Trigger 상세: [`S5_ModeTrigger_Modes.md`](S5_ModeTrigger_Modes.md) · [`S5_ModeTrigger_Triggers.md`](S5_ModeTrigger_Triggers.md)

---

## 4. COM / LdCom 연동

### 4.1 신호 ↔ data element 매핑

- **S/R**: `SenderReceiverToSignalMapping`(primitive → COM signal) / `SenderReceiverToSignalGroupMapping`(composite → COM signal group) (`SWS_Rte_03007`, `03008`).
- **C/S**: `ClientServerToSignalMapping` — call/return signal, transaction handle(client id + sequence counter).
- **Trigger**: `TriggerToSignalMapping`.

### 4.2 COM callbacks (5.9.2)

RTE가 생성하는 `Rte_COMCbk*` 함수를 **COM이 호출**한다 (`SWS_Rte_01264`). **block 금지** (`SWS_Rte_01165`).

| Callback | 의미 |
|---|---|
| `Rte_COMCbk_<sn>` / `Rte_COMCbk_<sg>` | 수신 데이터 준비 (primitive signal / signal group) |
| `Rte_COMCbkTAck_<sn>` / `_<sg>` | 전송 ack |
| `Rte_COMCbkTErr_<sn>` / `_<sg>` | 전송 오류 |
| `Rte_COMCbkInv_<sn>` / `_<sg>` | invalidation 알림 |
| `Rte_COMCbkRxTOut_<sn>` / `_<sg>` | 수신 timeout |
| `Rte_COMCbkTxTOut_<sn>` / `_<sg>` | 송신 timeout |

- callback prototype 헤더: **`Rte_Cbk.h`** (`SWS_Rte_03796`).
- COM callback은 interrupt에서 오는 경우가 많다 → RTE가 **interrupt decoupling**을 수행해 runnable activation/WaitPoint wakeup으로 변환한다 (`SWS_Rte_03530`~`03532`).

### 4.3 LdCom callbacks

`Rte_LdComCbkRxIndication_<sn>`, `StartOfReception`, `CopyRxData`, `TpRxIndication`, `CopyTxData`, `TpTxConfirmation`, `TriggerTransmit`, `TxConfirmation` — large/dynamic data(PDU) 경로.

### 4.4 Data transformation(Transformer)

- inter-ECU 통신에서 `DataTransformation`이 설정되면 RTE가 **transformer chain**을 실행한다. (최대 255개, sender 순서/receiver 역순)
- Transformer API: `<Mip>_<transformerId>` / `<Mip>_Inv_<transformerId>` (5.10.4).
- 오류: hard/soft error 구분, `TransformerHardErrorEvent`로 runnable에 통지, `Rte_TransformerError` OUT 파라미터(옵션), `csErrorReaction = autonomous`(server-side 자동 오류 응답).
- COM Based Transformer: serialization을 COM Based Transformer로 시작, array 기반 signal group API로 COM에 전달.
- 상세: [`S4_Communication_DataConsistency.md`](S4_Communication_DataConsistency.md) §8

### 4.5 NvM 연동

- NvBlock SWC의 NvBlockDescriptor → NvM block. NvM이 호출하는 RTE callback:
  - `Rte_SetMirror_<b>_<d>` — NvM 내부 버퍼 → RTE 변수 복사 (NvM이 `InitBlockCallbackFunction`으로 설정)
  - `Rte_GetMirror_<b>_<d>` — RTE 변수 → NvM 버퍼
  - `Rte_NvMNotifyJobFinished_<b>_<d>`, `Rte_NvMNotifyInitBlock_<b>_<d>`
- RTE가 NvM에 요청: `NvM_SetBlockProtection`, `NvM_EraseBlock`, `NvM_GetDataIndex`, `NvM_GetErrorStatus`, `NvM_InvalidateNvBlock`.
- NvBlock RAM 배치: `RteNvRamAllocation` (8.5.4). NvBlock SWC는 NvBlockDescriptor/NvDataInterface 사용.

---

## 5. BswM / ComM / EcuM 연동

| 모듈 | RTE와의 관계 |
|---|---|
| **BswM** | **mode manager**로서 `Rte_Switch`/`SchM_Switch`로 mode 전환 시작. BSW mode machine instance(SchM 소유)를 사용. `SchM_Start`가 `BswM_Init()` **전에** 호출된다 |
| **ComM** | communication mode 관련 mode manager/user. `Rte_Switch`/`SchM_Switch`/`Rte_Mode`/`SchM_Mode` 사용 |
| **EcuM** | lifecycle 호출자: `SchM_Init` → `Rte_Start` → `Rte_Stop` → `SchM_Deinit`. partition restart 시 `Rte_PartitionTerminated/Restarting/RestartPartition` 호출 주체(ProtectionHook/RestartTask) |
| **Det** | `RteDevErrorDetect` 활성 시 RTE가 DET에 development error 보고 (`RteDevErrorDetect`, `RteDevErrorDetectUninit`) |

- **Distributed Shared Mode Queue**(4.4.11): BswM/ComM 같은 여러 mode manager의 mode machine instance 전환 순서를 FIFO로 보장.
- **Hook**: RTE가 hook 함수를 생성하지 않으므로 관련 BSW/OS 설정과 함께 integrator가 구현.
- **EcuM/BswM 연계 상세**: [`S5_ModeTrigger_Lifecycle.md`](S5_ModeTrigger_Lifecycle.md) · [`S5_ModeTrigger_Modes.md`](S5_ModeTrigger_Modes.md)

---

## 6. Development Error Reporting (4.8)

- `RteDevErrorDetect = TRUE`이면 DET 사용. `RteDevErrorDetectUninit`이 TRUE면 초기화 전 사용 오류도 검출 (`CONSTR_03870`: 두 값 모두 true여야).
- DET report ID/Error ID/classification은 4.8.1~4.8.3.
- runtime 오류 코드(`RTE_E_IN_EXCLUSIVE_AREA`, `RTE_E_SEG_FAULT`, `RTE_E_OUT_OF_RANGE` 등)는 API 반환값으로 전달.

---

## 7. 설정 컨테이너 대응 (8.9 / 8.5)

- BSW Scheduler 설정: `RteBswGeneral`, `RteBswModuleInstance` 아래 `RteBswEventToTaskMapping`, `RteBswRequired*Connection`, `RteBswExternal/InternalTriggerConfig`, `RteBswModeMachineInstanceConfig`, `RteBswExclusiveAreaImpl`.
- SWC-Service 연계: SWC 쪽 mode switch/trigger config + BSW 쪽 `requiredTrigger`/`releasedTrigger`/`providedModeGroup`/`requiredModeGroup` + `SwcBswMapping`.
- 전체: [`S6_API_Configuration_Containers.md`](S6_API_Configuration_Containers.md)

---

## 8. 체크 질문

1. ServiceSwComponent / ECU Abstraction / CDD를 RTE가 어떻게 다루나?
2. ECU Abstraction port의 연결 제약은? (`SWS_Rte_02051`)
3. port-defined argument values는 왜 필요한가? (NvM block ID 등)
4. `SwcBswMapping`의 3가지 매핑 대상은? (Runnable↔BswModuleEntity, synchronized ModeGroup, synchronized Trigger)
5. synchronized mode group의 mode machine instance는 어디에 소유되나? (SchM)
6. COM의 RTE callback 종류를 4개 이상 말하라.
7. RTE callback이 block하면 안 되는 근거는? (`SWS_Rte_01165`)
8. NvM이 호출하는 RTE callback 4종은?
9. RTE가 COM/LdCom/NvM에 요청하는 대표 API는?
10. `RteDevErrorDetectUninit`과 `RteDevErrorDetect`의 관계는?
11. BswM/ComM은 RTE에 mode를 어떻게 전달하나?
12. EcuM은 RTE lifecycle을 어떤 순서로 호출하나?

---

## 9. 연결 문서

- OS 연계: [`Sx_연계_OS_RTE_Interaction.md`](Sx_연계_OS_RTE_Interaction.md)
- SchM API: [`S6_API_SchM_API_Reference.md`](S6_API_SchM_API_Reference.md)
- 통신/일관성: [`S4_Communication_SenderReceiver.md`](S4_Communication_SenderReceiver.md) · [`S4_Communication_ClientServer.md`](S4_Communication_ClientServer.md) · [`S4_Communication_DataConsistency.md`](S4_Communication_DataConsistency.md)
- Mode/Trigger/Lifecycle: [`S5_ModeTrigger_Modes.md`](S5_ModeTrigger_Modes.md) · [`S5_ModeTrigger_Triggers.md`](S5_ModeTrigger_Triggers.md) · [`S5_ModeTrigger_Lifecycle.md`](S5_ModeTrigger_Lifecycle.md)
- 관련 모듈 README: [`../04_Related_Modules/README.md`](../04_Related_Modules/README.md)
- RTE Spec 요약: [`../03_RTE_Spec/README.md`](../03_RTE_Spec/README.md) §9
