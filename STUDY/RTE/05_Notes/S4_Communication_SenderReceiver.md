# Sender/Receiver 통신 — explicit/implicit · queued/unqueued · buffering · timeout

> 근거: SWS RTE **4.3.1** (p232~283), **5.6.4~5.12** (p565~588), **5.6.18~5.22** (p600~608), **4.2.5** (p156~168)
> 관련: [`S4_Communication_ClientServer.md`](S4_Communication_ClientServer.md) · [`S4_Communication_DataConsistency.md`](S4_Communication_DataConsistency.md) · [`S6_API_RTE_API_Reference.md`](S6_API_RTE_API_Reference.md) · [`../06_Diagrams/S4_Communication_communication.md`](../06_Diagrams/S4_Communication_communication.md)

---

## 0. 한 줄 요약

> S/R은 **explicit(직접 API 호출) vs implicit(runnable 전후 RTE가 자동 read/write)** 두 모드와, **unqueued(데이터, last-is-best) vs queued(이벤트, FIFO)** 두 semantic으로 구성된다.
> 버퍼링은 **receiver 측**에서 일어난다 (`SWS_Rte_02515`). 버퍼는 `data`=값 1개(덮어쓰기), `event`=FIFO queue다.

---

## 1. 전체 개념 지도 (4.3.1.1~4.3.1.5)

```mermaid
flowchart TB
    S["Sender SWC<br/>Rte_Write / Rte_Send / Rte_IWrite"] --> BUF["RTE buffer (receiver side)"]
    BUF --> R["Receiver SWC<br/>Rte_Read / Rte_Receive / Rte_IRead"]
    subgraph MODES["두 축"]
        E["Explicit: SWC가 API 호출로 시점 결정"]
        I["Implicit: runnable 시작/종료 시 RTE가 자동"]
        U["Unqueued(data): last-is-best, 1 value"]
        Q["Queued(event): FIFO, queueLength"]
    end
```

| 축 | 구분 | API | 특징 |
|---|---|---|---|
| **접근 시점** | Explicit (`SRS_Rte_00098`) | `Rte_Read`, `Rte_Write`, `Rte_Send`, `Rte_Receive` | runnable이 직접 호출. **explicit read는 category 1B/2만** |
| | Implicit (`SRS_Rte_00128`, `SRS_Rte_00129`) | `Rte_IRead`, `Rte_IWrite`, `Rte_IWriteRef`, `Rte_IInvalidate`, `Rte_IStatus` | runnable 시작 전 read / 종료 후 write를 RTE가 자동 수행 |
| **버퍼 semantic** | Unqueued(data) | `Rte_Read`/`Rte_Write` | last-is-best. data element당 **single data set**, overwrite |
| | Queued(event) | `Rte_Receive`/`Rte_Send` | FIFO queue. `queueLength`로 크기 결정 (최소 1) |

- explicit/implicit **동시 사용 가능**(한 data element에 둘 다 가능).
- **implicit read** (`SWS_Rte_06000`, `06001`): runnable 시작 시점 데이터가 제공되고, **runnable 실행 중 데이터는 바뀌지 않는다.**
  - category 1A/1B는 유한 실행시간 보장. category 2는 실행 중 다른 task가 preempt할 수 있어, RTE가 **preemption area 단위 버퍼**로 consistency를 보장한다.
- **implicit write**: runnable 안에서 `Rte_IWrite`를 어느 시점에 호출하든 **runnable 종료 시점**에 flush된다. 여러 번 쓰면 **마지막 값만**(last-is-best).
  - preemption area buffer는 task 시작 시 global buffer 복사본으로 초기화되고, runnable 종료 시 global buffer로 copy back (`SWS_Rte_08418`).
  - `Rte_IWrite`를 한 번도 안 부른 경우: 첫 진입은 initValue, 이후 진입은 직전에 쓴 값 유지.
- **`Rte_IWriteRef`**: implicit write 대상의 **참조(pointer)** 를 얻어 직접 쓸 때 쓴다. **쓰기 전용** — 읽으려면 `Rte_IRead`를 써야 한다.

### Explicit API 구분 (sender/receiver)

| 목적 | Unqueued(data) | Queued(event) |
|---|---|---|
| Sender → | `Rte_Write` (즉시 전송 요청) | `Rte_Send` (queue enqueue 시도) |
| Receiver ← | `Rte_Read` / `Rte_DRead` | `Rte_Receive` |
| 완료 확인 | `Rte_Feedback`(send 완료), `Rte_IsUpdated`(갱신 여부) | `Rte_Receive`의 반환값 / `Rte_IsUpdated` |
| 무효화 | `Rte_Invalidate` | - |

