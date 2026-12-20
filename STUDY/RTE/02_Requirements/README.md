# 02_Requirements — RTE 요구사항 (SRS Ch4)

> 원본: [`AUTOSAR_SRS_RTE.pdf`](AUTOSAR_SRS_RTE.pdf)
> 요구사항/설정 Excel: [`../03_RTE_Spec/AUTOSAR_SWS_RTE_Summary.xlsx`](../03_RTE_Spec/AUTOSAR_SWS_RTE_Summary.xlsx)
> 읽을 범위: **4 Requirements on RTE (p20~105)**
> 추적성: 3 Requirements Tracing (p17~19)

---

## 1. SRS 구조

| 절 | 페이지 | 내용 | 읽는 포인트 |
|---|---|---|---|
| 4.1.1 Interaction with OS | p20~23 | OS 추상화, interrupt decoupling, task body, multi-core/IOC | RTE ↔ OS |
| 4.1.2 Interaction with COM | p24~27 | signal init, timeout, atomic transport, protocol, marshalling | RTE ↔ COM |
| 4.1.3 Interaction with SWC | p27~37 | multiple instance, PIM, Runnable category, data consistency | RTE ↔ SWC |
| 4.1.4 Interaction with BSW | p38~42 | BSW service component, mode, trigger | RTE ↔ BSW |
| 4.1.5 Generation of BSW Scheduler | p42~46 | SchM API generation | BSW Scheduler |
| 4.1.6 Measurement & Calibration | p47~49 | `Rte_Prm`, measurement | MC support |
| 4.1.7 General Requirements | p50~77 | mode, trigger, lifecycle, API, transformer, etc. | 폭넓은 기능 |
| 4.1.8 VFB Tracing | p78~79 | trace hook | 디버깅 |
| 4.1.9 SWC Init/Finalization | p80~81 | `Rte_Start`/`Rte_Stop`, init runnable | lifecycle |
| 4.1.10 API | p82~94 | API 요구 | API |
| 4.1.11 C/C++ API | p95 | C++ 지원 | language |
| 4.1.12 Init/Finalization Operation | p96 | lifecycle | |
| 4.1.13 Partition Restart/Termination | p96~97 | `Rte_PartitionTerminated` 등 | multi-partition |
| 4.1.14 Fault Operation | p98 | error handling | |
| 4.1.15 RTE Implementation Plug-Ins | p98~104 | RIPS | 고급 |
| 4.2 Non-Functional | p105 | 성능/자원 | |

---

## 2. 핵심 요구사항 ID / 내용

### 2.1 Interaction with OS

| ID | 요구 내용 |
|---|---|
| `SRS_Rte_00020` | RTE는 OS 기능을 SWC로부터 **추상화**해야 한다. SWC는 RTE service interface만 사용한다. |
| `SRS_Rte_00099` | RTE는 **interrupt context를 SWC로 전파하지 않아야** 한다. ISR notification은 task context runnable로 처리한다. |
| `SRS_Rte_00036` | partitioning 사용 시, 한 SWC instance의 Runnable은 **같은 OS-Application의 task**에 매핑되어야 한다. |
| `SRS_Rte_00049` | RTE generator는 Runnable/BswSchedulableEntity를 실행하는 **task body를 생성**해야 한다. |
| `SRS_Rte_00193` | Runnable monitoring을 위해 **task chaining**을 지원해야 한다. |
| `SRS_Rte_00210` | **inter-OS-Application communication**(다른 partition/core)을 지원해야 한다. |

### 2.2 Interaction with COM

| ID | 요구 내용 |
|---|---|
| `SRS_Rte_00068` | `INIT_VALUE`가 설정된 signal을 **초기화**해야 한다. |
| `SRS_Rte_00069` | blocking communication의 **timeout**을 runtime에 check해야 한다. |
| `SRS_Rte_00073` | data element/parameter를 **atomic unit**으로 송수신해야 한다. |
| `SRS_Rte_00082` | inter-ECU **client/server protocol**(message sequence)을 정의/구현해야 한다. |
| `SRS_Rte_00091` | inter-ECU data/parameter에 **공통 format(marshalling)** 을 사용해야 한다. |
| `SRS_Rte_00181` | internal/network data type 간 **conversion routine**을 생성할 수 있어야 한다. |
| `SRS_Rte_00246` | COM 외 **Efficient COM for large data(LdCom)** 를 지원해야 한다. |
| `SRS_Rte_00251` | transformer serialization 시 **uint8 array API**로 COM에 전달해야 한다. |

### 2.3 Interaction with SWC

