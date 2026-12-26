# Mode Management 치트시트

> 공부하면서 계속 갱신하는 요약본. (근거: AUTOSAR CP R4.4 EXP / SRS / SWS)
> 상세 문서: [IMMEDIATE vs DEFERRED](S2_Arbitration_IMMEDIATE_vs_DEFERRED.md)

---

## 1. 핵심 용어

| 용어 | 의미 |
|---|---|
| Mode | ECU 전역 상태 변수 (RTE/SchM이 유지). 예: `STARTUP`, `RUN`, `SLEEP` |
| ModeDeclaration | 모드 하나 (enum literal 같은 것) |
| ModeDeclarationGroup | 모드 집합 + `initialMode` |
| ModeSwitchInterface | 모드 **switch**를 주고받는 포트 인터페이스 (ModeDeclarationGroup 사용) |
| Mode Requester | 모드를 요청하는 주체 (SWC, Dcm 등) |
| Mode Manager | 요청을 중재하는 주체 (**BswM**) |
| Mode User | 모드에 따라 동작이 바뀌는 주체 (SWC, BSW) |
| Mode Proxy | 원격 ECU의 모드를 대신 요청/수신하는 ServiceProxy SWC |
| Mode Arbitration | BswM이 rule로 요청/indication을 평가하는 것 |
| Mode Control | 평가 결과대로 action list를 실행하는 것 |

---

## 2. Mode switch vs Mode request (가장 중요)

| | **Mode switch** | **Mode request** |
|---|---|---|
| 방향 | Mode manager → Mode user (통지) | Requester → Mode manager (요청) |
| 인터페이스 | `ModeSwitchInterface` | **SenderReceiverInterface** (enum) |
| 데이터 | `ModeDeclarationGroup` | `VariableDataPrototype` (enumeration) |
| 범위 | ECU 로컬 (RTE) | ECU 간 분산 가능 (1:n, COM 주기 신호) |
| API | `Rte_Switch`, `Rte_Mode` | 일반 `Rte_Read`/`Rte_Write` |
| 비고 | SWC는 **자기 partition의 BswM**이 보낸 switch만 받음 | 요청 값이 ModeDeclarationGroup과 일치해야 함 (conformance) |

> 헷갈리기 쉬운 포인트: **요청은 `Rte_Switch`가 아니라 SenderReceiver 통신**이다.
> BswM은 요청을 받아 rule을 평가하고, **결과를 `Rte_Switch`로 로컬에 통지**한다.

---

## 3. BswM 설정 구조

```
BswMConfig
├── BswMArbitration
│   └── BswMRule ──────────────┬── true  → BswMActionList
│       └── BswMLogicalExpression   └── false → BswMActionList
│           └── BswMModeCondition
│               └── BswMModeRequestPort / BswMEventRequestPort
├── BswMModeInitValue          (port별 초기값)
├── BswMActionList
│   └── BswMActionListItem (index 순서로 실행)
│       ├── BswMAction (BSW 호출)
│       ├── 다른 BswMActionList 참조
│       └── BswMRule 참조 (계층 평가)
└── BswMUserCallout            (사용자 함수 + 파라미터)
```

| 컨테이너 | 역할 |
|---|---|
| `BswMArbitration` | rule 묶음 |
| `BswMRule` | rule 하나. true/false action list, `BswMRuleInitState` |
| `BswMLogicalExpression` | AND/OR/XOR/NOT/NAND |
| `BswMModeCondition` | mode port: `EQUAL`/`NOT_EQUAL`, event port: `IS_SET`/`IS_CLEARED` |
| `BswMModeRequestPort` | 모드 요청/indication 입력. `BswMRequestProcessing` = IMMEDIATE/DEFERRED |
| `BswMEventRequestPort` | 이벤트 입력 (SET/CLEAR) |
| `BswMModeInitValue` | 초기 모드값 (`BswMBswModeInitValue` 또는 `BswMCompuScaleModeValue`) |
| `BswMActionList` | 순서 있는 action 목록. `BswMActionListExecution` = TRIGGER/CONDITION |
| `BswMActionListItem` | index 순 실행 단위 (action / list ref / rule ref) |

