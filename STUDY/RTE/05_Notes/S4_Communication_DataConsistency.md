# 데이터 일관성과 경계 통신 — ExclusiveArea · IRV · PIM · IOC · Transformer

> 근거: SWS RTE **4.2.5** (p156~168), **4.3.3** (p300~301), **4.3.4** (p301~307), **4.10** (p429~440), **8.5.3** (p905~907)
> 관련: [`S4_Communication_SenderReceiver.md`](S4_Communication_SenderReceiver.md) · [`S4_Communication_ClientServer.md`](S4_Communication_ClientServer.md) · [`Sx_연계_OS_RTE_Interaction.md`](Sx_연계_OS_RTE_Interaction.md) · [`../../OS/05_Notes/Sx_연계_ExclusiveArea_SchM.md`](../../OS/05_Notes/Sx_연계_ExclusiveArea_SchM.md)

---

## 0. 한 줄 요약

> SWC 내부(같은 instance의 runnable 사이)·SWC 간 데이터 일관성은 **ExclusiveArea**(critical section), **InterRunnableVariable(IRV)**, **implicit buffer/coherency**으로 해결하고,
> **partition/코어 경계**는 OS **IOC**에 위임하며, **네트워크 표현 변환**은 **Transformer**가 담당한다.
> "어떤 메커니즘을 쓸지"는 integrator가 ECU config로 정한다 (`RteExclusiveAreaImplMechanism`).

---

## 1. 통신 범위별 일관성 메커니즘 (4.2.5.2)

| 범위 | 메커니즘 | 근거 |
|---|---|---|
| **하나의 atomic SWC 내부** (runnable 사이) | **ExclusiveArea** 또는 **InterRunnableVariable(IRV)** 로만 지정해야 한다 | 4.2.5.2 |
| **intra-partition, SWC 간** | implicit/explicit data exchange, RTE 공유 RAM buffer | 4.2.5.2 |
| **inter-partition / inter-core** | OS **IOC** (RTE가 OS에 위임) | 4.3.4 |
| **inter-ECU** | COM/LdCom + Transformer, connectionless | 4.3.1, 4.3.2.6, 4.10 |
| **BSW 내부** | BSW 전용 ExclusiveArea → **SchM_Enter/Exit** | 4.2.5.5 |

> "RTE가 항상 무거운 lock을 거는 것"이 아니다. RTE는 SWC description의 표시(ExclusiveArea, IRV, implicit access)를 보고 **필요한 곳에만** 일관성 메커니즘을 적용한다.

---

## 2. 일관성 보장 수단 개요 (4.2.5.4)

SWS RTE 4.2.5.4는 구현 가능한 메커니즘을 나열한다(구현 세부는 RTE supplier 재량):

- **Sequential scheduling strategy**: task 우선순위/preemption 구조로 동시 접근 자체를 막는다.
- **Task blocking / interrupt blocking / resource / spinlock** 등 OS primitive.
- **Copy strategy**: implicit S/R read/write, implicit IRV에서 데이터를 buffer에 복사해 runnable 실행 중 불변성 유지.
- **Redirecting**: 같은 실행 문맥에서 이전/이후 접근을 copy로 돌린다.

| 메커니즘 | 주로 쓰이는 곳 |
|---|---|
| Copy / redirect | **implicit S/R** (dataReadAccess/dataWriteAccess), **implicit IRV** |
| ExclusiveArea | 같은 SWC instance 내 runnable 간 임의 code 구간 보호, BSW 내부 |
| Coherency group | 여러 data element를 **같은 시점 값**으로 묶어 읽고 쓰기 (`RteImplicitCommunication` 설정) |

---

## 3. ExclusiveArea (4.2.5.5)

### 3.1 개념

- ExclusiveArea는 **OS 객체가 아니라 SWC/BSW가 선언하는 "보호 구간" 추상화**다.
- 같은 ExclusiveArea를 쓰는 접근끼리 RTE가 **데이터 일관성을 보장**한다 (`SWS_Rte_03500` 등).
- Runnable은:
  - **`runsInsideExclusiveArea`**: runnable 전체(또는 지정 구간)가 EA 안에서 실행 → RTE가 자동 enter/exit.
  - **`canEnterExclusiveArea`**: 코드에서 `Rte_Enter()`/`Rte_Exit()`를 직접 호출.
