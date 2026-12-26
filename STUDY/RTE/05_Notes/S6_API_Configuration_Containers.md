# RTE ECU Configuration — 컨테이너 지도와 주요 파라미터

> 근거: SWS RTE **8** (p861~976), **3.3** (p88~89), **3.5~3.6** (p95~97)
> 관련: [`S2_Generation_Contract_Generation.md`](S2_Generation_Contract_Generation.md) · [`S3_Scheduling_Runnable_RTEEvent_Task.md`](S3_Scheduling_Runnable_RTEEvent_Task.md) · [`S5_ModeTrigger_Lifecycle.md`](S5_ModeTrigger_Lifecycle.md) · [`S6_API_RTE_API_Reference.md`](S6_API_RTE_API_Reference.md) · [`../03_RTE_Spec/README.md`](../03_RTE_Spec/README.md) §10

---

## 0. 한 줄 요약

> RTE ECU Configuration은 **① RTE generator를 설정하는 파라미터**(`RteGeneration`, pre-compile 고정)와 **② 생성된 RTE의 동작을 결정하는 파라미터**(instance/type/BSW 컨테이너)로 나뉜다.
> 모든 RTE 관련 container는 **`Rte` 모듈 루트** 아래에 있고, 표준화된 것 외의 벤더 전용 파라미터는 vendor specific 메커니즘으로 추가된다 (8.1).

---

## 1. 전체 컨테이너 구조 (8.1, Fig 8.2)

```text
Rte (EcucModuleDef)
├── RteGeneration                         [1]      ← generator 설정
├── RteSwComponentInstance                [0..*]   ← SWC instance(배치)
│   ├── RteEventToTaskMapping             [0..*]
│   ├── RteExclusiveAreaImplementation    [0..*]
│   ├── RteNvRamAllocation                [0..*]
│   ├── RteExternalTriggerConfig          [0..*]
│   ├── RteInternalTriggerConfig          [0..*]
│   ├── RteModeMachineInstanceConfig      [0..*]
│   └── (RteServerQueueLength 등 파라미터)
├── RteSwComponentType                    [0..*]   ← type 단위 설정
│   └── RteComponentTypeCalibration
├── RteOsInteraction                      [1..*]
│   ├── RteUsedOsActivation
│   ├── RteModeToScheduleTableMapping
│   │   ├── RteModeSchtblMapSwc
│   │   └── RteModeSchtblMapBsw
│   ├── RteSyncPoint
│   └── RteOsTaskChain
├── RteImplicitCommunication              [0..*]
├── RteInitializationBehavior             [1..*]
├── RteInitializationRunnableBatch        [0..*]
├── RtePostBuildVariantConfiguration      [0..1]
├── RteDistributedSharedModeQueue         [0..*]
├── RteBswGeneral                         [1]       ← SchM 공통
├── RteBswModuleInstance                  [0..*]   ← BSW instance
│   ├── RteBswExclusiveAreaImpl
│   ├── RteBswEventToTaskMapping
│   ├── RteBswRequiredTriggerConnection
│   ├── RteBswExternalTriggerConfig / RteBswInternalTriggerConfig
│   ├── RteBswRequiredModeGroupConnection
│   ├── RteBswRequiredClientServerConnection
│   ├── RteBswRequiredSenderReceiverConnection
│   └── RteBswModeMachineInstanceConfig
└── RteRips                               [0..1]    ← RTE Implementation Plug-In
```

- `SWS_Rte_05149`: RTE 설정 입력이 잘못되면 **invalid configuration**.
- `SWS_Rte_05150`: `strictConfigurationCheck = true`이면 generator가 **다른 BSW 설정을 수정하지 않는다**(오류만 보고).
- 참조 무결성: Rte 컨테이너가 참조하는 OsTask/OsEvent/OsResource/ComSignal 등이 다른 모듈 설정에 있어야 한다.

---

## 2. `RteGeneration` — generator 설정 (8.2, p865~872)

> **모든 파라미터가 pre-compile time에 정의**돼야 한다 (8.2 원문).