- `Rte_DRead`: direct read — buffering 없이 직접 접근(가능한 경우 최적화).
- `Rte_IsUpdated`: 마지막 read 이후 새 데이터 도착 여부(update flag). 4.3.1.13.
- `Rte_Feedback`: explicit send 완료(transmission acknowledgement) 확인. 4.3.1.6.
- `Rte_Invalidate`: sender가 data element를 invalid 상태로 만든다(4.3.1.8). invalid를 read하면 status code로 통지 가능. `handleInvalid` 설정에 따라 keep/replace, `handleNeverReceived`에 따라 never-received status 처리.

---

## 2. Buffering (4.3.1.10)

### 2.1 Last-is-best (data, `swImplPolicy` ≠ queued)

| 요구사항 | 내용 |
|---|---|
| `SWS_Rte_02515` | S/R 버퍼링은 **receiver 측**에서 수행 (COM sender 측 버퍼링 가능성과 별개) |
| `SWS_Rte_02516` | data element instance별 **single data set** = single element queue with overwrite |
| `SWS_Rte_02517` | 이 data set을 **initValue**로 초기화 |
| `SWS_Rte_02518` | implicit/explicit read 모두 **마지막 수신값** 반환 |

- 새 값이 오면 이전 값을 덮어쓴다. 과거 이력은 보존되지 않는다.
- RTE는 lower layer(COM 등)를 이용해 buffer를 구현할 수 있다.

### 2.2 Queueing (event, `swImplPolicy = queued`)

| 요구사항 | 내용 |
|---|---|
| `SWS_Rte_02521` | event-like data element마다 **receive queue** 구현. 크기 = QueuedReceiverComSpec.queueLength |
| `SWS_Rte_02522` | **FIFO**: 뒤에 쓰고, 앞에서 consuming read |
| `SWS_Rte_02523` | queue가 가득 찬 상태에서 새 event 도착 → **event를 버리고 error flag set**. 다음 explicit read에서 status로 통지 |
| `SWS_Rte_02525` | 빈 queue를 poll하면 **`RTE_E_NO_DATA`** 반환 |
| `SWS_Rte_02526` | queueLength ≤ 0은 reject (최소 1) |

- **inter-ECU event**는 receiver queue가 충분해도 loss가 날 수 있다 — COM 처리 타이밍을 맞춰야 한다.
- queued data element가 여러 `DataReceivedEvent`에 연결되면 **runnable이 queue를 모두 dequeue할 책임**이 있다. (4.2.3)

---

## 3. Transmission Acknowledgement · Timeout (4.3.1.6~4.3.1.7)

### 3.1 Transmission acknowledgement (4.3.1.6)

- explicit send 완료 결과는 **feedback**으로 수집: WaitPoint wakeup, explicit/implicit read, 또는 runnable activation.
- 여러 data item을 보낸 경우 상태 정보는 **last-is-best**로 버퍼링된다. data item을 보내면 status는 reset (`SRS_Rte_00122`).
- `DataSendCompletedEvent`(explicit), `DataWriteCompletedEvent`(implicit)가 acknowledgement 이벤트.

### 3.2 Communication timeout (4.3.1.7)

- `aliveTimeout`이 있으면 **네트워크로 전송되는 data semantic element**의 적시 수신을 모니터링 (`SWS_Rte_08061`).
  - timeout 시 **마지막으로 정상 수신한 값**을 SWC에 제공하고, implicit/explicit status information으로 timeout 상태를 전달.
- `aliveTimeout = 0` → timeout monitoring 없음 (`SWS_Rte_03759`).
- **같은 ECU의 다른 partition 간 통신**이면 `aliveTimeout`이 있어도 timeout monitoring이 **비활성화**된다 (partition stop/restart는 timeout 대신 partition 상태로 다룸, `SWS_Rte_02710`).
- 수신 SWC 쪽 `handleTimeoutType`:
  - `none`: 최신 수신값 유지
  - `replace`: `NonqueuedReceiverComSpec`의 **initValue**로 대체
- 이 경우 관련 ComSignal의 `ComRxDataTimeoutAction = NONE`이어야 RTE가 마지막 수신값에 접근할 수 있다.

---

## 4. Invalidation · Filters · Update/Never-received (4.3.1.8~4.3.1.13)

### 4.1 Invalidation (4.3.1.8)