- EA 안에서 **WaitPoint 사용 금지** — OSEK resource를 잡은 상태에서 OS event 대기 불가. `runsInsideExclusiveArea`는 generator가 검사 못 하므로 SWC 작성자 책임.
- **같은 SWC instance 안**에서만 의미가 있다(instance 간 공유가 필요하면 별도 SWC/service 설계).
- BSW용 EA는 SchM이 제공: `SchM_Enter()/SchM_Exit()`. BswSchedulableEntity의 `runsInsideExclusiveArea`는 제한(`SWS_Rte_07524`, WaitPoint 있으면 설정 거부 `SWS_Rte_07005`).

### 3.2 `RteExclusiveAreaImplMechanism` (8.5.3 / 4.2.5.5.1)

Integrator가 **SWC instance별 EA마다** 구현 메커니즘을 선택한다(→ API별 구현이 다를 수 있음).

| 값 | 실제 OS 동작 | 보호 범위 / 비고 | 스펙 |
|---|---|---|---|
| `ALL_INTERRUPT_BLOCKING` | `SuspendAllInterrupts` / `ResumeAllInterrupts` | 같은 코어 **모든 인터럽트(Cat1 포함)** 차단. 짧은 구간용. 타이밍 영향 큼 | `SWS_Rte_03504` |
| `OS_INTERRUPT_BLOCKING` | `SuspendOSInterrupts` / `ResumeOSInterrupts` | **Cat2 ISR만** 차단(Cat1은 못 막음) | `SWS_Rte_05164` |
| `OS_RESOURCE` | `GetResource` / `ReleaseResource` | OSEK PCP 기반, 같은 코어 Task/Cat2 ISR 간. busy-wait 없음. Cat1 ISR에선 호출 불가 | `SWS_Rte_03595` |
| `OS_SPINLOCK` | `GetSpinlock` / `ReleaseSpinlock` | **코어 간** 상호배제(busy-wait) | `SWS_Rte_08419` |
| `NONE` | 기능상 빈 구현 | 동시 접근 가능성이 없을 때(예: sequential scheduling) | `SWS_Rte_03999` |
| `RTE_PLUGIN` | RIPS 플러그인 | 고급/벤더 확장 (7.3.5) | - |

- `OS_RESOURCE` → `RteExclusiveAreaOsResourceRef`, `OS_SPINLOCK` → `RteExclusiveAreaOsSpinlockRef`로 OS 객체 참조.
- `SWS_Rte_CONSTR_03510`: **`RteExclusiveAreaImplementation` 컨테이너에서는 `OS_SPINLOCK` 사용 금지** (spinlock은 BSW/별도 컨텍스트 의미가 다름).
- **EA 설정 컨테이너**: `RteExclusiveAreaImplementation` — SWC instance ref, EA ref, mechanism, OsResource ref, Rips plugin ref 등 (`RteSwComponentInstance` 하위).
- OS 관점 상세: [`../../OS/05_Notes/Sx_연계_ExclusiveArea_SchM.md`](../../OS/05_Notes/Sx_연계_ExclusiveArea_SchM.md)

---

## 4. InterRunnableVariable (IRV) (4.2.5.6, 4.3.3.1)

- AtomicSwComponent(NvBlock 제외)가 **자기 runnable들만** 접근하는 변수를 예약한다. 다른 SWC에서 접근 불가.
- 2가지 행동(behavior):
  - **`implicitInterRunnableVariable`**: implicit S/R(read/write)과 같은 의미. **copy/redirect**로 일관성 보장 (`SWS_Rte_03517`).
    - runnable 실행 중 read 값은 그 runnable의 write로만 변한다 (`SWS_Rte_03582`).
    - 여러 번 write하면 **runnable 종료 시 마지막 값 하나만** 다른 runnable에 보인다 (`SWS_Rte_03583`).
    - runnable 안에서 write한 값은 **같은 runnable 안의 다음 read에는 즉시 반영** (`SWS_Rte_03584`).
    - 모든 category에서 사용 가능, category 2는 runnable이 종료될 때만 보장.
    - API: `Rte_IrvIRead`, `Rte_IrvIWrite`, `Rte_IrvIWriteRef` (5.6.23~25)
  - **`explicitInterRunnableVariable`**: explicit S/R과 같은 의미. **동시 접근 차단**으로 일관성 보장 (`SWS_Rte_03519`).
    - API: `Rte_IrvRead`, `Rte_IrvWrite` (5.6.26~27)