**동작 규칙 요약**
- Rule은 **요청/indication이 바뀔 때** + **MainFunction에서** 평가.
- **Immediate**: 해당 port를 쓰는 rule만 호출자 컨텍스트에서 즉시 평가.
- **Deferred**: MainFunction에서 매 주기 평가.
  → 설정 위치, RTE 생성 코드 차이, 주의점은 [S2_Arbitration_IMMEDIATE_vs_DEFERRED.md](S2_Arbitration_IMMEDIATE_vs_DEFERRED.md) 참고.
- 처리 중 들어온 요청은 postpone (immediate는 끝난 직후, deferred는 다음 주기).
- **Triggered** action list: rule 결과가 **바뀔 때만** (F→T, T→F).
- **Conditional** action list: 평가될 때마다.
- Nested action list는 execution 설정과 무관하게 부모 실행 시 실행.
- Top-level action list는 여러 rule이 동시 trigger해도 **1회만** 실행.
- action이 `E_NOT_OK` + `BswMAbortOnFail=true` → action list 중단.
- 계층(cascade) 최대 **7단계**.
- 초기값 없는 mode condition은 **undefined** → 그 rule은 평가 제외.
- event port는 초기화 시 **CLEAR**.

---

## 4. API 정리

### BswM

| API | 호출자 | 역할 |
|---|---|---|
| `BswM_Init(const BswM_ConfigType*)` | EcuM/BSW init | 초기화 |
| `BswM_Deinit()` | EcuM | 종료 |
| `BswM_RequestMode(User, Mode)` | SWC(Generic) | 일반 모드 요청 |
| `BswM_MainFunction()` | BSW scheduler | deferred rule 평가 + action |
| `BswM_GetVersionInfo()` | - | 버전 |
| `BswM_BswMPartitionRestarted()` | OS/BswM | partition 재시작 통지 |

**주요 notification (다른 모듈 → BswM)**

| API | 보내는 모듈 |
|---|---|
| `BswM_EcuM_CurrentState()` / `BswM_EcuM_RequestedState()` / `BswM_EcuM_CurrentWakeup()` | EcuM |
| `BswM_ComM_CurrentMode()` / `BswM_ComM_CurrentPNCMode()` / `BswM_ComM_InitiateReset()` | ComM |
| `BswM_Dcm_CommunicationMode_CurrentState()` / `BswM_Dcm_ApplicationUpdated()` | Dcm |
| `BswM_CanSM_CurrentState()` / `BswM_LinSM_CurrentState()` / `BswM_FrSM_CurrentState()` / `BswM_EthSM_CurrentState()` | Bus State Manager |
| `BswM_NvM_CurrentBlockMode()` / `BswM_NvM_CurrentJobMode()` | NvM |
| `BswM_Sd_ClientServiceCurrentState()` / `BswM_Sd_ConsumedEventGroupCurrentState()` / `BswM_Sd_EventHandlerCurrentState()` | Sd |
| `BswM_WdgM_RequestPartitionReset()` | WdgM |
| `BswM_Nm_CarWakeUpIndication()` | Nm |
| `BswM_J1939Nm_StateChangeNotification()` / `BswM_J1939DcmBroadcastStatus()` | J1939 |

### EcuM

