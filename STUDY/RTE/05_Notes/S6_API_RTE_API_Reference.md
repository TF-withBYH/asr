# RTE API Reference — 원칙 · 헤더 · API 그룹 · Runnable/콜백

> 근거: SWS RTE **5.1~5.2** (p441~474), **5.3** (p475~522), **5.4** (p523~544), **5.5** (p545~562), **5.6** (p563~630), **5.7** (p630~641), **5.8** (p642~652), **5.9** (p653~673), **5.10** (p674~675)
> 관련: [`S6_API_SchM_API_Reference.md`](S6_API_SchM_API_Reference.md) · [`S6_API_Configuration_Containers.md`](S6_API_Configuration_Containers.md) · [`S4_Communication_SenderReceiver.md`](S4_Communication_SenderReceiver.md) · [`S4_Communication_ClientServer.md`](S4_Communication_ClientServer.md) · [`S5_ModeTrigger_Modes.md`](S5_ModeTrigger_Modes.md)

---

## 0. 한 줄 요약

> RTE API는 **SWC가 OS/COM/BSW에 직접 접근하지 않고 쓰는 유일한 창구**다.
> 이름 규칙은 `Rte_<동작>_<port>_<data/op>()` 또는 `Rte_<동작>_<runnable>_<port>_<data>()`(implicit/IRV 계열)이고, **application header(`Rte_<SWC>.h`)에 생성**된다.
> 호출 가능 여부는 **runnable category와 SWC description(Existence)** 으로 compile-time에 제한된다.

---

## 1. API 원칙 (5.2)

| 항목 | 내용 |
|---|---|
| **Namespace** | RTE API는 `Rte_` prefix (5.2.1). 파일명도 `Rte.h`/`Rte.c` 제외 `Rte_` prefix (`SWS_Rte_07139`) |
| **Direct API** (5.2.2) | SWC가 직접 호출하는 API. port 이름/operation 이름이 API name에 들어간다 |
| **Indirect API** (5.2.3) | **port handle**을 얻어(`Rte_Port_<p>()`, `Rte_Ports_<i>_<R/P/PR>()`, `Rte_NPorts_...`) component data structure의 함수 포인터/port API를 통해 호출. optional port 다수(예: N개 port)일 때 유용 |
| **Instance handle** | multiple instantiation이면 `Rte_Instance <instance>`가 API 첫 인자(또는 component data structure 참조)로 들어간다 |
| **API mapping phase** (5.2.6) | Contract phase에는 SWC type만 알고 `Rte_<SWC>.h` 생성. Generation phase에는 instance/deployment 정보로 API를 최적화(elide). `RTE_RUNNABLEAPI_<rn>`로 runnable 단위로 API 노출 제한 가능(5.3.3.2) |
| **Naming convention** (5.2.6.4) | `<p>` port name, `<o>` data element/operation, `<re>` runnable entity |
| **Parameters** (5.2.6.5) | IN/OUT/INOUT. `<instance>`는 multiple instantiation일 때만 |
| **Return values** (5.2.6.6) | `Std_ReturnType`(`uint8`) = application error(1..63) + infrastructure error(128..141) + overlayed error |
| **Return references** (5.2.6.7) | `Rte_IWriteRef`, `Rte_IrvIWriteRef` 등 참조 반환 API |
| **Error handling** (5.2.6.8) | DET(development error) + runtime status. blocking API에서 EA 안이면 `RTE_E_IN_EXCLUSIVE_AREA` 등 |
| **Success feedback** (5.2.6.9) | `Rte_Feedback`, `Rte_IFeedback`, `Rte_SwitchAck` 등 전송/전환 성공 여부 |
| **Unconnected port** (5.2.7) | 연결 안 된 port 호출 시 정의된 동작: read는 init/invalid 값, write는 무시 등 (Existence/비고) |
| **Non-identical interface** (5.2.8) | 호환되지 않는 인터페이스도 mapping이 있으면 변환 |

---

## 2. 헤더 파일 / 생성 파일 지도 (5.3)

