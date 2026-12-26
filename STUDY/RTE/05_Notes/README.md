# 05_Notes — RTE 심화 노트 인덱스

> 큰 줄기 정리는 [`../03_RTE_Spec/README.md`](../03_RTE_Spec/README.md) · [`../99_Cheatsheet/README.md`](../99_Cheatsheet/README.md) · [`../01_Concept/README.md`](../01_Concept/README.md) 에 있고,
> 이 폴더는 **메커니즘 디테일과 횡단 규칙(생성/스케줄링/통신/모드/API/설정)** 을 주제별로 깊게 정리한 노트다.
> 새 노트를 쓸 때는 [`_TEMPLATE.md`](_TEMPLATE.md)를 복사해서 사용한다.
> 파일명 규칙: `S<단계>_<주제>_<이름>.md` (단계는 [`../00_ROADMAP.md`](../00_ROADMAP.md)의 Stage 1~6, 연계 주제는 `Sx_연계_...`)

---

## 1. 노트 목록

### Stage 1 — VFB와 RTE 역할

| 노트 | 핵심 내용 | 근거 |
|---|---|---|
| [`S1_Core_VFB_RTE_Role.md`](S1_Core_VFB_RTE_Role.md) | VFB→RTE 위치 구조, RTE 두 축(통신/스케줄링), SWC type/instance, 통신 paradigm·배치 4종·multiplicity, static communication, 동시성 모델, generator 2단계 개념, 설계 결정 | SWS RTE 2 (p73~78), 4.1 (p98~115), SRS_Rte_00020/00021/00023/00025 등 |

### Stage 2 — RTE 생성과 설정

| 노트 | 핵심 내용 | 근거 |
|---|---|---|
| [`S2_Generation_Contract_Generation.md`](S2_Generation_Contract_Generation.md) | 전체 방법론 흐름, RTE Generator 7역할, Contract/Generation phase 입출력, BSW Scheduler Contract, PreBuild/PostBuild Data Set, 생성 파일 지도, BSW module description 생성, strictConfigurationCheck | SWS RTE 3 (p79~97), 5.3 (p475~522), 8 (p861~976) |

### Stage 3 — 아키텍처 / 스케줄링

| 노트 | 핵심 내용 | 근거 |
|---|---|---|
| [`S3_Scheduling_Runnable_RTEEvent_Task.md`](S3_Scheduling_Runnable_RTEEvent_Task.md) | ExecutableEntity(Runnable/BswSchedulableEntity), category 1A/1B/2, RTEEvent 15종표(ACT/WUP), WaitPoint 4쌍, activation/wakeup·상태머신·offset, 다중 trigger, task mapping 5시나리오, `RteEventToTaskMapping`/`RteOsInteraction`/task chain/sync point, interrupt decoupling | SWS RTE 4.1.3~4.1.4, 4.2.2~4.2.4, 4.2.6, 5.7, 8.5.1~8.5.2, 8.12 |

### Stage 4 — 통신

| 노트 | 핵심 내용 | 근거 |
|---|---|---|
| [`S4_Communication_SenderReceiver.md`](S4_Communication_SenderReceiver.md) | explicit/implicit, queued/unqueued, implicit buffer·`Rte_IWriteRef`, last-is-best/queue buffering, transmission ack, aliveTimeout·handleTimeoutType, invalidation, filters, update flag/never-received, network representation, multiplicity | SWS RTE 4.3.1 (p232~283), 4.3.5~4.3.6, 5.6.4~5.12/5.6.18~5.22 |
| [`S4_Communication_ClientServer.md`](S4_Communication_ClientServer.md) | sync/async, n:1/1:n, call serialization, direct function call 4조건, timeout 규칙(intra vs inter-partition), request/response queue, port-defined argument values, transaction handle·sequence counter, parameter serialization, error values | SWS RTE 4.3.2 (p284~299), 5.6.13~5.6.14 |
| [`S4_Communication_DataConsistency.md`](S4_Communication_DataConsistency.md) | 통신 범위별 일관성 메커니즘, ExclusiveArea·`RteExclusiveAreaImplMechanism` 6종, IRV implicit/explicit, PIM/CData/Prm, coherency, inter-partition(IOC/TrustedFunction/pointer 검증/partition restart), Transformer chain·error handling, PortInterfaceMapping | SWS RTE 4.2.5, 4.3.3~4.3.4, 4.10, 8.5.3 |

