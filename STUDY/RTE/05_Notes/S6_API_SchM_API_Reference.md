# SchM API Reference — BSW Scheduler · SchM API · BSW entity

> 근거: SWS RTE **6** (p690~745), **4.1.8** (p113~115), **4.2.5.5** (p161~165), **8.9** (p928~960)
> 관련: [`S6_API_RTE_API_Reference.md`](S6_API_RTE_API_Reference.md) · [`Sx_연계_BSW_Service_Ports.md`](Sx_연계_BSW_Service_Ports.md) · [`S4_Communication_DataConsistency.md`](S4_Communication_DataConsistency.md) · [`../../OS/05_Notes/Sx_연계_ExclusiveArea_SchM.md`](../../OS/05_Notes/Sx_연계_ExclusiveArea_SchM.md)

---

## 0. 한 줄 요약

> **SchM(BSW Scheduler)은 별도의 스케줄러가 아니라 RTE의 스케줄링 부분과 맞물린 BSW용 스케줄링/바인딩 계층**이다. 파일은 모두 `SchM_` prefix이고, **RTE Generator가 생성**한다.
> BSW 모듈은 `SchM_Enter/Exit`(EA), `SchM_Call/Result`(C/S), `SchM_Send/Receive`(S/R), `SchM_Switch/Mode`(mode), `SchM_Trigger/ActMainFunction`(trigger) API로 RTE 기능에 접근하고, `BswSchedulableEntity`가 `BswEvent`에 따라 스케줄된다.

---

## 1. SchM의 위치와 원칙 (6.1~6.2)

- **namespace**: 모든 SchM 심볼은 `SchM_` prefix (`SWS_Rte_07284`). 내부 심볼은 RTE namespace를 공유 (`SWS_Rte_01171`).
- **파일 naming**: 모든 SchM 파일은 `SchM_` prefix (`SWS_Rte_07288`).
  - Module Interlink Types Header: `SchM_<bsnp>_[<vi>_<ai>]Type.h` (`SWS_Rte_07295`)
  - Module Interlink Header: `SchM_<bsnp>_[<vi>_<ai>].h` (6.3.2)
  - `<bsnp>` = **BswSchedulerNamePrefix**(BSW module abbreviation/shortName), `<vi>` = vendorId, `<ai>` = vendorApiInfix (6.2.2).
- **API options** (6.2.3):
  - `enableTakeAddress = TRUE`: 해당 SchM API를 **함수 주소로 취할 수 있게** 실제 함수 구현을 제공해야 한다 (`SWS_Rte_06811`). FALSE/미설정이면 function-like macro일 수 있다.
- **두 파일 세트**:
  - **Module Interlink Types Header** (6.3.1): BswSchedulerNamePrefix마다 type 정의 생성 (`SWS_Rte_07503`).
  - **Module Interlink Header** (6.3.2): API 선언 + BswModuleEntity entry point prototype.
- SchM은 RTE와 함께 **ECU별로 생성**되고, RTE generator의 Contract phase(SchM Contract Phase)에서 BSW 스터디용 헤더가 먼저 만들어진다 → [`S2_Generation_Contract_Generation.md`](S2_Generation_Contract_Generation.md) §4.2

---

## 2. 에러 코드 (6.4.1)

`Std_ReturnType`은 `uint8`. SchM은 RTE와 같은 값 체계를 쓰되 `SCHM_E_*` 이름을 정의한다.

| 값 | 코드 | 의미 |
|---|---|---|
| 0 | `SCHM_E_OK` | 성공 |
| 64 | `SCHM_E_LOST_DATA` | queue overflow 등으로 수신 데이터 손실 |
| 129 | `SCHM_E_TIMEOUT` | blocking call timeout (또는 shutdown 후 호출 무시) |
| 130 | `SCHM_E_LIMIT` | 내부 한계 초과 |
| 131 | `SCHM_E_NO_DATA` | explicit read 결과 없음 / async 결과 아직 없음 |
| 132 | `SCHM_E_TRANSMIT_ACK` | 전송 ack 수신 |
| 135 | `SCHM_E_IN_EXCLUSIVE_AREA` | EA 안에서 blocking 불가 |

