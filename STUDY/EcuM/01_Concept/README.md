# 01_Concept — EcuM 개념 (EXP)

> 이 폴더의 원본: [`AUTOSAR_EXP_ModeManagementGuide.pdf`](AUTOSAR_EXP_ModeManagementGuide.pdf)

---

## 1. 먼저 읽을 부분

| 순서 | 위치 | 주제 | 왜 읽나 |
|---|---|---|---|
| 0 | Ch2 (p9~17) | mode/switch/request 기본 | EcuM을 BswM 관점에서 이해하기 위한 전제 |
| 1 | **Ch3.3 (p33~39)** | **ECU state management** | startup / run / shutdown / sleep / wakeup의 전체 그림 |
| 2 | Ch4 (p61~66) | BswM 설정 예제 | startup/shutdown을 rule/action으로 어떻게 만드는지 |
| 3 | Ch5.1 (p67) | Technical Terms | phase/mode/state 용어 정리 |

> EXP는 BswM 중심 문서라서 EcuM 자체 API 설명은 거의 없습니다.
> "**왜 EcuM과 BswM이 협력해야 하는가**"를 가져오는 것이 목적입니다.

---

## 2. 이 챕터에서 가져갈 것

1. ECU state management는 **한 모듈이 다 하지 않는다.**
   - EcuM: 전원/phase/sequence/wakeup
   - BswM: 모드 중재와 action 실행
   - RTE/SchM: 모드 통지
2. startup은 **Pre-OS / Post-OS 두 단계**로 나뉜다.
3. shutdown은 **BswM/SchM de-init → OS shutdown → reset/off** 순서다.
4. sleep은 **wakeup source를 arm하고 MCU를 sleep mode로** 보내는 과정이다.
5. wakeup은 **event 기록 → validation → restart** 순서다.
6. mode 전이는 **BswM rule**로 표현되고, EcuM은 그 결과를 받아 phase를 진행한다.

---

## 3. 읽기 질문

1. EXP 3.3에서 EcuM과 BswM의 책임을 각각 어떻게 나누는가?
2. startup 중 BswM이 하는 일과 EcuM이 하는 일은?
3. shutdown target(SLEEP/OFF/RESET)에 따라 어떤 sequence가 달라지나?
4. sleep 중 wakeup source는 누가 enable/disable하나?
5. wakeup validation이 없으면 어떤 문제가 생기나?
6. "ECU mode"와 "ECU state"를 EXP는 어떻게 구분하나?

---

## 4. 그림으로 정리

- `../06_Diagrams/README.md` — phase 개요
- `../06_Diagrams/S2_Startup_startup_sequence.md`
- `../06_Diagrams/S4_SleepWakeup_shutdown_and_sleep.md`
- `../06_Diagrams/S4_SleepWakeup_wakeup_validation.md`

---

## 5. 연결 문서

- 요구사항: [`../02_Requirements/README.md`](../02_Requirements/README.md) → SRS 4.1 (p12~34)
- 구현 스펙: [`../03_EcuM_Spec/README.md`](../03_EcuM_Spec/README.md) → SWS Ch7 (p27~95)
- 관련 모듈: [`../04_Related_Modules/README.md`](../04_Related_Modules/README.md)
- BswM 개념: [`../../BswM/00_ROADMAP.md`](../../BswM/00_ROADMAP.md)
