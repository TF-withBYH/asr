# ComM (Communication Manager) 스터디 로드맵

> ← [전체 모듈 인덱스](../README.md) | [BswM](../BswM/00_ROADMAP.md) | [EcuM](../EcuM/00_ROADMAP.md) | **ComM** | [WdgM](../WdgM/00_ROADMAP.md) | [OS](../OS/00_ROADMAP.md) | [RTE](../RTE/00_ROADMAP.md) | [HWTestManager](../HWTestManager/00_ROADMAP.md)

> 대상 문서: AUTOSAR CP R4.4
> - 개념: `01_Concept/AUTOSAR_EXP_ModeManagementGuide.pdf` — Ch3.4 Communication Management (p40~49)
> - 요구사항: `02_Requirements/AUTOSAR_SRS_ModeManagement.pdf` — 4.3 ComM (p46~58)
> - 구현 스펙: `03_ComM_Spec/AUTOSAR_SWS_COMManager.pdf` — 134p
>
> 권장 기간: **5~6일** (하루 2~3시간 기준)

---

## 0. 문서 3종의 역할

| 폴더 | 문서 | 성격 | 읽는 목적 |
|---|---|---|---|
| `01_Concept` | EXP_ModeManagementGuide Ch3.4 | 개념 가이드 | user/channel/PNC가 **왜** 필요한가 |
| `02_Requirements` | SRS_ModeManagement 4.3 | 요구사항 | ComM이 **무엇을** 중재/보장해야 하는가 |
| `03_ComM_Spec` | SWS_COMManager | 구현 스펙 | **상태 머신/API/설정/Nm 연동**을 어떻게 구현하는가 |

> ComM은 "통신 모드"를 다루고, BswM은 "ECU 모드"를 다룹니다.
> 두 문서를 번갈아 읽으면서 **누가 누구에게 모드를 요청/통지하는지**를 항상 확인하세요.

---

## 1. 한 장 요약 (시작 전에 이것만 기억)

- **ComM = 통신 모드 중재자.** User( SWC, Dcm, BswM 등)의 요청을 **채널 단위**로 중재하고,
  Bus State Manager(CanSM/LinSM/FrSM/EthSM)와 Nm(Network Management)을 제어한다.
- 채널 상태는 3개:
  - `COMM_NO_COMMUNICATION` — 송수신 OFF
  - `COMM_SILENT_COMMUNICATION` — 수신만 ON, 송신 OFF (shutdown 동기화용)
  - `COMM_FULL_COMMUNICATION` — 송수신 ON
- **User는 `FULL`과 `NO`만 요청할 수 있다.** `SILENT`는 ComM 내부 상태다.
- **한 user가 여러 channel에 매핑될 수 있고, 한 channel에 여러 user가 붙을 수 있다.**
  - 중재는 "highest wins" (가장 높은 요청이 이김), `ComM_GetMaxComMode()`로 확인.
- **PNC(Partial Network Cluster)** 는 ECU 전체가 아니라 **기능 묶음 단위로 버스를 깨우는** 개념.
  - PNC별 상태 머신, EIRA/ERA bit vector, PNC gateway(active/passive).
- **Nm variant**에 따라 shutdown 동기화 방식이 달라진다: `FULL`, `LIGHT`, `PASSIVE`, `NONE`, `LINSLAVE`.
- **Inhibition / Limitation**:
  - `ComMNoWakeup`: wakeup 억제 (버스를 깨우지 않음)
  - `ComMNoCom`: FULL 진입 제한 (`ComM_LimitChannelToNoComMode` / `ComM_LimitECUToNoComMode`)
  - Dcm의 active diagnostic 동안 inhibition은 **일시적으로 무효**가 된다.
- ComM은 상태 변화를 **BswM과 RTE(user mode port)** 에 통지한다:
  - `BswM_ComM_CurrentMode()`, `BswM_ComM_CurrentPNCMode()`, `BswM_ComM_InitiateReset()`

---

## 2. 학습 순서 (5단계)