- `SWS_Rte_07291`: 이 코드들은 RTE Header File에 정의된다.
- `SCHM_E_NO_DATA`일 때 OUT parameter는 **변경하지 않는다** (`SWS_Rte_08756`).

---

## 3. SchM API Reference (6.5)

### 3.1 Exclusive Area — `SchM_Enter` / `SchM_Exit`

```c
void SchM_Enter_<bsnp>[_<vi>_<ai>]_[<me>_]<name>();
void SchM_Exit_<bsnp>[_<vi>_<ai>]_[<me>_]<name>();
```

- BSW 모듈의 ExclusiveArea 진입/이탈 (`SWS_Rte_07250`, `07253`).
- BswInternalBehavior에 선언된 **EA마다** 생성 (`SWS_Rte_07251`, `07254`). BswSchedulableEntity의 `runsInsideExclusiveArea`용 자동 enter/exit도 생성.
- **다른 EA끼리만 nested 허용**, 이탈은 **진입 역순** (`SWS_Rte_07252`).
- **`SchM_Init` 전에도 `SchM_Enter/Exit`는 호출 가능** (`SWS_Rte_07578`).
- OS 인터럽트 문맥에서도 호출 가능 (`SWS_Rte_07579`).
- 구현 메커니즘은 `RteExclusiveAreaImplMechanism`(OS Resource/Spinlock/Interrupt blocking/NONE/RTE_PLUGIN)이 결정한다. OS 관점 상세: [`../../OS/05_Notes/Sx_연계_ExclusiveArea_SchM.md`](../../OS/05_Notes/Sx_연계_ExclusiveArea_SchM.md)

### 3.2 BSW Client/Server — `SchM_Call` / `SchM_Result`

```c
Std_ReturnType SchM_Call_<bsnp>[_<vi>_<ai>]_<name>(
    [IN args...], [IN/OUT args...], [OUT returnValue]);
Std_ReturnType SchM_Result_<bsnp>[_<vi>_<ai>]_<name>(
    [OUT returnValue]);
```

- BSW 모듈 간 C/S 호출 (`SWS_Rte_08733`, `08743`). **`SchM_Call`은 동기** (`SWS_Rte_08734`?).
- `returnValue` OUT 파라미터는 operation이 반환값을 가질 때 생성 (`SWS_Rte_08420`).
- `SchM_Result`는 해당 `BswAsynchronousServerCallPoint`를 참조하는 **BswModuleEntity 안에서만** 사용.
- 반환: `SCHM_E_OK`, `SCHM_E_TIMEOUT`(shutdown 후 무시), `SCHM_E_NO_DATA`(결과 아직 없음 → 다시 `SchM_Result` 호출 가능).
- call serialization은 `RteBswServerQueueLength`로 server queue 크기 결정 (`SWS_Rte_02315`).

### 3.3 BSW Sender/Receiver — `SchM_Send` / `SchM_Receive`

```c
Std_ReturnType SchM_Send_<bsnp>[_<vi>_<ai>]_<name>(IN <data>);
Std_ReturnType SchM_Receive_<bsnp>[_<vi>_<ai>]_<name>(OUT <data>);
```

- BSW 모듈의 **explicit** S/R 송신/수신 (`SWS_Rte_08747`, `08754`).
- `SchM_Send`는 호출 시점에 전송을 시작하고, **RTE local memory(또는 IOC buffer)에 복사 후** 반환한다.
- `dataSendPoint`/`dataReceivePoint`를 참조하는 BswModuleEntity 안에서만 사용.
- 반환: `SCHM_E_OK`, `SCHM_E_LIMIT`, `SCHM_E_NO_DATA` 등.

### 3.4 Mode — `SchM_Switch` / `SchM_Mode` / `SchM_SwitchAck`

```c
Std_ReturnType SchM_Switch_<bsnp>[_<vi>_<ai>]_<name>(IN <mode>);
<return>       SchM_Mode_<bsnp>[_<vi>_<ai>]_<name>(void);
Std_ReturnType SchM_SwitchAck_<bsnp>[_<vi>_<ai>]_<name>(void);
```