- RTE generator가 implicit/explicit을 **임의로 선택할 수 없다** (`SWS_Rte_03580`) — SWC 설계 시점에 정해져야 한다(설계자가 read 일관성에 의존할 수 있으므로).
- 위버 구조: [`../03_RTE_Spec/README.md`](../03_RTE_Spec/README.md) §5.1/§9.1 · [`../99_Cheatsheet/README.md`](../99_Cheatsheet/README.md)

---

## 5. PerInstanceMemory(PIM) · 다른 메모리 API와의 구분

| API | 대상 | 일관성/용도 |
|---|---|---|
| `Rte_Pim_<name>()` | SWC **instance별** private memory | instance state. multiple instantiation에서 code 공유 + instance별 상태 |
| `Rte_CData_<name>()` | Calibration Data (상수) | calibration |
| `Rte_Prm_<p>_<o>()` | Parameter (per-instance parameter) | calibration/measurement |
| `Rte_IrvRead/Write` | 같은 SWC instance의 runnable 간 공유 변수 | EA 없이 데이터 공유 |
| implicit buffer | S/R dataWriteAccess/dataReadAccess | provider/receiver 간 자동 buffer |

- PIM은 **instance당 하나**의 영구 메모리. IRV는 **instance 내부 runnable 간** 변수.
- PIM/IRV는 다중 instance 코드 공유를 위한 수단이며, instance handle(`Rte_Instance`)로 구분된다.

---

## 6. Coherency Group / Implicit Communication 설정

- **Coherency group**(`RteImplicitCommunication`): 여러 data element를 **같은 시점의 값**으로 읽고 쓸 수 있게 묶는다.
- implicit communication은 task/preemption area 단위 buffer로 구현된다(상세: [`S4_Communication_SenderReceiver.md`](S4_Communication_SenderReceiver.md) §1).
- 설정 컨테이너: `RteImplicitCommunication` (8.7, p925~927) — implicit buffer/coherency group에 영향.

---

## 7. Inter-Partition / Inter-Core 통신 (4.3.4)

- partition 간 통신은 **inter-ECU처럼 connectionless** semantic이며, OS의 **IOC**를 사용한다.
- IOC는 RTE의 통신 요구를 위해 설계된 **data-oriented** OS 기능이다.
- BSW 모듈 간 통신 중 IOC로 부족한 S/R·C/S는 **BSW Scheduler** 메커니즘이 같은 패턴으로 제공하고, 내부적으로 IOC를 쓸 수 있다.
- 파티션의 OS 표현은 **OS-Application** (`OsAppEcucPartitionRef`). 상세는 OS 노트 참조: [`../../OS/01_Concept/S4_MultiCore_Core_and_Partition.md`](../../OS/01_Concept/S4_MultiCore_Core_and_Partition.md).

### 7.1 IOC 사용 규칙

- **inter-partition data communication using IOC** (4.3.4.1): RTE가 IOC communication object(`IocSend/IocReceive`)를 사용해 데이터를 넘긴다.
- **inter-partition data communication using BSW Scheduler** (4.3.4.2): BSW 모듈 간에는 SchM의 C/S·S/R 패턴 사용.
- **multi-core에서 Ld(Com)/Det 접근** (4.3.4.3): partition 바깥(trusted) BSW 서비스 접근은 trusted function 등으로 제한.

### 7.2 Trusted Partition / Trusted Function / Pointer 검증 (4.3.4.5~4.3.4.6)

