# 03_ComM_Spec — SWS ComM 읽기 지도

> 원본: [`AUTOSAR_SWS_COMManager.pdf`](AUTOSAR_SWS_COMManager.pdf) (R4.4, 134p)
> 요구사항/설정 요약: [`AUTOSAR_SWS_COMManager_Summary.xlsx`](AUTOSAR_SWS_COMManager_Summary.xlsx)
> 문서 ID 079

---

## 1. 챕터 지도

| 장 | 페이지 | 내용 | 우선순위 |
|---|---|---|---|
| 1 | p10 | 소개/기능 개요 | ★★ |
| 5 | p17~19 | EcuM/BswM/Nm/BusSM/Dcm 의존성 | ★★★ |
| 6 | p20~24 | 요구사항 추적성 | ★ |
| **7.1** | **p28~39** | **Partial Network Cluster (PNC)** | ★★★ |
| **7.2** | **p39~53** | **ComM channel state machine** | ★★★ |
| **7.3** | **p53~57** | **Inhibition / limitation** | ★★★ |
| 7.4 | p57 | Bus communication management | ★★ |
| 7.5 | p57~58 | Network management dependencies (Nm variants) | ★★★ |
| 7.6 | p58 | Bus error management (network start race) | ★★ |
| 7.7 | p58~59 | Inhibit counter | ★ |
| 7.8~7.9 | p59~60 | Error classification / non-functional | ★ |
| **7.10** | **p60~71** | **Module services / architecture / ports** | ★★★ |
| 8 | p72~103 | API / callback / service interface | ★★★ |
| 9 | p104~110 | Sequence diagrams (CAN) | ★★★ |
| 10 | p111~133 | Configuration | ★★ |

---

## 2. 먼저 읽을 순서

```
7.10 architecture / use cases
  → 7.2 channel state machine
  → 7.4 BusSM + 7.5 Nm
  → Ch9 CAN sequences
  → 7.1 PNC
  → 7.3 inhibition / limitation
  → 8 API
  → 10 Configuration
```

> 7.10을 먼저 읽으면 "누가 누구에게"를 잡을 수 있습니다.
> 그 다음 7.2 상태 머신, 7.5 Nm variant 순서가 자연스럽습니다.

---

## 3. 상태 머신 요약

### 3.1 Channel

| Main state | Sub-state | 송신 | 수신 | 의미 |
|---|---|---|---|---|
| `COMM_NO_COMMUNICATION` | `COMM_NO_COM_NO_PENDING_REQUEST` | OFF | OFF | 통신 없음, 요청 없음 |
| `COMM_NO_COMMUNICATION` | `COMM_NO_COM_REQUEST_PENDING` | OFF | OFF | FULL 요청 대기/허가 대기 |
| `COMM_SILENT_COMMUNICATION` | - | OFF | ON | 종료 동기화 중 |
| `COMM_FULL_COMMUNICATION` | `COMM_FULL_COM_NETWORK_REQUESTED` | ON | ON | 정상 통신 |
| `COMM_FULL_COMMUNICATION` | `COMM_FULL_COM_READY_SLEEP` | ON | ON | 요청 해제, 종료 준비 |

> `ComM_StateType`에는 `COMM_SILENT_COM`이라는 이름으로 SILENT가 들어 있습니다.

### 3.2 PNC

| Main state | Sub-state (`ComM_PncModeType`) | 의미 |
|---|---|---|
| `COMM_PNC_NO_COMMUNICATION` | `COMM_PNC_NO_COMMUNICATION` | PNC 통신 없음 |
| `COMM_PNC_FULL_COMMUNICATION` | `COMM_PNC_REQUESTED` | local user가 요청 |
| `COMM_PNC_FULL_COMMUNICATION` | `COMM_PNC_READY_SLEEP` | remote user가 요청 |
| `COMM_PNC_FULL_COMMUNICATION` | `COMM_PNC_PREPARE_SLEEP` | sleep 준비, deadline monitoring 없음 |

> 상태 머신의 main state는 2개지만, **enum에는 sub-state 값만** 있습니다.
> `COMM_PNC_FULL_COMMUNICATION`은 state machine 문서상의 main state 이름입니다.

---

## 4. API 지도

### 4.1 초기화 / 상태 조회

| API | 역할 | 페이지 |
|---|---|---|
| `ComM_Init(const ComM_ConfigType*)` | 초기화, NvM에서 inhibition 값 읽기 | p74 |
| `ComM_DeInit()` | de-init (모든 channel이 NO_COMMUNICATION + NO_PENDING_REQUEST일 때만) | p74~75 |
| `ComM_GetStatus(ComM_InitStatusType*)` | 초기화 상태 | p75 |
| `ComM_GetInhibitionStatus(Channel, ComM_InhibitionStatusType*)` | inhibition 상태 | p75~76 |
| `ComM_GetVersionInfo()` | 버전 | p82 |

### 4.2 User 요청 / 모드 조회

