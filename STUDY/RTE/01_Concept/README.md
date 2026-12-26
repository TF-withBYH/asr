# 01_Concept — RTE 개념 (EXP)

> 이 폴더의 원본
> - [`AUTOSAR_EXP_VFB.pdf`](AUTOSAR_EXP_VFB.pdf) — **주 개념 문서 (Virtual Functional Bus)**
> - [`AUTOSAR_EXP_LayeredSoftwareArchitecture.pdf`](AUTOSAR_EXP_LayeredSoftwareArchitecture.pdf) — 계층 구조 보조

---

## 1. 먼저 읽을 부분

| 순서 | 위치 | 주제 | 왜 읽나 |
|---|---|---|---|
| 1 | **EXP VFB Ch1~2** | VFB 개념, SWC/port/interface | RTE가 구현하는 대상 |
| 2 | **EXP VFB Ch3** | VFB communication | S/R, C/S, mode, trigger |
| 3 | **EXP VFB Ch4~5** | VFB timing/configuration | RTE generation 입력 |
| 4 | EXP Layered 2~3 (p10~20) | BSW 계층 | RTE의 위치 |
| 5 | SWS RTE 2.1~2.4 (p73~78) | RTE overview | 실제 스펙과 연결 |

> RTE SWS는 방대합니다. EXP VFB로 **"VFB가 무엇을 약속하는가"** 를 먼저 잡고,
> SWS 2장에서 **"그 약속을 ECU에서 어떻게 구현하는가"** 를 읽으면 길을 잃지 않습니다.

---

## 2. 이 문서에서 가져갈 것

1. **VFB(Virtual Functional Bus)** 는 SWC를 ECU/네트워크 배치와 무관하게 연결하는 추상 버스다.
2. **RTE는 VFB의 ECU별 구현**이다. ECU마다 하나의 RTE가 생성된다.
3. SWC는 **Port**를 통해 통신한다.
   - Sender/Receiver (data)
   - Client/Server (operation)
   - Mode switch
   - Trigger
   - NvBlock
4. SWC는 **Runnable Entity**로 구성되고, RTE가 RTEEvent에 따라 실행한다.
5. SWC는 OS/COM을 직접 보지 않는다. RTE가 OS/COM/IOC/NvM을 사용해 통신을 실현한다.
6. **정적 통신만** 지원한다. 런타임 동적 재구성은 없다.
7. RTE는 **ECU configuration + SWC description + system description**을 입력으로 생성된다.
8. 통신 semantic은 배치(local/inter-partition/inter-ECU)와 무관하게 유지되어야 한다.

---

## 3. 읽기 질문

1. VFB가 없으면 SWC 재사용/배치가 왜 어려운가?
2. RTE가 SWC와 BSW 사이에서 하는 일은?
3. Port/Interface/Connector는 각각 무엇인가?
4. S/R과 C/S의 근본적 차이는?
5. Runnable과 Task의 차이는?
6. RTE가 OS를 직접 노출하지 않는 이유는?
7. RTE가 ECU별로 생성되는 이유는?
8. 통신 semantic이 배치에 따라 바뀌면 어떤 문제가 생기나?
9. Mode/Trigger가 VFB에서 어떻게 표현되나?
10. RTE generator의 입력은 무엇인가?

---

## 4. 그림으로 정리

- `../06_Diagrams/README.md` — VFB/RTE/SWC/BSW 전체 구조
- `../06_Diagrams/S1_VFB_architecture.md` — RTE 계층과 통신
- `../06_Diagrams/S2_Generation_generation.md` — Contract/Generation
- `../06_Diagrams/S3_Scheduling_runnable_mapping.md` — Runnable/Event/Task
- `../06_Diagrams/S4_Communication_communication.md` — S/R, C/S
- `../06_Diagrams/S5_ModeTrigger_mode_trigger.md` — Mode/Trigger

---

## 5. 연결 문서

- 심화 노트: [`../05_Notes/README.md`](../05_Notes/README.md) — Stage 1~6 + 연계 노트
- 요구사항: [`../02_Requirements/README.md`](../02_Requirements/README.md) → SRS Ch4 (p20~105)
- 구현 스펙: [`../03_RTE_Spec/README.md`](../03_RTE_Spec/README.md) → SWS Ch2~8
- 관련 모듈: [`../04_Related_Modules/README.md`](../04_Related_Modules/README.md)
- OS 로드맵: [`../../OS/00_ROADMAP.md`](../../OS/00_ROADMAP.md)
- BswM 로드맵: [`../../BswM/00_ROADMAP.md`](../../BswM/00_ROADMAP.md)
