# Client/Server 통신 — sync/async · timeout · serialization · queue · transaction

> 근거: SWS RTE **4.3.2** (p284~299), **5.6.13~5.6.14** (p588~596), **4.2.3** (p141~152)
> 관련: [`S4_Communication_SenderReceiver.md`](S4_Communication_SenderReceiver.md) · [`S4_Communication_DataConsistency.md`](S4_Communication_DataConsistency.md) · [`S6_API_RTE_API_Reference.md`](S6_API_RTE_API_Reference.md) · [`../06_Diagrams/S4_Communication_communication.md`](../06_Diagrams/S4_Communication_communication.md)

---

## 0. 한 줄 요약

> C/S는 **client가 server operation을 호출**하고 결과를 받는 구조다. `n:1`(여러 client → 한 server)만 지원하며, **server는 오직 C/S 호출을 통해서만 실행**된다 (`SWS_Rte_06019`).
> Client 관점에서 **synchronous**(server 완료까지 대기) vs **asynchronous**(결과는 `Rte_Result`로 회수)로 나뉘고, server가 동시 호출을 허용하지 않으면(`canBeInvokedConcurrently = FALSE`) RTE가 **call serialization(요청 queue)** 을 보장한다.

---

## 1. 개념 (4.3.2.1)

```mermaid
sequenceDiagram
    autonumber
    participant CL as Client runnable
    participant RTE as RTE
    participant SV as Server runnable

    Note over CL,SV: Synchronous
    CL->>RTE: Rte_Call(op, in, out)
    RTE->>SV: OperationInvokedEvent activate
    SV-->>RTE: return (application error code)
    RTE-->>CL: Std_ReturnType (결과 포함)

    Note over CL,SV: Asynchronous
    CL->>RTE: Rte_Call(op, in)
    RTE->>RTE: request queue에 enqueue
    RTE->>SV: OperationInvokedEvent
    SV-->>RTE: return
    RTE-->>CL: AsynchronousServerCallReturnsEvent / Rte_Result
    CL->>RTE: Rte_Result(op, out)
    RTE-->>CL: 결과 or RTE_E_TIMEOUT / RTE_E_NO_DATA
```

- **client** = service requester(require port), **server** = provider(provide port). 한 컴포넌트가 상황에 따라 둘 다 될 수 있다.
- **호출은 항상 RTE를 통해** 시작된다. **server 구현 함수를 RTE 밖에서 직접 호출하는 것은 금지** (`SWS_Rte_06019`).
- RTE는 client 요청 시 server runnable을 호출한다. 호출 자체는 RTE 기준으로 **동기적**(보통 함수 호출)이지만, **client 관점**에서 sync(완료 대기) / async(대기 안 함)로 나뉜다.
- ⚠️ **비동기 operation은 피하라**: server가 요청을 받고 나중에 *다른 C/S 호출*로 응답하는 패턴은 RTE가 두 호출의 연관을 모르므로 피해야 한다. 특히 server에 OUT/INOUT 파라미터가 있으면 안 된다(RTE가 호출자 환경으로 결과를 복사할 수 없음).
- **결과 수집 방법**(4.3.2.1): WaitPoint wakeup, explicit read, runnable activation 중 하나.

---

## 2. API 요약 (5.6.13, 5.6.14)

| API | 시점 | 반환 | 비고 |
|---|---|---|---|
| `Rte_Call_<p>_<o>(...)` | sync/async 호출 | `Std_ReturnType` | sync는 server 결과(application error) 또는 infrastructure error. async는 요청 수락 여부 |
| `Rte_Result_<p>_<o>(...)` | async 결과 수집 | `Std_ReturnType` | 결과 없으면 `RTE_E_NO_DATA`. timeout이면 `RTE_E_TIMEOUT` |
| `OperationInvokedEvent` | server 측 | - | server runnable activate ( 또는 WaitPoint) |
| `AsynchronousServerCallReturnsEvent` | client 측 | - | async 결과 도착(또는 timeout) 알림 |