```text
Rte.h ── Std_Types.h 포함, 고정 RTE 정의
 ├─ Rte_Main.h        (lifecycle API: Rte_Start/Stop/..., SchM_*)
 ├─ Rte_<SWC>.h       (application header: SWC별 API; Rte_<SWC>_Type.h, Rte_DataHandleType.h 포함)
 │    └─ Rte_<SWC>_Type.h
 ├─ Rte_Type.h        (ImplementationDataType typedef 등)
 ├─ Rte_DataHandleType.h
 ├─ Rte_Cfg.h         (VFB trace switch, condition value macros, 사용자 설정)
 ├─ Rte_Hook.h        (VFB tracing hooks)
 ├─ Rte_Cbk.h         (COM/LdCom/NvM callback prototype)
 ├─ Rte_MemMap.h      (memory mapping)
 └─ Rte_PBcfg.h/.c    (post-build variant sets; SchM_ConfigType)
Rte.c                 (모든 코어 공유 RTE 본체)
Rte_Partition_<PartitionName>.c  (코어/partition별 코드)
```

- **Application header 제약**:
  - SWC type마다 1개 (`ParameterSwComponentType`, `NvBlockSwComponentType` 제외, `SWS_Rte_01000`).
  - **메모리 객체 생성 코드 금지** (`SWS_Rte_03786`).
  - multiple include 방지 (`RTE_APPLICATION_HEADER_FILE` 매크로 검사, `SWS_Rte_01006`).
  - `RTE_RUNNABLEAPI_<rn>` define 후 include하면 해당 runnable에 유효하지 않은 API는 **선언되지 않는다** (`SWS_Rte_02751`) → compile-time misuse 차단.
  - `Rte_<SWC>.h` 이름 형식: `Rte_[Byps_]<SWC>.h` (5.3.3.1).
- **VFB Tracing**(5.3.7 / 5.11): `RTE_VFB_TRACE` 매크로가 TRUE면 trace 활성. `Rte_Hook.h`의 hook prototype은 **user/integrator가 구현**. `Rte_Cfg.h`에 hook별 define이 있어야 활성화.
- **PostBuild variant**(5.3.10): `Rte_PBcfg.h`에 `SchM_ConfigType` 선언, `Rte_PBcfg.c`에 variant 초기화. **활성 variant는 하나**이며 그 포인터가 `SchM_Init`에 전달된다.

---

## 3. Component Data Structure / Instance Handle (5.4)

- **Instance Handle** `Rte_Instance`(5.4.1): multiple instantiation SWC의 instance 식별자.
- **Component Data Structure**(5.4.2): SWC instance별 데이터 구조체. 섹션:
  - Data Handles, Per-instance Memory Handles, Inter Runnable Variable Handles, Exclusive-area API, **Port API**, Calibration Parameter Handles, Inter Runnable Variable API, Inter Runnable Triggering API, Instance Id, RAM Block Data Updated Handles, Vendor Specific.
- Indirect API는 이 구조체의 port API/함수 포인터로 접근한다.
- 이 구조체 형태는 Contract phase와 Generation phase에서 **동일 규칙**(object-code SWC 호환).

---

## 4. API 데이터 타입 · 에러 코드 (5.5)

### 4.1 주요 타입

| 타입 | 의미 |
|---|---|
| `Std_ReturnType` | `uint8`. 에러/상태 코드 |
| `Rte_Instance` | instance handle |
| `Rte_TransformerError` | transformer 오류 정보 (`transformerClass`, `errorCode`) |
| `Rte_ModeType_<modegroup>` | mode 값 type (ImplementationDataType과 동일) |
| enum/range 타입 | 5.5.5 / 5.5.6, bitfield 변환 5.5.7 |

### 4.2 에러/상태 코드 전체 (Table 5.5)

