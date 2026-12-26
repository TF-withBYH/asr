# RTE 생성 과정 — Contract Phase · Generation Phase · Pre/PostBuild

> 근거: SWS RTE **3** (p79~97), **5.3** (p475~522), **5.2.6** (p458~470), **8** (p861~976)
> 관련: [`S1_Core_VFB_RTE_Role.md`](S1_Core_VFB_RTE_Role.md) · [`S6_API_Configuration_Containers.md`](S6_API_Configuration_Containers.md) · [`S6_API_RTE_API_Reference.md`](S6_API_RTE_API_Reference.md) · [`../06_Diagrams/S2_Generation_generation.md`](../06_Diagrams/S2_Generation_generation.md)

---

## 0. 한 줄 요약

> **Contract phase는 SWC description만으로 `Rte_<SWC>.h`(계약 헤더)를 만드는 단계**, **Generation phase는 ECU 전체 구성(ECU config + system description + SWC behavior)으로 ECU별 RTE 코드 1개(+SchM + IOC config)를 만드는 단계**다.
> 생성은 **결정적(deterministic)** — 같은 입력이면 같은 출력 (`SWS_Rte_02514`, `SRS_Rte_00065`).

---

## 1. 전체 방법론 흐름

```mermaid
flowchart LR
    VFB["VFB view<br/>(Composition, connector)"] --> SYS["System Configuration"]
    SYS --> EXT["ECU Extract"]
    EXT --> ECUC["ECU Configuration Values"]
    SWC["SWC Type + Internal Behavior"] --> CONTRACT["Contract Phase"]
    CONTRACT --> HDR["Rte_<SWC>.h"]
    ECUC --> GEN["Generation Phase"]
    HDR --> GEN
    GEN --> CODE["Rte.c / Rte.h / Rte_Main.h / Rte_Cfg.h / Rte_Type.h<br/>SchM / task body / IOC config / Rte_PBcfg"]
    CODE --> COMPILE["compile + link"]
    COMPILE --> EXE["ECU Executable"]
```

- "Configure System"에서 SWC prototype/atomic SWC를 ECU에 매핑하고, 통신 matrix를 만든다.
- System Configuration Description은 **ECU별로 split(= ECU Extract)** 되고, 내부 계층은 **flatten**되어 prototype이 실제 instance가 된다.
- ECU Configuration editor들이 반복적으로 설정을 맞춘 뒤 RTE Generator가 코드를 생성한다.

---

## 2. RTE Generator의 7가지 역할 (3장 도입부)

| 역할 | 목적 | 대표 출력 |
|---|---|---|
| **RTE Contract Phase** | SWC 개발용 API 헤더 생성 | `Rte_<SWC>.h` |
| **BSW Scheduler Contract Phase** | BSW 개발용 interlink 헤더 생성 | `SchM_<bsnp>.h` 계열 (Module Interlink Header/Types) |
| **PreBuild Data Set Contract Phase** | PreCompileTime 가변성용 condition 값 매크로 생성 | `Rte_Cfg.h` |
| **BSW Scheduler Generation Phase** | SWC 없이 BSW만 빌드할 때 SchM만 생성 | SchM 코드/API |
| **RTE Generation Phase** | ECU 전체 RTE + SchM 생성 | `Rte.c` 등 + SchM + IOC config |
| **PreBuild Data Set Generation Phase** | PreBuild variant용 condition 값 매크로 생성 | `Rte_Cfg.h` |
| **PostBuild Data Set Generation Phase** | PostBuild variant set 생성 | `Rte_PBcfg.c` |

---

## 3. 입력 산출물 (SWC가 납품할 때)

SWC type/구현이 완료되면 다음이 함께 전달된다 (3.1.1).

1. **SW-Component Type Description** (ports, interfaces, data types)
2. **SW-Component Internal Behavior Description** (runnables, RTEEvents, variable access)
3. **SW-Component Implementation** (source 또는 compiled object)
4. **SW-Component Implementation Description** (object file 분석으로 얻은 ROM/RAM 사용량 등)

추가로 RTE generation 입력:
- **ECU Extract of System Configuration** (배치·연결·signal)
- **ECU Configuration Values** (Rte 컨테이너들 — Ch8)
- **Timing Extensions** (실행 순서 제약 등; 3.3)
- 각 BSW module description / ECU resource description

---

## 4. Contract Phase (3.1)

### 4.1 RTE Contract Phase (3.1.1)

- 입력: **Software Component Internal Behavior Description (API generation)** + Software Component Type Description. (Type의 Port/Interface + Internal Behavior의 Runnable/RTEEvent)
- 출력: **Component API = Application Header File** (`Rte_<SWC>.h`).
- SWC 개발자는 이 헤더로 source를 작성하므로, 통신이 나중에 local이 될지 network가 될지 몰라도 된다.
- SWC description이 바뀌면 **header를 재생성**해야 한다 (반복 개발).
- SWC compile 후 object file을 분석해 **Implementation Description**(ROM/RAM·calibration 정보)을 채운다.
- **object-code SWC**: Contract phase 이후에 compile되므로 application header는 §5.4.1/§5.5.2 형태를 따른다.
- **source-code SWC**: Generation phase까지 끝난 뒤 compile되므로, instance/deployment 정보를 반영한 **최적화된 header**가 생성된다.
- `PreCompileTime` 가변성을 구현했다면 compile 전에 **PreBuild Data Set Contract Phase**가 추가로 필요하다.

