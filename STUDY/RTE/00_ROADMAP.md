# RTE (Run-Time Environment) 스터디 로드맵

> ← [전체 모듈 인덱스](../README.md) | [BswM](../BswM/00_ROADMAP.md) | [EcuM](../EcuM/00_ROADMAP.md) | [ComM](../ComM/00_ROADMAP.md) | [WdgM](../WdgM/00_ROADMAP.md) | [OS](../OS/00_ROADMAP.md) | **RTE** | [HWTestManager](../HWTestManager/00_ROADMAP.md)

> 대상 문서: AUTOSAR CP R4.4
> - 개념: `01_Concept/AUTOSAR_EXP_VFB.pdf`, `AUTOSAR_EXP_LayeredSoftwareArchitecture.pdf`
> - 요구사항: `02_Requirements/AUTOSAR_SRS_RTE.pdf` — Ch4 (p20~105)
> - 구현 스펙: `03_RTE_Spec/AUTOSAR_SWS_RTE.pdf` — 1267p (핵심 Ch2~8)
>
> 권장 기간: **2~3주** (하루 2~3시간 기준)

---

## 0. 문서 3종의 역할

| 폴더 | 문서 | 성격 | 읽는 목적 |
|---|---|---|---|
| `01_Concept` | EXP VFB / Layered Architecture | 개념 가이드 | VFB가 무엇이고 RTE가 **왜** 생성되는가 |
| `02_Requirements` | SRS_RTE | 요구사항 | RTE가 **무엇을** 보장해야 하는가 |
| `03_RTE_Spec` | SWS_RTE | 구현 스펙 | **통신/스케줄링/모드/API/설정**을 어떻게 구현하는가 |

> RTE는 라이브러리가 아니라 **ECU별로 생성되는 코드**입니다.
> "설정 → 계약(contract) → 생성(generation)" 흐름을 먼저 이해해야 1267p가 읽힙니다.

---

## 1. 한 장 요약 (시작 전에 이것만 기억)

- **RTE = VFB의 ECU별 구현.** SWC와 SWC, SWC와 BSW 사이의 통신과 스케줄링을 담당한다.
- **ECU마다 하나의 RTE**가 생성된다. 같은 입력이면 같은 출력(결정적 생성).
- **2단계 생성**:
  1. **Contract phase** — SWC별 application header file 생성 (`Rte_<SWC>.h`)
  2. **Generation phase** — ECU 전체 RTE 코드 생성 (통신, task body, IOC config)
- **정적 통신만 지원**한다. 런타임 동적 재구성 없음.
- **포트(Port)** 기반 통신:
  - Sender/Receiver (S/R)
  - Client/Server (C/S)
  - Mode switch
  - Trigger
  - NvBlock
- **Runnable Entity**가 실행 단위다. SWC는 thread/task를 직접 만들지 않는다.
- **RTEEvent**가 Runnable을 activate/wakeup한다.
  - Timing, Background, DataReceived, DataReceiveError, DataSendCompleted, DataWriteCompleted,
    OperationInvoked, AsynchronousServerCallReturns, ModeSwitch, ModeSwitchedAck, ModeManagerError,
    ExternalTriggerOccurred, InternalTriggerOccurred, Init, TransformerHardError
- **Runnable category**:
  - 1A: implicit read/write만, block 불가
  - 1B: explicit read/write 가능, block 불가
  - 2: block 가능 (`WaitPoint`)
- **Task mapping**은 RTE가 결정하지 않는다. ECU configuration 입력이다.
  - RTE generator가 task body를 생성한다.
  - Category 2는 extended task, category 1은 basic/extended 모두 가능.
- **통신 semantic**:
  - Explicit: `Rte_Read`/`Rte_Write`/`Rte_Send`/`Rte_Receive`/`Rte_Call`/`Rte_Result`
  - Implicit: runnable 전후 자동 read/write (`Rte_IRead`/`Rte_IWrite`)
  - Queued(event) / unqueued(data, last-is-best)
- **Client/Server**:
  - Sync / async, timeout, call serialization, queue
  - Direct function call 최적화 가능