| 파라미터 | 값/의미 |
|---|---|
| `RteGenerationMode` | `COMPATIBILITY_MODE`(default) / `VENDOR_MODE` — RTE 생성 모드(호환 모드 vs 벤더 최적화) |
| `RteOptimizationMode` | `RUNTIME`(default) / `MEMORY` |
| `RteMeasurementSupport` | measurement 지원 여부 (default false) |
| `RteCalibrationSupport` | `NONE` / `SINGLE_POINTERED` / `DOUBLE_POINTERED` / `INITIALIZED_RAM` |
| `RteVfbTraceEnabled` | VFB tracing 전역 enable (default false) |
| `RteVfbTraceFunction` | trace 함수 목록 |
| `RteVfbTraceClientPrefix` | trace client prefix |
| `RteValueRangeCheckEnabled` | range check (default false) |
| `RteDevErrorDetect` | DET 사용 여부 (default false) |
| `RteDevErrorDetectUninit` | 초기화 전 DET 검출 (true면 `RteDevErrorDetect`도 true여야 함: `CONSTR_03870`) |
| `RteInExclusiveAreaCheckEnabled` | EA 안 API 호출 검사 (default true) |
| `RteToolChainSignificantCharacters` | toolchain symbol 유효 길이 (default 31) |
| `RteCodeVendorId` | vendor id |
| `RteBypassSupport` | `NONE` / `COMPONENT_WRAPPER` / `EXTENDED_BUFFER_ACCESS` |
| `RteBypassSupportEnabled` | (루트 `Rte` 파라미터) bypass 지원 |

- **PreBuild**(8.3): `RteGeneration`이 아니라 **EcuC `EcucVariationResolver`** (PredefinedVariantRef)로 `SwSystemconst` 값을 정의해 해석한다.
- **PostBuild**(8.4): `RtePostBuildVariantConfiguration`의 `RtePostBuildUsedPredefinedVariant`가 PredefinedVariant를 참조. 값 결정은 2단계(PredefinedVariant → PostBuildVariantCriterionValueSet). **PredefinedVariant의 shortName이 variant 이름**.

---

## 3. SWC Instance 설정 (8.5)

### 3.1 `RteSwComponentInstance` (8.5, p877~879)

- Ecu Extract의 `SwComponentPrototype`(= instance)을 주소 지정. `RteSoftwareComponentInstanceRef`로 연결.
- 하위 컨테이너/파라미터: `RteEventToTaskMapping`, `RteExclusiveAreaImplementation`, `RteNvRamAllocation`, trigger config, mode machine instance config, 서버 queue length(`RteServerQueueLength` 등), sync point.
- **(8.5.1) `RteEventToTaskMapping`**: `RTEEvent`가 activation의 원인이므로 mapping의 기준이다.

| 파라미터/참조 | 의미 |
|---|---|
| `RteEventRef` | 매핑할 RTEEvent (foreign ref, 1..*) |
| `RteMappedToTaskRef` | 매핑 대상 OsTask |
| `RtePositionInTask` | 같은 task 내 실행/평가 순서 (0..65535) |
| `RteUsedOsEventRef` | extended task용 OsEvent |
| `RteActivationOffset` | 시간기반 runnable activation offset |
| `OsTask` (subcontainer) | task 참조/가상 매핑, alarm, schedule table expiry point, initial runnable batch, sync point 등 |
| `OsAlarm` / `OsScheduleTableExpiryPoint` / `OsEvent` / `OsResource` | OS 객체 참조 |

- `SWS_Rte_07843`: 같은 RTEEvent instance를 여러 task mapping이 참조하면 reject.
- direct function call이어도 mapping container는 제공(`SWS_Rte_06798`, 8.5.1.2).

### 3.2 `RteOsInteraction` (8.5.2, p896~905)

| 하위 컨테이너 | 역할 |
|---|---|
| `RteUsedOsActivation` | task/entity 활성화 속성(OsAlarm/OsSchTbl/OsTask 참조, expected activation offset/tick) |
| `RteModeToScheduleTableMapping` | mode ↔ OS ScheduleTable 매핑 (`RteModeSchtblMapSwc`/`RteModeSchtblMapBsw`) |
| `RteSyncPoint` | 같은 event source지만 다른 코어/파티션 task로 매핑된 경우 cross-core 동기화 지점 |
| `RteOsTaskChain` | task chain (predecessor/successor OsTask) — `SWS_Rte_04558`, `04559` |