- **Trusted Partition**: 같은 코어의 다른 partition OS object에 full access. BSW가 trusted partition에 있다고 가정하며, trusted partition은 **terminate/restart되지 않는다**고 가정.
- untrusted → trusted 호출은 OS **`CallTrustedFunction`** 로 구현. **untrusted↔untrusted, 다른 코어 사이에는 사용 불가.**
- `SWS_Rte_02761`: stop/restart 가능한 partitioned 시스템에서 untrusted partition의 Task가 다른 partition의 BSW/SWC를 **pure function이 아니면 direct call하지 않는다**. memory protection이 없어도 적용.
- **포인터 검증**: untrusted partition이 composite/OUT/IN reference 파라미터를 trusted partition으로 넘길 때 RTE가 **호출자 partition 소유 여부**를 검사한다 (`SWS_Rte_02752`, `02753`). 위반 시 `RTE_E_SEG_FAULT` 등.
- trusted function 실행 중 호출자 partition은 terminate/restart되지 않는다(다른 trusted partition이 원인이면 trusted function 반환 후 지연).
- 상세: [`../../OS/01_Concept/S3_Protection_Trusted_NonTrusted.md`](../../OS/01_Concept/S3_Protection_Trusted_NonTrusted.md) · [`../03_RTE_Spec/README.md`](../03_RTE_Spec/README.md) §8.2

### 7.3 Partition stop/restart (4.6.1.3)

- stop/restart 중 RTE는 해당 partition의 ExecutableEntity를 **활성화/시작/해제하지 않는다** (`SWS_Rte_07604`).
- `Rte_PartitionTerminated_<PID>`/`Rte_PartitionRestarting_<PID>`(ProtectionHook), `Rte_RestartPartition_<PID>`(RestartTask) API. 상세는 [`S5_ModeTrigger_Lifecycle.md`](S5_ModeTrigger_Lifecycle.md) §5.
- `SWS_Rte_07610`: restart 가능한 partition에 매핑된 SWC가 `handleTerminationAndRestart = canBeTerminatedAndRestarted`가 아니면 reject.

---

## 8. Transformer · Data Transformation (4.10)

### 8.1 위치와 종류

```mermaid
flowchart LR
    SWC["SWC data"] -->|"inter-ECU: transformer chain 1..255"| T1["T1"] --> T2["T2"] --> COM["COM/LdCom"]
    COM -->|"receiver: retransformer 역순"| RSWC["Receiver SWC"]
    SWC2["SWC data (intra-ECU)"] -->|"single transformer, unqueued only"| SWC3["다른 SWC/BSW"]
```

- **inter-ECU**: `DataTransformation` chain — **최대 255개** transformer (`SWS_Rte_08798`). sender는 chain **순서대로**, receiver는 retransformer를 **역순**으로 (`SWS_Rte_08799`, `SWS_Rte_08588`).
  - C/S: client는 IN/INOUT을 chain 순서로, server는 retransformer 역순; 응답은 server가 chain 순서, client가 역순 (`SWS_Rte_08589`~`08516`).
- **intra-ECU**: transformer 가능하지만 **unqueued S/R로 제한**, **chain 불가** (`SWS_Rte_08110`).
- 실행 시점:
  - explicit API: 해당 `Rte_Write`/`Rte_Send`/`Rte_Call`/`Rte_Trigger` 호출 안에서.
  - implicit: sender는 runnable 종료 후 ~ COM handover 사이, receiver는 COM 수신 후 ~ runnable 시작 전.
  - `dataReadAccess` role은 runnable 시작 전, `dataWriteAccess` role은 종료 후 (`SWS_Rte_08570`, `08571`, `08108`, `08109`).
- Buffer handling (4.10.3): in-place buffer, header space, fan-out 전 복사(`SWS_Rte_08537`), `needsOriginalData`면 원본 전달(`SWS_Rte_08550`).
- **COM Based Transformer** (4.10.6): 첫 transformer로 COM Based Transformer를 써서 serialize하고, 이후 transformer는 array에 추가, COM에는 array 기반 signal group API로 전달.

### 8.2 Error Handling (4.10.5)

| 구분 | RTE 동작 |
|---|---|
| **soft error** | warning. chain 계속 실행 (`SWS_Rte_08540`). SWC에는 **첫 soft error** 통지 (`SWS_Rte_08559`) |
| **hard error** + `executeDespiteDataUnavailability = false` | chain 즉시 중단 (`SWS_Rte_08541`), 호출 runnable에 오류 통지 |
| **hard error** + `executeDespiteDataUnavailability = true` | chain 계속 (`SWS_Rte_08424`) |
| server-side request transformer hard error | `OperationInvokedEvent`를 trigger하지 않음 (`SWS_Rte_07417`). `csErrorReaction = autonomous`면 자동 오류 응답 생성(`SWS_Rte_07419`~`07420`) |

