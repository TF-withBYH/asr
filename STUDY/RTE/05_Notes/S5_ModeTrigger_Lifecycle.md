# RTE / SchM Lifecycle — 초기화 · 종료 · Partition restart

> 근거: SWS RTE **4.6** (p365~369), **5.8** (p642~652), **6.7** (p741~745), **8.11~8.12** (p961~965), **8.5.1** (p879~895)
> 관련: [`S5_ModeTrigger_Modes.md`](S5_ModeTrigger_Modes.md) · [`S4_Communication_DataConsistency.md`](S4_Communication_DataConsistency.md) · [`S6_API_RTE_API_Reference.md`](S6_API_RTE_API_Reference.md) · [`S6_API_SchM_API_Reference.md`](S6_API_SchM_API_Reference.md) · [`Sx_연계_OS_RTE_Interaction.md`](Sx_연계_OS_RTE_Interaction.md)

---

## 0. 한 줄 요약

> RTE와 BSW Scheduler(SchM)는 **nested lifecycle**이다.
> **`SchM_Init` → `Rte_Start` → (`Rte_Init_*` → `Rte_StartTiming`) → … → `Rte_Stop` → `SchM_Deinit`** 순서를 지키고, EcuM이 각 단계를 호출한다.
> partition 단위로는 **`Rte_PartitionTerminated`/`Rte_PartitionRestarting`(ProtectionHook) → `Rte_RestartPartition`(RestartTask)** 으로 stop/restart를 처리한다.

---

## 1. 전체 Lifecycle

```mermaid
sequenceDiagram
    autonumber
    participant ECUM as EcuM
    participant SCHM as SchM (BSW Scheduler)
    participant RTE as RTE
    participant SWC as SWC runnables

    ECUM->>SCHM: SchM_Init()
    Note over SCHM: BSW mode machine init<br/>BswBackgroundEvent 시작
    ECUM->>SCHM: SchM_Start()
    Note over SCHM: SchM 초기화 완료<br/>(BswM_Init 전에 호출)
    ECUM->>RTE: Rte_Start()
    Note over RTE: RTE mode machine init<br/>(on-entry/initial mode)<br/>리소스 할당
    ECUM->>RTE: Rte_Init_<batch>()  (선택)
    ECUM->>RTE: Rte_StartTiming()  (Rte_Init 있으면)
    ECUM->>SCHM: SchM_StartTiming()
    Note over RTE,SCHM: scheduling
    ECUM->>RTE: Rte_Stop()
    ECUM->>SCHM: SchM_Deinit()
```

| 단계 | 호출자 | API | 핵심 제약 |
|---|---|---|---|
| 1 | EcuM | `SchM_Init(ConfigPtr)` | 최초에 **`SchM_Enter`/`SchM_Exit`만** 사용 가능 (`SWS_Rte_07578`). BSW mode machine instance 초기화, initial mode disabling/on-entry, **BswBackgroundEvent** 활성화 시작 (`07584`) |
| 2 | EcuM | `SchM_Start()` | BSW Scheduler 초기화 완료. **`BswM_Init()` 전에** 호출 (`04546`). |
| 3 | EcuM | `Rte_Start()` | **OS가 사용 가능하고 모든 BSW가 초기화된 뒤** startup phase II 끝에 호출. core별 1회 |
| 4 | EcuM/startup | `Rte_Init_<batch>()` | `Rte_Start` **이후에만** (`CONSTR_09060`). `RteInitializationRunnableBatch`마다 1개 |
| 5 | EcuM/startup | `Rte_StartTiming()` | `Rte_Init`이 하나라도 있으면 생성 (`06755`). Timing/BackgroundEvent 활성화를 **release** |
| 5' | EcuM | `SchM_StartTiming()` | **BswTimingEvent** activation 시작 (`07574`) |
| 6 | EcuM | `Rte_Stop()` | **BSW shutdown(OS/COM/memory services 종료) 전에** 호출 (`CONSTR_09038`). trusted context에서만 |
| 7 | EcuM | `SchM_Deinit()` | **`Rte_Stop` 이후에만** (`CONSTR_09056`). BSW shutdown 전 (`CONSTR_09057`) |

- **nested 제약**: SchM 초기화 전에는 RTE를 초기화할 수 없다 (`CONSTR_09036`). RTE finalize 전에는 SchM을 finalize할 수 없다 (`CONSTR_09056`).
- `Rte_Start`/`Rte_Stop`은 **호출된 core에서** 동작한다 (`Rte_Start`는 multicore에서 **각 core가 독립적으로** 호출, `SWS_Rte_07615`; 호출 core에 매핑된 partition들의 startup 포함 `07616`).
- `Rte_Start`/`Rte_Stop`/`Rte_Init`/`Rte_StartTiming`/`SchM_*`는 **유한 시간 내 반환**해야 한다.
- `SchM_Init`/`SchM_Start`/`SchM_StartTiming`은 각 core에서 **한 번만** 호출 (`CONSTR_09055`). `Rte_Start`도 한 번만 (`CONSTR_09035`).

