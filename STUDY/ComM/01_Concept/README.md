# 01_Concept — ComM 개념 (EXP)

> 이 폴더의 원본: [`AUTOSAR_EXP_ModeManagementGuide.pdf`](AUTOSAR_EXP_ModeManagementGuide.pdf)

---

## 1. 먼저 읽을 부분

| 순서 | 위치 | 주제 | 왜 읽나 |
|---|---|---|---|
| 0 | Ch2 (p9~17) | mode/switch/request 기본 | ComM mode도 결국 mode request/switch의 한 종류 |
| 1 | **Ch3.4 (p40~49)** | **Communication Management** | user/channel/PNC/shutdown의 전체 그림 |
| 2 | Ch3.2 (p19~32) | BswM rule/action | ComM indication이 어떻게 BswM rule로 들어가는지 |
| 3 | Ch4 (p61~66) | 설정 예제 | startup/shutdown/PNC를 action list로 설계하는 법 |

> EXP는 ComM API를 자세히 설명하지 않습니다.
> "**통신 모드를 왜 user/channel/PNC로 나누는가**"를 가져오는 것이 목적입니다.

---

## 2. 이 챕터에서 가져갈 것

1. 통신 모드는 **ECU 전체가 아니라 채널/기능 단위**로 관리된다.
2. User는 "내 통신이 필요하다/필요 없다"만 말하고, **중재는 ComM이** 한다.
3. 채널 상태는 **NO → SILENT → FULL**로 이어지고, SILENT는 종료 동기화용이다.
4. BusSM은 **버스별 상태 머신**이고, ComM은 BusSM에 모드를 요청한다.
5. Nm은 **네트워크를 깨우고 잠재우는** 역할을 하며, ComM과 긴밀히 동기화한다.
6. PNC는 **기능 단위 partial networking**으로, 버스 전체를 깨우지 않고 필요한 ECU만 깨운다.
7. Dcm/BswM/EcuM은 ComM의 중요한 입력원이다.

---

## 3. 읽기 질문

1. EXP 3.4에서 ComM의 책임과 BusSM의 책임을 어떻게 나누는가?
2. User가 `SILENT`를 요청할 수 없는 이유를 EXP는 어떻게 설명하나?
3. Nm과 ComM은 어떤 순서로 서로를 호출하나?
4. PNC를 쓰면 어떤 이점이 있나? (전력/버스 부하)
5. Dcm 진단 세션이 ComM 상태에 어떤 영향을 주나?
6. BswM은 ComM indication을 받아 무엇을 하나?

---

## 4. 그림으로 정리

- `../06_Diagrams/README.md` — User/Channel/BusSM/Nm 구조
- `../06_Diagrams/S2_Channel_user_request_to_fullcom.md`
- `../06_Diagrams/S3_NetworkMgmt_network_shutdown.md`
- `../06_Diagrams/S4_PNC_pnc_activation.md`

---

## 5. 연결 문서

- 요구사항: [`../02_Requirements/README.md`](../02_Requirements/README.md) → SRS 4.3 (p46~58)
- 구현 스펙: [`../03_ComM_Spec/README.md`](../03_ComM_Spec/README.md) → SWS Ch7 (p25~71)
- 관련 모듈: [`../04_Related_Modules/README.md`](../04_Related_Modules/README.md)
- BswM 로드맵: [`../../BswM/00_ROADMAP.md`](../../BswM/00_ROADMAP.md)