- sender가 data element를 **invalid**로 만들 수 있고, 수신자는 invalid 상태를 알 수 있어야 한다.
- `Rte_Invalidate()` 사용이 의도된다. invalid value를 직접 parameter로 넘기는 것은 `dontInvalidate`일 때만 허용.
- invalid 수신 시 runnable activation으로 통지 가능, read 시 API status code로 invalid 통지.
- invalid/initValue/never-received 조합별 세부 규칙(08005, 08008, 08009, 08046 등)은 SWC template 설정에 따른다.

### 4.2 Filters (4.3.1.9)

- **receiver-side value-based filter**는 unqueued S/R에 대해 지원 (`SWS_Rte_05503`).
- 필터 알고리즘은 OSEK COM 3.0.2 계열. **unsigned integer/enum 호환 신호에만** 허용, 복합 타입은 불가.
- **inter-ECU**는 **COM이 필터링**, **intra-ECU/inter-partition**은 **RTE가 직접** 필터링 (`SWS_Rte_05500`).
- filtered buffer / unfiltered buffer 구분, 같은 data element라도 port별 필터가 다르면 **별도 filtered buffer** (`SWS_Rte_08077`~`08079`).

### 4.3 Update flag / Never received (4.3.1.12~4.3.1.13)

- **Update flag**: unqueued data element가 system start(또는 partition start) 이후 갱신됐는지 여부. `Rte_IsUpdated` (5.6.35), `Rte_IStatus`(5.6.22).
- **Never received status**: 아직 수신한 적 없음을 나타내는 상태. receiver com spec의 `handleNeverReceived`로 처리 방법을 정한다.

---

## 5. Inter-ECU Representation · TP (4.3.1.14~4.3.1.17, 4.3.6)

- **Dynamic data type**(4.3.1.14): 가변 길이(`uint8[n]`) 데이터는 `Rte_Receive`/dynamic API로 처리.
- **Inter-ECU TP**(4.3.1.15): 큰 payload는 TP(Transport Protocol) 경유. `Rte_Write`/`Rte_Read`는 그대로이고, 실제 전송은 COM/LdCom이 담당.
- **Array of bytes**(4.3.1.16): `uint8` array 전송 — Transformer 시 `uint8 array` API 계약.
- **Network representation**(4.3.6): ISignal의 `networkRepresentationProps`/`physicalProps`로 dataTypePolicy에 따라 **RTE가 송신/수신 ECU에서 변환**할 수 있다. (`override`/`legacy`는 RTE가 변환, `networkRepresentationFromComSpec`은 ComSpec의 networkRepresentation 사용, 없으면 변환 없음)
- **PortInterface element mapping / data conversion**(4.3.5): 포트 인터페이스 shortName이 안 맞거나 타입이 다르면 `PortInterfaceMapping`으로 element 매핑/변환. **수신(R-port) ECU의 RTE에서 변환** 수행 (1:n에서 sender에서 변환하면 비효율적이므로). 매핑 없이 불일치면 generator reject.
- **Multiplicity** (4.3.1.4): 1:n / n:1 모두 지원, RTE는 송신자/수신자 실행을 조율하지 않는다.

---

## 6. 체크 질문

1. explicit read가 가능한 runnable category는? (1B/2)
2. implicit read/write의 시점은 각각 언제인가?
3. `Rte_IWriteRef`로 읽을 수 있는가? (쓰기 전용)
4. unqueued와 queued의 버퍼 semantic 차이는?
5. queue가 가득 찼을 때 RTE는? (`RTE_E_LIMIT`/error flag + event discard, 다음 read에 통지)
6. 빈 queue poll 반환값은? (`RTE_E_NO_DATA`)
7. 버퍼링은 어느 쪽에서? (`SWS_Rte_02515`) 그 이유는?
8. `aliveTimeout=0`의 의미와 inter-partition timeout 미적용 규칙은?
9. timeout 시 `handleTimeoutType`의 `none`/`replace` 차이는?
10. 필터는 누가 수행하는가? (inter-ECU=COM, intra/inter-partition=RTE)
11. implicit write에서 여러 번 쓰면 어떤 값이 남나? (마지막 값)
12. `DataSendCompletedEvent`/`DataWriteCompletedEvent`는 각각 explicit/implicit 중 어디에?

---

## 7. 연결 문서

- C/S: [`S4_Communication_ClientServer.md`](S4_Communication_ClientServer.md)
- 데이터 일관성: [`S4_Communication_DataConsistency.md`](S4_Communication_DataConsistency.md)
- API: [`S6_API_RTE_API_Reference.md`](S6_API_RTE_API_Reference.md)
- 다이어그램: [`../06_Diagrams/S4_Communication_communication.md`](../06_Diagrams/S4_Communication_communication.md)
- SWS RTE: [`../03_RTE_Spec/README.md`](../03_RTE_Spec/README.md) §5.1