---

## 2. `SchM_Init` / `SchM_Start` / `SchM_StartTiming` (4.6.1.1, 6.7)

- **`SchM_Init(const SchM_ConfigType *ConfigPtr)`** (Service ID 0x00):
  - 호출된 core의 Basic Software Scheduler part 리소스 할당·초기화.
  - 이때 **SchM에 할당된 mode machine instance들이 initial mode로 전환**된다 (`SWS_Rte_02544`): disabling 활성 + on-entry 실행 (이전 mode가 없으므로 on-exit/on-transition/ack 등은 생략).
  - 초기화 후 **BswTimingEvent**로 활성화되는 BswSchedulableEntity의 활성화가 시작된다.
  - 전에는 `SchM_Enter`/`SchM_Exit`만 가능.
- **`SchM_Start()`** (0x70): BSW Scheduler 초기화 완료. **`BswM_Init()` 전에** 호출해야 한다.
- **`SchM_StartTiming()`** (0x76): BswTimingEvent 기반 BswSchedulableEntity activation 시작. `SchM_Init`이 먼저 호출돼야 한다.
- **`SchM_Deinit()`** (0x01): RTE finalize 후, BSW shutdown 전. 이후 BswSchedulableEntity activation/start 금지 (`SWS_Rte_07586`), incoming C/S 요청 무시 (`SWS_Rte_04552`). 실행 중 task를 kill하지는 않는다.
- **`SchM_GetVersionInfo()`** (0x02).

---

## 3. `Rte_Start` (4.6.1.2, 5.8.1)

```c
Std_ReturnType Rte_Start(void);   // Service ID 0x70, Non Reentrant, Rte_Main.h
```

- 반환: `RTE_E_OK`, `RTE_E_LIMIT`(내부 한계/리소스 할당 실패).
- 하는 일:
  1. OS/COM/memory services 등 RTE가 쓰는 시스템·통신 리소스 **할당/초기화**.
  2. **RTE 소유 mode machine instance 초기화**:
     - initial mode의 on-entry runnable이 `RteInitializationRunnableBatch`에 매핑되지 않았으면 `Rte_Start`에서 initial mode 전환 (`SWS_Rte_06766`) — disabling 활성(`02661`) + on-entry(`02564`).
     - 매핑됐으면 `Rte_Init_*`에서 전환 (`SWS_Rte_06767`).
     - 공통 mode machine(common mode machine)은 이미 `SchM_Init`에서 초기화됐으므로, **RTE 초기화 시 현재 active mode의 on-entry runnable**을 실행 (`SWS_Rte_07582`). 단 transition 중이면 안 한다(`07583`).
  3. **Timing/BackgroundEvent 기반 runnable 활성화 시작** — 단 `Rte_StartTiming`이 **존재하지 않을 때** (`SWS_Rte_07575`, `07178`).
- **초기화 완료 전/중 incoming 처리 제한**:
  - COM으로 들어오는 데이터는 제한적으로만 처리.
  - C/S 요청은 완전 초기화 전과 stop 후 **무시** (`SWS_Rte_02535`).
  - S/R 수신 data/event도 완전 초기화 전과 stop 후 **무시** (`SWS_Rte_02536`).
- `Rte_Start` 종료 후, SWC의 초기화는 **run state에 진입하는 mode change event**로 trigger된다 (5.8.1.5).
- **`Rte_StartTiming`** (0x76): `Rte_Init_*`의 **마지막 호출 이후** Timing/BackgroundEvent 활성화를 release (`06756`, `06759`, `06760`). `Rte_StartTiming`이 있으면 `Rte_Start`는 Timing/Background를 시작하지 않는다.
- **`Rte_Init_<InitContainer>`** (0x75):
  - `RteInitializationRunnableBatch` 컨테이너마다 생성 (`Rte_Init_<shortName>`). 컨테이너에 매핑된 RTEEvent의 runnable을 **`RtePositionInTask` 순서대로** 호출 (`06751`).
  - 매핑 가능한 RTEEvent는 **`SwcModeSwitchEvent`(onEntry, initialMode 참조) 또는 `InitEvent`** 뿐 (`CONSTR_09063`, `06769`).
  - 하나의 batch에 **다른 partition의 RTEEvent를 섞을 수 없다** (`CONSTR_09064`, `06770`).
  - `Rte_Start` 이후에만 사용 (`CONSTR_09060`). 함수로 구현 (`06753`).

---

## 4. 초기화 전략 · 변수 초기화 (8.11)