### 4.2 Basic Software Scheduler Contract Phase (3.1.2)

- 입력: BswModuleDescription, BswInternalBehavior, BswModuleImplementation
- 출력: **Module Interlink Header** (6.3.2) + **Module Interlink Types Header** (6.3.1) — 해당 BSW module instance용 SchM API 정의/선언.

### 4.3 PreBuild Data Set Contract Phase (3.2)

- `PredefinedVariants`의 `SwSystemconstValues`로부터 **Condition Value Macros**를 생성해 **`Rte_Cfg.h`**에 넣는다.
- PreCompileTime 가변성은 전처리기(`#if`)로 해석되므로 이 매크로가 compile에 필요하다.

---

## 5. Generation Phase (3.4)

### 5.1 BSW Scheduler Generation Phase (3.4.1)

- SWC가 하나도 없는 **BSW 단독 빌드**용. SchM만 생성한다.
- `SWS_Rte_07569`: RTE 기능(application header, runnable call, RTE mode machine 등) **없이** SchM API/scheduling 코드만 생성.
- `SWS_Rte_07585`: 입력에 SWC 관련 정보가 있으면 **reject**.
- SchM도 BswModuleDescription(`SWS_Rte_06725`)과 MC-Support 설명(`SWS_Rte_06726`)을 생성한다.

### 5.2 RTE Generation Phase (3.4.2)

ECU 설정이 끝나면 다른 BSW 모듈과 **병렬로** 생성 가능하다. 이 단계에서 SchM도 함께 생성된다.

| 요구사항 | 내용 |
|---|---|
| `SWS_Rte_05086` | 생성된 RTE 속성을 담는 **BswModuleDescription** 생성 |
| `SWS_Rte_05087` | **MC-Support** description 생성 |
| `SWS_Rte_05147` | IOC 사용 시 **Ioc configuration** 생성 |
| `SWS_Rte_08400` | IOC용 internal ImplementationDataTypes를 `Rte_Type.h`에 생성 |
| `SWS_Rte_08305` | ICS 카테고리 XML content는 무시 |
| `SWS_Rte_02514` | 동일 입력 → 동일 API/코드 (deterministic) |
| `SWS_Rte_05000` | RTE는 **ECU instance별**로 설정·생성 |

### 5.3 생성되는 산출물(파일) 지도 (5.3)

| 파일 | 성격 | 내용/비고 |
|---|---|---|
| `Rte.h` | 고정 헤더 | ECU 비의존 RTE 정의. `Std_Types.h` 포함 |
| `Rte.c` | 생성 C | 모든 코어가 공유하는 RTE 본체 |
| `Rte_Partition_<PartitionName>.c` | 생성 C | 멀티파티션의 코어별 RTE 코드 조각 |
| `Rte_Main.h` | Lifecycle header | `Rte_Start`/`Rte_Stop`/partition APIs 선언 |
| `Rte_<SWC>.h` | **Application header** | SWC별 API/데이터 구조. 메모리 객체 생성 금지. `Rte_<SWC>_Type.h` 포함 |
| `Rte_<SWC>_Type.h` | Application types | SWC-local enum/range 이름 공간 |
| `Rte_Type.h` | RTE types | ImplementationDataType typedef/구조체/배열/포인터 등 |
| `Rte_DataHandleType.h` | Data handle types | data element handle type(without/with/extended status) |
| `Rte_Cfg.h` | Configuration header | VFB trace switch, condition value macros, 사용자 정의 |
| `Rte_Hook.h` | VFB tracing | trace hook prototype |
| `Rte_Cbk.h` | Callback header | COM/LdCom/NvM callback prototype |
| `Rte_PBcfg.h/.c` | Post-build variant | `SchM_ConfigType` 선언 / variant 초기화 |
| `Rte_MemMap.h` | Memory mapping | RTE 메모리 객체 매핑 (AUTOSAR MemMap 메커니즘) |
| `SchM_<bsnp>.h/.c` | SchM | BSW Scheduler API + 본문 (RTE generator가 생성) |

- 모든 RTE 파일은 `Rte.h`/`Rte.c`를 제외하고 **`Rte_` prefix**를 붙인다 (`SWS_Rte_07139`).
- Application header에는 **`RTE_APPLICATION_HEADER_FILE` 재포함 방지 가드**, `RTE_RUNNABLEAPI_<rn>`로 **runnable 단위 API 제한**(compile-time 오용 차단)이 있다 (`SWS_Rte_01006`, `SWS_Rte_02751`).
- 유실/RTE 버전 확인용 매크로 등은 5.3.8/5.3.9 참조.

### 5.4 BswModuleDescription 생성 (3.4.3)