| 값 | 코드 | 의미 |
|---|---|---|
| 0 | `RTE_E_OK` | 성공 |
| 1 | `RTE_E_INVALID` | sender invalidation에 의한 generic application error |
| 1..63 | application error | interface별 정의. `#define RTE_E_<interface>_<error>` |
| 64 | `RTE_E_LOST_DATA`, `RTE_E_MAX_AGE_EXCEEDED` | overlayed error (다른 에러 위에 겹침) |
| 128 | `RTE_E_COM_STOPPED` | IPDU group 비활성화 등으로 통신 중단 |
| 129 | `RTE_E_TIMEOUT` | blocking API timeout |
| 130 | `RTE_E_LIMIT` | 내부 RTE 한계 초과 |
| 131 | `RTE_E_NO_DATA` | explicit read 결과 없음 (에러 아님) |
| 132 | `RTE_E_TRANSMIT_ACK` | 전송 ack 수신 |
| 133 | `RTE_E_NEVER_RECEIVED` | system start/partition restart 후 미수신 |
| 134 | `RTE_E_UNCONNECTED` | port 미연결 |
| 135 | `RTE_E_IN_EXCLUSIVE_AREA` | blocking API가 EA 안에서 wait 진입 불가 |
| 136 | `RTE_E_SEG_FAULT` | 접근 불가 메모리 참조 |
| 137 | `RTE_E_OUT_OF_RANGE` | 수신 데이터 범위 초과 |
| 138 | `RTE_E_SERIALIZATION_ERROR`, `RTE_E_HARD_TRANSFORMER_ERROR` | transformer hard error |
| 139 | `RTE_E_SERIALIZATION_LIMIT`, `RTE_E_TRANSFORMER_LIMIT` | 변환 버퍼 생성 실패 |
| 140 | `RTE_E_SOFT_TRANSFORMER_ERROR` | transformer soft error(warning) |
| 141 | `RTE_E_COM_BUSY` | 동일 signal에 다른 송수신 진행 중 |

- Application error는 **Application Header**에, standard error는 **RTE Header**에 정의 (`SWS_Rte_01269`, `02575`, `02576`).
- `Rte_HasOverlayedError(status)`, `Rte_IsInfrastructureError(status)`, `Rte_ApplicationError(status)` 헬퍼 매크로 사용 예(5.5.1).

---

## 5. API 그룹 Reference (5.6)

### 5.1 통신 — Sender/Receiver

| API | signature(요약) | 역할 |
|---|---|---|
| `Rte_Write_<p>_<o>` | `Std_ReturnType ([instance], IN data, [OUT xfrmErr])` | unqueued explicit write. 즉시 전송 요청 |
| `Rte_Send_<p>_<o>` | `Std_ReturnType ([instance], IN data, [OUT xfrmErr])` | queued explicit send. queue enqueue 시도 |
| `Rte_Read_<p>_<o>` | `Std_ReturnType ([instance], OUT data, [OUT xfrmErr])` | unqueued explicit read (last value) |
| `Rte_DRead_<p>_<o>` | `<return> ([instance], [OUT xfrmErr])` | direct read (최적화) |
| `Rte_Receive_<p>_<o>` | `Std_ReturnType ([instance], OUT data, [OUT xfrmErr])` | queued explicit receive. WaitPoint 가능(category 2) |
| `Rte_Invalidate_<p>_<o>` | `Std_ReturnType ([instance], [OUT xfrmErr])` | data element invalid 처리 (sender) |
| `Rte_Feedback_<p>_<o>` | `Std_ReturnType ([instance])` | explicit send 완료 status. WaitPoint 가능 |
| `Rte_IsUpdated_<p>_<o>` | `boolean ([instance])` | 마지막 read 후 갱신 여부 |
| `Rte_IsAvailable_<i>_<e>` | `boolean (IN data)` | optional struct member 존재 여부 (DRAFT) |
| `Rte_SetAvailable_<i>_<e>` | `void (IN/OUT data, boolean)` | optional member availability 설정 (DRAFT) |

### 5.2 통신 — Implicit / IRV

| API | signature(요약) | 역할 |
|---|---|---|
| `Rte_IRead_<re>_<p>_<o>` | `<return> ([instance])` | implicit read (runnable 시작 시 buffer 값) |
| `Rte_IWrite_<re>_<p>_<o>` | `void ([instance], IN data)` | implicit write (runnable 종료 시 flush) |
| `Rte_IWriteRef_<re>_<p>_<o>` | `<return reference> ([instance])` | implicit write 대상 참조 (쓰기 전용) |
| `Rte_IInvalidate_<re>_<p>_<o>` | `void ([instance])` | implicit invalidate |
| `Rte_IStatus_<re>_<p>_<o>` | `Std_ReturnType ([instance], [OUT xfrmErr])` | implicit status/transform error |
| `Rte_IFeedback_<re>_<p>_<o>` | `Std_ReturnType ([instance])` | implicit feedback (status는 last-is-best) |
| `Rte_IrvIRead_<re>_<o>` | `<return> ([instance])` | **implicit** IRV read |
| `Rte_IrvIWrite_<re>_<o>` | `void ([instance], IN data)` | implicit IRV write |
| `Rte_IrvIWriteRef_<re>_<o>` | `<return reference> ([instance])` | implicit IRV write 참조 |
| `Rte_IrvRead_<re>_<o>` | `<return> ([instance])` | **explicit** IRV read |
| `Rte_IrvWrite_<re>_<o>` | `void ([instance], IN data)` | explicit IRV write |

