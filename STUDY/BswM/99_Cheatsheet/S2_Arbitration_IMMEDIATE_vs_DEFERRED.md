# IMMEDIATE vs DEFERRED (BswM 입력 처리)

> 한 줄 요약: **인터페이스(SenderReceiver/ModeSwitch)와 무관하게, BswM이 입력 포트의 값을 "즉시 평가"할지 "MainFunction에서 주기적으로 평가"할지를 정하는 설정.**
> 근거: AUTOSAR CP R4.4 SWS BswM 7.1.3.1 / 7.6.4 / 10.2.10 · SWS RTE 4.2.2.4 / 5.7.5.7 · EXP 3.2.2.3

---

## 0. 먼저 구분할 3가지 축

| 축 | 결정하는 것 | 설정 / 모델 |
|---|---|---|
| 인터페이스 | 값이 어떻게 전달되나 | `ModeSwitchInterface`(switch) vs `SenderReceiverInterface`(request) |
| **입력 처리 시점** | 언제 rule을 평가하나 | **`BswMRequestProcessing` = `IMMEDIATE` / `DEFERRED`** |
| action 실행 | 언제 action list를 실행하나 | `BswMActionListExecution` = `TRIGGER` / `CONDITION` |

이 셋은 서로 독립입니다. "SenderReceiver 요청인데 deferred"도 정상이고, "ModeSwitch notification인데 immediate"도 정상입니다.

---

## 1. 어디에 설정하나

`BswMRequestProcessing`은 **BswM 모듈의 ECU 설정**입니다.

```
BswM
└── BswMConfig                    (partition당 1개)
    ├── BswMArbitration
    │   ├── BswMModeRequestPort
    │   │   ├── BswMRequestProcessing = BSWM_DEFERRED   ← 여기
    │   │   └── BswMModeRequestSource
    │   │       ├── BswMSwcModeRequest        (SWC 요청, SenderReceiver)
    │   │       ├── BswMSwcModeNotification   (SWC mode switch 통지)
    │   │       ├── BswMComMIndication        (ComM indication)
    │   │       └── ...
    │   ├── BswMEventRequestPort
    │   │   └── BswMEventRequestProcessing = BSWM_DEFERRED
    │   ├── BswMModeCondition
    │   ├── BswMLogicalExpression
    │   └── BswMRule
    └── BswMModeControl
        └── BswMActionList ...
```

| 항목 | 내용 |
|---|---|
| 파라미터 | `BswMRequestProcessing` (ECUC_BswM_00822) |
| 이벤트 포트 | `BswMEventRequestProcessing` (ECUC_BswM_01056) |
| 값 | `BSWM_IMMEDIATE`, `BSWM_DEFERRED` |
| 설정 클래스 | **pre-compile / link-time variant** (post-build time은 `--`) |
| 범위 | `BswMConfig`가 partition마다 1개 → **partition별 설정** |

> SWC 쪽에는 "이 모드를 요청한다"는 Sender Port/인터페이스만 있고, **처리 시점은 BswM이 결정**합니다.

---

## 2. 전제: MRP는 요청과 통지를 모두 받는다

`BswMModeRequestPort`(MRP)는 이름과 달리 **세 종류의 입력을 모두** 받습니다 (SWS 10.2.10).

1. SWC의 mode request
2. Dcm 같은 BSW 모듈의 mode request
3. EcuM/ComM/CanSM 등의 **state/mode indication**, SWC mode switch notification

> "The BswM treats all request and indications in the exact same way."

따라서 **deferred는 통지 전용이 아닙니다.** 요청에도, indication에도, notification에도 붙을 수 있습니다.

---

## 3. 동작 의미

### IMMEDIATE

- 입력이 들어오면 **그 포트를 참조하는 rule만** 평가.
- 평가와 action 실행이 **호출자 컨텍스트**에서 일어남.
- SWC 요청이면 RTE가 `DataReceivedEvent`로 arbitration runnable을 트리거.
- BSW 모듈 indication이면 `BswM_ComM_CurrentMode()` 같은 C-API 호출 안에서 평가.
- `canBeInvokedConcurrently = TRUE` → 동시 호출 가능성을 전제로 해야 함.

### DEFERRED

- RTE는 특별한 트리거를 만들지 않음.
- `BswM_MainFunction`에서 **deferred 조건을 가진 모든 rule**을 매 주기 평가.
- 요청은 큐잉되지 않음 → **last-is-best** (MainFunction 전에 들어온 마지막 값만 사용).
- SWC 요청이면 BswM 코드가 `Rte_Read_..._requestedMode()`로 값을 읽음.

### 혼합 / 재진입

- 한 rule에 immediate 포트와 deferred 포트가 섞일 수 있음.
- deferred 조건이 하나라도 있으면 그 rule은 매 MainFunction에서 평가됨.
- BswM 처리 중 들어온 요청은 postpone:
  - immediate 요청 → 현재 처리 끝난 직후
  - deferred 요청 → 다음 MainFunction
