# VFB와 RTE의 역할 — ECU별로 생성되는 VFB 구현

> 근거: SWS RTE **2** (p73~78), **4.1** (p98~115), **2.4** (p78), EXP VFB
> 관련: [`S2_Generation_Contract_Generation.md`](S2_Generation_Contract_Generation.md) · [`S3_Scheduling_Runnable_RTEEvent_Task.md`](S3_Scheduling_Runnable_RTEEvent_Task.md) · [`../06_Diagrams/S1_VFB_architecture.md`](../06_Diagrams/S1_VFB_architecture.md) · [`../03_RTE_Spec/README.md`](../03_RTE_Spec/README.md) §3·§4 · [`../99_Cheatsheet/README.md`](../99_Cheatsheet/README.md) §1

---

## 0. 한 줄 요약

> **VFB는 SWC를 ECU/네트워크 배치와 무관하게 연결하는 '개념적 버스'이고, RTE는 그 VFB를 특정 ECU에서 실현한(ECU마다 하나 생성되는) 코드다.**
> RTE는 논리적으로 **① SWC 간 통신**과 **② SWC 스케줄링**이라는 두 부분으로 나뉘고, 스케줄링은 BSW Scheduler(SchM)와 강하게 결합되어 있다.

---

## 1. VFB → RTE 위치 구조

```mermaid
flowchart TB
    subgraph APP["Application SWC"]
        A["SWC A<br/>(Runnable, Port)"]
        B["SWC B<br/>(Runnable, Port)"]
    end
    subgraph RTE["RTE (ECU-specific generated)"]
        direction LR
        COM_P["통신<br/>S/R·C/S·Mode·Trigger·NvBlock"]
        SCH_P["스케줄링<br/>Runnable ↔ Task / RTEEvent"]
    end
    subgraph BSW["Basic Software"]
        OS["OS"]
        COM["COM / LdCom"]
        IOC["IOC (OS)"]
        NVM["NvM"]
        SCHM["BSW Scheduler (SchM)"]
        XF["Transformer"]
    end

    A -->|Port| RTE
    B -->|Port| RTE
    RTE --> OS
    RTE --> COM
    RTE --> IOC
    RTE --> NVM
    RTE --> XF
    RTE --- SCHM
```

- SWS RTE 2.1 원문: RTE는 **"AUTOSAR ECU architecture의 심장"**이며, **"AUTOSAR Virtual Function Bus(VFB)의 인터페이스를 특정 ECU에서 실현한 것"**이다.
- RTE는 **SWC 간 통신**을 가능하게 하는 인프라 서비스 + **SWC가 OS·통신 서비스 등 BSW 모듈에 접근하는 수단**이다.
- 역할은 크게 두 축으로 나뉜다.
  1. **SWC 간 통신** (communication)
  2. **SWC 스케줄링** (scheduling)
- BSW의 main function(=`BswSchedulableEntity`)을 스케줄링하는 **Basic Software Scheduler(SchM)**도 함께 고려해야 한다.
  같은 OS Task가 SWC와 BSW 모듈 스케줄링에 함께 쓰일 수 있어서 **RTE의 스케줄링 부분과 SchM은 깔끔히 분리되지 않는다.**
- RTE와 SchM은 **ECU마다 생성된다** — ECU에 최적화하기 위해서다. (`SRS_Rte_00023`)
  > 구현체에 따라 전부 생성 대신 전부/일부 설정(configuration)으로 대체할 수도 있다고 명시(SWS RTE 2.1 각주).

---

## 2. RTE가 하는 일 (책임 목록)

| 영역 | RTE의 책임 | 근거 절 |
|---|---|---|
| SWC 간 통신 | S/R, C/S, Mode switch, Trigger, NvBlock 상호작용 | 2.2.3, 4.3~4.5 |
| SWC ↔ BSW 통신 | Service port(ServiceSwComponent/ECU Abstraction/CDD) 연결 | 4.1.5~4.1.7 |
| 스케줄링 | Runnable을 RTEEvent에 따라 **활성화/웨이크업**, task body 생성 | 4.2, 5.7 |
| OS/COM/IOC/NvM/Transformer 사용 | SWC 대신 OS task/event/alarm/schedule table, COM signal, IOC, NvM, Transformer 호출 | 4.2, 4.3.4, 5.9, 5.10 |
| Mode 관리 | mode machine instance 유지, mode switch 순서/ack 처리 | 4.4 |
| BSW Scheduler 생성 | BswEvent → BswSchedulableEntity 실행, SchM API 생성 | 4.1.8, 6 |
| 데이터 일관성 | exclusive area, implicit buffer, IRV, PIM | 4.2.5, 4.3.1.5 |

- SWC는 **OS도 COM도 직접 접근할 수 없다.** 모든 접근은 AUTOSAR interface(=port)를 통하고 RTE의 통제 아래 있다. (`SRS_Rte_00020`) — 이는 OS와 통신 서비스에도 똑같이 적용된다.
- SWC는 **thread/task를 직접 만들 수 없다.** AUTOSAR application에는 "task"가 없고, **RunnableEntity**가 RTE에 의해 호출된다.