| 단계 | 주제 | 볼 문서 / 챕터 | 산출물 |
|---|---|---|---|
| **1** | 전체 구조와 용어 | EXP 3.4 (p40~49) → SWS 7.10 (p60~71) → SRS 4.3.1 (p46) | User/Channel/BusSM/Nm 관계도 |
| **2** | 채널 상태 머신 | SWS 7.2 (p39~53) → SRS 4.3.2.1 (p46~55) | 상태 전이표 + sub-state 표 |
| **3** | BusSM / Nm / shutdown | SWS 7.4~7.5 (p57~58) → SWS Ch9 (p104~110) | CAN startup/shutdown 시퀀스 |
| **4** | PNC | SWS 7.1 (p28~39) → SRS 4.3.2.2.5~7 (p56~57) | PNC 상태 머신 + EIRA/ERA 흐름 |
| **5** | Inhibition / Dcm / 설정 | SWS 7.3 (p53~57), 7.6~7.7 (p58~59), 8.4 (p82~87), Ch10 (p111~133) | inhibition 표 + 설정 치트시트 |

> 3단계와 4단계는 순서를 바꿔도 됩니다. 다만 **채널 상태 머신(2단계)을 먼저** 봐야 PNC가 쉽습니다.

---

## 3. 단계별 상세

### Stage 1 — 전체 구조와 용어 (0.5~1일)

**읽기**
1. EXP 3.4 (p40~49) — Communication Management 개념
2. SWS 7.10 Communication Manager Module Services (p60~71)
   - 7.10.2 Use Cases, 7.10.3 Ports and Port Interfaces
3. SRS 4.3.1 Functional Overview (p46)

**체크 질문**
1. ComM의 3가지 대상: **User**, **Channel**, **PNC**는 각각 무엇인가?
2. User와 Channel은 어떤 관계인가? (1:N, N:1)
3. Channel과 Bus State Manager는 어떤 관계인가?
4. Nm은 ComM과 어떤 관계인가?
5. ComM이 SWC에 모드를 알리는 경로는? (RTE mode switch)
6. ComM이 BswM에 모드를 알리는 API는?
7. `ComM_CommunicationAllowed()`는 누가 호출하나? (EcuM/Flex에서는 BswM)
8. ComM이 직접 버스 드라이버를 제어하나?

**산출물:** `06_Diagrams/README.md`의 구조도 직접 그리기

---

### Stage 2 — 채널 상태 머신 (1.5일)

**읽기**
1. SWS 7.2 ComM channel state machine (p39~53)
   - 7.2.1 managed/managing channel
   - 7.2.2 `COMM_NO_COMMUNICATION` + sub-state
   - 7.2.3 `COMM_SILENT_COMMUNICATION`
   - 7.2.4 `COMM_FULL_COMMUNICATION` + sub-state
2. SRS 4.3.2.1 Normal Operation (p46~55)
3. SWS 7.10.2 Use Cases (p61~65)

**체크 질문**
1. 채널 상태 3개와 sub-state 4개를 모두 쓰시오.
2. `COMM_NO_COMMUNICATION`의 두 sub-state는 무엇이고, 어떻게 전이하나?
3. `COMM_FULL_COMMUNICATION`의 두 sub-state는 무엇이고, 어떻게 전이하나?
4. `SILENT_COMMUNICATION`에서 송신/수신은 각각 어떻게 되나?
5. User가 `SILENT`를 요청할 수 있나? 왜?
6. "highest wins" 중재는 어디에 구현되나? (`ComM_GetMaxComMode`)
7. User request가 FULL인데 `ComM_CommunicationAllowed=FALSE`이면 어떻게 되나?
8. Dcm이 `ComM_DCM_ActiveDiagnostic()`을 호출하면 상태가 어떻게 바뀌나?
9. Nm이 `PrepareBusSleepMode`를 알리면 어디로 가나?
10. Nm이 `BusSleepMode`를 알리면 어디로 가나?
11. managed channel과 managing channel의 차이는? (Nm을 누가 다루나)
12. `ComM_RequestComMode()`에서 `COMM_E_MODE_LIMITATION`은 언제 반환되나?

**산출물:** 상태 전이표 `상태 | 트리거 | 조건 | 다음 상태 | 호출 API` +
`06_Diagrams/S2_Channel_user_request_to_fullcom.md` 직접 그리기

---

### Stage 3 — BusSM / Nm / shutdown (1일)