- **`RteInitializationBehavior`**: VariableDataPrototype을 구현하는 변수의 초기화 전략을 `RteSectionInitializationPolicy` 집합별로 지정.
  - `RteInitializationStrategy` 값:
    - `RTE_INITIALIZATION_STRATEGY_AT_DATA_DECLARATION` — 선언 시 initValue로 초기화.
    - `..._AT_DATA_DECLARATION_AND_PARTITION_RESTART` — 선언 시 + `Rte_RestartPartition` 시.
    - `..._AT_RTE_START_AND_PARTITION_RESTART` — `Rte_Start` 시 + `Rte_RestartPartition` 시.
    - `RTE_INITIALIZATION_STRATEGY_NONE` — 초기화 안 함 (NvM 등에서 별도 초기화).
  - `SWS_Rte_07075`: 모든 `sectionInitializationPolicy` 값에 전략이 설정되지 않으면 **reject**.
- **MemorySection initialization policy**(Methodology): `NO-INIT`, `INIT`, `POWER-ON-INIT`, `CLEARED`, `POWER-ON-CLEARED`.
- `RteInitializationRunnableBatch`는 startup code(EcuM/BswM)가 호출하는 **`Rte_Init_*` API**를 만든다 — startup 순서를 제어하고자 할 때 사용.

---

## 5. `Rte_Stop` (4.6.1.4, 5.8.2)

```c
Std_ReturnType Rte_Stop(void);   // Service ID 0x71, Non Reentrant, Rte_Main.h
```

- EcuM이 **shutdown phase I 시작 시, OS가 아직 살아 있을 때** 호출.
- 호출된 core의 RTE를 finalize하고 그 core에서 할당한 시스템/통신 리소스를 해제. 반환: `RTE_E_OK` / `RTE_E_LIMIT`(리소스 해제 실패).
- **`SWS_Rte_02538`**: `Rte_Stop` 후에는 해당 core에서 RunnableEntity를 **activate/start/release하지 않는다**.
  - 단 "실행 중인 runnable의 task를 kill"하지는 않는다.
- 이후 incoming C/S 요청(`02535`)과 S/R data/event(`02536`)는 무시.
- **BSW shutdown 전에** 호출해야 하며 OS/COM/memory services가 아직 살아 있어야 한다. trusted context에서만 호출.
- 실행 중인 category 2 runnable의 종료 조건은 application/implementer 책임(4.6.2).

---

## 6. Partition Stop / Restart (4.6.1.3, 5.8.3~5.8.5)

```mermaid
sequenceDiagram
    autonumber
    participant OS as OS (ProtectionHook)
    participant RTE as RTE
    participant RT as RestartTask
    participant SWC as SWC (partition)

    OS->>RTE: Rte_PartitionTerminated_<PID>() / Rte_PartitionRestarting_<PID>()
    Note over RTE: flag 수준 처리만 (ProtectionHook 문맥)<br/>partition ExecutableEntity 비활성화/통신 무시
    OS->>OS: partition 종료/재시작 (task kill)
    OS->>RT: RestartTask
    RT->>RTE: Rte_RestartPartition_<PID>()
    Note over RTE: 초기 환경 복원 + 통신 재개
    RTE->>SWC: InitEvent/initial mode on-entry (init runnable)
```

### 6.1 RTE의 partition 처리 원칙

- stop/restarting 중 RTE는 그 partition의 ExecutableEntity를 **활성화/시작/해제하지 않는다** (`SWS_Rte_07604`). RTE가 시작되기 전에 시작된 ExecutableEntity에도 적용.
- 이 partition으로의 event/activation은 **버려진다**(OS가 event를 버리거나 task activation을 폐기하는 기능에 의존).
- `Rte_RestartPartition` 호출 시 RTE는 그 partition SWC의 **초기 환경을 복원**한다 (`SWS_Rte_02735`).
- **SWC 자체 내부 상태 복원은 SWC 책임** — compiler 초기화에 의존하지 말고 initialization runnable에서 복원해야 한다.

### 6.2 API

| API | Service ID | 호출 문맥 | 역할 |
|---|---|---|---|
| `void Rte_PartitionTerminated_<PID>(void)` | 0x72 | **ProtectionHook** (1회) | partition이 종료/재시작됨을 통지. 통신 무시 시작. **flag 수준 처리만** 허용 (`SWS_Rte_07334`, `07617`) |
| `void Rte_PartitionRestarting_<PID>(void)` | 0x73 | **ProtectionHook** (1회) | restart 가능한 partition이 재시작 중임을 통지. **flag 수준, 최대한 빠르게** (`SWS_Rte_07617`, `07622`) |
| `Std_ReturnType Rte_RestartPartition_<PID>(void)` | 0x74 | 해당 partition의 **RestartTask** | RTE 초기 환경 복원 + 통신 재개. 반환 `RTE_E_OK` / `RTE_E_LIMIT` |

