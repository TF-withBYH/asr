# ComM 치트시트

> 공부하면서 계속 갱신하는 요약본. (근거: AUTOSAR CP R4.4 SRS / SWS / EXP)
> 상세: [`../00_ROADMAP.md`](../00_ROADMAP.md) · [`../03_ComM_Spec/README.md`](../03_ComM_Spec/README.md)

---

## 1. 핵심 용어

| 용어 | 의미 |
|---|---|
| ComM User | 통신 모드를 요청하는 주체 (SWC, Dcm, BswM 등) |
| ComM Channel | 하나의 물리/논리 네트워크. BusSM과 1:1로 연결 |
| PNC | Partial Network Cluster. 기능 묶음 단위 partial network |
| BusSM | CanSM/LinSM/FrSM/EthSM. 실제 버스 상태 제어 |
| Nm | Network Management. 네트워크 wakeup/shutdown 동기화 |
| SILENT | 수신만 ON, 송신 OFF. shutdown 동기화용 중간 상태 |
| Inhibition | 통신을 제한/억제하는 상태 (`ComMNoWakeup`, `ComMNoCom`) |
| Limitation | FULL로 올라가지 못하게 제한 (`LimitChannel/ECUToNoComMode`) |
| EIRA / ERA | PNC 상태를 나르는 NM user data bit vector |
| Active / Passive PNC Gateway | PNC 요청을 집계·전파하는 방식 |
| main state / sub-state | 채널 상태 머신의 큰 상태와 세부 상태 |
| managing / managed channel | Nm 상호작용을 대신하는 채널 / 위임받는 채널 |

---

## 2. 상태 정리

### 2.1 Channel main state

| Mode (`ComM_ModeType`) | 송신 | 수신 | 의미 |
|---|---|---|---|
| `COMM_NO_COMMUNICATION` | OFF | OFF | 통신 없음 |
| `COMM_SILENT_COMMUNICATION` | OFF | ON | 종료 동기화 중 |
| `COMM_FULL_COMMUNICATION` | ON | ON | 정상 통신 |

### 2.2 Channel sub-state (`ComM_StateType`)

| Sub-state | 의미 |
|---|---|
| `COMM_NO_COM_NO_PENDING_REQUEST` | 요청 없음 |
| `COMM_NO_COM_REQUEST_PENDING` | FULL 요청 대기 / 통신 허가 대기 |
| `COMM_FULL_COM_NETWORK_REQUESTED` | 정상 FULL |
| `COMM_FULL_COM_READY_SLEEP` | 요청 해제, 종료 준비 |
| `COMM_SILENT_COM` | SILENT 상태 |

### 2.3 PNC (`ComM_PncModeType`)

| 값 | 의미 |
|---|---|
| `COMM_PNC_NO_COMMUNICATION` | PNC 통신 없음 |
| `COMM_PNC_REQUESTED` | local user가 요청 |
| `COMM_PNC_READY_SLEEP` | remote user가 요청 |
| `COMM_PNC_PREPARE_SLEEP` | sleep 준비 |

> PNC state machine의 main state는 `COMM_PNC_FULL_COMMUNICATION` / `COMM_PNC_NO_COMMUNICATION`이지만,
> enum에는 sub-state 값만 있습니다.

---

## 3. 전이 요약

```
NO_COMMUNICATION
  ├─ user request FULL / Dcm active → REQUEST_PENDING
  └─ communication allowed → FULL_COMMUNICATION (NETWORK_REQUESTED)
FULL_COMMUNICATION
  ├─ 모든 user request release → READY_SLEEP
  ├─ Nm_PrepareBusSleepMode → SILENT_COMMUNICATION
  └─ BusSM BusSleepMode (LINSLAVE) → NO_COMMUNICATION
SILENT_COMMUNICATION
  ├─ user request FULL / Dcm active / Nm_NetworkMode → FULL_COMMUNICATION
  └─ Nm_BusSleepMode → NO_COMMUNICATION
```

> R4.4에는 `NO → SILENT` 직접 전이가 없습니다. `NO → FULL → SILENT → NO`가 일반적입니다.

---

## 4. API 정리

### 4.1 초기화 / 조회