### 3.3 `RteExclusiveAreaImplementation` (8.5.3, p905~907)

| 파라미터 | 의미 |
|---|---|
| `RteExclusiveAreaRef` | 대상 ExclusiveArea (SWC InternalBehavior) |
| `RteSoftwareComponentInstanceRef` | 대상 SWC instance |
| `RteExclusiveAreaImplMechanism` | `ALL_INTERRUPT_BLOCKING` / `OS_INTERRUPT_BLOCKING` / `OS_RESOURCE` / `OS_SPINLOCK` / `NONE` / `RTE_PLUGIN` |
| `RteExclusiveAreaOsResourceRef` / `RteExclusiveAreaOsSpinlockRef` | OS 객체 참조 |
| `RteExclusiveAreaResponsibleRipsPluginRef` | RIPS 플러그인 참조 |

- `SWS_Rte_CONSTR_03510`: **이 컨테이너에서는 `OS_SPINLOCK` 사용 금지**.
- 메커니즘 상세: [`S4_Communication_DataConsistency.md`](S4_Communication_DataConsistency.md) §3

### 3.4 기타 instance 설정

| 컨테이너 | 역할 |
|---|---|
| `RteNvRamAllocation` (8.5.4, p908~912) | NvBlock SWC의 NVRAM block 할당/RAM 배치 |
| `RteExternalTriggerConfig` / `RteInternalTriggerConfig` (8.5.5, p913~916) | SWC trigger source queue 길이(`RteTriggerSourceQueueLength`) 등 |
| `RteModeMachineInstanceConfig` (8.5.6, p917~919) | mode machine instance 설정 (initial mode, ack, disabling 관련 등) |
| `RteSyncPoint` | cross-core synchronization point |

---

## 4. SWC Type 설정 (8.6)

- `RteSwComponentType` (p920~921): component type 단위 설정. `RteComponentTypeRef`로 SWC type 연결.
- `RteComponentTypeCalibration` (8.6.2, p922~924): component type 수준 calibration 설정.
- (8.6.1) `Selection of Software-Component Implementation`: object-code 구현 변형 선택.

---

## 5. Implicit Communication (8.7)

- `RteImplicitCommunication` (p925~927): implicit buffer / **coherency group** 설정.
- implicit S/R read/write, preemption area buffer, coherency 여부 등에 영향.

---

## 6. BSW Scheduler 설정 (8.9)

| 컨테이너 | 주요 내용 |
|---|---|
| **`RteBswGeneral`** (8.9.1, p929~930) | SchM 일반 파라미터 |
| **`RteBswModuleInstance`** (8.9.2, p930~960) | ECU에 배치된 BSW module instance. `RteBswModuleInstanceRef` 등 |
| ├ `RteBswExclusiveAreaImpl` | BSW EA → `RteExclusiveAreaImplMechanism`, OsResource/Spinlock 참조 |
| ├ `RteBswEventToTaskMapping` | BswEvent → OsTask, RtePositionInTask, RteUsedOsEventRef, activation offset 등 (BswEvent mapping) |
| ├ `RteBswRequiredTriggerConnection` | releasedTrigger ↔ requiredTrigger 연결 |
| ├ `RteBswExternalTriggerConfig` / `RteBswInternalTriggerConfig` | `RteBswTriggerSourceQueueLength` 등 queue 설정 |
| ├ `RteBswRequiredModeGroupConnection` | BSW mode group 연결 |
| ├ `RteBswRequiredClientServerConnection` | BSW module instance의 C/S 연결 |
| ├ `RteBswRequiredSenderReceiverConnection` | BSW module instance의 S/R 연결 |
| └ `RteBswModeMachineInstanceConfig` | BSW mode machine instance 설정 |

- BswEvent도 `RtePositionInTask`로 같은 task 내 실행 순서를 정한다 (`SWS_Rte_07517`).
- BswEvent-mapped task 나열: `SWS_Rte_07516`.

---

## 7. 동기화 · 초기화 · Task chain (8.10~8.12)

