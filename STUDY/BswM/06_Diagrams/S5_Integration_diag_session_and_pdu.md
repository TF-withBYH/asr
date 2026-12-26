# 05. 진단 세션 변경 → PDU Group / 통신 제어

> 시나리오: Tester가 UDS `0x10`(세션 변경) 또는 `0x28`(CommunicationControl)을 보냈을 때,
> Dcm이 BswM에 상태를 알리고 BswM이 PDU group/통신 모드를 바꾸는 흐름.

## A. 진단 세션 변경 (0x10)

```mermaid
sequenceDiagram
    autonumber
    participant T as Tester
    participant Dcm as Dcm
    participant BswM as BswM
    participant PduR as PduR
    participant COM as COM

    T->>Dcm: 0x10 0x03 (Extended Session)
    Dcm->>Dcm: 세션 상태 변경 (Default -> Extended)

    Dcm-->>BswM: session mode notification<br/>(mode switch port 또는 generic request)
    Note over BswM: rule 평가<br/>Session == EXTENDED

    BswM->>PduR: BswMPduGroupSwitch<br/>(진단 PDU group ON)
    opt 즉시 송신이 필요한 경우
        BswM->>COM: BswMTriggerIPduSend
    end

    Dcm-->>T: 0x50 0x03 (positive response)
```

## B. CommunicationControl (0x28)

```mermaid
sequenceDiagram
    autonumber
    participant T as Tester
    participant Dcm as Dcm
    participant BswM as BswM
    participant ComM as ComM
    participant PduR as PduR

    T->>Dcm: 0x28 0x03 0x01 (disable Rx/Tx, normal)
    Dcm->>BswM: BswM_Dcm_CommunicationMode_CurrentState(Channel, mode)
    Note over BswM: rule 평가<br/>통신 제어 == DISABLED

    BswM->>ComM: BswMComMModeLimitation<br/>ComM_LimitChannelToNoComMode(Channel, TRUE)

    opt PDU 단위로 막는 구성
        BswM->>PduR: BswMPduGroupSwitch (해당 PDU group OFF)
    end

    Dcm-->>T: 0x68 0x03 0x01 (positive response)
```

## 단계 설명

| 흐름 | Dcm → BswM | BswM action | 결과 |
|---|---|---|---|
| 세션 변경 | session mode 통지 (설정에 따라 mode switch port / generic request) | `BswMPduGroupSwitch`, `BswMTriggerIPduSend` | 진단용 PDU group 활성화 |
| 통신 제어 | `BswM_Dcm_CommunicationMode_CurrentState()` | `BswMComMModeLimitation`, `BswMPduGroupSwitch` | 채널 통신 제한 / PDU 차단 |
| ECU Reset | Dcm → `BswM_ComM_InitiateReset()` 또는 reset 요청 | `BswMEcuMSelectShutdownTarget`, `BswMEcuMStateSwitch` | RESET target으로 종료 |

## 주의 (설정 의존)

- **세션 → BswM 연결 방법은 통합 설정에 따라 다르다.**
  - Dcm 세션을 `ModeSwitchInterface`로 BswM에 연결하는 방식
  - `BswM_Dcm_...` 계열 API 또는 generic mode request를 쓰는 방식
- `0x28`은 전용 콜백 `BswM_Dcm_CommunicationMode_CurrentState()`가 표준이다.
- `0x28`의 세 번째 바이트는 communicationType(1=normal, 2=NM)이다.
- PDU group 차단은 `BswMPduGroupSwitch`, 라우팅 경로 제어는 `BswMPduRouterControl`을 쓴다.

**읽을 문서:** EXP 3.5 Diagnostics (p50~57) · SWS BswM 8.3.7~8.3.8, 10.2.53~10.2.55, 10.2.68~10.2.69 · SWS Dcm (Session / CommunicationControl)