---

## 3. SWC · SWC Type · Instance

- **SWC type**은 인터페이스(Port)를 정의하고, ECU에 배치될 때 **instance**가 된다(Component Type → Component Prototype).
- 같은 SWC type을 같은 ECU에 여러 번 배치할 수 있다 = **multiple instantiation**.
  - RTE는 instance별 private state를 위한 **PerInstanceMemory(PIM)** 섹션을 지원한다.
- RTE는 **source-code SWC** (`SRS_Rte_00024`)와 **object-code SWC** (`SRS_Rte_00140`) 둘 다 지원한다. → 그래서 Contract phase(application header 선배포)가 필요하다. 상세는 [`S2_Generation_Contract_Generation.md`](S2_Generation_Contract_Generation.md).
- SWC 종류(4.1.3):

| 종류 | 특징 |
|---|---|
| `ApplicationSwComponentType` | 일반 application (ECU/location independent) |
| `SensorActuatorSwComponentType` | ECU HW 의존. 로컬 ECU Abstraction에만 직접 접근 가능, 원격 접근은 중간 SWC를 거친다 |
| `ServiceProxySwComponentType` | Service port proxy |
| `NvBlockSwComponentType` | NvM block 접근 |
| `ServiceSwComponentType` | AUTOSAR service (BSW) |
| `EcuAbstractionSwComponentType` | ECU Abstraction (BSW) |
| `ComplexDeviceDriverSwComponentType` | CDD (BSW, AUTOSAR interface 보유) |

- Port는 `PPort`(provide) / `RPort`(require) / `PRPort`로 분류되고, **PortInterface**가 통신 semantic을 정한다: S/R, C/S, ModeSwitch, Trigger, NvData.
- **ECU Abstraction/SensorActuator 제약**: RTE는 SWC와 ECU Abstraction 포트 간 통신을 SWC 간과 동일하게 생성하되, **원격 ECU의 ECU Abstraction으로 연결하는 구성은 reject**한다. (`SWS_Rte_02051`)

---

## 4. 통신 paradigm · 배치 · multiplicity

### 4.1 통신 paradigm (4.1.3 / 4.3)

| Paradigm | 의미 | 주 API/요소 |
|---|---|---|
| **Sender-Receiver** | message/data 전달 | `Rte_Read/Write/Send/Receive`, implicit `Rte_IRead/IWrite` |
| **Client-Server** | operation 호출(function invocation) | `Rte_Call`, `Rte_Result` |
| **Mode switch** | mode 전환 통지 | `Rte_Switch`, `Rte_SwitchAck`, `Rte_Mode` |
| **Trigger** | event 기반 activation | `Rte_Trigger`, `Rte_IrTrigger`, `SchM_Trigger` |
| **NvBlock** | NvM block 접근 | NvBlock SWC |

### 4.2 배치에 따른 4가지 통신 거리 (2.2.3.1)

| 배치 | 정의 | 특징 |
|---|---|---|
| **intra-task** | 같은 OS Task의 runnable끼리 | context switch 없음 |
| **inter-task** | 같은 Partition, 다른 Task | context switch 가능 |
| **inter-Partition** | 같은 ECU, 다른 Partition | context switch + 보호 경계(memory/timing/코어 격리) |
| **inter-ECU** | 다른 ECU | 본질적으로 동시성 존재, 통신 신뢰성 낮음 |

> **핵심**: 통신 semantic은 배치와 무관하게 유지된다. 같은 SWC 코드가 local이든 network든 수정 없이 동작한다. (그래서 Contract phase가 중요)

### 4.3 Multiplicity (2.2.3.4)

- **S/R**: `1:1`, `1:n`(한 sender, 여러 receiver) (`SRS_Rte_00028`), `n:1`(여러 sender, 한 receiver) (`SRS_Rte_00131`) 모두 지원. 단 **mode switch notification은 다중 sender 불가** (`SWS_Rte_02670`).
  - RTE는 다중 실행을 조율하지 않는다 — sender/receiver 동작은 서로 독립적이다.
- **C/S**: `n:1`(여러 client, 한 server)만 지원 (`SRS_Rte_00029`). **`1:n`(한 client, 여러 server) 미지원.**
- 어떤 multiplicity든 **연결 구현은 RTE가 책임**지므로 SWC는 구성(mapping)을 모른다.

---

## 5. Explicit / Implicit · Static Communication

- RTE는 S/R에 두 모드를 지원한다 (2.2.3.2).
  - **Explicit** (`SRS_Rte_00098`): SWC가 명시적 RTE API 호출로 송수신.
  - **Implicit** (`SRS_Rte_00128`, `SRS_Rte_00129`): runnable 실행 **전** RTE가 data를 자동 read, 실행 **후** 자동 write. runnable은 송수신을 시작하지 않는다.