### 5.3 통신 — Client/Server

| API | signature(요약) | 역할 |
|---|---|---|
| `Rte_Call_<p>_<o>` | `Std_ReturnType ([instance], [IN/INOUT/OUT args...], [OUT xfrmErr])` | sync/async operation 호출 |
| `Rte_Result_<p>_<o>` | `Std_ReturnType ([instance], [IN/INOUT/OUT args...], [OUT xfrmErr])` | async 결과 수집. WaitPoint 가능 |

### 5.4 Mode / Trigger

| API | signature(요약) | 역할 |
|---|---|---|
| `Rte_Switch_<p>_<o>` | `Std_ReturnType ([instance], IN mode)` | mode switch notification (non-blocking, ECU-local 통신으로 제한) |
| `Rte_SwitchAck_<p>_<o>` | `Std_ReturnType ([instance])` | switch 완료 ack 확인. WaitPoint 가능(category 2) |
| `Rte_Mode_<p>_<o>` | `<return> ([instance])` | 현재 active mode 조회. transition 중엔 `RTE_TRANSITION_<ModeDeclarationGroup>` |
| **Enhanced `Rte_Mode`** | `<return> ([instance], OUT prev, OUT next)` | transition 중 previous/next mode 함께 조회 (`enhancedModeApi = true`, `SWS_Rte_08500`) |
| `Rte_Trigger_<p>_<o>` | queuing 없음: `void ([instance], [OUT xfrmErr])` / queuing 있음: `Std_ReturnType ([instance])` | external trigger 발생 |
| `Rte_IrTrigger_<re>_<o>` | queuing 없음: `void ([instance], [OUT xfrmErr])` / queuing 있음: `Std_ReturnType ([instance])` | inter-runnable trigger 발생 |

### 5.5 Memory / Calibration / Exclusive

| API | signature(요약) | 역할 |
|---|---|---|
| `Rte_Pim_<name>` | `<type>/<return reference> ([instance])` | PerInstanceMemory 접근 |
| `Rte_CData_<name>` | `<return> ([instance])` | calibration data 접근 |
| `Rte_Prm_<p>_<o>` | `<return> ([instance])` | parameter 접근 |
| `Rte_Enter_[<re>_]<name>` | `void ([instance])` | SWC exclusive area 진입 |
| `Rte_Exit_[<re>_]<name>` | `void ([instance])` | SWC exclusive area 이탈 |
| `Rte_Ports_<i>_<R/P/PR>` / `Rte_Port_<p>` / `Rte_NPorts_...` | port handle/개수 조회 | indirect API용 port handle |
| `Rte_PBCon_<vpp>` | post-build consistency check | post-build variant 정합성 확인 |

- `<re>_` 부분은 `SwcExclusiveAreaPolicy.apiPrinciple = perExecutable`일 때만 붙는다.
- API별 **Existence(호출 가능 runnable 조건) 및 반환값 상세**는 SWS RTE 5.6.x의 "Existence" 절 참조.

---

## 6. Runnable Reference (5.7)

### 6.1 Signature (5.7.1)

```c
<void | Std_ReturnType> [Byps_]<prefix><name>(
    [IN Rte_Instance <instance>],
    [IN Rte_ActivatingEvent_<name> <activation>],
    [role parameters]);
```

- `<prefix>` = SWC `SymbolProps.symbol`(있으면).
- `<instance>` = SWC가 `supportsMultipleInstantiation = TRUE`일 때만 첫 파라미터 (`SWS_Rte_01016`).
- `<activation>` = "provide activating event" 기능이 있을 때만.
- **반환값**: `Std_ReturnType`은 **server runnable이 application error를 가질 때만**, 그 외는 `void` (`SWS_Rte_01130`).
- Entry point prototype은 **application header에 생성**되고 Memory Mapping/Compiler Abstraction 매크로(`FUNC`, `MemMap`)로 감싼다 (`SWS_Rte_01132`, `07194`).
- `#define RTE_RUNNABLE_<name> <prefix><symbol>` 매크로로 심볼 추상화 (`SWS_Rte_06713`).

### 6.2 Role parameters (5.7.3) · Triggering events (5.7.5)