- immediate 모드에서도 `BswM_MainFunction`은 **사라지지 않음** (다른 deferred rule, timer, 주기 처리).

---

## 4. RTE 코드 생성 차이

> 아래 코드는 이해를 위한 **개념적 pseudo-code**입니다. 실제 생성 형태는 RTE 구현, implicit/explicit 통신, partition 구성에 따라 달라집니다.

### 4.1 DEFERRED — pull 방식

BswM internal behavior에 수신 이벤트가 **없습니다**. RTE는 `Rte_Read` API만 생성합니다.

```c
/* SWC 쪽 (RTE 생성) */
Rte_Write_ModeRequest(FULL_COM);      /* 공유 버퍼 값만 갱신, 추가 호출 없음 */

/* BswM 쪽 (RTE 생성 + BswM 코드) */
void BswM_MainFunction(void)          /* 주기 task (TimingEvent) */
{
    ModeType req;
    Rte_Read_ModeRequest(&req);       /* 그 주기에 읽음 */
    BswM_Arbitrate();                 /* rule 평가 */
}
```

- 요청 시점과 평가 시점 사이에 **MainFunction 주기만큼 지연**
- MainFunction 전에 여러 번 요청되면 **마지막 값만** 읽힘 (last-is-best)

### 4.2 IMMEDIATE — push 방식

BswM internal behavior에 **`DataReceivedEvent`**가 추가됩니다 (SWS BswM 7.6.4, p43).

```c
/* BswM internal behavior (설정에서 생성) */
RunnableEntity ModeArbitrationRunnable {
    symbol = <mode_arbitration_function>;
    canBeInvokedConcurrently = TRUE;
};

DataReceiveEvent AppModeRequestEvent {
    port = modeRequestPort0;
    dataElement = requestedMode;
    startOnEvent = ModeArbitrationRunnable;
};
```

RTE는 이 이벤트를 보고 **데이터 수신 시 BswM runnable을 호출하는 코드**를 생성합니다.

```c
/* RTE 생성 코드 (개념) */
void Rte_Write_ModeRequest(ModeType v)
{
    shared.req = v;
    ModeArbitrationRunnable();        /* 같은 partition이면 직접 호출 */
}

void ModeArbitrationRunnable(void)
{
    BswM_Arbitrate_ForPort(MRP_ModeRequest);  /* 이 포트 참조 rule만 */
}
```

#### 주의

1. **"직접 호출"은 같은 partition일 때**
   BswM이 다른 partition에 있으면 RTE가 OS event/task activation으로 넘깁니다. 이때 "immediate"는 "가능한 한 빨리"이지, 호출자 함수 안에서 끝난다는 뜻은 아닙니다.

2. **implicit 통신이면 호출 시점이 다름**
   RTE 스펙(p638)에 따르면 intra-ECU에서 DataReceivedEvent는 **write가 완료된 시점**에 발생합니다. implicit access면 runnable이 끝날 때, explicit이면 `Rte_Write` 호출 시점입니다.

3. **inter-ECU 요청은 COM 수신 후**
   원격 ECU 요청은 물리 네트워크를 통해 주기적으로 오기 때문에, immediate라도 "원격 요청자가 쓴 순간"이 아니라 "로컬 RTE가 COM에서 받은 순간"에 평가됩니다.

4. **`canBeInvokedConcurrently = TRUE`**
   여러 요청이 동시에 들어오면 arbitration runnable이 동시에 호출될 수 있습니다. BswM 구현/설정 쪽에서 동기화를 고려해야 합니다.

5. **MainFunction은 계속 존재**
   해당 포트 때문에 추가되는 트리거만 없을 뿐, deferred rule/timer/주기 처리를 위해 `BswM_MainFunction`은 계속 스케줄됩니다.

### 4.3 BSW 모듈 소스는 RTE를 거치지 않음

ComM/EcuM/Dcm처럼 C-API로 직접 호출하는 경우 (`BswM_ComM_CurrentMode()` 등):

- **immediate**: API 함수 안에서 값 갱신 + rule 평가 + action 실행 (호출자 컨텍스트, ISR이면 제약)
- **deferred**: API는 값만 저장, MainFunction에서 평가
- RTE 입장에서는 차이가 거의 없고, **BswM 생성 코드의 동작 차이**입니다. RTE에서 달라지는 건 action으로 호출하는 `Rte_Switch` 정도입니다.

---

## 5. 비교표