- C/S error code 번역: `ClientServerApplicationErrorMapping`이 있으면 server error code를 **client interface error code로 번역**하고, 매핑 없는 error는 **`RTE_E_OK`** 로 번역한다 (`SWS_Rte_07925`, `07926`).
- 포트 API 옵션 `errorHandling = transformerErrorHandling`이면 RTE API에 `Rte_TransformerError` OUT 파라미터가 붙는다.
- transformer 오류로 runnable을 깨우는 이벤트: `TransformerHardErrorEvent` (RTEEvent 15종 중 THE).
- 오류코드: `RTE_E_SERIALIZATION_ERROR`/`RTE_E_HARD_TRANSFORMER_ERROR`(138), `RTE_E_SERIALIZATION_LIMIT`/`RTE_E_TRANSFORMER_LIMIT`(139), `RTE_E_SOFT_TRANSFORMER_ERROR`(140).
- 스펙 상세: [`../03_RTE_Spec/README.md`](../03_RTE_Spec/README.md) §7 · SWS RTE 4.10

---

## 9. 데이터 타입일치/변환과의 관계 (4.3.5, 4.3.6)

- `PortInterfaceMapping`(VariableAndParameterInterfaceMapping, ClientServerInterfaceMapping, ModeInterfaceMapping, TriggerInterfaceMapping): 호환되지 않는 포트 인터페이스 연결 시 element 매핑/변환.
  - 변환은 **R-port(수신) ECU의 RTE**에서 수행. 매핑 없이 불일치면 generator reject.
- `networkRepresentationProps`/`physicalProps`(4.3.6): ISignal의 `dataTypePolicy`에 따라 RTE가 네트워크 표현 ↔ application data type 변환.
- 이 둘은 **Transformer(4.10)와 별개**로 RTE가 직접 수행하는 변환 계층이다.

---

## 10. 체크 질문

1. SWC 내부 runnable 간 일관성은 어떤 수단으로만 지정할 수 있나?
2. `RteExclusiveAreaImplMechanism` 5종(+plugin)과 각 OS 동작은?
3. `OS_SPINLOCK`을 `RteExclusiveAreaImplementation`에서 못 쓰는 이유/근거는?
4. `runsInsideExclusiveArea`와 `canEnterExclusiveArea`의 차이는?
5. implicit IRV와 explicit IRV의 일관성 보장 방식 차이는?
6. 같은 runnable 안에서 IRV를 write하면 다음 read에 언제 반영되나? (즉시)
7. PIM/IRV/CData/Prm의 차이는?
8. partition 경계 통신에서 RTE가 위임하는 OS 기능은?
9. `SWS_Rte_02761`(untrusted→trusted direct call 제한)의 내용은?
10. transformer chain 최대 길이와 intra-ECU 제약은?
11. soft error와 hard error 시 RTE 동작 차이는?
12. `csErrorReaction = autonomous`란?

---

## 11. 연결 문서

- S/R: [`S4_Communication_SenderReceiver.md`](S4_Communication_SenderReceiver.md) · C/S: [`S4_Communication_ClientServer.md`](S4_Communication_ClientServer.md)
- OS 연계: [`Sx_연계_OS_RTE_Interaction.md`](Sx_연계_OS_RTE_Interaction.md)
- OS EA 노트: [`../../OS/05_Notes/Sx_연계_ExclusiveArea_SchM.md`](../../OS/05_Notes/Sx_연계_ExclusiveArea_SchM.md)
- OS Partition 노트: [`../../OS/01_Concept/S4_MultiCore_Core_and_Partition.md`](../../OS/01_Concept/S4_MultiCore_Core_and_Partition.md)
- Trusted/NonTrusted: [`../../OS/01_Concept/S3_Protection_Trusted_NonTrusted.md`](../../OS/01_Concept/S3_Protection_Trusted_NonTrusted.md)
- 설정: [`S6_API_Configuration_Containers.md`](S6_API_Configuration_Containers.md)