**읽기**
1. SWS 7.4 Bus communication management (p57)
2. SWS 7.5 Network management dependencies (p57~58)
3. SWS 7.6 Bus error management (p58)
4. SWS Ch9 Sequence diagrams (p104~110)
5. SRS 4.3.2.1.5~4.3.2.1.9 (p48~50)

**체크 질문**
1. ComM이 BusSM에 요청하는 API는? (`XXSM_RequestComMode`)
2. BusSM이 ComM에 알리는 API는? (`ComM_BusSM_ModeIndication`, `ComM_BusSM_BusSleepMode`)
3. `ComMNmVariant` 5가지와 각각의 shutdown 동기화 특성은?
4. `FULL` variant에서 `Nm_NetworkRequest()`는 언제 호출되나?
5. `PASSIVE` variant에서 `Nm_NetworkRequest()`를 호출하지 않는 이유는?
6. `ComM_Nm_NetworkStartIndication()`은 어떤 race condition을 처리하나?
7. `ComM_Nm_RestartIndication()`은 언제 호출되나?
8. CAN에서 full communication 진입 시퀀스는?
9. CAN network shutdown 시퀀스는?
10. `ComMTMinFullComModeDuration`은 왜 필요한가?
11. LIGHT variant에서 `ComMNmLightTimeout`은 무엇인가?
12. `ComM_BusSM_BusSleepMode()`는 어떤 경우에만 쓰나? (LIN slave)

**산출물:** `06_Diagrams/S3_NetworkMgmt_network_shutdown.md` + variant 비교표

---

### Stage 4 — PNC (1~1.5일)

**읽기**
1. SWS 7.1 Partial Network Cluster Management (p28~39)
   - 7.1.2 기능, 7.1.3 PNC state machine, 7.1.4 PNC Gateway, 7.1.5 User-PNC 관계
2. SRS 4.3.2.1.3~4 (p47), 4.3.2.2.5~7 (p56~57)
3. EXP 3.4 중 PNC 부분

**체크 질문**
1. PNC란 무엇이고, 왜 필요한가?
2. PNC main state 2개와 sub-state 3개를 쓰시오.
3. PNC 상태는 어디에 저장/전파되나? (EIRA/ERA bit vector)
4. EIRA와 ERA의 차이는?
5. active PNC gateway와 passive PNC gateway의 차이는?
6. `ComM_RequestComMode()`가 PNC 상태를 바꾸는가? 아니면 별도 API인가?
7. PNC wakeup은 누가 알리나? (`ComM_EcuM_PNCWakeUpIndication`)
8. PNC 상태 변경은 누구에게 통지되나? (`BswM_ComM_CurrentPNCMode`)
9. PNC 하나가 FULL이 되면 어떤 channel이 FULL이 되나?
10. 최대 PNC 개수는? (56)
11. `ComMPncPrepareSleepTimer`는 무엇인가?
12. PNC와 I-PDU group의 관계는? (누가 PDU group을 켜나: BswM)

**산출물:** `06_Diagrams/S4_PNC_pnc_activation.md` + PNC 상태 전이표

---

### Stage 5 — Inhibition / Dcm / 설정 (1일)

**읽기**
1. SWS 7.3 Extended functionality (p53~57)
   - 7.3.1 Communication inhibition / bus wakeup inhibition / limit to NO_COMMUNICATION
2. SWS 7.6~7.7 (p58~59) — bus error / inhibit counter
3. SWS 8.4 Callback notifications (p82~87) — Nm/Dcm/EcuM/BusSM interfaces
4. SWS Ch10 Configuration (p111~133)
5. SRS 4.3.2.2 Configuration (p55~58)

**체크 질문**
1. `ComMNoWakeup`과 `ComMNoCom`의 차이는?
2. `ComMEcuGroupClassification`은 무엇을 하는가?
3. `ComM_PreventWakeUp()`은 어떤 상태에서 효과가 있나?
4. `ComM_LimitChannelToNoComMode()`와 `ComM_LimitECUToNoComMode()`의 차이는?
5. limit to NO_COMMUNICATION은 어느 상태에서만 수행되나?
6. inhibition 중 user request는 어떻게 저장되나? (나중에 grant)
7. Dcm active diagnostic이 inhibition을 무효화하는 이유는?
8. `ComM_ReadInhibitCounter()` / `ComM_ResetInhibitCounter()`는 무엇을 세나?
9. `ComMNoWakeup`은 왜 non-volatile인가?
10. `ComMResetAfterForcingNoComm=TRUE`이면 어떻게 되나?
11. ComM 설정 컨테이너: `ComMConfigSet`, `ComMUser`, `ComMChannel`, `ComMNetworkManagement`,
    `ComMUserPerChannel`, `ComMPnc`, `ComMPncComSignal`은 각각 무엇을 정하나?