| 컨테이너 | 역할 |
|---|---|
| **`RteSyncPoint`** (8.10, p959~960) | **cross-core synchronization**. 같은 event source로 trigger됐지만 다른 코어/파티션의 task에 매핑된 경우, 정해진 sync point에 도달해야 실행이 계속된다. predecessor/successor sync point ref로 sync 전/후 실행을 지정 |
| **`RteInitializationBehavior`** (8.11, p961~962) | `RteSectionInitializationPolicy` 집합 + `RteInitializationStrategy`(`AT_DATA_DECLARATION`, `AT_DATA_DECLARATION_AND_PARTITION_RESTART`, `AT_RTE_START_AND_PARTITION_RESTART`, `NONE`). 모든 section policy가 strategy로 매핑 안 되면 reject (`SWS_Rte_07075`) |
| **`RteInitializationRunnableBatch`** (8.11, p963~964) | `Rte_Init_<shortName>` 함수를 만드는 컨테이너. RTEEvent는 **initialMode onEntry `SwcModeSwitchEvent` 또는 `InitEvent`**만 매핑 가능(`CONSTR_09063`), **한 partition의 RTEEvent만**(`CONSTR_09064`). `RtePositionInTask` 순서로 invoke (`06751`) |
| **`RteOsTaskChain`** (8.12, p964~965) | task chain(`ChainTask`): `RtePredecessorOsTaskRef`, `RteSuccessorOsTaskRef` |

- 초기화 전략 상세: [`S5_ModeTrigger_Lifecycle.md`](S5_ModeTrigger_Lifecycle.md) §4

---

## 8. Distributed Shared Mode Queue · RIPS (8.13~8.14)

- **`RteDistributedSharedModeQueue`** (8.13, p965~967): 여러 mode machine instance의 **mode 전환 순서(FIFO)** 를 보장하는 queue. (4.4.11) — 전환 중인 mode machine instance는 한 번에 하나. OsTask들은 exclusive하게 배정(`CONSTR_09102`).
- **`RteRips`** (8.14, p968~976): RTE Implementation Plug-In 설정.
  - `RteRipsPluginProps`, `RteRipsPluginFillFlushRoutineFnc`, `RteRipsInvocationHandlerFnc`.
  - 컨테이너가 없으면 RIPS 전체 비활성. (선택 기능, Ch7 참조)

---

## 9. 체크 질문

1. `RteGeneration`과 instance 컨테이너의 역할 차이는?
2. `RteGenerationMode`의 두 값은? (`COMPATIBILITY_MODE`, `VENDOR_MODE`)
3. `RteEventToTaskMapping`의 주요 파라미터 5가지는?
4. `RteExclusiveAreaImplementation`에서 `OS_SPINLOCK`이 금지되는 근거는?
5. `RteOsTaskChain`과 `RteSyncPoint`의 차이는?
6. `RteInitializationRunnableBatch`에 매핑 가능한 RTEEvent는?
7. `RteInitializationStrategy` 4종은?
8. `RteBswEventToTaskMapping`과 `RteEventToTaskMapping`의 차이는?
9. PreBuild는 `RteGeneration`이 아니라 어디서 설정하나? (`EcucVariationResolver`/PredefinedVariant)
10. PostBuild variant 설정 컨테이너와 variant 이름 결정 방법은?
11. `RteDistributedSharedModeQueue`의 목적은?
12. `strictConfigurationCheck`의 의미는?

---

## 10. 연결 문서

- 생성: [`S2_Generation_Contract_Generation.md`](S2_Generation_Contract_Generation.md)
- 스케줄링: [`S3_Scheduling_Runnable_RTEEvent_Task.md`](S3_Scheduling_Runnable_RTEEvent_Task.md)
- API: [`S6_API_RTE_API_Reference.md`](S6_API_RTE_API_Reference.md) · [`S6_API_SchM_API_Reference.md`](S6_API_SchM_API_Reference.md)
- Lifecycle: [`S5_ModeTrigger_Lifecycle.md`](S5_ModeTrigger_Lifecycle.md)
- RTE Spec 요약: [`../03_RTE_Spec/README.md`](../03_RTE_Spec/README.md) §10