| ID | 요구 내용 |
|---|---|
| `SRS_Rte_00011` | 같은 SWC type의 **multiple instance**를 지원해야 한다. |
| `SRS_Rte_00012` | binary SWC multiple instance는 **code를 공유**해야 한다. |
| `SRS_Rte_00013` | instance별 **PerInstanceMemory**를 제공해야 한다. |
| `SRS_Rte_00077` | PIM을 SWC description에 따라 **instantiate**해야 한다. |
| `SRS_Rte_00017` | 잘못된 RTE API 호출을 **compile time에 reject**해야 한다. |
| `SRS_Rte_00134` | Runnable category **1A, 1B, 2**를 지원해야 한다. |
| `SRS_Rte_00072` | Runnable을 연결된 **RTEEvent에 따라 start/resume**해야 한다. |
| `SRS_Rte_00160` | Runnable의 **debounced start**를 설정할 수 있어야 한다. |
| `SRS_Rte_00161` | Runnable의 **activation offset**을 설정할 수 있어야 한다. |
| `SRS_Rte_00031` | 한 SWC에 **multiple Runnable**을 지원해야 한다. |
| `SRS_Rte_00032` | SWC instance 내 **data consistency mechanism**(exclusive area)을 지원해야 한다. |
| `SRS_Rte_00046` | "runs inside" **exclusive area**를 지원해야 한다. |
| `SRS_Rte_00142` | **InterRunnableVariable**을 지원해야 한다. |

### 2.4 Mode / Trigger / Lifecycle

| ID | 요구 내용 |
|---|---|
| `SRS_Rte_00143` | **mode switch**를 지원해야 한다. (mode manager/user, disabling, ack) |
| `SRS_Rte_00213` | BSW module의 **mode switch**를 지원해야 한다. |
| `SRS_Rte_00214` | SWC/BSW **common mode machine**을 지원해야 한다. |
| `SRS_Rte_00162` | **external trigger event communication**을 지원해야 한다. |
| `SRS_Rte_00163` | **inter-runnable triggering**을 지원해야 한다. |
| `SRS_Rte_00216` | BSW **external trigger**를 지원해야 한다. |
| `SRS_Rte_00230` | BSW **inter-module entity triggering**을 지원해야 한다. |
| `SRS_Rte_00235` | **trigger queuing**을 지원해야 한다. |
| `SRS_Rte_00045` | RTE **initialization/finalization**을 지원해야 한다. |
| `SRS_Rte_00220` | RTE 초기화 전 Runnable activation을 막아야 한다. |
| `SRS_Rte_00211` | BSW Scheduler lifecycle을 지원해야 한다. |

### 2.5 API / Partition / Fault

| ID | 요구 내용 |
|---|---|
| `SRS_Rte_00098` / `00128` / `00129` | explicit / implicit communication API |
| `SRS_Rte_00075` | **PerInstanceMemory API** |
| `SRS_Rte_00147` | blocking communication timeout |
| `SRS_Rte_00079` | asynchronous C/S result/timeout |
| `SRS_Rte_00110` | C/S queue/buffering |
| `SRS_Rte_00139` | unconnected port 처리 |
| `SRS_Rte_00140` | object-code SWC 지원 |
| `SRS_Rte_00219` | task body generation input |
| `SRS_Rte_00255`~`00260` | partition restart/termination API |
| `SRS_Rte_00244` | fault operation |
| `SRS_Rte_00300`~`00317` | RIPS / shared mode queue / core sync |

---

## 3. 읽는 방법

1. 요구사항을 **"OS 연동" / "COM 연동" / "SWC 연동" / "Mode·Trigger" / "API·Lifecycle"** 5묶음으로 나눈다.
2. `00020`(OS 추상화)와 `00049`(task body)가 RTE의 뼈대다.
3. `00134`(Runnable category)와 `00072`(RTEEvent)가 스케줄링의 핵심이다.
4. `00032`/`00142`는 data consistency, `00143`/`00162`/`00163`은 mode/trigger다.
5. `00069`/`00073`/`00082`/`00091`은 통신 semantics, `00210`은 IOC다.
6. `00246`/`00251`은 대용량/transformer 통신이다.

---

## 4. 체크 질문

1. RTE가 OS를 추상화한다는 의미는?
2. interrupt context를 SWC로 전파하지 않는다는 것은?
3. task body를 RTE generator가 만드는 이유는?
4. Runnable category 1A/1B/2는 각각 무엇을 허용하나?
5. RTEEvent와 Runnable activation의 관계는?
6. explicit/implicit communication 요구사항은 각각 무엇인가?
7. C/S timeout과 queue 요구사항은?
8. mode switch 요구사항 3개는?
9. trigger 요구사항 4개는?
10. partition restart API 요구사항은?
11. RIPS는 어떤 요구사항인가?
12. RTE 초기화/종료 요구사항은?

---

## 5. 연결 문서

- 개념: [`../01_Concept/README.md`](../01_Concept/README.md)
- 구현 스펙: [`../03_RTE_Spec/README.md`](../03_RTE_Spec/README.md)
- 관련 모듈: [`../04_Related_Modules/README.md`](../04_Related_Modules/README.md)
