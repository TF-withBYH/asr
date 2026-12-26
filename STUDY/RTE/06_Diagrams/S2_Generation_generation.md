# S2 — RTE 생성 과정 (Contract / Generation)

> 근거: SWS RTE Ch3 (p79~97), Ch8 (p861~976)
> 관련 노트: [`../05_Notes/S2_Generation_Contract_Generation.md`](../05_Notes/S2_Generation_Contract_Generation.md) · [`../05_Notes/S6_API_Configuration_Containers.md`](../05_Notes/S6_API_Configuration_Containers.md)

---

## 1. 전체 흐름

```mermaid
flowchart LR
    SYS["System Configuration<br/>(VFB view)"] --> EXTRACT["ECU Extract"]
    EXTRACT --> ECUC["ECU Configuration"]
    SWC["SWC Description<br/>(ports, runnables, events)"] --> CONTRACT["Contract Phase"]
    CONTRACT --> HDR["Rte_&lt;SWC&gt;.h<br/>(application header)"]
    ECUC --> GEN["Generation Phase"]
    HDR --> GEN
    GEN --> CODE["Rte.c / Rte.h / SchM.c / SchM.h<br/>task body / Ioc config"]
    CODE --> BUILD["compile + link"]
```

---

## 2. Contract phase vs Generation phase

| 구분 | Contract | Generation |
|---|---|---|
| 목적 | SWC와 RTE의 **계약** 정의 | ECU 전체 RTE 구현 생성 |
| 입력 | SWC type, port/interface | ECU config, system description, SWC internal behavior |
| 출력 | `Rte_<SWC>.h` | RTE code, SchM, task body, IOC config |
| 시점 | SWC 개발/배포 전 | ECU 통합 시 |
| 반복 | SWC type 변경 시 | ECU config 변경 시 |

> Contract phase 덕분에 source-code SWC와 object-code SWC가 같은 header를 사용할 수 있다.

---

## 3. Task body 생성

```mermaid
sequenceDiagram
    autonumber
    participant CFG as ECU Config
    participant GEN as RTE Generator
    participant OS as OS Task
    participant R1 as Runnable1
    participant R2 as Runnable2

    CFG->>GEN: RteEventToTaskMapping
    GEN->>GEN: generate task body
    OS->>OS: Task activation (alarm/event)
    OS->>R1: call entry point
    R1->>R1: execute
    OS->>R2: call entry point
    R2->>R2: execute
```

- RTE generator는 **task를 만들지 않는다.**
- task body만 생성하고, OS task는 integrator가 설정한다.
- `RtePositionInTask`로 같은 task 내 runnable 순서를 정한다.
- `RteOsTaskChains`가 있으면 `ChainTask()`를 생성한다.
- task body는 memory mapping section으로 감싼다.

---

## 4. 주요 설정 컨테이너

| 컨테이너 | 역할 |
|---|---|
| `RteGeneration` | generation parameter |
| `RteSwComponentInstance` | ECU에 배치된 SWC instance |
| `RteEventToTaskMapping` | event → task, position, OS event |
| `RteOsInteraction` | OS activation, schedule table, task chain |
| `RteImplicitCommunication` | implicit buffer/coherency |
| `RteExclusiveAreaImplementation` | exclusive area 구현 |
| `RteInitializationRunnableBatch` | init runnable 묶음 |
| `RtePostBuildVariantConfiguration` | post-build variant |
| `RteBswGeneral` / `RteBswModuleInstance` | BSW Scheduler |
| `RteModeToScheduleTableMapping` | mode → schedule table |
| `RteExternalTriggerConfig` / `RteInternalTriggerConfig` | trigger |
| `RteRips` | RTE Implementation Plug-In |

---

## 5. PreBuild vs PostBuild

| 구분 | PreBuild | PostBuild |
|---|---|---|
| variant 결정 | generation 시 | link/런타임 |
| 코드 크기 | 최적화 유리 | variant set 필요 |
| 설정 | 단일 | `RtePostBuildVariantConfiguration` |
| 사용 | 일반 | variant가 많은 ECU |

> PostBuild variant는 RTE 설정에서 지원되지만, 구현/툴에 따라 제약이 있다.