- **Mode**:
  - Mode manager(BswM/ComM/EcuM/SWC)가 `Rte_Switch`로 전환
  - RTE/SchM이 mode machine instance 유지
  - mode disabling dependency, on-entry/on-exit/on-transition, `Rte_SwitchAck`
  - 동기/비동기 mode switch
- **Trigger**:
  - External trigger, inter-runnable trigger, inter-BSW trigger, inter-ECU trigger
  - `Rte_Trigger`, `Rte_IrTrigger`, `SchM_Trigger`, `SchM_ActMainFunction`
  - queuing 지원
- **초기화/종료**:
  - `SchM_Init()` → `Rte_Start()` → `Rte_Stop()` → `SchM_Deinit()`
  - nested lifecycle
- **Basic Software Scheduler (SchM)**:
  - BSW main function을 OS task에 통합
  - `SchM_Enter`/`SchM_Exit` (exclusive area), `SchM_Call`/`SchM_Result`,
    `SchM_Send`/`SchM_Receive`, `SchM_Switch`/`SchM_Mode`, `SchM_Trigger`, `SchM_ActMainFunction`
- **IOC**: OS-Application/코어 경계를 넘을 때 RTE가 IOC를 호출한다.

---

## 2. 학습 순서 (6단계)

| 단계 | 주제 | 볼 문서 / 챕터 | 산출물 |
|---|---|---|---|
| **1** | VFB와 RTE 역할 | EXP VFB → SWS Ch1~2 (p26~78) → SRS 1~2 (p14~16) | VFB/RTE/SWC/BSW 관계도 |
| **2** | RTE 생성과 설정 | SWS Ch3 (p79~97) → Ch8 (p861~976) | Contract/Generation 흐름도 |
| **3** | 아키텍처/스케줄링 | SWS 4.1~4.2 (p98~230) → SRS 4.1.1 (p20~23) | Runnable/Event/Task 매핑표 |
| **4** | 통신 (S/R, C/S) | SWS 4.3 (p231~324) → SRS 4.1.2~4.1.3 (p24~37) | S/R·C/S 시퀀스 |
| **5** | Mode / Trigger / 초기화 | SWS 4.4~4.6 (p325~369) | Mode 전환 시퀀스 |
| **6** | API / BSW Scheduler / 설정 | SWS Ch5 (p441~689) → Ch6 (p690~745) → Ch7~8 (p746~976) | API/설정 치트시트 |

> 1~2단계에서 **"RTE는 무엇을 입력으로 무엇을 출력하는가"** 를 잡아야 합니다.
> 3단계는 **Runnable/RTEEvent/Task**가 핵심이고, 4~5단계는 통신/모드입니다.
> 6단계는 API reference라 필요할 때 찾아보는 방식이 효율적입니다.

---

## 3. 단계별 상세

### Stage 1 — VFB와 RTE 역할 (2~3일)

**읽기**
1. EXP VFB (전체, 특히 VFB concept/ports/interfaces)
2. SWS 1 Introduction / Scope / Dependency (p26~35)
3. SWS 2 RTE Overview (p73~78)
4. SRS 1~2 (p14~16)
5. EXP Layered Software Architecture (RTE 위치)

**체크 질문**
1. VFB란 무엇인가?
2. RTE와 VFB의 관계는?
3. RTE가 SWC와 BSW 사이에서 하는 일 3가지는?
4. 왜 RTE는 ECU별로 생성되나?
5. RTE가 직접 OS/COM을 노출하지 않는 이유는?
6. SWC가 OS API를 직접 호출할 수 없는 이유는?
7. RTE generator의 두 가지 phase는?
8. Contract phase의 산출물은?
9. Generation phase의 입력은?
10. RTE와 BSW Scheduler의 관계는?

**산출물:** `06_Diagrams/S1_VFB_architecture.md` 직접 그리기

---

### Stage 2 — RTE 생성과 설정 (2~3일)

**읽기**
1. SWS 3 RTE Generation Process (p79~97)
   - Contract phase, PreBuild/PostBuild, generation phase
