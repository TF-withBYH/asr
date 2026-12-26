# IOC 상세 — Inter-OS-Application Communicator API/Semantics

> 근거: SWS OS **7.10** (p108~116), **8.5** (p173~185), **8.6.2** (p186), **9.6** (p198~201), **10.3** (p243~248), **7.9.15** (`StartOS` IOC 초기화 `SWS_Os_00611`)
> 관련: [`S4_MultiCore_Core_and_Partition.md`](../01_Concept/S4_MultiCore_Core_and_Partition.md) §5 · [`S4_MultiCore_multicore_ioc.md`](../06_Diagrams/S4_MultiCore_multicore_ioc.md) §4~5 · [`S6_API_OS_Generation_Consistency.md`](S6_API_OS_Generation_Consistency.md) · [`Sx_연계_OSAL_RTE_Interaction.md`](Sx_연계_OSAL_RTE_Interaction.md) · [`Sx_연계_RTE_Companion.md`](../04_Related_Modules/Sx_연계_RTE_Companion.md)

---

## 0. 한 줄 요약

> **IOC는 OS의 일부**로, **서로 다른 OS-Application(= partition/코어 경계) 사이의 Sender/Receiver 통신**을 OS가 대신 처리해 주는 메커니즘이다 (`SWS_Os_00671`).
> 통신 semantic은 두 가지: **data(last-is-best, `IocWrite`/`IocRead`)** 와 **event(queued, `IocSend`/`IocReceive`)**.
> RTE generator가 IOC 설정을 만들고, OS generator가 `Ioc.h`와 코드를 생성한다.

---

## 1. 위치와 경계

- 통신 3계층: 같은 OS-App 내부 = RTE 직접 / **다른 OS-App(같은 코어·다른 코어) = IOC** / 다른 ECU = COM.
- IOC는 **OS의 일부**다 (SWS_Os_00671). 같은 코어의 메모리 보호 파티션 경계와 다른 코어 경계 모두에서 동작한다.
- **Sender/Receiver만** IOC가 직접 지원한다. Client/Server는 RTE가 S/R로 변환해 IOC를 사용한다.
- 같은 OS-Application 내부 통신에는 IOC를 사용하지 않는다.
- IOC API는 **data-specific generated API**로 `Ioc.h`에 선언된다.

---

## 2. 두 가지 Semantic

| Semantic | 송신 API | 수신 API | 동작 | Return 후보 |
|---|---|---|---|---|
| **data (last-is-best)** | `IocWrite` / `IocWriteGroup` | `IocRead` / `IocReadGroup` | 항상 **가장 최근에 쓴 데이터**를 읽음. 이전 값은 덮어씀 | `IOC_E_OK`, `IOC_E_LENGTH`(송신) |
| **event (queued)** | `IocSend` / `IocSendGroup` | `IocReceive` / `IocReceiveGroup` | 송신할 때마다 내부 queue에 쌓임. **전달 순서 보장**(같은 코어/동일 sender) | `IOC_E_OK`, `IOC_E_LIMIT`(send, queue full), `IOC_E_LENGTH`, `IOC_E_NO_DATA`(receive, queue empty), `IOC_E_LOST_DATA`(receive, overlayed) |

- 상세 의미는 [`S4_MultiCore_Core_and_Partition.md`](../01_Concept/S4_MultiCore_Core_and_Partition.md) §5, SWS OS 7.10.3 참조. `event`의 "queue full"은 수신자가 송신자보다 느리거나 `OsIocBufferLength`가 작을 때 발생한다.

```mermaid
flowchart LR
    subgraph OA1["OS-Application A (sender)"]
        S["IocWrite / IocRead<br/>(data, last-is-best)"]
        Q["IocSend / IocReceive<br/>(event, queued)"]
    end
    subgraph OA2["OS-Application B (receiver)"]
        R1["IocRead"]
        R2["IocReceive"]
        CB["OsIocReceiverPullCB<br/>(선택)"]
    end
    S -->|"buffer (최신값 1개)"| R1
    Q -->|"queue (순서 보장)"| R2
    R1 -.-> CB
    R2 -.-> CB
```