- `Rte_Call`의 OUT/INOUT 파라미터로 결과를 돌려받는다. **IN/OUT/INOUT 파라미터와 결과는 원자적으로 취급**된다 (`SWS_Rte_04518`).
- **async client는 한 번에 outstanding server invocation을 하나만** 가질 수 있다 → RTE가 재호출 가능 시점을 모니터링한다. `Rte_Result`를 timeout 후 다시 호출하는 패턴은 스펙 notes 참조(5.6.14).
- `Std_ReturnType`은 `uint8`. `RTE_E_OK=0`, application error 1..63, infrastructure error 128..141, overlayed error 64 (`RTE_E_LOST_DATA`, `RTE_E_MAX_AGE_EXCEEDED`). 전체 표는 [`S6_API_RTE_API_Reference.md`](S6_API_RTE_API_Reference.md) §6.

---

## 3. Multiplicity (4.3.2.2)

| 항목 | 지원 | 요구사항 |
|---|---|---|
| 여러 client → 한 server (`n:1`) | O | `SWS_Rte_04519` |
| 한 client → 여러 server (`1:n`) | **X** (not required, `constr_1037`) | - |
| 한 interface의 **여러 operation 독립 호출** | O | `SWS_Rte_04517` |
| 여러 operation을 묶어 한 번에 호출 | **X** | - |

- 각 client의 호출 결과는 **올바른 client에게** 돌아가야 한다 (`SWS_Rte_04516`).
- `canBeInvokedConcurrently = FALSE`여도 SWC type이 multiple instantiate되면 instance별로는 serial, **instance 간에는 병렬 실행 가능**(instance handle이 다름).

---

## 4. Call Serialization (4.3.2.2.4)

- **정의**: 한 시점에 runnable instance를 실행하는 thread of control이 최대 하나. (개별 instance에만 적용, multiple instance끼리는 병렬 가능)
- `SWS_Rte_04515`: server runnable의 `canBeInvokedConcurrently = FALSE`면 RTE는 **call serialization을 보장**해야 한다.
- `SWS_Rte_04522`: server가 이전 요청 처리를 **완료한 뒤** 다음 요청을 처리해야 한다. (client task mapping이 동시 호출을 만들 수 있는 경우)
- 즉시 처리 못 하는 요청은 **queue에 대기**한다. queue 유무/깊이는 설정 가능.

| 구분 | 동작 |
|---|---|
| `canBeInvokedConcurrently = TRUE` (reentrant) | serialization 불필요 → **direct function call 최적화 가능** |
| `canBeInvokedConcurrently = FALSE` | serialization 필요. 단, task mapping이 동시 실행을 만들지 않으면 direct call 가능 |
| 한 runnable에 여러 operation이 매핑 & serialization 필요 | **같은 task·같은 RtePositionInTask**여야 하며(`SWS_Rte_08001`), **하나의 queue**를 공유(`SWS_Rte_08002`) |
| 설정 위반 | RTE generator reject |

---

## 5. Direct Function Call 최적화 (4.3.2.1)

다음 **모두** 만족하면 RTE generator는 **반드시 direct function call**로 구현한다 (`SWS_Rte_07409`):

1. server runnable의 `canBeInvokedConcurrently = TRUE`
2. client와 server가 **같은 partition**(intra-partition)
3. `ServerCallPoint`가 **synchronous**
4. `OperationInvokedEvent`가 **OsTask에 매핑되지 않음**

추가 규칙:
- `SWS_Rte_04522` 조건이 충족되면 `canBeInvokedConcurrently = FALSE`여도 direct call **가능**(may).
- direct call이면 **참조(by-reference) 파라미터 복사본을 만들지 않는다** (`SWS_Rte_07008`).
- `canBeInvokedConcurrently = TRUE` & direct call이면 **timeout monitoring 없음** (`SWS_Rte_03768`).
- direct call로 구현돼도 `RteEventToTaskMapping`/mapping container는 여전히 제공되어야 한다 (`SWS_Rte_06798`).
- RTE를 통한다는 개념은 유지되므로 "server는 C/S 요청으로만 호출" 요구는 위배되지 않는다.

---

## 6. Timeout (4.3.2.3)