- **`SchM_Switch`**: BSW mode manager가 보내는 mode switch notification (`SWS_Rte_07286`). ack이 enable면 전환 완료를 manager에 통지. queue가 full이고 transition 중이면 discard될 수 있다.
- **`SchM_Mode`** (6.5.8): 현재 active mode 조회. 반환형은 ModeDeclarationGroup ImplementationDataType. transition 중에는 `RTE_TRANSITION_<ModeDeclarationGroup>`. 연결된 모든 required/provided ModeDeclarationGroupPrototype에 same mode.
  - **Enhanced `SchM_Mode`** (6.5.9): `enhancedModeApi = TRUE`일 때 previous/next mode OUT 파라미터 포함.
- **`SchM_SwitchAck`** (6.5.10): mode 통신 ack 조회. **non-blocking API**(BSW는 WaitPoint가 없음). ack이 enabled이고 `managedModeGroup`이 있으면 생성 (`SWS_Rte_07558`).
  - 반환: `SCHM_E_OK`, `SCHM_E_TIMEOUT`(`SWS_Rte_07055`).
  - ack status는 last-is-best; **여러 transmission이 outstanding이면 어느 것이 먼저 ack인지 구분 불가**.
- Mode 상세: [`S5_ModeTrigger_Modes.md`](S5_ModeTrigger_Modes.md)

### 3.5 Trigger — `SchM_Trigger` / `SchM_ActMainFunction`

```c
// queuing 미설정
void SchM_Trigger_<bsnp>[_<vi>_<ai>]_<name>(void);
// queuing 설정(swImplPolicy = queued)
Std_ReturnType SchM_Trigger_<bsnp>[_<vi>_<ai>]_<name>(void);

Std_ReturnType SchM_ActMainFunction_<bsnp>[_<vi>_<ai>]_<name>(void);
```

- **`SchM_Trigger`** (6.5.11): BSW trigger source의 `releasedTrigger` 발생. `issuedTrigger`가 있으면 생성 (`SWS_Rte_07264`).
- **`SchM_ActMainFunction`** (6.5.12): inter-BSW module entity triggering.
- 즉시 sink의 BswSchedulableEntity를 활성화한다. queuing 설정 시 trigger queue에 넣는다. (4.5 참조)
- `BswTriggerDirectImplementation`이 있으면 `SchM_Trigger` 대신 trigger source가 OS task를 직접 활성화한다.

### 3.6 Calibration — `SchM_CData` / `SchM_Pim`

```c
<return> SchM_CData_<bsnp>[_<vi>_<ai>]_<name>(void);
<return> SchM_Pim_<bsnp>[_<vi>_<ai>]_<name>(void);
```

- BSW 모듈의 calibration data / per-instance parameter 접근.

### 3.7 Lifecycle (6.7)

`SchM_Init`(0x00, `const SchM_ConfigType*` 인자), `SchM_Start`(0x70), `SchM_StartTiming`(0x76), `SchM_Deinit`(0x01), `SchM_GetVersionInfo`(0x02). 상세: [`S5_ModeTrigger_Lifecycle.md`](S5_ModeTrigger_Lifecycle.md) §2.

---

## 4. BswModuleEntity Reference (6.6)

### 4.1 두 종류

| 종류 | 트리거 | signature |
|---|---|---|
| **BswSchedulableEntity** (main function) | `BswScheduleEvent` (BswTiming/Background/DataReceived/... ) | `FUNC(void, <memclass>) <bsnp>[_<vi>_<ai>]_<name>([IN SchM_ActivatingEvent_<name> <activation>])` (`SWS_Rte_07282`) |
| **BswCalledEntity** | `BswOperationInvokedEvent` | `FUNC(<returnType>, <memclass>) <bsnp>[_<vi>_<ai>]_<name>([params])` (`SWS_Rte_08765`) |

- `SchM_ActivatingEvent`는 "provide activating Bsw event" 기능이 있을 때만 선택적으로 들어간다 (`SWS_Rte_08056`). BswCalledEntity는 activating event를 얻을 수 없다.
- `<vi>_<ai>`는 vendorApiInfix가 있을 때만 붙는다.
- Entry point prototype은 **Module Interlink Header**에 생성되고 MemMap/Compiler Abstraction으로 감싼다 (`SWS_Rte_04542`, `07195`).
- BswCalledEntity prototype 생성은 `functionPrototypeEmitter = "RTE"`일 때 (`SWS_Rte_04543`).

