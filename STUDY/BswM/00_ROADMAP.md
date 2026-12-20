# BswM (Basic Software Mode Manager) 스터디 로드맵

> 대상 문서: AUTOSAR CP R4.4 (EXP / SRS / SWS)
> 권장 기간: **5~7일** (하루 2~3시간 기준)

> **모듈별 스터디 바로가기**
> - **BswM** — 이 폴더 (현재 문서)
> - [**EcuM**](../EcuM/00_ROADMAP.md) — ECU 상태/전원/슬립/웨이크업
> - [**ComM**](../ComM/00_ROADMAP.md) — 통신 모드/채널/PNC
> - [**WdgM**](../WdgM/00_ROADMAP.md) — 감시(Alive/Deadline/Logical)/워치독
> - [**OS**](../OS/00_ROADMAP.md) — Task/ISR/ScheduleTable/보호/Multi-Core
> - [**RTE**](../RTE/00_ROADMAP.md) — VFB/통신/스케줄링/Mode/Trigger
> - [**HWTestManager**](../HWTestManager/00_ROADMAP.md) — Startup/Shutdown HW 테스트
> - [**전체 모듈 인덱스**](../README.md)

---

## 0. 문서 3종의 역할

| 폴더 | 문서 | 성격 | 읽는 목적 |
|---|---|---|---|
| `01_Concept` | EXP_ModeManagementGuide (70p) | 개념 가이드 | 왜 이렇게 동작하는가, 전체 그림 |
| `02_Requirements` | SRS_ModeManagement (74p) | 요구사항 | 각 모듈이 **무엇을** 제공해야 하는가 |
| `03_BswM_Spec` | SWS_BSWModeManager (147p) | 구현 스펙 | **어떻게** 구현/설정하는가 (API, rule, action) |

**핵심 원칙: 같은 주제를 세 문서에서 번갈아 읽는다.**
개념(EXP)으로 뼈대를 잡고 → 요구사항(SRS)으로 빠진 부분을 확인하고 → 스펙(SWS)으로 실제 API/설정을 확인.

---

## 1. 한 장 요약 (시작 전에 이것만 기억)

- **Mode** = ECU 전역 상태 변수 (예: `ECUMODE = STARTUP/RUN/POST_RUN/SLEEP`)
- 값의 집합은 `ModeDeclarationGroup`, 시작값은 `InitialMode`로 정의 (SWC Template)
- **Mode Requester** (SWC, Dcm 등) → **BswM** (중재) → **Mode User** (다른 BSW/SWC)
- BswM은 두 일만 한다:
  1. **Mode Arbitration** — 들어온 request/indication을 **미리 설정된 rule**(Boolean 식)로 평가
  2. **Mode Control** — rule 결과가 바뀌면 **Action List**를 실행해서 다른 BSW/RTE를 호출
- BswM은 **모드를 저장하는 모듈이 아니라 "설정으로 동작이 결정되는 중재 프레임워크"** 다.

---

## 2. 학습 순서 (5단계)

| 단계 | 주제 | 볼 문서 / 챕터 | 산출물 |
|---|---|---|---|
| **1** | 전체 개념 | EXP Ch1~2 (p8~17) | 용어 카드 + 아키텍처 그림 |
| **2** | BswM 동작 원리 | EXP 3.1~3.2 (p18~32) → SWS BswM Ch7.1~7.2 (p25~36) → SWS Ch9 (p72~73) | rule→action 흐름도, immediate/deferred 비교표 |
| **3** | ECU 상태 | SRS 4.1 (p12~34) → EXP 3.3 (p33~39) → SWS EcuM Ch7 (p27~65) | EcuM 상태도 |
| **4** | 통신 모드 | SRS 4.3 (p46~58) → EXP 3.4 (p40~49) → SWS ComM Ch7 (p28~57) | ComM user/channel/PNC 관계도 |
| **5** | RTE/OS + 진단 | EXP 2.3~2.4 (p11~12) → SWS RTE 4.4 (p325~353) → EXP 3.5 (p50~57) → SWS BswM Ch10 (p74~145) | SWC mode switch 시퀀스, 미니 BswM 설정 |

> 3단계(EcuM)와 4단계(ComM)는 순서를 바꿔도 됩니다. 다만 **BswM(2단계)을 먼저** 봐야 3~4단계가 쉬워집니다.

---

## 3. 단계별 상세

### Stage 1 — 전체 개념 잡기 (0.5일)

**읽기:** `01_Concept` EXP Ch2 전체 (p9~17)

**체크 질문**
1. mode와 state의 차이는? (EXP 5.1 Technical Terms)
2. `ModeDeclarationGroup`과 `InitialMode`는 어디에 정의되나?
3. Mode manager와 mode user는 각각 누구인가? (EXP 2.2)
4. **mode switch**와 **mode request**의 차이는? (2.5.1 / 2.5.2)
5. "conformance of mode switches and requests"란? (2.5.3)
6. mode proxy는 왜 필요한가? (2.5.4)
7. multi-core ECU에서 모드 통신은 어떻게 하나? (2.5.5)

