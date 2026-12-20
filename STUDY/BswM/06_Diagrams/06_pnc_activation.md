# 06. PNC (Partial Network Cluster) 활성화 흐름

> 시나리오: 일부 기능만 쓰려는 SWC가 PNC 통신을 요청 → ComM이 PNC 상태를 관리 → Nm user data로 원격 ECU에 전파 → BswM이 PNC 상태를 받아 rule 평가.

## PNC / Channel / User 관계

```mermaid
flowchart LR
    U1["User A<br/>(PNC user)"] --> PNC1["PNC 1"]
    U2["User B<br/>(PNC user)"] --> PNC1
    U3["User C<br/>(channel user)"] --> CH1["CAN Channel"]
    PNC1 --> CH1
    PNC2["PNC 2"] --> CH1
    PNC3["PNC 3"] --> CH2["Ethernet Channel"]

    note1["하나의 채널에 여러 PNC가 있을 수 있고<br/>하나의 PNC가 여러 채널에 걸칠 수 있다"]
```

## 전체 시퀀스

```mermaid
sequenceDiagram
    autonumber
    participant SWC as PNC User SWC
    participant ComM as ComM
    participant Nm as Nm
    participant Remote as Remote ECU<br/>(Nm)
    participant BswM as BswM
    participant CanSM as CanSM

    SWC->>ComM: PNC 통신 요청 (ComM user 요청)
    Note over ComM: PNC: NO_COMMUNICATION -> REQUESTED<br/>(internal request)

    ComM->>Nm: PNC bit를 Nm user data에 실어 전달
    Nm->>Remote: NM PDU 송신 (PNC bit = 1)

    Remote-->>Nm: NM PDU 수신 (PNC bit = 1)
    Nm-->>ComM: PNC 활성화 indication (external request)
    Note over ComM: PNC: -> READY_SLEEP<br/>(원격 요청만 존재)

    ComM-->>BswM: BswM_ComM_CurrentPNCMode(PNC, state)
    Note over BswM: PNC별 rule 평가

    opt PNC 통신을 유지/해제해야 하는 경우
        BswM->>ComM: PNC 통신 요청 또는 해제<br/>(ComM user 매핑, 설정 의존)
    end

    ComM->>CanSM: PNC가 사용하는 채널 통신 요청
    CanSM-->>ComM: ComM_BusSM_ModeIndication(...)
```

## PNC 상태

| 상태 | 의미 |
|---|---|
| `COMM_PNC_NO_COMMUNICATION` | PNC 통신 없음 |
| `COMM_PNC_REQUESTED` | **로컬** ComM 사용자가 요청 |
| `COMM_PNC_READY_SLEEP` | **원격** ComM 사용자가 요청 (로컬 요청은 없음) |
| `COMM_PNC_PREPARE_SLEEP` | 활성 상태지만 deadline monitoring 없음 |

> 상태 전이의 상세 조건은 SWS ComM 7.1을 참고. 위 표는 "누가 요청했는가"를 구분하는 것이 핵심.

## 단계 설명

| # | 단계 | 핵심 |
|---|---|---|
| 1 | 로컬 요청 | SWC → ComM (PNC user). internal request |
| 2 | Nm 전파 | PNC 활성화 요청을 **Nm user data**(bit vector)로 전송 |
| 3 | 원격 수신 | 다른 ECU가 PNC bit를 받아 external request로 처리 |
| 4 | 상태 통지 | ComM이 `BswM_ComM_CurrentPNCMode()`로 BswM에 PNC 상태 전달 |
| 5 | BswM 중재 | PNC 상태를 조건으로 PDU group/통신 모드 action 실행 |
| 6 | 채널 제어 | PNC가 걸린 채널만 통신 활성화 (항상 ECU 전체가 아님) |

## 주의

- **PNC는 채널과 1:1이 아니다.** 하나의 채널에 여러 PNC, 하나의 PNC가 여러 채널에 매핑될 수 있다.
- internal request(로컬 사용자)와 external request(원격 Nm)를 구분해서 rule을 설계해야 한다.
- PNC 요청/해제 API와 포트는 **ComM 사용자 매핑 설정**에 따라 달라진다 (`BswMComMPncRequest` 참고).
- PNC 상태 변경은 `BswM_ComM_CurrentPNCMode()` indication으로 BswM에 도달한다.

**읽을 문서:** SWS ComM 7.1 Partial Network Cluster Management (p28~38) · SRS 4.3.2.1.20~4.3.2.1.22 · SWS BswM 10.2.20 `BswMComMPncRequest`, 8.3.5 `BswM_ComM_CurrentPNCMode`
