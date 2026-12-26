# S1 — RTE 아키텍처와 통신 경로 (VFB)

> 근거: SWS RTE Ch2 (p73~78), Ch4.1 (p98~115), EXP VFB
> 관련 노트: [`../05_Notes/S1_Core_VFB_RTE_Role.md`](../05_Notes/S1_Core_VFB_RTE_Role.md) · [`../05_Notes/Sx_연계_BSW_Service_Ports.md`](../05_Notes/Sx_연계_BSW_Service_Ports.md)

---

## 1. VFB / RTE / SWC

```mermaid
flowchart LR
    subgraph VFB["Virtual Functional Bus (개념)"]
        direction LR
        V1["SWC A"] --- V2["SWC B"]
    end

    subgraph ECU["ECU (실제 구현)"]
        direction TB
        A["SWC A"] --> RTE["RTE"]
        B["SWC B"] --> RTE
        RTE --> OS["OS"]
        RTE --> COM["COM / LdCom"]
        RTE --> IOC["IOC"]
        RTE --> NVM["NvM"]
        RTE --> XF["Transformer"]
    end
```

> VFB는 추상 연결, RTE는 그 연결을 **ECU 안에서** 실현한다.

---

## 2. Port / Interface

```mermaid
flowchart LR
    subgraph SWCA["SWC A"]
        PP["PPort<br/>provide"]
    end
    subgraph SWCB["SWC B"]
        RP["RPort<br/>require"]
    end
    PP -->|AssemblySwConnector| RP
    PP -.->|DelegationSwConnector| OUT["composition boundary"]
```

| 요소 | 의미 |
|---|---|
| `PPortPrototype` | service/data 제공 |
| `RPortPrototype` | service/data 요구 |
| `PRPortPrototype` | 둘 다 |
| `PortInterface` | S/R, C/S, ModeSwitch, Trigger, NvData |
| Connector | assembly(내부), delegation(경계) |

---

## 3. 배치별 통신 경로

```mermaid
flowchart TB
    subgraph SAME["Same task"]
        A1["Runnable"] -->|direct| B1["Runnable"]
    end
    subgraph SAME_ECU["Same ECU / different task"]
        A2["Runnable"] -->|RTE buffer| B2["Runnable"]
    end
    subgraph PART["Different partition / core"]
        A3["Runnable"] -->|RTE → IOC| B3["Runnable"]
    end
    subgraph ECU2["Different ECU"]
        A4["Runnable"] -->|RTE → COM| B4["Runnable"]
    end
```

| 배치 | RTE가 사용하는 것 |
|---|---|
| same task | direct access / buffer |
| same ECU, different task | RTE internal buffer/queue, OS event/resource |
| different partition/core | IOC |
| different ECU | COM/LdCom + Transformer |

> 통신 semantic은 배치와 무관하게 유지된다. (SWS RTE 4.1.3.2)

---

## 4. SWC 종류

| 종류 | 특징 |
|---|---|
| `ApplicationSwComponentType` | 일반 application |
| `SensorActuatorSwComponentType` | ECU HW 의존, local ECU abstraction |
| `ServiceProxySwComponentType` | service port proxy |
| `NvBlockSwComponentType` | NvM block |
| `ServiceSwComponentType` | BSW service |
| `ComplexDeviceDriverSwComponentType` | CDD |
| `EcuAbstractionSwComponentType` | ECU abstraction |