- `<PID>` = EcuC `EcucPartition`의 shortName.
- `SWS_Rte_07336`: restart 가능한(`PartitionCanBeRestarted = TRUE`) partition마다 `Rte_RestartPartition` API 생성.
- `SWS_Rte_07339`: `Rte_RestartPartition`은 초기 RTE 환경(신호 init value, mode, queued event, sequence counter)을 복원하고 통신을 재활성화한다.
- `SWS_Rte_07340`: 이전에 `Rte_PartitionTerminated`/`Restarting`으로 stop되지 않은 partition이면 **무시**.
- `SWS_Rte_07610`: restart 가능한 partition에 매핑된 SWC인데 `handleTerminationAndRestart ≠ canBeTerminatedAndRestarted`면 **generator reject**.
- **트리거 방향(OS 관점)**: ProtectionHook → `Rte_PartitionTerminated`/`Restarting` → (OS) terminate/restart → `OsRestartTask` → `AllowAccess()` → `Rte_RestartPartition`. 상세는 OS 노트 참조.

> 상세 개념: [`../../OS/01_Concept/S4_MultiCore_Core_and_Partition.md`](../../OS/01_Concept/S4_MultiCore_Core_and_Partition.md) · [`../../OS/04_Related_Modules/Sx_연계_RTE_Companion.md`](../../OS/04_Related_Modules/Sx_연계_RTE_Companion.md)

---

## 7. SWC Initialization / Finalization (4.6.2)

- RTE는 SWC 초기화/종료용으로 **mode switch 메커니즘**을 제공한다.
  - 초기화 mode 진입 시의 `SwcModeSwitchEvent`(on-entry)로 init runnable을 trigger.
  - 종료는 finalization mode의 on-exit runnable 등.
  - 또는 **`InitEvent`**로 초기화 runnable 활성화 (`SWS_Rte_06748`). InitEvent runnable이 "regular" runnable보다 먼저 모두 실행된다는 보장은 없다.
- 초기화/종료 동안 실행하면 안 되는 runnable은 해당 mode에서 **mode disabling dependency**로 막는다.
- **여러 단계 초기화**가 필요하면 초기화 mode를 연속으로 정의하는 방식이 권장된다.
- **category 2 runnable**은 실행 시간 예측 불가 + mode disabling으로 종료 불가 → implementer가 meaningful termination criteria를 정해야 한다. 최종적으로 shutdown 시 RTE가 처리 (`SWS_Rte_02538`).

---

## 8. 체크 질문

1. SchM↔RTE nested lifecycle 순서를 말하라.
2. `SchM_Init` 전에 사용 가능한 API는? (`SchM_Enter`/`SchM_Exit`)
3. `SchM_Start`는 무엇 전에 호출해야 하나? (`BswM_Init()`)
4. `Rte_Start`가 하는 일 3가지는?
5. `Rte_StartTiming`과 `Rte_Init_*`의 관계는?
6. `Rte_Init`에 매핑 가능한 RTEEvent는? (initial mode onEntry `SwcModeSwitchEvent`, `InitEvent`)
7. `Rte_Init`/`Rte_StartTiming`의 prefix/호출 조건은?
8. `Rte_Start`와 `Rte_Stop`은 어느 core에서 동작하나?
9. `Rte_Stop` 후 incoming C/S와 S/R은 어떻게 되나?
10. `Rte_PartitionTerminated`는 어떤 문맥에서 호출되고 무엇만 허용되나?
11. `Rte_RestartPartition`이 복원하는 4가지는?
12. restart 가능한 partition에서 SWC의 `handleTerminationAndRestart` 제약은?
13. SWC 초기화/finalization을 mode로 처리하는 방법은?
14. `RteInitializationStrategy` 4종은?

---

## 9. 연결 문서

- Mode: [`S5_ModeTrigger_Modes.md`](S5_ModeTrigger_Modes.md) · Trigger: [`S5_ModeTrigger_Triggers.md`](S5_ModeTrigger_Triggers.md)
- API: [`S6_API_RTE_API_Reference.md`](S6_API_RTE_API_Reference.md) · [`S6_API_SchM_API_Reference.md`](S6_API_SchM_API_Reference.md)
- 설정: [`S6_API_Configuration_Containers.md`](S6_API_Configuration_Containers.md)
- OS 연계: [`Sx_연계_OS_RTE_Interaction.md`](Sx_연계_OS_RTE_Interaction.md)
- 다이어그램: [`../06_Diagrams/S5_ModeTrigger_mode_trigger.md`](../06_Diagrams/S5_ModeTrigger_mode_trigger.md)