- **`ServerCallPoint.timeout`** 으로 client가 server 무응답을 통지받는다.
  - **synchronous**: `Rte_Call` API의 반환값으로 timeout 통지.
  - **asynchronous**: `Rte_Result` API의 반환값으로 통지.
- `SWS_Rte_03763`: receive mode와 무관하게 timeout monitoring 수행.
- async + WaitPoint 결과 수집이면 **ServerCallPoint timeout과 WaitPoint timeout 두 값**이 있고, **서로 다르면 reject** (`SWS_Rte_03764`).
- `SWS_Rte_03767`: `timeout = 0` → **monitoring 없음**.
- `SWS_Rte_03770`: timeout 후에는 **어떤 결과도 client에 전달하지 않는다**.
- timeout 이후 재호출 가능 여부:
  - **intra-partition async**: timeout 후 server를 다시 invoke하지 않는다 (`SWS_Rte_03771`).
  - **inter-ECU/inter-partition async**: timeout 통지 후 **다시 호출 가능** (`SWS_Rte_03772`). 이때 응답이 이전 호출의 것일 수 있어 **application이 동기화를 처리**해야 한다.
- **inter-partition**: 호출 시점 또는 수행 중에 server partition이 **stop/restarting**이면 즉시 timeout 통지 (`SWS_Rte_02709`).
- **권고**: inter-ECU/inter-partition sync call은 **항상 timeout > 0** 지정 — queue가 가득 찬 상태에서 timeout이 없으면 client가 무한 대기한다.
- timeout 시 동작: "timeout이 검출되면 결과를 전달하지 않는다", OUT buffer는 수정하지 않는다(`RTE_E_TIMEOUT` semantic).

---

## 7. Buffering · Queue (4.3.2.5)

Direct function call이 아니면 RTE는 **request(server 측)** 와 **response(client 측)** 를 버퍼링한다.

| 대상 | 규칙 |
|---|---|
| **Server request queue** | FIFO queue (`SWS_Rte_02527`). 최소 IN/INOUT 파라미터 + client identifier 저장 |
| **Client response queue** | **queue length 1** (`SWS_Rte_02528`). IN/OUT, OUT 파라미터, error code 저장 |
| Server queue 길이 결정 우선순위 | 1) ECU-C `RteServerQueueLength` → 2) `ServerComSpec.queueLength` (`SWS_Rte_02314`) |
| BSW Scheduler 쪽 queue 길이 | `RteBswServerQueueLength` (`SWS_Rte_02315`) |
| queue length ≤ 0 | reject (`SWS_Rte_02529`) |
| serialization | request queue를 사용해 호출을 직렬화 (`SWS_Rte_02530`) |

- queue full & sync call: client가 서버 응답을 기다리는 상황 → timeout이 없으면 무한 대기(위 권고).
- async는 client당 outstanding invocation 1개 제약.

---

## 8. Port-Defined Argument Values (4.3.2.4)

- **목적**: Application SWC와 **BSW module** 연동. NvM block ID, Dem event ID 같은 정수 식별자는 client가 알 수 없고 ECU mapping 후에 정해진다.
- 필요한 port-defined argument(존재 여부/타입/값)는 **RTE generator 입력**에 지정된다.
- `SWS_Rte_01360`: server runnable 호출 시 RTE는 **instance handle(있으면)과 operation 고유 파라미터 사이**에 port-defined argument를 **SWC template 순서대로** 전달한다.
- client는 instance handle + 자기 operation 파라미터만 넣지만, server는 **암묵 파라미터**를 함께 받는다.
- 값은 해당 server runnable에 대해 **상수** → RAM overhead 없음(스택 제외).
- 현재 **C/S에서만** 지원(S/R에서는 미지원, 4.1.5).

---

## 9. Inter-ECU / Inter-Partition C/S (4.3.2.6, 4.3.2.7)

### 9.1 Call/Response mapping

- `ClientServerToSignalMapping`(또는 SignalGroup)으로 request/response를 signal에 매핑한다. 한 operation 결과를 어느 client에 보낼지 **transaction handle**로 식별한다.

