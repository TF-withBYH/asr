# 03 — OS-Application과 Protection

> 근거: SWS OS 7.5~7.8 (p56~81), SRS 4.4~4.5 (p17~23)
> Trusted / Non-trusted·TrustedFunction 상세: [`S3_Protection_Trusted_NonTrusted.md`](../01_Concept/S3_Protection_Trusted_NonTrusted.md)
> 심화 노트: [`S3_Protection_TimingProtection.md`](../05_Notes/S3_Protection_TimingProtection.md) · [`S3_Protection_ServiceProtection_ErrorHandling.md`](../05_Notes/S3_Protection_ServiceProtection_ErrorHandling.md) · [`S3_Protection_StackMonitoring.md`](../05_Notes/S3_Protection_StackMonitoring.md) · [`S5_Scalability_Hook_Functions.md`](../05_Notes/S5_Scalability_Hook_Functions.md)

---

## 1. OS-Application 상태

```mermaid
stateDiagram-v2
    [*] --> APPLICATION_ACCESSIBLE: StartOS()
    APPLICATION_ACCESSIBLE --> APPLICATION_RESTARTING: TerminateApplication(RESTART)<br/>or ProtectionHook(PRO_TERMINATEAPPL_RESTART)
    APPLICATION_RESTARTING --> APPLICATION_ACCESSIBLE: AllowAccess()
    APPLICATION_ACCESSIBLE --> APPLICATION_TERMINATED: TerminateApplication(NO_RESTART)<br/>or ProtectionHook(PRO_TERMINATEAPPL)
    APPLICATION_RESTARTING --> APPLICATION_TERMINATED: restart 실패/중단
```

| 상태 | 의미 |
|---|---|
| `APPLICATION_ACCESSIBLE` | 다른 OS-Application이 object 접근 가능 |
| `APPLICATION_RESTARTING` | restart 중, object 접근 불가 |
| `APPLICATION_TERMINATED` | 종료됨, 접근 불가 |

---

## 2. Protection 3종

```mermaid
flowchart TB
    subgraph MEM["Memory Protection"]
        M1["OS-Application private data"]
        M2["Task/ISR private stack"]
        M3["Code section / shared library"]
        M4["Peripheral area"]
    end

    subgraph TIME["Timing Protection"]
        T1["Execution Budget"]
        T2["Lock Budget<br/>(resource/interrupt)"]
        T3["Time Frame<br/>(inter-arrival)"]
    end

    subgraph SERV["Service Protection"]
        S1["invalid handle/value"]
        S2["wrong context"]
        S3["unreleased resource"]
        S4["unauthorized object access"]
        S5["OS-wide service abuse"]
    end

    MEM --> ERR["Protection Error"]
    TIME --> ERR
    SERV --> ERR
    ERR --> HOOK["ProtectionHook()"]
    HOOK --> ACT{"return value"}
    ACT -->|PRO_IGNORE| CONT["continue"]
    ACT -->|PRO_TERMINATETASKISR| TT["terminate task/ISR"]
    ACT -->|PRO_TERMINATEAPPL| TA["terminate OS-App"]
    ACT -->|PRO_TERMINATEAPPL_RESTART| TR["terminate + restart"]
    ACT -->|PRO_SHUTDOWN| SD["ShutdownOS()"]
```

---

## 3. Protection Error → Hook

```mermaid
sequenceDiagram
    autonumber
    participant T as Task/ISR
    participant OS as OS
    participant PH as ProtectionHook
    participant APP as OS-Application

    T->>OS: illegal memory access
    OS->>PH: ProtectionHook(E_OS_PROTECTION_MEMORY)
    alt PRO_TERMINATETASKISR
        PH-->>OS: PRO_TERMINATETASKISR
        OS->>T: force terminate
    else PRO_TERMINATEAPPL_RESTART
        PH-->>OS: PRO_TERMINATEAPPL_RESTART
        OS->>APP: terminate + activate OsRestartTask
    else PRO_SHUTDOWN
        PH-->>OS: PRO_SHUTDOWN
        OS->>OS: ShutdownOS()
    end
```

| Status | 의미 |
|---|---|
| `E_OS_PROTECTION_MEMORY` | memory access violation |
| `E_OS_PROTECTION_TIME` | execution budget 초과 |
| `E_OS_PROTECTION_ARRIVAL` | time frame 위반 (너무 이른 도착) |
| `E_OS_PROTECTION_LOCKED` | resource/interrupt lock budget 초과 |
| `E_OS_STACKFAULT` | stack monitoring fault |
| `E_OS_PROTECTION_EXCEPTION` | hardware exception (div0, illegal instruction 등) |

---

## 4. ProtectionHook 반환 규칙

| 반환값 | 허용 조건 | 동작 |
|---|---|---|
| `PRO_IGNORE` | `E_OS_PROTECTION_ARRIVAL`만 | 계속 실행 |
| `PRO_TERMINATETASKISR` | 대부분 | 해당 task/ISR 종료 |
| `PRO_TERMINATEAPPL` | 대부분 | OS-Application 종료 |
| `PRO_TERMINATEAPPL_RESTART` | `OsRestartTask` 설정 시 | 종료 후 restart |
| `PRO_SHUTDOWN` | 모든 경우 | `ShutdownOS()` |

> `PRO_IGNORE`를 arrival 이외에 반환하면 `ShutdownOS()`가 호출된다.
> ProtectionHook이 없으면 protection error는 즉시 `ShutdownOS()`로 이어진다.

---

## 5. Stack Monitoring vs MPU

| 구분 | Stack Monitoring | MPU Stack Protection |
|---|---|---|
| 방식 | context switch 시 stack pointer 범위 확인 | MPU로 stack 영역 write 차단 |
| 탐지 시점 | 늦을 수 있음 | 즉시 |
| HW 요구 | 없음 | MPU 필요 |
| 오류 | `E_OS_STACKFAULT` | `E_OS_PROTECTION_MEMORY` |
| 한계 | 이미 덮어쓴 뒤일 수 있음 | MPU 영역 설정 필요 |