2. SWS 8 RTE ECU Configuration (p861~976)
   - `RteGeneration`, `RteSwComponentInstance`, `RteEventToTaskMapping`, `RteOsInteraction`,
     `RteImplicitCommunication`, `RteExclusiveAreaImplementation`, `RteInitializationRunnableBatch`,
     `RtePostBuildVariantConfiguration`
3. SWS Appendix E (p1136~1210) — Com/LdCom/EcuC/NvM/Os 참조 파라미터

**체크 질문**
1. RTE generation의 입력 파일은?
2. Contract phase와 generation phase의 차이는?
3. PreBuild/PostBuild dataset은 무엇인가?
4. `RteGeneration`의 주요 파라미터는?
5. `RteSwComponentInstance`는 무엇을 나타내나?
6. `RteEventToTaskMapping`은 무엇을 정하나?
7. `RtePositionInTask`는 왜 필요한가?
8. `RteOsInteraction`의 역할은?
9. `RteImplicitCommunication`은 무엇을 정하나?
10. `RteExclusiveAreaImplementation`은?
11. RTE generator가 task body를 만드는 이유는?
12. RTE가 OS task를 직접 만들지 않는 이유는?

**산출물:** `06_Diagrams/S2_Generation_generation.md` + 설정 컨테이너 표

---

### Stage 3 — 아키텍처 / 스케줄링 (3~4일)

**읽기**
1. SWS 4.1 Architectural concepts (p98~115)
   - SWC types, ports, interfaces, internal behavior, runnable
2. SWS 4.2 RTE and BSW Scheduler (p115~230)
   - OS objects, BswSchedulableEntity, Runnable categories, RTEEvents, task mapping
3. SRS 4.1.1 Interaction with OS (p20~23)
4. SRS 4.1.3 Interaction with SWC (p27~37)

**체크 질문**
1. `AtomicSwComponentType`의 종류는?
2. Port/PortInterface/Connector의 관계는?
3. `RunnableEntity`란 무엇이고 어떻게 실행되나?
4. Runnable category 1A/1B/2의 차이는?
5. RTEEvent 15종을 나열할 수 있나?
6. Activation과 Wakeup의 차이는?
7. WaitPoint는 어떤 API에서 설정되나?
8. Task mapping은 누가 결정하나?
9. Basic/Extended task mapping 규칙은?
10. Category 2 runnable은 왜 extended task에 매핑되나?
11. `RtePositionInTask`와 execution order는?
12. Task chain(`RteOsTaskChains`)은 언제 쓰나?
13. BswSchedulableEntity와 Runnable의 차이는?
14. RTE가 OS resource/event/alarm을 사용하는 방식은?
15. `Rte_Start`/`Rte_Stop`과 `SchM_Init`/`SchM_Deinit`의 순서는?

**산출물:** `06_Diagrams/S3_Scheduling_runnable_mapping.md` + Runnable/Event/Task 표

---

### Stage 4 — 통신 (S/R, C/S) (3~4일)

**읽기**
1. SWS 4.3 Communication Paradigms (p231~324)
   - S/R explicit/implicit, queued/unqueued, C/S sync/async, timeout, buffering
2. SRS 4.1.2 Interaction with COM (p24~27)
3. SRS 4.1.3 Interaction with SWC (p27~37)
4. SWS 5.6 API Reference (p563~630)
   - `Rte_Read/Write/Send/Receive/Feedback/Call/Result/IsUpdated`

**체크 질문**
1. S/R explicit과 implicit의 차이는?
2. Queued(event)와 unqueued(data)의 semantic 차이는?
3. `Rte_Write`/`Rte_Send`/`Rte_Receive`/`Rte_Read`의 차이는?
4. `Rte_Feedback`은 언제 쓰나?
5. Implicit access는 언제 buffer에 반영되나?
6. Coherency group이란?
7. C/S sync와 async의 차이는?
8. Server call serialization은 무엇인가?
9. C/S timeout은 어떻게 동작하나?
10. Direct function call 최적화 조건은?
11. Asynchronous server call의 `Rte_Result`/`Rte_Call` return 값은?
12. Inter-ECU C/S의 transaction handle/sequence counter는?
13. `Rte_IsUpdated`/`Rte_IsAvailable`/`Rte_SetAvailable`은?
14. `Rte_Enter`/`Rte_Exit` exclusive area는?
15. InterRunnableVariable과 PerInstanceMemory의 차이는?