- `BswModuleDescription`(p92~94): `BswModuleEntry`(RTE가 제공하는 standard interface), `BswModuleDependency`(callback/다른 모듈 호출), `BswInternalBehavior`(lifecycle/BSW-callable entity), `BswImplementation`(vendor, version, programming language, dependency artifact) 등을 생성한다.

### 5.5 다른 BSW 모듈과의 설정 일관성 (3.7)

- RTE 설정은 COM/OS 등 다른 모듈 설정값을 참조한다. AUTOSAR는 동기화 방법을 표준화하지 않는다 → 입력이 서로 맞다는 가정.
- `SWS_Rte_05149`: RTE 설정 입력 오류는 **invalid configuration**으로 간주.
- `SWS_Rte_05150`: `strictConfigurationCheck = true`이면 RTE Generator는 **입력 설정을 생성/수정하지 않는다**. false이면 경고 후 다른 모듈 설정을 보정할 수 있다.

---

## 6. PreBuild · PostBuild 변형 (3.5, 3.6)

| 구분 | PreBuild (3.5) | PostBuild (3.6) |
|---|---|---|
| 결정 시점 | generation(compile 전) | link 이후, **startup/runtime** |
| 기반 | `PredefinedVariant` + `SwSystemconst` (EcuC `EcucVariationResolver`) | `RtePostBuildVariantConfiguration` + `PostBuildVariantCriterion` |
| 산출물 | **Condition Value Macros** → `Rte_Cfg.h` | **`Rte_PBcfg.c`** (variant set), `Rte_PBcfg.h`는 generation phase에 생성 |
| 검증 | `SWS_Rte_06610`: resolved pre-build variant 상호 정합성(메타모델 위반 시 reject) | `SWS_Rte_06611`: DET 활성 시 **초기화 시점에** variant 정합성 검증, 위반 시 DET report. `Rte_Start`/`SchM_Init`에 variant config 포인터 전달 |

- PostBuild 추가 규칙:
  - `SWS_Rte_06612`: `Rte_PBcfg.c` = PredefinedVariant 정의 집합 (subsystem/system configuration별).
  - `SWS_Rte_06613`: 같은 `RtePostBuildVariantConfiguration`에서 서로 다른 PredefinedVariant가 **같은 criterion에 다른 값**을 주면 reject.
  - `SWS_Rte_06814`: PostBuild variant용 `ParameterDataPrototype` instance가 여러 개면 **정확히 하나만 선택**돼야 한다.
  - 한 RTE에 **활성 PostBuild variant는 하나뿐**이며, 그 포인터가 `SchM_Init`에 전달된다.
- 구현/툴마다 제약이 있을 수 있다(치트시트에도 명시).

---

## 7. 설정 컨테이너와의 대응 (6·8장 요약)

- Generation parameter는 **`RteGeneration`** (pre-compile time 고정): `RteGenerationMode`(`COMPATIBILITY_MODE`/`VENDOR_MODE`), `RteOptimizationMode`(`RUNTIME`/`MEMORY`), `RteMeasurementSupport`, `RteCalibrationSupport`, `RteVfbTraceEnabled`, `RteDevErrorDetect`, `RteInExclusiveAreaCheckEnabled`, `RteValueRangeCheckEnabled`, `RteBypassSupport`, `RteToolChainSignificantCharacters` 등.
- 실행/매핑 관련은 **instance·instance-type 컨테이너**(`RteEventToTaskMapping`, `RteOsInteraction`, `RteExclusiveAreaImplementation`, `RteInitializationRunnableBatch` 등)로 들어간다.
- 전체 목록·파라미터: [`S6_API_Configuration_Containers.md`](S6_API_Configuration_Containers.md)

---

## 8. 체크 질문

1. Contract phase와 Generation phase의 입력/출력은 각각 무엇인가?
2. BSW Scheduler Contract Phase가 만드는 두 헤더는?
3. `Rte_Cfg.h`가 Contract phase(PreBuild Data Set)와 Generation phase 양쪽에서 나오는 이유는?
4. object-code SWC와 source-code SWC가 같은 `Rte_<SWC>.h`를 쓸 수 있는 이유는?
5. RTE Generator의 7가지 역할은?
6. `strictConfigurationCheck`가 true일 때 RTE Generator의 동작은?
7. PostBuild variant는 언제 활성 variant가 결정되고, 정합성 검증은 언제 하나?
8. BSW 단독 빌드(SchM Generation Phase)에서 SWC 관련 입력이 들어오면?
9. deterministic generation 요구사항 ID는? (`SWS_Rte_02514`)
10. `Rte_Type.h`와 `Rte_<SWC>_Type.h`의 차이는?

---

## 9. 연결 문서

- 개요: [`S1_Core_VFB_RTE_Role.md`](S1_Core_VFB_RTE_Role.md)
- API/헤더: [`S6_API_RTE_API_Reference.md`](S6_API_RTE_API_Reference.md)
- 설정: [`S6_API_Configuration_Containers.md`](S6_API_Configuration_Containers.md)
- 다이어그램: [`../06_Diagrams/S2_Generation_generation.md`](../06_Diagrams/S2_Generation_generation.md)
- 로드맵: [`../00_ROADMAP.md`](../00_ROADMAP.md) Stage 2