| API | 역할 |
|---|---|
| `EcuM_Init()` / `EcuM_StartupTwo()` / `EcuM_MainFunction()` | 시작/주기 |
| `EcuM_RequestRUN()` / `EcuM_ReleaseRUN()` | RUN 유지 요청/해제 |
| `EcuM_RequestPOST_RUN()` / `EcuM_ReleasePOST_RUN()` | POST_RUN 유지/해제 |
| `EcuM_GoDown(reason)` / `EcuM_GoDownHaltPoll()` / `EcuM_Shutdown()` | 종료 시작 |
| `EcuM_SelectShutdownTarget(target, mode)` / `EcuM_GetShutdownTarget()` / `EcuM_GetLastShutdownTarget()` | 종료 대상 선택/조회 |
| `EcuM_SelectShutdownCause()` / `EcuM_GetShutdownCause()` | 종료 원인 |
| `EcuM_GetState()` / `EcuM_SetState()` | 현재 ECU 상태 |
| `EcuM_SelectBootTarget()` / `EcuM_GetBootTarget()` | 부팅 대상 |
| `EcuM_SetWakeupEvent()` / `EcuM_ValidateWakeupEvent()` / `EcuM_ClearWakeupEvent()` / `EcuM_GetPendingWakeupEvents()` | 웨이크업 이벤트 |
| `EcuM_SetRelWakeupAlarm()` / `EcuM_SetAbsWakeupAlarm()` / `EcuM_AbortWakeupAlarm()` | 알람 클럭 |
| `EcuM_AL_*` | 통합 콜아웃 (드라이버 init, reset, switch off 등) |

### ComM

| API | 역할 |
|---|---|
| `ComM_Init()` / `ComM_DeInit()` / `ComM_MainFunction()` | 초기화/주기 |
| `ComM_RequestComMode(User, mode)` | 사용자 통신 모드 요청 (`FULL`/`NO`만) |
| `ComM_GetCurrentComMode()` / `ComM_GetRequestedComMode()` / `ComM_GetMaxComMode()` | 모드 조회 |
| `ComM_GetStatus()` / `ComM_GetInhibitionStatus()` | 상태 조회 |
| `ComM_LimitChannelToNoComMode()` / `ComM_LimitECUToNoComMode()` | 모드 제한 |
| `ComM_ReadInhibitCounter()` / `ComM_ResetInhibitCounter()` | 억제 카운터 |
| `ComM_PreventWakeUp()` | 웨이크업 방지 |
| `ComM_SetECUGroupClassification()` | ECU group 설정 |
| `ComM_CommunicationAllowed(Channel, bool)` | EcuM/BswM → ComM 통신 허용 |
| `ComM_BusSM_ModeIndication()` / `ComM_BusSM_BusSleepMode()` | BusSM → ComM |
| `ComM_Nm_NetworkStartIndication()` / `ComM_Nm_RestartIndication()` / `ComM_Nm_NetworkMode()` / `ComM_Nm_BusSleepMode()` / `ComM_Nm_PrepareBusSleepMode()` | Nm → ComM |
| `ComM_EcuM_WakeUpIndication()` / `ComM_EcuM_PNCWakeUpIndication()` | EcuM → ComM |
| `ComM_DCM_ActiveDiagnostic()` / `ComM_DCM_InactiveDiagnostic()` | Dcm → ComM |

### RTE (생성 API, 이름은 설정에 따라 달라짐)

| API | 방향 | 역할 |
|---|---|---|
| `Rte_Switch_<modeGroup>_<port>(mode)` | BswM → user | 모드 전환 통지 |
| `Rte_Mode_<modeGroup>_<port>()` | user | 현재 모드 조회 |
| `Rte_SwitchAck_<...>()` | user → manager | 비동기 전환 ack |
| `SchM_Switch()` / `SchM_Mode()` | BSW용 | BSW Scheduler 모드 |
| `Rte_Read_<...>` / `Rte_Write_<...>` | requester ↔ BswM | **mode request** (SenderReceiver enum) |

---

## 5. BswM Action 종류 (설정 시 자주 쓰는 것)