**산출물:** `06_Diagrams/S4_Communication_communication.md` + S/R·C/S 시퀀스

---

### Stage 5 — Mode / Trigger / 초기화 (2~3일)

**읽기**
1. SWS 4.4 Modes (p325~353)
2. SWS 4.5 External and Internal Trigger (p354~364)
3. SWS 4.6 Initialization and Finalization (p365~369)
4. SRS 4.1.3 (mode/trigger 관련)
5. SWS 5.6.6/5.6.9/5.6.30~5.6.33 (mode/trigger API)

**체크 질문**
1. Mode manager와 mode user의 역할은?
2. Mode machine instance는 무엇인가?
3. `Rte_Switch`와 `Rte_SwitchAck`의 동작은?
4. Mode disabling dependency는 무엇인가?
5. On-entry/on-exit/on-transition runnable의 실행 순서는?
6. Synchronous vs asynchronous mode switch의 차이는?
7. Mode switch 중 queue가 가득 차면?
8. External trigger와 inter-runnable trigger의 차이는?
9. `Rte_Trigger`/`Rte_IrTrigger`/`SchM_Trigger`/`SchM_ActMainFunction`은?
10. Trigger queuing은 어떻게 동작하나?
11. RTE 초기화/종료 순서는?
12. `Rte_Start`에서 mode machine instance는 어떻게 초기화되나?
13. `Rte_PartitionTerminated`/`Rte_PartitionRestarting`/`Rte_RestartPartition`은?
14. `Rte_Init`/`Rte_StartTiming`은?

**산출물:** `06_Diagrams/S5_ModeTrigger_mode_trigger.md` + 초기화 시퀀스

---

### Stage 6 — API / BSW Scheduler / 설정 (3~4일)

**읽기**
1. SWS Ch5 RTE Reference (p441~689)
   - 5.2 API principles
   - 5.3 RTE modules/header files
   - 5.6 API reference
   - 5.7 Runnable reference
   - 5.8 Lifecycle API
   - 5.9 callbacks
2. SWS Ch6 Basic Software Scheduler (p690~745)
   - `SchM_Enter/Exit`, `SchM_Call/Result`, `SchM_Send/Receive`, `SchM_Switch/Mode`,
     `SchM_Trigger`, `SchM_ActMainFunction`, `SchM_Init/Start/StartTiming/Deinit`
3. SWS Ch7 RIPS (p746~860) — 선택
4. SWS Ch8 (p861~976)
5. SWS Appendix A~F (p977~1239) — 필요 시 참조

**체크 질문**
1. RTE header file 종류는? (`Rte.h`, `Rte_<SWC>.h`, `Rte_Type.h`, ...)
2. Direct API와 indirect API의 차이는?
3. `Rte_Instance`/instance handle은?
4. `Rte_Pim`, `Rte_CData`, `Rte_Prm`의 차이는?
5. `Rte_IRead`/`Rte_IWrite`/`Rte_IWriteRef`는?
6. `Rte_IrvRead`/`Rte_IrvWrite`는?
7. `Rte_Enter`/`Rte_Exit`/`Rte_IsUpdated`/`Rte_IsAvailable`은?
8. RTE lifecycle API 7종은?
9. BSW Scheduler API 그룹은?
10. `SchM_Enter/Exit`는 어떤 critical section을 만드나?
11. `SchM_Call`/`SchM_Result`는 C/S를 어떻게 감싸나?
12. `SchM_Send`/`SchM_Receive`는 S/R를 어떻게 감싸나?
13. `SchM_Switch`/`SchM_Mode`는 mode를 어떻게 감싸나?
14. RTE configuration container의 종류는?
15. RTE generation parameter와 generated RTE parameter의 차이는?

**산출물:** `99_Cheatsheet/README.md` + API/설정 치트시트

---

