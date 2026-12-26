# 06_Diagrams — RTE 다이어그램

Mermaid 문법이라 VS Code의 *Mermaid Chart* 확장이나 [mermaid.live](https://mermaid.live)에서 바로 렌더링됩니다.
**읽기만 하지 말고, 빈 종이에 직접 다시 그려보세요.**

---

## 1. 전체 구조

```mermaid
flowchart TB
    subgraph SWC["Application SWC"]
        A["SWC A"]
        B["SWC B"]
        C["SWC C"]
    end

    subgraph RTE["RTE (ECU-specific generated)"]
        P["Port / Interface"]
        R["Runnable / RTEEvent"]
        M["Mode machine"]
        T["Trigger"]
    end

    subgraph BSW["Basic Software"]
        OS["OS"]
        COM["COM / LdCom"]
        IOC["IOC (OS)"]
        NVM["NvM"]
        SCHM["BSW Scheduler (SchM)"]
    end

    A --> P --> B
    A --> R --> OS
    B --> C
    R --> COM
    R --> NVM
    R --> IOC
    M --> R
    T --> R
    SCHM --> BSW
    OS --> SCHM
```

---

## 2. Lifecycle

```mermaid
sequenceDiagram
    autonumber
    participant ECUM as EcuM
    participant SCHM as SchM
    participant RTE as RTE
    ECUM->>SCHM: SchM_Init()
    SCHM->>SCHM: BSW mode machine init
    ECUM->>RTE: Rte_Start()
    RTE->>RTE: RTE mode machine init
    RTE->>RTE: init runnable / on-entry
    Note over RTE: scheduling
    ECUM->>RTE: Rte_Stop()
    ECUM->>SCHM: SchM_Deinit()
```

> `SchM_Init` → `Rte_Start` → `Rte_Stop` → `SchM_Deinit` 순서를 지킨다.

---

## 3. 상세 다이어그램

| 파일 | 흐름 | 한 줄 요약 |
|---|---|---|
| [`S1_VFB_architecture.md`](S1_VFB_architecture.md) | SWC/port/RTE/BSW | 계층과 통신 |
| [`S2_Generation_generation.md`](S2_Generation_generation.md) | Contract → Generation | RTE 생성 |
| [`S3_Scheduling_runnable_mapping.md`](S3_Scheduling_runnable_mapping.md) | Runnable/RTEEvent/Task | 실행 모델 |
| [`S4_Communication_communication.md`](S4_Communication_communication.md) | S/R, C/S | 통신 semantic |
| [`S5_ModeTrigger_mode_trigger.md`](S5_ModeTrigger_mode_trigger.md) | Mode/Trigger | 상태 전환 |

> 관련 심화 노트: [`../05_Notes/README.md`](../05_Notes/README.md) — 각 다이어그램 상단에 해당 노트 링크가 있습니다.

---

## 4. 직접 그려볼 것 (연습)

1. SWC A가 `Rte_Write`로 SWC B에 data를 보내는 local 통신
2. SWC A가 `Rte_Call`로 SWC B server를 sync/async로 호출하는 흐름
3. Category 1A/1B/2 runnable을 각각 basic/extended task에 매핑한 경우
4. Mode switch `OFF → RUN`의 on-exit/on-transition/on-entry 순서
5. Trigger source → trigger sink의 queued/non-queued 동작
6. Inter-partition 통신에서 RTE → IOC → RTE 경로
