# 02_Requirements — OS 요구사항 (SRS Ch4)

> 원본: [`AUTOSAR_SRS_OS.pdf`](AUTOSAR_SRS_OS.pdf)
> 요구사항/설정 Excel: [`../03_OS_Spec/AUTOSAR_SWS_OS_Summary.xlsx`](../03_OS_Spec/AUTOSAR_SWS_OS_Summary.xlsx)
> 읽을 범위: **4 Requirement Specification (p11~34)**
> 추적성: 5 Requirements Tracing (p35~39)

---

## 1. SRS 구조

| 절 | 페이지 | 내용 | 읽는 포인트 |
|---|---|---|---|
| 4.2 Real-Time Operating System | p12~14 | OSEK 호환, OS-Application, interrupt mask, vector table | core OS |
| 4.3 Statically Defined Scheduling | p15~16 | Schedule Table, switch, global time sync | time-triggered |
| 4.4 Monitoring Facilities | p17 | stack monitoring | best-effort detection |
| 4.5 Protection Facilities | p18~23 | memory/timing/service protection, ProtectionHook | fault containment |
| 4.6 Timer Services | p24 | software counter tick/cascade | counter abstraction |
| 4.7 Scalability | p25 | SC1~SC4 | feature scaling |
| 4.8 Application Error Handling | p26~27 | terminate/restart OS-Application | recovery |
| 4.9 General Multi-Core issues | p28~30 | locatable entity, core assignment | multi-core basics |
| 4.10 Assignment of runtime objects | p30~31 | OS-Application ↔ core | config rules |
| 4.11 Startup of Multi-Core | p31~32 | master/slave, StartCore | boot |
| 4.12 Shutdown of Multi-Core | p32~33 | ShutdownAllCores | shutdown |
| 4.13 Configuration of Multi-Core | p33~34 | common config, IDs | integration |

---

## 2. 핵심 요구사항 ID / 내용

### 2.1 Core OS

| ID | 요구 내용 |
|---|---|
| `SRS_Os_00097` | OS는 **OSEK OS API와 backward compatible** 해야 한다. |
| `SRS_Os_11001` | OS는 **fault isolation/recovery를 위한 partition(OS-Application)** 을 제공해야 한다. |
| `SRS_Os_11018` | `StartOS()` 전과 `ShutdownOS()` 후에도 **interrupt mask function** 을 제공해야 한다. |
| `SRS_Os_11019` | OS generation tool이 **interrupt vector table** 을 생성해야 한다. |

### 2.2 Scheduling

| ID | 요구 내용 |
|---|---|
| `SRS_Os_00098` | OS는 **statically configurable schedule table** 을 optional service로 제공해야 한다. |
| `SRS_Os_00099` | 서로 다른 schedule table 간 **switch mechanism** 을 제공해야 한다. |
| `SRS_Os_11002` | schedule table을 **global system time base** 와 동기화할 수 있어야 한다. (hard/soft sync) |

### 2.3 Monitoring

| ID | 요구 내용 |
|---|---|
| `SRS_Os_11003` | OS는 **task/ISR별 stack usage/overflow** 를 monitoring할 수 있어야 한다. |

### 2.4 Protection

| ID | 요구 내용 |
|---|---|
| `SRS_Os_11005` | OS-Application이 다른 OS-Application의 **memory를 수정하지 못하도록** 해야 한다. |
| `SRS_Os_11006` | 같은 OS-Application 내 task/ISR은 **shared memory로 데이터 교환** 할 수 있어야 한다. |
| `SRS_Os_11007` | OS-Application이 **shared code** 를 실행할 수 있어야 한다. |
| `SRS_Os_11000` | (선택) OS-Application memory를 다른 OS-Application의 **read access로부터** 보호할 수 있다. |
| `SRS_Os_11008` | **timing fault** 가 다른 OS-Application으로 전파되지 않아야 한다. (execution time, arrival rate) |
| `SRS_Os_11009` | system service 호출로 **OS가 corruption되지 않아야** 한다. |
| `SRS_Os_11010` | OS-Application이 **소유하지 않은 OS object를 수정하지 못하도록** 해야 한다. |
| `SRS_Os_11011` | OS-Application이 OS가 관리하는 **control register를 직접 수정하지 못하도록** 해야 한다. |
| `SRS_Os_11012` | protection feature에 **scalability** 를 제공해야 한다. |
| `SRS_Os_11013` | **protection error 발생을 runtime에 통지** 해야 한다. |
| `SRS_Os_11014` | protection error에 대해 **OS/OS-Application/task-ISR 수준 recovery action** 을 선택할 수 있어야 한다. |