| 항목 | DEFERRED | IMMEDIATE |
|---|---|---|
| BswM internal behavior | 수신 이벤트 없음 | `DataReceivedEvent` 추가 |
| RTE가 생성하는 것 | `Rte_Read` API, MainFunction 스케줄 | `Rte_Read` + **수신 시 runnable 호출** |
| 평가 시점 | MainFunction 주기 | 데이터 수신 직후 |
| 실행 컨텍스트 | BswM main function task | 요청자 컨텍스트 (same partition) |
| 평가 범위 | deferred 조건을 가진 모든 rule | **그 포트를 참조하는 rule만** |
| 지연 | main function 주기 | 거의 없음 (cross-partition이면 task 스케줄만큼) |
| 요청 큐잉 | 없음 (last-is-best) | 이벤트마다 트리거 |
| 적용 대상 | SWC 요청, BSW 요청, indication, notification | 동일 |

### 시간축으로 보면

```
DEFERRED
  SWC write ──────────────────┐
                              │ (다음 MainFunction)
                              ▼
                        rule 평가 → action

IMMEDIATE
  SWC write ──► rule 평가 → action   (같은 task)
```

---

## 6. 헷갈리는 조합 정리

| 상황 | 처리 시점 설정 | 비고 |
|---|---|---|
| SWC mode request (SenderReceiver) | deferred 가능 | BswM이 `Rte_Read`로 주기 polling |
| SWC mode request (SenderReceiver) | immediate 가능 | RTE `DataReceivedEvent` |
| SWC mode switch notification | deferred 가능 | BswM이 `Rte_Mode`로 현재 모드 확인 |
| SWC mode switch notification | immediate 가능 | mode switch event로 runnable 트리거 |
| ComM/EcuM/CanSM indication | deferred 가능 | C-API 호출 후 값만 저장 |
| ComM/EcuM/CanSM indication | immediate 가능 | C-API 호출 안에서 즉시 평가 |
| **BswM → SWC mode switch (출력)** | **해당 없음** | `Rte_Switch` action일 뿐 |
| action list 실행 | 별도 설정 | `TRIGGER` / `CONDITION` |

---

## 7. 설계 체크리스트

- [ ] 이 입력은 얼마나 빨리 반응해야 하는가? (main function 주기로 충분한가?)
- [ ] immediate일 때 실행 컨텍스트가 ISR인가? (ISR에서 허용되지 않는 API는 없는가?)
- [ ] BswM과 요청자가 같은 partition인가? (cross-partition이면 즉시성이 보장되지 않음)
- [ ] deferred일 때 last-is-best를 허용할 수 있는가? (중간 요청을 놓쳐도 되는가?)
- [ ] immediate에서 같은 값이 반복 write될 때 `CONDITION` action list가 반복 실행되지 않는가?
- [ ] `canBeInvokedConcurrently`에 대비한 동기화가 되어 있는가?
- [ ] 초기값(`BswMModeInitValue`)이 설정되어 있는가? (없으면 rule 평가 제외)
- [ ] remote/inter-ECU 요청의 도착 주기와 timeout을 고려했는가?

---

## 8. 스펙 참조

| 주제 | 문서 / 위치 |
|---|---|
| Immediate vs Deferred 요구사항 | SWS BswM 7.1.3.1 (p28~29) |
| 초기화 직후 동작 | SWS BswM 7.1.4 (p29~30) |
| `BswMRequestProcessing` | SWS BswM 10.2.10 (p83, ECUC_BswM_00822) |
| `BswMEventRequestProcessing` | SWS BswM 10.2.9 (p82, ECUC_BswM_01056) |
| internal behavior / DataReceiveEvent | SWS BswM 7.6.4 (p43) |
| MRP 입력 3종 / 동일 취급 | SWS BswM 10.2.10 (p83) |
| MRP source 선택지 | SWS BswM 10.2.14 (p86~87) |
| deferred last-is-best | EXP 3.2.2.3 (p31~32) |
| RTEEvents / DataReceivedEvent | SWS RTE 4.2.2.4 (p122~124), 5.7.5.7 (p638~639) |

---

## 9. 셀프테스트

1. "Mode request는 SenderReceiver니까 deferred를 못 쓴다" — 맞나?
2. deferred에서 요청이 3번 연속 들어오면 rule은 몇 번 평가되나?
3. immediate에서 평가되는 rule의 범위는?
4. immediate인데 cross-partition이면 어떤 차이가 있나?
5. immediate에서도 `BswM_MainFunction`이 필요한 이유는?
6. `BswMRequestProcessing`과 `BswMActionListExecution`은 각각 무엇을 결정하나?

<details>
<summary>정답 보기</summary>

1. 틀렸다. 인터페이스와 처리 시점은 독립이다. SenderReceiver 요청도 deferred 가능.
2. MainFunction 주기에 따라 1번(마지막 값)만 유효. 큐잉 없음.
3. 그 포트를 참조하는 rule만.
4. 직접 함수 호출이 아니라 OS event/task activation으로 전달되므로, 지연이 partition 스케줄에 의존한다.
5. deferred rule, timer, 기타 주기 처리를 위해 항상 스케줄된다.
6. 전자는 입력 rule 평가 시점(즉시/주기), 후자는 action list 실행 방식(변화 시/평가마다).

</details>