**산출물:** 위 7개 질문에 한 줄씩 답 + `06_Diagrams`의 아키텍처 그림을 직접 그려보기

---

### Stage 2 — BswM 내부 동작 (1.5~2일)

**읽기 순서**
1. EXP 3.1~3.2.3 (p18~32) — BswM 설정 개념, mode request port / action
2. SWS BswM **Ch7.1 Mode Arbitration** (p25~30)
3. SWS BswM **Ch7.2 Mode Control** (p30~36)
4. SWS BswM **Ch9 Sequence diagrams** (p72~73)

**체크 질문**
1. rule은 무엇으로 구성되나? (mode condition + AND/OR/XOR/NOT/NAND)
2. 조건 타입 `EQUAL/NOT_EQUAL`(mode request port) vs `SET/CLEAR`(event request port) 차이는?
3. **rule 평가 시점**은 언제인가? (request/indication 시 + MainFunction)
4. **Immediate vs Deferred**의 차이와, 처리 중 재진입 요청은 어떻게 미루나? (7.1.3.1)
5. **Triggered vs Conditional** action list 차이는? (7.2.3)
6. Action list에 들어갈 수 있는 3가지 요소는? (BSW 호출 / 다른 action list 참조 / rule 참조)
7. action list 계층은 최대 몇 단계까지? (7단계)
8. 초기화 직후 동작은 무엇으로 결정되나? (`BswMModeInitValue`, `BswMRuleInitState`)
9. mode condition이 **undefined**면 rule은 어떻게 되나?
10. top-level action list가 여러 rule에서 동시에 trigger되면?

**산출물:** "입력 → rule → action list" 표 1개 + immediate/deferred 시퀀스 직접 그리기

---

### Stage 3 — ECU 상태 관리 (EcuM) (1일)

**읽기 순서**
1. SRS 4.1 (p12~34) — EcuM 요구사항 (Fixed / Flex)
2. EXP 3.3 (p33~39) — startup / run / shutdown / sleep / wakeup
3. SWS EcuM Ch7.1~7.7 (p27~65), Ch9 (p152~173)

**체크 질문**
1. EcuM **Fixed**와 **Flex**의 차이는?
2. 주요 상태: STARTUP / RUN / POST_RUN / SLEEP / WAKEUP / OFF
3. `EcuM_RequestRUN` / `EcuM_ReleaseRUN`은 누가, 왜 호출하나?
4. shutdown target(SLEEP/OFF/RESET)은 어떻게 선택하나?
5. wakeup event는 어떻게 검증(`EcuM_ValidateWakeupEvent`)되나?
6. alarm clock은 무엇이고 언제 쓰나?
7. EcuM과 BswM의 역할 분담은? (누가 누구에게 indication을 주나)

**산출물:** EcuM 상태 전이도 + 각 전이에서 BswM이 하는 일

---

### Stage 4 — 통신 모드 관리 (ComM) (1.5일)

**읽기 순서**
1. SRS 4.3 (p46~58)
2. EXP 3.4 (p40~49)
3. SWS ComM Ch7.1~7.5 (p28~57), Ch9 (p104~110)

**체크 질문**
1. ComM **user**와 **channel**의 관계는? (한 user가 여러 channel에 매핑 가능)
2. 채널 상태 3개: `NO_COMMUNICATION` / `SILENT_COMMUNICATION` / `FULL_COMMUNICATION`
   - 왜 SILENT가 필요한가? (사용자는 요청할 수 없음, shutdown 동기화용)
3. mode limitation(`ComM_LimitChannelToNoComMode`)은 언제 쓰나?
4. PNC(Partial Network Cluster)란? internal/external request 차이는?
5. Nm(Network Management)과 ComM의 관계는?
6. Bus State Manager(CanSM/LinSM/FrSM/EthSM)는 누구의 지시를 받나?
7. 진단(Dcm) 통신 제어와 ComM은 어떻게 연결되나?

**산출물:** `User → ComM Channel → BusSM → Nm` 관계도 + 상태 전이표

---

### Stage 5 — RTE/OS 모드 + 진단/설정 (1~2일)

**읽기 순서**
1. EXP 2.3~2.4 (p11~12)
2. SWS RTE **Ch4.4 Modes** (p325~353)
3. EXP 3.5 (p50~57) — 진단 세션, ECU reset, communication control
4. SWS BswM **Ch10 Configuration** (p74~145) — 실제 설정 컨테이너
5. EXP **Ch4 예제** (p61~66) — startup/shutdown/wakeup 설정 예

**체크 질문**
1. SWC는 mode를 어떤 포트로 주고받나? (`ModeSwitchInterface`)
2. `Rte_Switch` / `Rte_Mode` / `Rte_SwitchAck`는 각각 언제 쓰나?
3. on-entry / on-exit runnable은 mode switch와 어떻게 연결되나?
4. BSW Scheduler mode(SchM)는 RTE mode와 어떻게 다른가?
5. Dcm 세션 변경이 BswM rule을 통해 통신/PDU group을 바꾸는 흐름은?
6. BswM 설정 컨테이너: `BswMArbitration` / `BswMRule` / `BswMLogicalExpression` / `BswMModeCondition` / `BswMActionList` / `BswMModeRequestPort`
7. pre-compile / post-build 설정 차이는?