| API | 역할 |
|---|---|
| `ComM_Init(const ComM_ConfigType*)` | 초기화, NvM inhibition 값 읽기 |
| `ComM_DeInit()` | de-init (모든 channel이 NO_COMMUNICATION + NO_PENDING_REQUEST일 때만) |
| `ComM_GetStatus(ComM_InitStatusType*)` | 초기화 상태 |
| `ComM_GetInhibitionStatus(Channel, ComM_InhibitionStatusType*)` | inhibition 상태 |
| `ComM_GetVersionInfo()` | 버전 |

### 4.2 User / mode

| API | 역할 |
|---|---|
| `ComM_RequestComMode(User, ComMode)` | `FULL`/`NO` 요청. `SILENT` 불가 |
| `ComM_GetMaxComMode(User, ComMode*)` | user가 얻을 수 있는 최대 mode |
| `ComM_GetRequestedComMode(User, ComMode*)` | 요청한 mode |
| `ComM_GetCurrentComMode(User, ComMode*)` | 현재 mode (BusSM 조회) |

### 4.3 Inhibition / limitation

| API | 역할 |
|---|---|
| `ComM_PreventWakeUp(Channel, boolean)` | wakeup inhibition (`ComMNoWakeup`) |
| `ComM_LimitChannelToNoComMode(Channel, boolean)` | 채널 FULL 진입 제한 |
| `ComM_LimitECUToNoComMode(boolean)` | ECU 전체 FULL 진입 제한 |
| `ComM_ReadInhibitCounter(uint16*)` | 거절된 FULL 요청 카운터 |
| `ComM_ResetInhibitCounter()` | 카운터 초기화 |
| `ComM_SetECUGroupClassification(status)` | inhibition mask 설정 |

### 4.4 Callback (다른 모듈 → ComM)

| API | 보내는 모듈 | 역할 |
|---|---|---|
| `ComM_Nm_NetworkStartIndication(Channel)` | Nm | network start race |
| `ComM_Nm_NetworkMode(Channel)` | Nm | network mode 진입 |
| `ComM_Nm_PrepareBusSleepMode(Channel)` | Nm | bus sleep 준비 |
| `ComM_Nm_BusSleepMode(Channel)` | Nm | bus sleep 진입 |
| `ComM_Nm_RestartIndication(Channel)` | Nm | shutdown 중 restart |
| `ComM_DCM_ActiveDiagnostic(Channel)` | Dcm | 진단 세션 시작 |
| `ComM_DCM_InactiveDiagnostic(Channel)` | Dcm | 진단 세션 종료 |
| `ComM_EcuM_WakeUpIndication(Channel)` | EcuM | 채널 wakeup |
| `ComM_EcuM_PNCWakeUpIndication(PNCid)` | EcuM | PNC wakeup |
| `ComM_CommunicationAllowed(Channel, boolean)` | EcuM/BswM | 통신 허가 gate |
| `ComM_BusSM_ModeIndication(Channel, mode)` | BusSM | 실제 bus mode 통지 |
| `ComM_BusSM_BusSleepMode(Channel)` | BusSM | bus sleep (LIN slave) |
| `ComM_COMCbk_<sn>()` | Com | EIRA/ERA signal 변경 |

### 4.5 Scheduled

| API | 역할 |
|---|---|
| `ComM_MainFunction_<Channel>()` | channel별 주기 처리 |

---

## 5. 타입 / 상수

| 이름 | 값 / 의미 |
|---|---|
| `ComM_ModeType` | `COMM_NO_COMMUNICATION`=0, `COMM_SILENT_COMMUNICATION`=1, `COMM_FULL_COMMUNICATION`=2 |
| `ComM_StateType` | `NO_COM_NO_PENDING_REQUEST`, `NO_COM_REQUEST_PENDING`, `FULL_COM_NETWORK_REQUESTED`, `FULL_COM_READY_SLEEP`, `SILENT_COM` |
| `ComM_PncModeType` | `COMM_PNC_REQUESTED`, `COMM_PNC_READY_SLEEP`, `COMM_PNC_PREPARE_SLEEP`, `COMM_PNC_NO_COMMUNICATION` |
| `ComM_InhibitionStatusType` | bit0 `WakeupInhibitionActive` (0x01), bit1 `LimitedToNoCom` (0x02) |
| `ComM_InitStatusType` | `COMM_UNINIT`, `COMM_INIT` |
| `COMM_E_MODE_LIMITATION` | inhibition 때문에 mode를 grant할 수 없음 (2) |
| `COMM_NOT_USED_USER_ID` | 255, user ID로 사용 불가 |