---

## 3. API 정리 (SWS OS 8.5, 8.6.2)

### 3.1 송신

| API | Semantic | 반환값 | 비고 |
|---|---|---|---|
| `Std_ReturnType IocSend_<IocId>[_<SenderId>](<Data> IN, [uint16 numberOfBytesIN])` | event (queued) | `IOC_E_OK`, `IOC_E_LIMIT`, `IOC_E_LENGTH` | N:1에서 `<SenderId>`로 sender 구분. 1:1이면 생략 |
| `Std_ReturnType IocWrite_<IocId>[_<SenderId>](<Data> IN, [uint16 numberOfBytesIN])` | data | `IOC_E_OK`, `IOC_E_LENGTH` | |
| `Std_ReturnType IocSendGroup_<IocId>(<Data1> IN1, ..., ...)` | event (queued) | `IOC_E_OK`, `IOC_E_LIMIT`, `IOC_E_LENGTH` | 1:1 그룹 전송 |
| `Std_ReturnType IocWriteGroup_<IocId>(<Data1> IN1, ..., ...)` | data | `IOC_E_OK`, `IOC_E_LENGTH` | |

- **비동기 semantic**: 송신자는 수신자가 데이터를 읽을 때까지 기다리지 않는다 (`SWS_Os_00719`, `00729`).
- 단, 함수가 반환할 때는 데이터가 **공유 RAM/통신 매체로 완전히 복사되었다**는 것이 보장된다 (`SWS_Os_00720`, `00730`).
- `IocSend`/`IocSendGroup`은 event semantic에서 **전달 순서**를 보장한다 (`SWS_Os_00721`, `00731`).
- 데이터 무결성(data integrity)을 보장하며 OS-Application 보호 경계를 넘는다 (`SWS_Os_00722`, `00732`).
- 파라미터 전달: primitive는 by value, array는 array base pointer, 기타는 by reference (`SWS_Os_00723`, `00733`). `IocSend`/`IocWrite`는 반환 시점에 **파라미터를 재사용해도 안전**함을 보장한다 (`SWS_Os_00724`, `00734`).
- `IOC_E_LIMIT`(queue full)이면 해당 데이터는 queue에 들어가지 않았고, 수신 측 다음 `IocReceive`에서 `IOC_E_LOST_DATA` overlayed error로 드러난다 (`SWS_Os_00726`, `00736`, `00745`, `00753`).
- queue 크기는 `OsIocBufferLength` (`SWS_Os_00727`, `00737`).
- `numberOfBytesIN`이 buffer 크기 초과이거나 0이면 `IOC_E_LENGTH` (API 설명).

### 3.2 수신

| API | Semantic | 반환값 | 비고 |
|---|---|---|---|
| `Std_ReturnType IocReceive_<IocId>(<Data> OUT, [uint16* numberOfBytesOUT])` | event (queued) | `IOC_E_OK`, `IOC_E_NO_DATA`, `IOC_E_LOST_DATA` | 데이터 없으면 `IOC_E_NO_DATA` (`SWS_Os_00744`) |
| `Std_ReturnType IocRead_<IocId>(<Data> OUT, [uint16* numberOfBytesOUT])` | data | `IOC_E_OK` | **항상 마지막 사용 가능한 데이터**를 전달 (`SWS_Os_00741`) |
| `Std_ReturnType IocReceiveGroup_<IocId>(<Data1> OUT1, ..., ...)` | event (queued) | `IOC_E_OK`, `IOC_E_NO_DATA`, `IOC_E_LOST_DATA` | |
| `Std_ReturnType IocReadGroup_<IocId>(<Data1> OUT1, ..., ...)` | data | `IOC_E_OK` | `SWS_Os_00749` |
| `Std_ReturnType IocEmptyQueue_<IocId>(void)` | event (queued) | `IOC_E_OK` | 해당 IOC queue를 비움. **queued 통신에는 반드시 존재**(`SWS_Os_00755`), 효율적 queue 삭제 (`SWS_Os_00756`) |