| API | 역할 | 페이지 |
|---|---|---|
| `ComM_RequestComMode(User, ComMode)` | `FULL`/`NO` 요청 | p76 |
| `ComM_GetMaxComMode(User, ComMode*)` | user가 얻을 수 있는 최대 mode | p76~77 |
| `ComM_GetRequestedComMode(User, ComMode*)` | user가 요청한 mode | p77~78 |
| `ComM_GetCurrentComMode(User, ComMode*)` | 현재 mode (BusSM에서 조회) | p78 |

> `ComM_RequestComMode()`는 `SILENT`를 받지 않습니다.
> inhibition 때문에 grant되지 않으면 `COMM_E_MODE_LIMITATION`을 반환할 수 있습니다.

### 4.3 Inhibition / limitation

| API | 역할 | 페이지 |
|---|---|---|
| `ComM_PreventWakeUp(Channel, boolean)` | wakeup inhibition (`ComMNoWakeup`) | p78~79 |
| `ComM_LimitChannelToNoComMode(Channel, boolean)` | 채널을 NO_COM으로 제한 | p79 |
| `ComM_LimitECUToNoComMode(boolean)` | ECU 전체 채널 제한 | p80 |
| `ComM_ReadInhibitCounter(uint16*)` | 거절된 FULL 요청 카운터 | p80~81 |
| `ComM_ResetInhibitCounter()` | 카운터 초기화 | p81 |
| `ComM_SetECUGroupClassification(status)` | inhibition mask 설정 | p81 |

### 4.4 Callback (다른 모듈 → ComM)

| API | 보내는 모듈 | 역할 | 페이지 |
|---|---|---|---|
| `ComM_Nm_NetworkStartIndication(Channel)` | Nm | network start race | p82 |
| `ComM_Nm_NetworkMode(Channel)` | Nm | network mode 진입 | p83 |
| `ComM_Nm_PrepareBusSleepMode(Channel)` | Nm | bus sleep 준비 | p83 |
| `ComM_Nm_BusSleepMode(Channel)` | Nm | bus sleep 진입 | p83 |
| `ComM_Nm_RestartIndication(Channel)` | Nm | shutdown 중 restart | p84 |
| `ComM_DCM_ActiveDiagnostic(Channel)` | Dcm | 진단 세션 시작 | p84 |
| `ComM_DCM_InactiveDiagnostic(Channel)` | Dcm | 진단 세션 종료 | p84~85 |
| `ComM_EcuM_WakeUpIndication(Channel)` | EcuM | 채널 wakeup | p85 |
| `ComM_EcuM_PNCWakeUpIndication(PNCid)` | EcuM | PNC wakeup | p85 |
| `ComM_CommunicationAllowed(Channel, boolean)` | EcuM/BswM | 통신 허가 gate | p86 |
| `ComM_BusSM_ModeIndication(Channel, mode)` | BusSM | 실제 bus mode 통지 | p86 |
| `ComM_BusSM_BusSleepMode(Channel)` | BusSM | bus sleep (LIN slave) | p86~87 |
| `ComM_COMCbk_<sn>()` | Com | EIRA/ERA signal 변경 | p87 |

### 4.5 Scheduled

| API | 역할 | 페이지 |
|---|---|---|
| `ComM_MainFunction_<Channel>()` | channel별 주기 처리 | p87~88 |

---

## 5. 설정 컨테이너 지도 (Ch10)

| 컨테이너 | 페이지 | 역할 |
|---|---|---|
| `ComM` | p113 | 모듈 루트 |
| `ComMGeneral` | p113~119 | 일반 설정 (main function period, Nm variant, PNC support 등) |
| `ComMConfigSet` | p119~120 | 설정 묶음 |
| `ComMUser` | p120~121 | user 정의 |
| `ComMChannel` | p121~127 | channel 정의 (bus type, Nm, manage reference 등) |
| `ComMNetworkManagement` | p127~129 | Nm 연결 |
| `ComMUserPerChannel` | p129~130 | user-channel 매핑 |
| `ComMPnc` | p130~131 | PNC 정의 |
| `ComMPncComSignal` | p131~133 | PNC bit vector signal (EIRA/ERA) |

---

## 6. 이 챕터에서 답할 것

- [ ] channel main/sub-state 전이 조건
- [ ] `ComM_CommunicationAllowed`가 없을 때 대기 동작
- [ ] Nm variant별 network request/release 호출
- [ ] CAN full communication 진입 시퀀스
- [ ] CAN network shutdown 시퀀스
- [ ] PNC 상태 전이와 EIRA/ERA 전파
- [ ] active/passive PNC gateway 차이
- [ ] inhibition/limitation이 user request에 미치는 영향
- [ ] Dcm active diagnostic이 inhibition을 무효화하는 경로
- [ ] BswM/RTE user mode port로의 통지

---

## 7. 연결 문서

- 개념: [`../01_Concept/README.md`](../01_Concept/README.md)
- 요구사항: [`../02_Requirements/README.md`](../02_Requirements/README.md)
- 다이어그램: [`../06_Diagrams/README.md`](../06_Diagrams/README.md)
- 치트시트: [`../99_Cheatsheet/README.md`](../99_Cheatsheet/README.md)