---

## 6. Nm variant 비교

| Variant | 버스 유지 | shutdown 동기화 | Nm 서비스 |
|---|---|---|---|
| `FULL` | O | **O** | `Nm_NetworkRequest` / `Release` |
| `PASSIVE` | O | **O** | `Nm_NetworkRequest` 생략 |
| `LIGHT` | O | X (toggle 위험) | Nm 서비스 생략, `ComMNmLightTimeout` |
| `LINSLAVE` | O | X | LIN slave 특화 |
| `NONE` | X | X | Nm 없음 |

> 동기화를 보장하는 것은 **FULL / PASSIVE**뿐입니다.

---

## 7. 설정 컨테이너

| 컨테이너 | 역할 |
|---|---|
| `ComMGeneral` | main function period, Nm variant, PNC support, inhibition enable |
| `ComMConfigSet` | 설정 묶음 |
| `ComMUser` | user 정의 |
| `ComMChannel` | channel 정의 (bus type, Nm, manage reference) |
| `ComMNetworkManagement` | Nm 연결 |
| `ComMUserPerChannel` | user-channel 매핑 |
| `ComMPnc` | PNC 정의 |
| `ComMPncComSignal` | PNC bit vector signal (EIRA/ERA) |

---

## 8. BswM / EcuM / Nm / BusSM / Dcm 연결

| 상대 | 방향 | API | 언제 |
|---|---|---|---|
| BswM | ComM → BswM | `BswM_ComM_CurrentMode()` | channel mode 변경 |
| BswM | ComM → BswM | `BswM_ComM_CurrentPNCMode()` | PNC mode 변경 |
| BswM | ComM → BswM | `BswM_ComM_InitiateReset()` | reset 요청 |
| BswM | BswM → ComM | `ComM_CommunicationAllowed()` | 통신 허가 |
| EcuM | EcuM → ComM | `ComM_EcuM_WakeUpIndication()` | 채널 wakeup |
| EcuM | EcuM → ComM | `ComM_EcuM_PNCWakeUpIndication()` | PNC wakeup |
| BusSM | ComM → BusSM | `XXSM_RequestComMode()` | mode 요청 |
| BusSM | BusSM → ComM | `ComM_BusSM_ModeIndication()` | 실제 mode 통지 |
| BusSM | BusSM → ComM | `ComM_BusSM_BusSleepMode()` | LIN slave sleep |
| Nm | ComM → Nm | `Nm_NetworkRequest()` / `Nm_NetworkRelease()` / `Nm_PassiveStartUp()` | network 제어 |
| Nm | Nm → ComM | `ComM_Nm_NetworkMode()` / `PrepareBusSleepMode()` / `BusSleepMode()` / `RestartIndication()` / `NetworkStartIndication()` | 상태 통지 |
| Dcm | Dcm → ComM | `ComM_DCM_ActiveDiagnostic()` / `InactiveDiagnostic()` | 진단 세션 |
| COM | ComM ↔ COM | `Com_ReceiveSignal()` / `Com_SendSignal()` | PNC bit vector |
| NvM | ComM ↔ NvM | `NvM_ReadBlock()` / `NvM_WriteBlock()` | inhibition 저장 |

---

## 9. 헷갈리기 쉬운 포인트