12. `ComM_MainFunction_<Channel>`은 왜 channel마다 따로 있나?

**산출물:** inhibition/limitation 표 + 설정 치트시트

---

## 4. 스터디 방법 (효율 팁)

1. **User → ComM → BusSM → Nm** 4층으로 항상 그려서 읽는다.
2. 상태 머신은 **main state / sub-state / trigger / API** 4열 표로 정리한다.
3. PNC는 **"누가 요청 → 어떤 bit → 어느 channel을 깨우나"** 로 추적한다.
4. Nm variant는 **"누가 버스를 깨우나 / 누가 동기화하나"** 두 축으로 비교한다.
5. 마지막에 **"SWC가 FULL 요청 → ComM → CanSM → CAN 통신"** 시나리오를 API 순서로 쓴다.
6. inhibition은 "요청을 거절"이 아니라 **"보류 후 나중에 grant"** 라는 점을 기억한다.

---

## 5. 산출물 체크리스트

- [ ] User / Channel / PNC / BusSM / Nm 관계도
- [ ] 채널 상태 전이표 (main + sub-state)
- [ ] PNC 상태 전이표
- [ ] User request → FULL communication 시퀀스
- [ ] Network shutdown 시퀀스
- [ ] PNC activation / gateway 흐름
- [ ] Nm variant 비교표
- [ ] inhibition / limitation 비교표
- [ ] Dcm / EcuM / BswM 인터페이스 표
- [ ] ComM API + 설정 치트시트

---

## 6. 미리 알아두면 덜 헷갈리는 포인트

1. **ComM은 버스 드라이버를 직접 제어하지 않는다.** BusSM에 모드를 요청하고, BusSM이 드라이버를 제어한다.
2. **SILENT는 user가 요청할 수 없다.** shutdown 동기화를 위한 내부 중간 상태다.
3. **FULL은 "즉시 송수신"이 아니다.** Nm/BusSM과의 핸드셰이크가 끝나야 실제 통신이 된다.
4. **`ComM_CommunicationAllowed`는 ComM의 요청을 "허가"하는 gate다.** EcuM/Flex에서는 BswM이 호출한다.
5. **한 user가 여러 channel에 매핑되면, 가장 낮은 mode가 그 user의 최대 mode**가 된다 (`ComM_GetMaxComMode`).
6. **PNC는 channel과 1:1이 아니다.** 하나의 PNC가 여러 channel을 깨울 수 있다.
7. **PNC 상태 변경은 BswM에 통지**되고, PDU group 제어는 BswM action이 한다.
8. **inhibition은 요청을 버리지 않는다.** 요청을 저장했다가 inhibition 해제 시 반영한다.
9. **Dcm active diagnostic은 inhibition을 일시 무효화**한다. 진단 중 ECU가 잠들면 안 되기 때문.
10. **`ComMNoWakeup`은 NvM에 저장**되어 startup 초기에도 유효하다.
11. **Nm variant에 따라 shutdown 동기화 보장이 다르다.** FULL/PASSIVE만 동기화 보장.
12. **`ComM_MainFunction_<Channel>`이 채널별로 존재**한다. 상태 전이는 대부분 여기서 수행된다.

---

## 7. 폴더 구조

```
ComM/
├── 00_ROADMAP.md              ← 이 문서
├── 01_Concept/                ← EXP (개념) + 읽기 가이드
├── 02_Requirements/           ← SRS 4.3 (요구사항) + 요구사항 ID 표
├── 03_ComM_Spec/              ← SWS ComM + 요구사항/설정 Summary.xlsx
├── 04_Related_Modules/        ← BswM/EcuM/Nm/BusSM/Dcm 링크 + 인터페이스
├── 05_Notes/                  ← 노트 템플릿
├── 06_Diagrams/               ← Mermaid 시퀀스/상태도
└── 99_Cheatsheet/             ← API/설정/용어 요약
```