### 2.5 Timer / Scalability / Error Handling

| ID | 요구 내용 |
|---|---|
| `SRS_Os_11020` | **software counter를 tick** 하는 표준 interface를 제공해야 한다. |
| `SRS_Os_11021` | 하나의 hardware counter에서 **여러 software counter를 cascade** 할 수 있어야 한다. |
| `SRS_Os_11016` | OS는 generation tool로 설정 가능한 **SC1~SC4 scalability** 를 제공해야 한다. |
| `SRS_Os_11022` | OS-Application을 **terminate** 하는 mechanism을 제공해야 한다. |
| `SRS_Os_11023` | OS-Application을 **restart** 하는 mechanism을 제공해야 한다. |

### 2.6 Multi-Core

| ID | 요구 내용 |
|---|---|
| `SRS_Os_80001` | OS는 **multiple closely coupled cores** 를 관리할 수 있어야 한다. |
| `SRS_Os_80003` | multi-core extension은 **single-core와 동일한 기능** 을 제공해야 한다. |
| `SRS_Os_80005` | OS-Application/Task/ISR을 **core에 assign** 할 수 있어야 한다. |
| `SRS_Os_80006` | **startup** 은 master/slave 개념으로 동작해야 한다. |
| `SRS_Os_80007` | **shutdown** 은 어느 코어에서든 trigger될 수 있어야 한다. |
| `SRS_Os_80008` | 모든 코어가 **common OS configuration** 을 공유해야 한다. |
| `SRS_Os_80011` | OS가 제어하는 **core 수를 설정** 할 수 있어야 한다. |
| `SRS_Os_80013` | multi-core service 동작이 single-core와 **동일** 해야 한다. (cross-core 제약 포함) |
| `SRS_Os_80015` | **cross-core task activation** mechanism을 제공해야 한다. |
| `SRS_Os_80016` | **event mechanism이 cross-core로** 동작해야 한다. |
| `SRS_Os_80018` | 여러 코어의 task를 **synchronize** 할 방법이 있어야 한다. |
| `SRS_Os_80020` | **data exchange mechanism** (IOC)을 제공해야 한다. |
| `SRS_Os_80021` | multi-core 환경에서 **deadlock-free mutual exclusion** 을 제공해야 한다. |
| `SRS_Os_80022/80023` | task가 없을 때 idle 동작을 선택할 수 있어야 한다. |
| `SRS_Os_80026/80027` | 임의의 코어를 **start/initialize** 할 수 있어야 한다. |

---

## 3. 읽는 방법

1. 요구사항을 **"core OS" / "scheduling" / "protection" / "multi-core"** 4묶음으로 나눈다.
2. `00097`(OSEK 호환)과 `11001`(OS-Application)이 전체의 뿌리다.
3. Protection은 `11005`(memory) → `11008`(timing) → `11009~11011`(service) → `11013/11014`(notify/recovery)
   순서로 읽는다.
4. Scalability `11016`은 SWS 7.11의 SC1~SC4 표와 함께 읽는다.
5. Multi-core는 `80006`(startup) → `80013`(service 동일성) → `80020`(IOC) → `80021`(spinlock) 순서로 읽는다.
6. SRS에 **"왜"** 가 부족한 부분은 SWS 7장과 EXP Layered Architecture로 보완한다.

---

## 4. 체크 질문

1. OSEK backward compatibility가 중요한 이유는?
2. OS-Application은 어떤 요구사항에서 나오나?
3. Schedule Table은 왜 optional service인가?
4. Stack monitoring과 memory protection의 차이는?
5. Timing fault 2종은?
6. Service protection이 막는 대상 3가지는?
7. Protection error 통지와 recovery는 각각 어떤 요구사항인가?
8. SC1~SC4는 어떤 요구사항에서 정의되나?
9. Multi-core에서 common configuration이 필요한 이유는?
10. IOC는 어떤 SRS 요구사항을 만족하나?
11. Spinlock은 어떤 SRS 요구사항과 연결되나?
12. `SRS_Os_80013`이 "동일 동작"을 요구하는 이유는?

---

## 5. 연결 문서

- 개념: [`../01_Concept/README.md`](../01_Concept/README.md)
- 구현 스펙: [`../03_OS_Spec/README.md`](../03_OS_Spec/README.md)
- 관련 모듈: [`../04_Related_Modules/README.md`](../04_Related_Modules/README.md)