### Stage 5 — Mode / Trigger / 초기화

| 노트 | 핵심 내용 | 근거 |
|---|---|---|
| [`S5_ModeTrigger_Modes.md`](S5_ModeTrigger_Modes.md) | mode manager/user/machine instance, disabling(새 activation만 차단), RTE/SchM/common mode machine 배치, 초기 mode 전환(`Rte_Start` vs `Rte_Init`), switch 10단계, sync/async, `Rte_Switch` queue 동작, ack, 오류 처리(user/manager terminate), ModeDeclaration mapping, Distributed Shared Mode Queue | SWS RTE 4.4 (p325~353), 5.6.6/5.6.9/5.6.30~31, 8.5.6, 8.13 |
| [`S5_ModeTrigger_Triggers.md`](S5_ModeTrigger_Triggers.md) | Trigger 4종 비교, multiplicity(1:n only), synchronized trigger, OS task activation vs direct function call, BswTriggerDirectImplementation, synchronous/asynchronous trigger, trigger queue(counter) 동작 예, Inter-ECU trigger | SWS RTE 4.5 (p354~365), 5.6.32~33, 8.5.5, 6.5.11~12 |
| [`S5_ModeTrigger_Lifecycle.md`](S5_ModeTrigger_Lifecycle.md) | nested lifecycle(`SchM_Init`→`Rte_Start`→`Rte_Init`/`Rte_StartTiming`→…→`Rte_Stop`→`SchM_Deinit`), SchM lifecycle, `Rte_Init_*`/`RteInitializationRunnableBatch`, 초기화 전략 4종, partition stop/restart API, SWC init/finalization(mode/InitEvent) | SWS RTE 4.6, 5.8, 6.7, 8.11~8.12 |

### Stage 6 — API / SchM / 설정

| 노트 | 핵심 내용 | 근거 |
|---|---|---|
| [`S6_API_RTE_API_Reference.md`](S6_API_RTE_API_Reference.md) | API 원칙(direct/indirect/component data structure), 헤더 파일 지도, 에러코드 전체표(0~141), API 그룹별 signature(S/R·implicit/IRV·C/S·Mode/Trigger·Memory/EA·port handle), Runnable entry point signature, Lifecycle API, COM/LdCom/NvM callback, Expected interfaces, VFB tracing | SWS RTE 5 (p441~689) |
| [`S6_API_SchM_API_Reference.md`](S6_API_SchM_API_Reference.md) | SchM namespace/파일 naming/api option, `SCHM_E_*` 에러코드, `SchM_Enter/Exit`, `SchM_Call/Result`, `SchM_Send/Receive`, `SchM_Switch/Mode/SwitchAck`, `SchM_Trigger/ActMainFunction`, `SchM_CData/Pim`, BswSchedulableEntity/BswCalledEntity signature, SchM 설정 컨테이너 | SWS RTE 6 (p690~745), 4.1.8, 8.9 |
| [`S6_API_Configuration_Containers.md`](S6_API_Configuration_Containers.md) | 전체 컨테이너 트리, `RteGeneration` 파라미터, PreBuild(`EcucVariationResolver`)/PostBuild variant, `RteEventToTaskMapping`, `RteOsInteraction`, `RteExclusiveAreaImplementation`, trigger config, `RteImplicitCommunication`, BSW 컨테이너들, `RteSyncPoint`/`RteInitializationBehavior`/`RteInitializationRunnableBatch`/`RteOsTaskChain`, `RteDistributedSharedModeQueue`, `RteRips` | SWS RTE 8 (p861~976) |

### 연계 (Sx)