- Role parameter의 유무/타입은 **RTEEvent 종류**에 따라 다르다 (5.7.5). `OperationInvokedEvent`는 IN/INOUT/OUT 파라미터가 signature에 드러난다.
- 주요 RTEEvent 별 runnable signature 형태:
  - `TimingEvent` / `BackgroundEvent` / `InitEvent`: `void <name>([instance])`
  - `OperationInvokedEvent`(server): operation parameters + `Std_ReturnType` 반환
  - `AsynchronousServerCallReturnsEvent`: `Rte_Result`로 결과 회수
  - `DataReceivedEvent`등: 필요한 role param 또는 API로 접근
  - `TransformerErrorEvent`: `void <name>([instance], IN Rte_TransformerError transformerError)` (`SWS_Rte_08791`)
- **Reentrancy** (5.7.6): 같은 instance의 동시 활성화는 `canBeInvokedConcurrently = TRUE`일 때만 허용 (4.2.6).

---

## 7. Lifecycle API (5.8)

| API | Service ID | Signature | 반환 | 비고 |
|---|---|---|---|---|
| `Rte_Start` | 0x70 | `Std_ReturnType Rte_Start(void)` | `RTE_E_OK`, `RTE_E_LIMIT` | core별 1회, OS/COM/memory 초기화 후 |
| `Rte_Stop` | 0x71 | `Std_ReturnType Rte_Stop(void)` | `RTE_E_OK`, `RTE_E_LIMIT` | BSW shutdown 전, trusted context |
| `Rte_PartitionTerminated_<PID>` | 0x72 | `void (void)` | - | ProtectionHook 문맥, flag 수준 |
| `Rte_PartitionRestarting_<PID>` | 0x73 | `void (void)` | - | ProtectionHook 문맥, 최대한 빠르게 |
| `Rte_RestartPartition_<PID>` | 0x74 | `Std_ReturnType (void)` | `RTE_E_OK`, `RTE_E_LIMIT` | RestartTask 문맥 |
| `Rte_Init_<InitContainer>` | 0x75 | `void (void)` | - | `RteInitializationRunnableBatch`마다. `Rte_Start` 후 |
| `Rte_StartTiming` | 0x76 | `void (void)` | - | `Rte_Init` 있으면 생성. Timing/Background release |

- 모두 **Non Reentrant**. 스펙 notes 기준 lifecycle header file(**`Rte_Main.h`**)에 선언되며, 일부 API 표의 "Available via"는 `Rte.h`로 기재돼 있다. 상세는 [`S5_ModeTrigger_Lifecycle.md`](S5_ModeTrigger_Lifecycle.md).

---

## 8. Callback Reference (5.9) · Expected Interfaces (5.10)

> **`SWS_Rte_01165`: RTE가 생성하는 callback은 block할 수 없다.**

### 8.1 COM / LdCom callbacks (`Rte_Cbk.h`)

| Callback | 의미 |
|---|---|
| `Rte_COMCbk_<sn>` / `Rte_COMCbk_<sg>` | signal / signal group 수신 알림 (new data ready) |
| `Rte_COMCbkTAck_<sn>` / `_<sg>` | transmission acknowledgement |
| `Rte_COMCbkTErr_<sn>` / `_<sg>` | transmission error |
| `Rte_COMCbkInv_<sn>` / `_<sg>` | invalidation 알림 |
| `Rte_COMCbkRxTOut_<sn>` / `_<sg>` | receive timeout |
| `Rte_COMCbkTxTOut_<sn>` / `_<sg>` | transmit timeout |
| `Rte_LdComCbkRxIndication_<sn>` | LdCom PDU 수신 |
| `Rte_LdComCbkStartOfReception_<sn>` | LdCom 수신 시작 |
| `Rte_LdComCbkCopyRxData_<sn>` | LdCom 수신 버퍼 복사 |
| `Rte_LdComCbkTpRxIndication_<sn>` | LdCom TP 수신 완료 |
| `Rte_LdComCbkCopyTxData_<sn>` | LdCom 송신 버퍼 복사 |
| `Rte_LdComCbkTpTxConfirmation_<sn>` | LdCom TP 송신 확인 |
| `Rte_LdComCbkTriggerTransmit_<sn>` | LdCom transmit 요청 |
| `Rte_LdComCbkTxConfirmation_<sn>` | LdCom PDU 전송 확인 |

