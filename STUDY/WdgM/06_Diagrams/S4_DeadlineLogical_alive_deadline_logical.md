# 02 — Alive / Deadline / Logical

> 근거: SWS WdgM 7.1.5~7.1.7 (p39~52), Annex A (p121~124)

---

## 1. 한눈에 비교

| 항목 | Alive | Deadline | Logical |
|---|---|---|---|
| 질문 | 충분히 자주 실행되는가? | 제시간에 도달하는가? | 올바른 순서인가? |
| 입력 | CP 도달 횟수 | start/end CP timestamp | CP 도달 순서 |
| 계산 시점 | `WdgM_MainFunction` | `WdgM_CheckpointReached` | `WdgM_CheckpointReached` |
| 핵심 설정 | EAI, Min/MaxMargin, reference cycle | DeadlineMin/Max, start/stop ref | transition, initial/final CP |
| tolerance | `WdgMFailedAliveSupervisionRefCycleTol` | 없음 | 없음 |
| graph | 사용 안 함 | start→end transition | internal/external graph |

---

## 2. Alive Supervision

```mermaid
flowchart LR
    C1["CP periodic"] -->|CheckpointReached| CNT["alive counter++"]
    CNT --> MAIN["WdgM_MainFunction"]
    MAIN -->|reference cycle 종료| CHK{"EAI-Min ≤ count ≤ EAI+Max ?"}
    CHK -->|yes| OK["correct"]
    CHK -->|no| BAD["incorrect"]
    BAD --> TOL{"failed cycle > tolerance?"}
    TOL -->|no| FAILED["Local FAILED"]
    TOL -->|yes| EXPIRED["Local EXPIRED"]
```

예:
- `EAI=10`, `MinMargin=1`, `MaxMargin=2`, reference cycle=10 cycles
- 허용 횟수: 9 ~ 12
- 8회 → incorrect → tolerance만큼 FAILED 유지, 초과 시 EXPIRED

---

## 3. Deadline Supervision

```mermaid
sequenceDiagram
    autonumber
    participant SE
    participant WDGM
    SE->>WDGM: CheckpointReached(SE, CP_start)
    WDGM->>WDGM: timestamp_start = now
    Note over SE: ... 실행 ...
    SE->>WDGM: CheckpointReached(SE, CP_end)
    WDGM->>WDGM: delta = now - timestamp_start
    alt DeadlineMin ≤ delta ≤ DeadlineMax
        WDGM->>WDGM: result = correct
    else delta < Min or delta > Max
        WDGM->>WDGM: result = incorrect (→ EXPIRED)
    end
```

---

## 4. Logical Supervision

```mermaid
flowchart LR
    subgraph INTERNAL["Internal Graph (mode-independent)"]
        A["CP0 initial"] --> B["CP1"]
        B --> C["CP2 final"]
        C --> A
    end
    subgraph EXTERNAL["External Graph (mode-dependent)"]
        D["SE1 CPx initial"] --> E["SE2 CPy"]
        E --> F["SE1 CPz final"]
    end
```

### Activity Flag 규칙

| 현재 Activity Flag | 도달한 CP | 결과 |
|---|---|---|
| false | initial CP | correct, flag=true |
| false | initial CP 아님 | incorrect |
| true | 현재 CP의 successor | correct |
| true | successor 아님 | incorrect |
| true | final CP | correct, flag=false |

> CP가 어떤 graph에도 속하지 않으면 Logical 결과를 갱신하지 않는다.
> (Alive/Deadline용 CP일 수 있기 때문)

---

## 5. 상태와의 연결

```
Alive incorrect + tolerance 남음  → Local FAILED
Alive incorrect + tolerance 초과   → Local EXPIRED
Deadline incorrect                → Local EXPIRED
Logical incorrect                 → Local EXPIRED
Local FAILED (하나라도)            → Global FAILED
Local EXPIRED (하나라도)           → Global EXPIRED (tolerance > 0)
                                  → Global STOPPED (tolerance = 0)
```