- 수신 함수는 반환 시 OUT 파라미터가 **안전하게 사용 가능**함을 보장한다 (`SWS_Os_00742`, `00750`). OUT은 array면 array base pointer, 기타는 by reference (`SWS_Os_00803`, `00804`).
- `IOC_E_LOST_DATA`는 반환된 데이터 자체에 오류가 있다는 뜻이 아니라, 송신 측 overflow로 일부 데이터가 유실됐음을 알리는 overlayed error다 (`SWS_Os_00745`, API 설명).

### 3.3 Reentrancy / 호출 규칙

- `IocSend`/`IocWrite`/group/`IocReceive`/`IocRead`/group은 **sender(또는 receiver)별로 생성된 함수**다.
  - 같은 sender/receiver에 속한 서로 다른 runnable entity에서 **동시에 호출하면 non-reentrant**(직렬화 보장 안 됨).
  - **다른 sender/receiver의 함수끼리는 병렬 호출 가능**.
- `IocEmptyQueue`는 **non-reentrant**.
- IOC는 호출 시 block/wait하지 않는다. (queue full/empty는 상태 반환)

---

## 4. Notification / Pull Callback

| 항목 | 내용 | 근거 |
|---|---|---|
| 설정 | `OsIocReceiverPullCB` 속성에 callback 함수 이름을 설정 | `SWS_Os_00740`, `00757`, `00758` |
| 호출 시점 | 수신 코어에서 **데이터 전송 1건마다** IOC가 callback 호출 | `SWS_Os_00740`, `00748`, `00757` |
| Semantic | queued와 unqueued **둘 다** 지원 | `SWS_Os_00761` |
| 권한 | 수신 OS-Application의 접근 권한으로 실행 | `SWS_Os_00760` |
| 이름 | µC 전체에서 유일해야 함. 예: `Rte_IocReceiveCB_<IocId>` | `SWS_Os_00759` |
| prototype | `void <ReceiverPullCB>(void)` (`Os.h`) | SWS OS 8.6.2 |

- RTE 입장에서 pull notification은 `Rte_IocReceiveCB_<Id>` 같은 callback으로 연결되어, 수신 측 RTE가 IOC에서 데이터를 pull(`IocReceive`/`IocRead`)하도록 한다.
- 시퀀스 예시는 SWS OS **9.6** (p198~201):
  - 9.6.1 LastIsBest communication
  - 9.6.2 Queued communication without pull callback
  - 9.6.3 Queued communication with pull callback

```mermaid
sequenceDiagram
    autonumber
    participant S as Sender (OS-App A)
    participant IOC as IOC (OS)
    participant R as Receiver (OS-App B)
    participant CB as ReceiverPullCB

    S->>IOC: IocSend_<Id>(data)  (event semantic)
    IOC->>IOC: queue에 저장 (가득 차면 IOC_E_LIMIT, 데이터 미저장)
    IOC->>CB: pull callback (설정 시, 수신 코어)
    CB->>R: 수신 처리 트리거 (RTE)
    R->>IOC: IocReceive_<Id>(&data)
    alt 데이터 있음
        IOC-->>R: IOC_E_OK + data
    else queue 비어 있음
        IOC-->>R: IOC_E_NO_DATA
    end
```

---

## 5. 설정·생성

| 단계 | 담당 | 내용 |
|---|---|---|
| 1. IOC 통신 설정 | 통합자/RTE 설정 | `OsIoc` 하위 `OsIocCommunication`, `OsIocSenderProperties`, `OsIocReceiverProperties`, `OsIocDataProperties` (SWS OS 10.3.1~10.3.5) |
| 2. IOC configuration description 생성 | **RTE generator** | RTE 설정에서 IOC 통신/queue/semantic 정보를 OS용 설정으로 전달 |
| 3. 코드 생성 | **OS generator** | `Ioc.h`, `IocSend_<Id>`/`IocReceive_<Id>` 등 data-specific API와 IOC 구현 생성 |
| 4. 초기화 | OS (`StartOS`) | IOC가 설정돼 있으면 `StartOS()`가 IOC 데이터 구조를 초기화 (`SWS_Os_00611`) |

