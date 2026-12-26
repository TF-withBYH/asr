# S4 — Sender/Receiver & Client/Server

> 근거: SWS RTE 4.3 (p231~324), 5.6 API (p563~630)
> 관련 노트: [`../05_Notes/S4_Communication_SenderReceiver.md`](../05_Notes/S4_Communication_SenderReceiver.md) · [`../05_Notes/S4_Communication_ClientServer.md`](../05_Notes/S4_Communication_ClientServer.md) · [`../05_Notes/S4_Communication_DataConsistency.md`](../05_Notes/S4_Communication_DataConsistency.md)

---

## 1. Sender/Receiver

### 1.1 Explicit vs Implicit

| 구분 | Explicit | Implicit |
|---|---|---|
| Read | `Rte_Read`, `Rte_Receive` | `Rte_IRead` |
| Write | `Rte_Write`, `Rte_Send` | `Rte_IWrite`, `Rte_IWriteRef` |
| 시점 | runnable이 직접 | runnable 전후 자동 |
| buffer | 호출 시 | task/preemption area 단위 |
| category | 1B/2 read, 1A/1B/2 write | 1A/1B/2 |

```mermaid
sequenceDiagram
    autonumber
    participant P as Producer runnable
    participant RTE as RTE buffer
    participant C as Consumer runnable

    Note over P: explicit write
    P->>RTE: Rte_Write(data)
    C->>RTE: Rte_Read(&data)

    Note over P: implicit write
    P->>P: Rte_IWrite(data)
    P->>RTE: (runnable 종료 시 flush)
    RTE->>C: (runnable 시작 시 fill)
    C->>C: Rte_IRead()
```

### 1.2 Queued vs Unqueued

| 구분 | Unqueued (data) | Queued (event) |
|---|---|---|
| semantic | last-is-best | FIFO, history |
| API | `Rte_Read`/`Rte_Write` | `Rte_Receive`/`Rte_Send` |
| buffer | 1 value | queue |
| overflow | 덮어씀 | `RTE_E_LIMIT`/오류 |
| 사용 | 주기 상태 | event/명령 |

- `Rte_Feedback`은 explicit send 완료를 확인한다.
- `Rte_IsUpdated`는 새 데이터 도착 여부를 확인한다.
- `Rte_Invalidate`는 invalid value를 전달한다.
- Coherency group은 여러 data element를 같은 시점 값으로 읽고/쓴다.

---

## 2. Client/Server

### 2.1 Sync vs Async

```mermaid
sequenceDiagram
    autonumber
    participant CL as Client runnable
    participant RTE as RTE
    participant SV as Server runnable

    Note over CL,SV: Synchronous
    CL->>RTE: Rte_Call(op, in, &out)
    RTE->>SV: invoke server
    SV-->>RTE: result
    RTE-->>CL: E_OK / error

    Note over CL,SV: Asynchronous
    CL->>RTE: Rte_Call(op, in)
    RTE->>SV: queue + invoke
    SV-->>RTE: result
    RTE-->>CL: AsynchronousServerCallReturnsEvent
    CL->>RTE: Rte_Result(op, &out)
    RTE-->>CL: E_OK / RTE_E_TIMEOUT
```

### 2.2 Timeout / Queue / Serialization

| 항목 | 내용 |
|---|---|
| timeout | `ServerCallPoint.timeout` > 0이면 monitoring |
| sync timeout | `Rte_Call` return `RTE_E_TIMEOUT` |
| async timeout | `Rte_Result` return `RTE_E_TIMEOUT` |
| server queue | `RteServerQueueLength` / `ServerComSpec.queueLength` |
| result queue | client당 1 |
| serialization | `canBeInvokedConcurrently=FALSE`이면 RTE가 직렬화 |
| overflow | client는 timeout을 받는다 |
| direct call | same partition + sync + canBeInvokedConcurrently + no task mapping 등 |

### 2.3 Error values

| 값 | 의미 |
|---|---|
| `RTE_E_OK` | 성공 |
| `RTE_E_TIMEOUT` | timeout |
| `RTE_E_LIMIT` | queue/outstanding 한계 |
| `RTE_E_COM_STOPPED` | COM 중지 |
| `RTE_E_COM_BUSY` | COM busy |
| `RTE_E_UNCONNECTED` | port 미연결 |
| `RTE_E_IN_EXCLUSIVE_AREA` | exclusive area 안에서 호출 |
| `RTE_E_SEG_FAULT` | segmentation fault |
| `RTE_E_NO_DATA` | async result 없음 |

### 2.4 Inter-ECU C/S

- `ClientServerToSignalMapping`: call signal / return signal.
- transaction handle = client id + sequence counter.
- server는 transaction handle을 그대로 반환한다.
- client는 response의 sequence counter를 검증하고 stale response를 무시한다.
- inter-partition에서 client partition이 restart되면 response를 전달하지 않는다.

---

## 3. Data consistency

| 메커니즘 | API | 범위 |
|---|---|---|
| Exclusive area | `Rte_Enter` / `Rte_Exit` | SWC instance |
| Runs-inside | configuration | runnable set |
| InterRunnableVariable | `Rte_IrvRead` / `Rte_IrvWrite` | SWC instance |
| PerInstanceMemory | `Rte_Pim` | instance |
| Implicit buffer | configuration | task/preemption area |
| Coherency group | `RteImplicitCommunication` | 여러 data element |

> Exclusive area는 **같은 SWC instance**의 runnable 간 consistency를 보장한다.
> Instance 간 공유가 필요하면 별도 SWC/service를 설계한다.

---

## 4. Transformer / Large Data

- Transformer chain: E2E, SOME/IP, COM-based transformer.
- `Rte_Call`/`Rte_Write` 경로에서 transformer가 serialize/deserialize.
- LdCom: large/dynamic data, `uint8` array API.
- `TransformerHardErrorEvent`로 transformer 오류를 runnable에 통지.