1. **ComM은 버스 드라이버를 직접 제어하지 않는다.** BusSM에 요청한다.
2. **SILENT는 user가 요청할 수 없다.** 내부 중간 상태다.
3. **`NO → SILENT` 직접 전이는 R4.4에 없다.** `NO → FULL → SILENT → NO`.
4. **통신 허가(`ComM_CommunicationAllowed`)가 없으면 요청은 pending**으로 남는다.
5. **inhibition은 요청을 버리지 않는다.** 저장했다가 해제 시 반영한다.
6. **Dcm active diagnostic은 inhibition을 일시 무효화**한다.
7. **`ComMNoWakeup`은 NvM에 저장**된다.
8. **한 user가 여러 channel에 매핑되면 가장 낮은 mode가 최대 mode**가 된다.
9. **PNC는 channel과 1:1이 아니다.** 하나의 PNC가 여러 channel을 깨울 수 있다.
10. **PDU group 제어는 BswM action**이 한다. ComM은 PNC 상태만 알린다.
11. **`ComM_MainFunction_<Channel>`이 채널별로 존재**한다. 상태 전이는 주로 여기서 일어난다.
12. **LIGHT variant는 shutdown 동기화를 보장하지 않는다.**
13. **`ComM_DeInit()`은 모든 channel이 NO_COMMUNICATION + NO_PENDING_REQUEST일 때만** 동작한다.
14. **`ComM_RequestComMode()`는 `COMM_E_MODE_LIMITATION`을 반환할 수 있다.**

---

## 10. Self-test (답을 가리고 풀어보기)

1. ComM이 관리하는 3가지 대상은?
2. 채널 상태 3개와 각각의 송/수신 능력은?
3. `SILENT_COMMUNICATION`은 왜 필요한가?
4. `ComM_RequestComMode()`로 요청할 수 없는 mode는?
5. `ComM_CommunicationAllowed()`는 누가 호출하나?
6. `ComMNoWakeup`과 `ComMNoCom`의 차이는?
7. PNC 상태 4개(`ComM_PncModeType`)는?
8. EIRA/ERA는 무엇을 나르나?
9. `Nm_PrepareBusSleepMode`를 받으면 ComM은 어디로 가나?
10. Nm variant 중 shutdown 동기화를 보장하는 것은?
11. Dcm이 진단을 시작하면 inhibition은 어떻게 되나?
12. `ComM_GetMaxComMode()`가 필요한 이유는?

<details>
<summary>정답 보기</summary>

1. User, Channel, PNC
2. `NO`(송/수 OFF), `SILENT`(송 OFF/수 ON), `FULL`(송/수 ON)
3. 종료 시 다른 ECU와 동기화하면서 수신은 유지해 application signal 오류를 줄이기 위해
4. `COMM_SILENT_COMMUNICATION`
5. EcuM 또는 BswM (EcuM-Flex에서는 BswM)
6. `ComMNoWakeup`은 버스를 깨우지 않도록 억제, `ComMNoCom`은 FULL 진입을 제한
7. `COMM_PNC_REQUESTED`, `COMM_PNC_READY_SLEEP`, `COMM_PNC_PREPARE_SLEEP`, `COMM_PNC_NO_COMMUNICATION`
8. PNC 상태 bit vector
9. `SILENT_COMMUNICATION`
10. `FULL`, `PASSIVE`
11. inhibition이 일시적으로 무효화된다 (진단 중 ECU가 잠들면 안 됨)
12. user가 여러 channel에 매핑될 때 실제로 얻을 수 있는 최대 mode를 알기 위해. 가장 낮은 mode가 반환된다.

</details>

---

## 11. 문서 페이지 지도

| 주제 | EXP | SRS | SWS |
|---|---|---|---|
| 개요/구조 | p40~49 | 4.3.1 (p46) | 7.10 (p60~71) |
| channel 상태 머신 | p40~49 | 4.3.2.1 (p46~55) | 7.2 (p39~53) |
| BusSM | p40~49 | 4.3.2.1.6 | 7.4 (p57) |
| Nm variant/shutdown | p40~49 | 4.3.2.1 | 7.5 (p57~58), Ch9 (p104~110) |
| PNC | p40~49 | 4.3.2.1.3~4, 4.3.2.2.5~7 | 7.1 (p28~39) |
| inhibition/limitation | p40~49 | 4.3.2.1.8 | 7.3 (p53~57) |
| Dcm | p50~57 | - | 8.4.2 (p84) |
| API | - | - | Ch8 (p72~103) |
| Config | - | 4.3.2.2 (p55~58) | Ch10 (p111~133) |