관련 설정 파라미터(개념): `OsIocBufferLength`(queue 크기), `OsIocReceiverPullCB`(pull callback 이름), sender/receiver/communication/data properties, queued/unqueued semantic, 초기값.
→ 컨테이너 전체 목록은 [`S1_Core_OS_Entities.md`](../01_Concept/S1_Core_OS_Entities.md) §5 (10.3.x) 참조.

---

## 6. 제약과 헷갈리는 포인트

1. **IOC는 다른 OS-Application과의 통신에만** 쓴다. 같은 OS-App 내부는 RTE가 직접 처리한다.
2. **Sender/Receiver만** 지원한다. C/S는 RTE가 S/R로 변환한다.
3. **`IocSend`(queued/event)와 `IocWrite`(data/last-is-best)는 다르다.** `IocReceive`는 queue가 비면 `IOC_E_NO_DATA`, `IocRead`는 항상 최신값을 준다.
4. **queue full은 송신 측 `IOC_E_LIMIT`, 수신 측 `IOC_E_LOST_DATA`** 로 나타난다.
5. **같은 sender/receiver 함수는 동시 호출 금지(non-reentrant)**, 다른 sender/receiver 함수는 병렬 가능.
6. IOC API는 asynchronous semantic이지만, **반환 시점에는 데이터 전송(복사)이 완료**되어 있다.
7. `IocEmptyQueue`는 queued 통신에 필수로 생성된다.
8. pull callback(`OsIocReceiverPullCB`)은 **수신 코어**에서 호출되고 수신 OS-App 권한으로 실행된다.
9. IOC는 OS의 일부이며, 설정은 RTE generator → OS generator 순으로 전달된다.

---

## 7. 체크 질문

1. IOC가 필요한 경계와 필요 없는 경계는?
2. `IocSend`/`IocReceive`와 `IocWrite`/`IocRead`의 semantic 차이는?
3. queued 통신에서 queue가 가득 차면 송신/수신 측에서 각각 어떤 값이 반환되나?
4. `IocReceive`가 `IOC_E_NO_DATA`를 반환하는 조건은? `IocRead`는?
5. `IocSend`가 반환됐을 때 데이터 전송은 어디까지 보장되나?
6. `IocSend_<Id>`의 reentrancy 규칙은?
7. Receiver pull callback은 어디에 설정하고 어느 권한/코어에서 실행되나?
8. `IocEmptyQueue`는 어떤 통신에 생성되고 reentrancy는?
9. IOC API 생성의 입력과 출력은 각각 무엇인가?
10. SWS OS 9.6의 IOC 시퀀스 3가지는 무엇인가?

---

## 8. 관련 스펙 / 문서

- SWS OS **7.10** (p108~116), **8.5** (p173~185), **8.6.2** (p186), **9.6** (p198~201), **10.3** (p243~248)
- SWS OS **7.9.15** (`SWS_Os_00611` StartOS IOC 초기화)
- [`S4_MultiCore_Core_and_Partition.md`](../01_Concept/S4_MultiCore_Core_and_Partition.md) §5 — IOC 기본/제약
- [`S4_MultiCore_multicore_ioc.md`](../06_Diagrams/S4_MultiCore_multicore_ioc.md) §4~5 — IOC sequence/필요성
- [`S1_Core_OS_Entities.md`](../01_Concept/S1_Core_OS_Entities.md) §3, §5 — `OsIoc*` 컨테이너
- [`S6_API_OS_Generation_Consistency.md`](S6_API_OS_Generation_Consistency.md) §1 — RTE→OS generator 연결
- [`Sx_연계_OSAL_RTE_Interaction.md`](Sx_연계_OSAL_RTE_Interaction.md) §3 — RTE/OS 역할 분담
- [SWS OS PDF](../../../SWS/OS_RTE/AUTOSAR_SWS_OS.pdf) · [OS 요구사항 요약 xlsx](../03_OS_Spec/AUTOSAR_SWS_OS_Summary.xlsx)