### 8.2 NvM callbacks

| Callback | 의미 |
|---|---|
| `Rte_SetMirror_<b>_<d>` | NvM internal buffer → RTE 변수로 복사 |
| `Rte_GetMirror_<b>_<d>` | RTE 변수 → NvM buffer 복사 |
| `Rte_NvMNotifyJobFinished_<b>_<d>` | NvM job 완료 통지 |
| `Rte_NvMNotifyInitBlock_<b>_<d>` | NvM init block 통지 |

### 8.3 Expected Interfaces (5.10) — RTE가 호출하는 다른 모듈 API

| 모듈 | 사용 API |
|---|---|
| **COM** | `Com_SendSignal`, `Com_ReceiveSignal`, `Com_SendDynSignal`, `Com_ReceiveDynSignal`, `Com_SendSignalGroup`, `Com_ReceiveSignalGroup`, `Com_InvalidateSignal`, `Com_InvalidateSignalGroup`, `Com_SendSignalGroupArray`, `Com_ReceiveSignalGroupArray` |
| **LdCom** | `LdCom_Transmit` |
| **OS** | 임의의 표준 OS API + multicore에서 IOC 모듈(OS 일부) |
| **Transformer** | `<Mip>_<transformerId>`, `<Mip>_Inv_<transformerId>` |
| **NvM** | `NvM_SetBlockProtection`, `NvM_EraseBlock`, `NvM_GetDataIndex`, `NvM_GetErrorStatus`, `NvM_InvalidateNvBlock` |
| - | thread/communication services, memory services (Rte_Start/Stop 관련) |

- partition 시스템에서 COM/LdCom 접근은 `CallTrustedFunction`을 거칠 수 있다 (`SWS_Rte_02761`).

### 8.4 VFB Tracing (5.11)

- SWC 디버깅용 **소스 레벨 tracing**(RTE 자체 디버깅 아님). `RTE_VFB_TRACE`로 전역 enable/disable, `Rte_Cfg.h`의 hook별 define으로 개별 활성화.
- trace event마다 user/integrator가 hook 함수를 구현해야 한다.

---

## 9. 체크 질문

1. Direct API와 Indirect API의 차이는?
2. Application header(`Rte_<SWC>.h`)의 제약 3가지는? (메모리 객체 금지, multiple include 금지, runnable 단위 API 제한 가능)
3. `Rte_Type.h` vs `Rte_<SWC>_Type.h` vs `Rte_DataHandleType.h`의 역할은?
4. `Rte_IWrite`와 `Rte_IWriteRef`의 차이는?
5. `Rte_IrvIRead`와 `Rte_IrvRead`의 차이는?
6. `Rte_Call`/`Rte_Result`의 반환값 의미는?
7. Enhanced `Rte_Mode`의 추가 파라미터 2개는?
8. queuing 설정 여부에 따라 `Rte_Trigger` signature가 어떻게 변하나?
9. 에러 코드 128~141의 의미를 대표적으로 말하라.
10. Runnable entry point signature에서 `Rte_Instance`가 들어가는 조건은? (`supportsMultipleInstantiation = TRUE`)
11. Runnable 반환이 `Std_ReturnType`인 경우는? (server + application error 정의)
12. RTE callback이 block하면 안 되는 이유/근거는? (`SWS_Rte_01165`)
13. `Rte_SetAvailable`은 무엇을 설정하나? (optional struct member)
14. Lifecycle API 7종과 Service ID를 매칭하라.

---

## 10. 연결 문서

- SchM API: [`S6_API_SchM_API_Reference.md`](S6_API_SchM_API_Reference.md)
- 설정: [`S6_API_Configuration_Containers.md`](S6_API_Configuration_Containers.md)
- 통신: [`S4_Communication_SenderReceiver.md`](S4_Communication_SenderReceiver.md) · [`S4_Communication_ClientServer.md`](S4_Communication_ClientServer.md)
- Modes/Trigger: [`S5_ModeTrigger_Modes.md`](S5_ModeTrigger_Modes.md) · [`S5_ModeTrigger_Triggers.md`](S5_ModeTrigger_Triggers.md)
- Lifecycle: [`S5_ModeTrigger_Lifecycle.md`](S5_ModeTrigger_Lifecycle.md)
- 치트시트: [`../99_Cheatsheet/README.md`](../99_Cheatsheet/README.md)