| 요구사항 | 내용 |
|---|---|
| `SWS_Rte_02649` | **transaction handle** = (Client Identifier, Client Sequence Counter), unsigned integer |
| `SWS_Rte_08711` | Client Identifier = `uint16` |
| `SWS_Rte_08712` | Client Sequence Counter = `uint16` |
| `SWS_Rte_02651` | COM/LdCom 경유 transaction 식별에 transaction handle 사용 |
| `SWS_Rte_02653` | server는 request의 transaction handle을 **변형 없이** response와 함께 반환 (MetaData가 있으면 LdCom 응답 전송 시 전달) |
| `SWS_Rte_02654`~`02656` | sequence counter 지원, **`Rte_Start`에서 0으로 초기화**, 성공 또는 timeout 후 cyclic 증가 |
| - | sequence counter는 response를 올바른 request에 매핑하고, **client restart 후 stale response 검출**에 사용 |

- **inter-partition에서 client partition이 restart되면** response를 전달하지 않는다(`S4 C/S 다이어그램` 참고). partition은 inter-ECU처럼 **connectionless**로 동작한다.

### 9.2 Parameter Serialization / Transformer (4.3.2.7)

- inter-ECU C/S에서 파라미터는 **serialize**되어 signal로 전송된다. Transformer가 설정되면 RTE가 transformer chain을 실행한다.
- `SWS_Rte_08731`: serialization 호출이 `E_OK`가 아니면 RTE는 **`Com_SendSignal`을 호출하지 않는다**.
- IN/OUT 방향별로 transformer/retransformer 순서가 정해져 있다(4.10.2): client→server IN/INOUT은 chain 순서, server→client OUT/INOUT/return은 retransformer 역순.

---

## 10. 헷갈리기 쉬운 포인트

1. **server는 C/S 요청으로만 호출**된다 — 직접 함수 호출 금지(단 RTE가 구현 최적화로 direct call하는 것은 허용).
2. **timeout은 sync면 `Rte_Call`에서, async면 `Rte_Result`에서** 반환된다.
3. **async client는 outstanding invocation 1개**만 유지한다.
4. **direct function call 조건 4가지**(concurrently TRUE, same partition, sync, OI event not mapped to task).
5. **server queue는 FIFO**, **response queue는 length 1**.
6. **port-defined argument**는 instance handle과 operation 파라미터 **사이**에, SWC template 순서대로 들어간다.
7. **inter-ECU transaction handle = client id + sequence counter** (둘 다 uint16), `Rte_Start`에서 0으로 초기화.
8. **timeout 이후 inter-partition/ECU async는 재호출 가능**하지만 응답 동기화는 application 몫.

---

## 11. 체크 질문

1. `n:1`은 지원되고 `1:n`은 지원되지 않는 이유/근거는?
2. synchronous와 asynchronous의 결과 회수 경로는 각각 무엇인가?
3. `canBeInvokedConcurrently = FALSE`일 때 RTE가 하는 일은?
4. direct function call 조건 4가지를 말하라.
5. `timeout = 0`의 의미는?
6. async + WaitPoint에서 timeout이 다르면 왜 reject인가?
7. server queue 길이 우선순위와 response queue 길이는?
8. port-defined argument가 필요한 대표 예는?
9. transaction handle의 두 구성요소와 크기는?
10. sequence counter는 언제 초기화/증가하고 무엇을 검출하나?
11. timeout 후 intra-partition과 inter-partition의 server 재호출 규칙 차이는?

---

## 12. 연결 문서

- S/R: [`S4_Communication_SenderReceiver.md`](S4_Communication_SenderReceiver.md)
- 일관성/Transformer: [`S4_Communication_DataConsistency.md`](S4_Communication_DataConsistency.md)
- API: [`S6_API_RTE_API_Reference.md`](S6_API_RTE_API_Reference.md)
- 다이어그램: [`../06_Diagrams/S4_Communication_communication.md`](../06_Diagrams/S4_Communication_communication.md)
- SWS RTE: [`../03_RTE_Spec/README.md`](../03_RTE_Spec/README.md) §5.2