| 영역 | Action |
|---|---|
| ComM | `BswMComMAllowCom`, `BswMComMModeLimitation`, `BswMComMModeSwitch` |
| EcuM | `BswMEcuMSelectShutdownTarget`, `BswMEcuMStateSwitch`, `BswMEcuMGoDownHaltPoll`, `BswMEcuMDriverInitListBswM` |
| COM/PduR | `BswMPduGroupSwitch`, `BswMPduRouterControl`, `BswMSwitchIPduMode`, `BswMTriggerIPduSend` |
| RTE | `BswMRteSwitch`, `BswMRteModeRequest`, `BswMRteStart`, `BswMRteStop`, `BswMSchMSwitch` |
| Nm | `BswMNMControl` |
| LIN/FlexRay | `BswMLinScheduleSwitch`, `BswMFrSMAllSlots` |
| J1939 | `BswMJ1939DcmStateSwitch`, `BswMJ1939RmStateSwitch` |
| Sd | `BswMSdClientServiceModeRequest`, `BswMSdConsumedEventGroupModeRequest`, `BswMSdServerServiceModeRequest` |
| Timer/Event | `BswMTimerControl`, `BswMClearEventRequest` |
| 기타 | `BswMCoreHaltMode`, `BswMDeadlineMonitoringControl`, `BswMEthIfSwitchPortGroupRequestMode`, `BswMUserCallout` |

---

## 6. Self-test (답을 가리고 풀어보기)

1. Mode switch와 mode request는 각각 어떤 인터페이스/API를 쓰나?
2. BswM이 하는 두 가지 일은?
3. rule의 조건 타입 4가지는?
4. Immediate와 Deferred의 차이는?
5. Triggered와 Conditional action list의 차이는?
6. 초기값이 없는 mode condition이 있으면 rule은?
7. Top-level action list가 두 rule에서 동시에 trigger되면 몇 번 실행되나?
8. EcuM, ComM, BswM의 역할을 한 줄씩?
9. ComM 채널 상태 3개와, 사용자가 요청할 수 없는 상태는?
10. BswM이 action의 반환값을 신뢰하지 않는 이유는?

<details>
<summary>정답 보기</summary>

1. switch = `ModeSwitchInterface` + `Rte_Switch`/`Rte_Mode`; request = `SenderReceiverInterface`(enum) + `Rte_Read`/`Rte_Write`.
2. Mode Arbitration(rule 평가) + Mode Control(action list 실행).
3. `EQUAL`, `NOT_EQUAL`(mode port), `IS_SET`, `IS_CLEARED`(event port).
4. immediate = 요청 시 호출자 컨텍스트에서 즉시; deferred = `BswM_MainFunction`에서 매 주기.
5. triggered = rule 결과가 바뀔 때만; conditional = 평가될 때마다.
6. undefined로 취급되어 그 rule은 평가되지 않는다.
7. 1회.
8. EcuM = ECU 전원/상태, ComM = 통신 모드, BswM = 둘 사이 중재.
9. `NO_COMMUNICATION`, `SILENT_COMMUNICATION`, `FULL_COMMUNICATION`; 사용자는 `SILENT`를 요청할 수 없다.
10. BSW 모듈들이 자기 상태를 indication으로 알려주는 구조이므로, BswM은 결과값이 아니라 상태 통지를 입력으로 쓴다.

</details>

---

## 7. 문서 페이지 지도

| 주제 | EXP | SRS | SWS |
|---|---|---|---|
| mode 선언/개념 | p9~12 | - | - |
| switch/request/proxy | p13~16 | - | RTE p325~ |
| BswM 개념/설정 | p18~32 | 4.4 (p59~69) | Ch7.1~7.2, Ch10 |
| EcuM | p33~39 | 4.1 (p12~34) | Ch7 (p27~65) |
| ComM/PNC | p40~49 | 4.3 (p46~58) | Ch7 (p28~57) |
| 진단 | p50~57 | - | Dcm 문서 |
| 예제 | p61~66 | - | Ch9 (p72~73) |