### 4.2 Reentrancy / 활성화 규칙

- `isReentrant = TRUE`일 때만 동시 활성화 허용 (`SWS_Rte_07525`).
- **`SWS_Rte_07588`**: referenced `BswModuleEntry.isReentrant = false`인 BswSchedulableEntity가 서로 preempt 가능한 **다른 task들에 매핑되면 reject**.
- **WaitPoint 없음**: BswEvents는 WaitPoint를 지원하지 않는다 (4.2.2.5).
- `SWS_Rte_07516`: BswEvent를 시작하는 schedulable entity가 OS task에 매핑 안 되면 reject(direct function call 예외).
- BswSchedulableEntity가 RunnableEntity와 매핑되면 그 runnable의 category에 따른다(예: category 2면 WaitPoint 사용 가능).

---

## 5. BSW Scheduler 설정 (8.9)

| 컨테이너 | 역할 |
|---|---|
| `RteBswGeneral` | SchM 공통 설정 |
| `RteBswModuleInstance` | ECU에 배치된 BSW 모듈 instance 1개 |
| `RteBswExclusiveAreaImpl` | BSW EA 구현 메커니즘 |
| `RteBswEventToTaskMapping` | BswEvent → OsTask, position, OsEvent |
| `RteBswRequiredTriggerConnection` | releasedTrigger ↔ requiredTrigger 연결 |
| `RteBswExternalTriggerConfig` / `RteBswInternalTriggerConfig` | BSW trigger queue 길이(`RteBswTriggerSourceQueueLength`) 등 |
| `RteBswRequiredModeGroupConnection` | BswModeGroup 연결 |
| `RteBswRequiredClientServerConnection` | BSW C/S 연결 |
| `RteBswRequiredSenderReceiverConnection` | BSW S/R 연결 |
| `RteBswModeMachineInstanceConfig` | BSW mode machine instance 설정 |

- 상세: [`S6_API_Configuration_Containers.md`](S6_API_Configuration_Containers.md)

---

## 6. 체크 질문

1. SchM은 별도 스케줄러인가? (아니오 — RTE generator가 생성하는 BSW용 스케줄링/바인딩 계층)
2. `SchM_Init` 전에 사용 가능한 API는?
3. `SchM_Enter/Exit`의 naming에서 `<bsnp>`, `<vi>`, `<ai>`, `<me>`는 각각 무엇인가?
4. `SchM_Call`과 `SchM_Result`의 차이는?
5. `SchM_Send`/`SchM_Receive`는 explicit인가 implicit인가?
6. `SchM_SwitchAck`가 block하지 않는 이유는?
7. `SchM_Trigger` signature가 두 가지인 이유는?
8. BswSchedulableEntity vs BswCalledEntity의 트리거/시그니처 차이는?
9. `isReentrant = false` BswSchedulableEntity가 다른 preempt 가능 task에 매핑되면?
10. SchM 파일 naming 규칙과 Module Interlink Header의 역할은?
11. `enableTakeAddress`의 의미는?
12. `SchM_Enter/Exit`는 어느 OS primitive로 구현되나?

---

## 7. 연결 문서

- RTE API: [`S6_API_RTE_API_Reference.md`](S6_API_RTE_API_Reference.md)
- BSW 연계: [`Sx_연계_BSW_Service_Ports.md`](Sx_연계_BSW_Service_Ports.md)
- Lifecycle: [`S5_ModeTrigger_Lifecycle.md`](S5_ModeTrigger_Lifecycle.md)
- 데이터 일관성: [`S4_Communication_DataConsistency.md`](S4_Communication_DataConsistency.md)
- OS EA 노트: [`../../OS/05_Notes/Sx_연계_ExclusiveArea_SchM.md`](../../OS/05_Notes/Sx_연계_ExclusiveArea_SchM.md)
- 설정: [`S6_API_Configuration_Containers.md`](S6_API_Configuration_Containers.md)