**산출물 (가장 중요):** 아래 시나리오를 **rule 표 + action list**로 직접 설계
- 예: "IGN ON → EcuM RUN → CAN 채널 FULL_COMMUNICATION → 통신 PDU group 활성화"
- 예: "진단 세션 Default→Extended → 특정 PDU group 전환 + Dcm 응답"
- 예: "sleep 요청 → ComM NO_COMMUNICATION → NvM write → EcuM SLEEP"

---

## 4. 스터디 방법 (효율 팁)

1. **3단 읽기**: 같은 주제를 EXP(개념) → SRS(요구) → SWS(구현)로 연결해서 읽기.
   예: "BswM rule" → EXP 3.2.3 → SRS 4.4.2 → SWS 7.1 + 10.2.47
2. **모든 rule을 표로**: `입력(port) | 조건 | 논리식 | True action | False action`
3. **그림은 직접**: Mermaid로 그리면 나중에 검색/수정이 쉽습니다 (`06_Diagrams` 참고).
4. **API는 호출 관계로**: "누가 호출 → 무엇을 받나"를 한 줄로 정리 (치트시트에 정리).
5. **마지막에 미니 설정 1개**: 문서만 읽으면 금방 잊습니다. rule 3~5개짜리 설정을 손으로 만들어 보세요.
6. **모르는 용어는 EXP 5.1**에서 먼저 확인.

---

## 5. 산출물 체크리스트

- [ ] Mode management 아키텍처 그림 (requester / BswM / user)
- [ ] mode switch vs mode request 비교표
- [ ] BswM rule → action list 처리 흐름도
- [ ] immediate vs deferred 비교표
- [ ] EcuM 상태 전이도
- [ ] ComM user/channel/PNC 관계도
- [ ] RTE mode switch 시퀀스
- [ ] 미니 BswM 설정(rule + action list) 3개
- [ ] `99_Cheatsheet/README.md` 빈칸 채우기

---

## 6. 미리 알아두면 덜 헷갈리는 포인트

1. **BswM에는 자기 자신의 "모드"가 없다.** rule 평가 결과와 action list 실행이 전부다.
2. **mode request ≠ mode switch**
   - request: "이 모드로 가고 싶다" (입력)
   - switch: "이 모드로 바뀌었다" (BswM이 `Rte_Switch`로 통지)
   - SWC는 **자기 partition의 BswM**이 보내는 switch만 받는다 (proxy SWC를 통한 원격 요청도 동일).
3. **Immediate는 호출자 컨텍스트에서 실행**된다. interrupt context에서 호출되면 제약이 그대로 적용되므로 통합자가 주의해야 한다.
4. **Deferred rule은 MainFunction에서 매번 평가**된다. 반면 immediate rule은 해당 request가 들어올 때만.
5. **Triggered action list는 "결과가 바뀔 때만"**, conditional은 "평가될 때마다" 실행.
6. **초기값이 없는 mode condition은 undefined** → 그 rule은 평가되지 않는다. `BswMModeInitValue` 설정이 중요한 이유.
7. **BswM은 action의 반환값을 신뢰하지 않는다.** 각 BSW가 자기 상태를 indication으로 알려주는 구조.
8. **EcuM = ECU 전원/상태**, **ComM = 통신 모드**, **BswM = 그 사이 중재자**.
9. **Top-level action list는 여러 rule이 동시에 trigger해도 1회만** 실행된다 (nested는 순서 보장).
10. **Partition마다 BswM 인스턴스**가 있고, partition 간 통신은 별도 규칙(inter-partition)을 따른다.

---

## 7. 폴더 구조

```
STUDY/
├── README.md                  ← 전체 모듈 인덱스
├── BswM/
│   ├── 00_ROADMAP.md          ← 이 문서
│   ├── 01_Concept/            ← EXP (개념)
│   ├── 02_Requirements/       ← SRS (요구사항)
│   ├── 03_BswM_Spec/          ← SWS (구현 스펙)
│   ├── 04_Related_Modules/    ← 관련 모듈 링크
│   ├── 05_Notes/              ← 노트 템플릿
│   ├── 06_Diagrams/           ← Mermaid 개념도/시퀀스
│   └── 99_Cheatsheet/         ← API/설정/용어 요약
│
├── EcuM/                      ← [EcuM 스터디](../EcuM/00_ROADMAP.md) (같은 8단 구조)
├── ComM/                      ← [ComM 스터디](../ComM/00_ROADMAP.md) (같은 8단 구조)
└── WdgM/                      ← [WdgM 스터디](../WdgM/00_ROADMAP.md) (같은 8단 구조)
```

> 각 모듈 폴더는 `00_ROADMAP.md` + `01_Concept` ~ `99_Cheatsheet` 의 동일한 구조를 가집니다.