## 4. 스터디 방법 (효율 팁)

1. **"VFB → Contract → Generation → Runtime"** 4단계로 항상 정리한다.
2. 1267p를 처음부터 읽지 않는다. **Ch2 → Ch3 → Ch4.1~4.2 → Ch4.3 → Ch4.4~4.6 → Ch5.6 → Ch6** 순서.
3. 통신은 **S/R explicit/implicit × queued/unqueued × local/inter-partition/inter-ECU** 표로 정리한다.
4. C/S는 **sync/async × direct call/queue × timeout** 표로 정리한다.
5. Mode는 **mode machine instance의 상태 전이**로 그린다.
6. API는 **호출 문맥(Runnable category, task, ISR)** 과 함께 외운다.
7. 마지막에 SWC 2개(S/R, C/S) + mode 1개 + trigger 1개짜리 미니 설정을 손으로 만들어 본다.

---

## 5. 산출물 체크리스트

- [x] VFB/RTE/SWC/BSW/OS/COM 관계도
- [x] Contract/Generation phase 흐름도
- [x] Port/Interface/Connector 구조
- [x] Runnable category 1A/1B/2 비교표
- [x] RTEEvent 15종 표
- [x] Runnable → RTEEvent → Task 매핑표
- [x] S/R explicit/implicit, queued/unqueued 비교표
- [x] C/S sync/async, timeout, serialization 표
- [x] Mode machine/mode disabling 시퀀스
- [x] Trigger 4종 비교표
- [x] RTE lifecycle 순서
- [x] RTE API + SchM API 치트시트
- [x] RTE configuration container 표

> 심화 노트: [`05_Notes/README.md`](05_Notes/README.md) — Stage 1~6 + 연계 노트 14편 (S1~S6, Sx)

---

## 6. 미리 알아두면 덜 헷갈리는 포인트

1. **RTE는 손으로 작성하는 코드가 아니라 생성되는 코드**다.
2. **RTE는 ECU마다 하나**다. SWC마다 RTE가 있는 게 아니다.
3. **SWC는 task/thread를 만들 수 없다.** RTE가 Runnable을 task에 매핑한다.
4. **RTE가 task mapping을 결정하지 않는다.** ECU configuration이 결정한다.
5. **Runnable category 2는 block 가능**하고, 보통 extended task에 매핑된다.
6. **Implicit communication은 runnable 전후에 자동으로 buffer를 갱신**한다.
7. **Queued = event semantics(history), unqueued = data semantics(last-is-best)**.
8. **C/S는 RTE가 내부적으로 S/R로 변환**할 수 있다. (특히 inter-ECU)
9. **Direct function call 최적화**는 조건이 맞을 때만 일어난다.
10. **Mode switch는 즉시 끝나지 않는다.** mode machine instance가 상태를 유지한다.
11. **Mode disabling은 runnable을 kill하지 않는다.** 새 activation만 막는다.
12. **Trigger는 activation과 다르다.** trigger event는 runnable을 깨우거나 activate한다.
13. **IOC는 RTE가 직접 처리하지 않고 OS에 위임**한다.
14. **RTE와 SchM은 nested lifecycle**이다. `SchM_Init` → `Rte_Start` → `Rte_Stop` → `SchM_Deinit`.
15. **PostBuild variant**는 RTE 설정에서 지원되지만, 모든 구현이 동일하지 않다.

---

## 7. 폴더 구조

```text
RTE/
├── 00_ROADMAP.md              ← 이 문서
├── 01_Concept/                ← EXP VFB + Layered Architecture
├── 02_Requirements/           ← SRS RTE + 요구사항 ID 표
├── 03_RTE_Spec/               ← SWS RTE + Requirements/Config Summary.xlsx
├── 04_Related_Modules/        ← OS/COM/LdCom/NvM/IOC/BswM/ComM/EcuM 링크
├── 05_Notes/                  ← 심화 노트 + 템플릿 (README.md 인덱스)
├── 06_Diagrams/               ← Mermaid 구조도/시퀀스
└── 99_Cheatsheet/             ← API/설정/용어 요약
```