| 노트 | 핵심 내용 | 근거 |
|---|---|---|
| [`Sx_연계_OS_RTE_Interaction.md`](Sx_연계_OS_RTE_Interaction.md) | RTE↔OS 책임 분담, RTE가 쓰는 OS 객체·서비스 전체, interrupt decoupling(COM callback, Cat1 금지, BswExecutionContext), task body 정체/task chain, EA→OS 메커니즘, partition/IOC/Trusted/restart, lifecycle 경계 | SWS RTE 4.2.2, 4.2.4, 4.2.5.5, 4.3.4, 4.6.1, 5.8, 5.10.3 |
| [`Sx_연계_BSW_Service_Ports.md`](Sx_연계_BSW_Service_Ports.md) | AUTOSAR Service/ECU Abstraction/CDD, `SwcBswMapping`(Runnable↔BswEntity, synchronized ModeGroup, synchronized Trigger), COM/LdCom/NvM/Transformer/Det 연동, COM/LdCom/NvM callback, port-defined argument, BswM/ComM/EcuM 관계 | SWS RTE 4.1.5~4.1.8, 4.3.5~4.3.6, 4.8, 4.10, 5.9~5.10, 6.6 |

---

## 2. 읽는 순서 제안

1. [`S1_Core_VFB_RTE_Role.md`](S1_Core_VFB_RTE_Role.md) — VFB/RTE가 무엇인지 큰 그림
2. [`S2_Generation_Contract_Generation.md`](S2_Generation_Contract_Generation.md) — Contract/Generation 입력·출력
3. [`S3_Scheduling_Runnable_RTEEvent_Task.md`](S3_Scheduling_Runnable_RTEEvent_Task.md) — Runnable/Event/Task 실행 모델 (RTE의 뼈대)
4. [`S4_Communication_SenderReceiver.md`](S4_Communication_SenderReceiver.md) → [`S4_Communication_ClientServer.md`](S4_Communication_ClientServer.md) → [`S4_Communication_DataConsistency.md`](S4_Communication_DataConsistency.md)
5. [`S5_ModeTrigger_Modes.md`](S5_ModeTrigger_Modes.md) → [`S5_ModeTrigger_Triggers.md`](S5_ModeTrigger_Triggers.md) → [`S5_ModeTrigger_Lifecycle.md`](S5_ModeTrigger_Lifecycle.md)
6. [`S6_API_RTE_API_Reference.md`](S6_API_RTE_API_Reference.md) → [`S6_API_SchM_API_Reference.md`](S6_API_SchM_API_Reference.md) → [`S6_API_Configuration_Containers.md`](S6_API_Configuration_Containers.md) (필요할 때 찾아보기)
7. [`Sx_연계_OS_RTE_Interaction.md`](Sx_연계_OS_RTE_Interaction.md) · [`Sx_연계_BSW_Service_Ports.md`](Sx_연계_BSW_Service_Ports.md) — 주변 모듈과의 접점

> 각 노트 끝에 **체크 질문**이 있으니 답을 가리고 풀어보세요.

---

## 3. 아직 심화 노트가 없는 주제 (후보)

- Variant handling 상세 (4.7: binding time별 RTE generation 영향, variability affecting SWC/BSW)
- Bypass support (4.9) · RIPS (Ch7, 4.9.5 Service Based Prototyping 등 고급 기능)
- Bypass/RPT service points, measurement & calibration 상세 (4.2.8, 4.2.9 NvBlock)
- VFB Tracing 상세 (5.11 trace event 목록, hook 구현)
- DET 에러 report ID/classification 전체 표 (4.8.1~4.8.3)
- Appendix A 메타모델 제약 전체 (WaitPoint, RTEEvent, queued policy, ServerCallPoint 등)
- Appendix E 참조 ECUC 파라미터(Com/LdCom/EcuC/NvM/Os) 매핑 상세
- 실제 미니 예제: SWC 2개 + mode + trigger를 직접 설정해 생성 코드 상상하기
- PPT 제작 (`07_PPT`) — OS 모듈처럼 발표 자료

---

## 4. 관련 문서

- [`../00_ROADMAP.md`](../00_ROADMAP.md) — 6단계 로드맵
- [`../03_RTE_Spec/README.md`](../03_RTE_Spec/README.md) — SWS RTE 읽기 지도
- [`../99_Cheatsheet/README.md`](../99_Cheatsheet/README.md) — API/설정/용어 요약
- [`../06_Diagrams/README.md`](../06_Diagrams/README.md) — 다이어그램
- [`../../OS/05_Notes/README.md`](../../OS/05_Notes/README.md) — OS 심화 노트(연계 관점)
- [`../../OS/04_Related_Modules/Sx_연계_RTE_Companion.md`](../../OS/04_Related_Modules/Sx_연계_RTE_Companion.md) — OS 스터디용 RTE companion