- **Static communication only** (`SWS_Rte_06026`, `SRS_Rte_00025`):
  - 모든 통신 연결의 source/destination이 **RTE 생성 시점에 알려져 있어야** 한다.
  - **런타임 동적 재구성은 지원하지 않는다** (run-time/code overhead 때문에).
  - Variant handling은 "가능한 connector 집합(superset) 중 선택"이므로 static 범위 안에 포함된다.

---

## 6. 동시성(Concurrency) 모델

- SWC는 OS에 직접 접근할 수 없고, application에 task가 없다.
- **RunnableEntity** = VFB 정의로 "RTE가 시작할 수 있는 명령 sequence".
  - component는 보통 1개 이상의 runnable을 가진다 (`SRS_Rte_00031`). (runnable이 하나도 없는 SWC use case도 존재)
  - runnable은 **정확히 하나의 entry point**를 가진다.
- 모든 activity는 **RTEEvent** 발생에 따라 RTE가 runnable을 호출하면서 시작된다.
- RTEEvent 15종·Runnable category(1A/1B/2)·task mapping은 [`S3_Scheduling_Runnable_RTEEvent_Task.md`](S3_Scheduling_Runnable_RTEEvent_Task.md)에서 상세히 다룬다.

---

## 7. RTE Generator와 2단계 생성 (개요)

```mermaid
flowchart LR
    SWC["SWC Description<br/>Type + Internal Behavior"] --> CP["Contract Phase"]
    CP --> HDR["Rte_<SWC>.h<br/>(application header)"]
    ECUCFG["ECU Configuration<br/>+ System Description"] --> GP["Generation Phase"]
    HDR --> GP
    GP --> OUT["Rte.c / Rte.h / SchM / task body<br/>IOC config / Rte_PBcfg"]
```

- **Contract phase**: SWC type + Internal Behavior(API generation) → SWC별 **application header file** (`Rte_<SWC>.h`). SWC와 RTE 사이의 **계약(contract)**.
- **Generation phase**: 컴포넌트/배치/연결 정보 전체 → ECU별 **RTE 1개** (+ 필요 시 Ioc config) 생성.
- 2단계 모델 덕분에 **source-code SWC와 object-code SWC 둘 다** 같은 application header를 사용할 수 있다.
- 상세: [`S2_Generation_Contract_Generation.md`](S2_Generation_Contract_Generation.md)

---

## 8. 설계 결정 (SWS RTE 2.4) — 알아두면 좋은 전제

1. 이 문서는 **RTE 구현이 아니라 동작(behavior)을 규정**한다. 구현 세부는 명시적 RTE requirement가 아닌 한 스펙이 아니다.
2. 여러 vendor의 RTE가 **상호운용**해야 하므로 그 규약도 이 스펙 범위다.
3. **RTE는 runnable→OS task mapping을 스스로 도출할 정보가 없다** → mapping은 **RTE 입력(ECU configuration)으로 지정**한다.
4. **C++ 지원은 별도 OO API가 아니라 C RTE API를 C++에서도 쓸 수 있게** 하는 방식이다.
5. **Java는 지원하지 않는다.**
6. 메타모델 표현력은 높지만 실용성을 위해 **Appendix A에 제약(restrictions)** 을 둔다.

---

## 9. 헷갈리기 쉬운 포인트

1. **RTE는 라이브러리가 아니라 ECU별 생성 코드**다. (ECU마다 하나, SWC마다 하나가 아니다)
2. **SWC는 OS/COM을 직접 못 본다.** OS service interface도 RTE를 통해 노출된다.
3. **Runnable ↔ Task 매핑은 RTE가 정하지 않는다.** integrator의 ECU configuration이다.
4. **Static communication만** 지원한다 — 동적 재구성 없음.
5. **C/S 1:n은 미지원**, S/R은 1:n/n:1 모두 지원(단 mode switch notification은 다중 sender 불가).
6. **통신 semantic은 배치(local/inter-partition/inter-ECU)와 무관**해야 한다.
7. **RTE + SchM은 사실상 한 덩어리**다. 같은 task를 공유할 수 있어 생성도 함께 된다.

---

## 10. 연결 문서

- 생성: [`S2_Generation_Contract_Generation.md`](S2_Generation_Contract_Generation.md)
- 스케줄링: [`S3_Scheduling_Runnable_RTEEvent_Task.md`](S3_Scheduling_Runnable_RTEEvent_Task.md)
- 통신: [`S4_Communication_SenderReceiver.md`](S4_Communication_SenderReceiver.md) · [`S4_Communication_ClientServer.md`](S4_Communication_ClientServer.md)
- 연계: [`Sx_연계_OS_RTE_Interaction.md`](Sx_연계_OS_RTE_Interaction.md) · [`Sx_연계_BSW_Service_Ports.md`](Sx_연계_BSW_Service_Ports.md)
- 다이어그램: [`../06_Diagrams/S1_VFB_architecture.md`](../06_Diagrams/S1_VFB_architecture.md)
- 개념 원문: [`../01_Concept/README.md`](../01_Concept/README.md)
- 관련 모듈: [`../04_Related_Modules/README.md`](../04_Related_Modules/README.md)
