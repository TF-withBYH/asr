# 02_Requirements — WdgM 요구사항 (SRS 4.2)

> 원본: [`AUTOSAR_SRS_ModeManagement.pdf`](AUTOSAR_SRS_ModeManagement.pdf)
> 요구사항/설정 Excel: [`../03_WdgM_Spec/AUTOSAR_SWS_WatchdogManager_Summary.xlsx`](../03_WdgM_Spec/AUTOSAR_SWS_WatchdogManager_Summary.xlsx)
> 읽을 범위: **4.2 Watchdog Manager (p35~45)**
> 추적성: 5 Requirements Tracing (p70~73)

---

## 1. SRS 4.2 구조

| 절 | 페이지 | 내용 | 읽는 포인트 |
|---|---|---|---|
| 4.2.1 Functional Overview | p35 | WdgM 기능 개요 | temporal / logical monitoring |
| 4.2.2.1 Initialization | p35~36 | 초기화 | mode 선택, watchdog disable 금지 |
| 4.2.2.2 Normal Operation | p36~43 | 정상 감시/트리거 | Alive/Logical/Deadline, reset, mode |
| 4.2.2.3 Configuration | p43~44 | 설정 | pre-compile / post-build, transition |
| 4.2.3 Fault Operation | p44~45 | 고장 동작 | DEM 보고 |

---

## 2. 핵심 요구사항 ID / 내용

### 2.1 Initialization

| ID | 요구 내용 |
|---|---|
| `SRS_ModeMgm_09107` | WdgM은 초기화 서비스를 제공해야 한다. 이 서비스는 정적 설정된 WdgM mode 중 하나를 선택할 수 있어야 한다. |
| `SRS_ModeMgm_09109` | pre-processor switch로 **watchdog disable 허용 여부**를 설정할 수 있어야 한다. (안전 관련 ECU에서 disable 코드 방지) |

### 2.2 Normal Operation — 감시

| ID | 요구 내용 |
|---|---|
| `SRS_ModeMgm_09112` | SE의 **주기성(periodicity)** 을 주기적으로 검사해 aliveness를 감지해야 한다. |
| `SRS_ModeMgm_09221` | SE의 **코드 실행 순서**가 올바른지 검사해야 한다. |
| `SRS_ModeMgm_09125` | SE가 **alive indication**을 보낼 수 있는 서비스를 제공해야 한다. |
| `SRS_ModeMgm_09222` | SWC/BSW가 **checkpoint 도달**을 알릴 수 있는 서비스를 제공해야 한다. |
| `SRS_ModeMgm_09160` | temporal monitoring 실패를 **RTE를 통해 application에 통지**해야 한다. (어느 SE인지 포함) |
| `SRS_ModeMgm_09225` | logical monitoring 실패를 **RTE를 통해 application에 통지**해야 한다. (SEID + checkpoint 포함) |

### 2.3 Normal Operation — 실패 반응 / watchdog

| ID | 요구 내용 |
|---|---|
| `SRS_ModeMgm_09161` | temporal monitoring이 **설정된 시간 동안 연속 실패**하면 watchdog trigger condition을 0으로 설정해야 한다. (0이면 소프트웨어 복구 불가) |
| `SRS_ModeMgm_09226` | logical program flow 위반 시 **즉시** trigger condition을 0으로 설정해야 한다. (tolerance 없음) |
| `SRS_ModeMgm_09169` | temporal/logical 실패 시 **HW watchdog 만료를 기다리지 않고 MCU를 즉시 reset**할 수 있어야 한다. (설정 가능, 이 경우 application 통지 없음) |
| `SRS_ModeMgm_09162` | trigger condition reset 결정을 **software에 통지**할 수 있어야 한다. (reset 전 NvM 저장 등) |
| `SRS_ModeMgm_09163` | trigger condition reset 결정과 실제 reset 사이에 **지연**을 설정할 수 있어야 한다. |
| `SRS_ModeMgm_09143` | 감시가 비활성/불필요할 때도 **trigger condition을 설정**해야 한다. (의도치 않은 reset 방지) |
| `SRS_ModeMgm_09231` | 감시가 실패하지 않는 한 **주기적으로 trigger condition을 설정**해야 한다. |
| `SRS_ModeMgm_09110` | WdgM mode를 선택하는 **서비스 인터페이스**를 제공해야 한다. 각 mode는 watchdog driver mode와 대응한다. |
| `SRS_ModeMgm_09028` | **여러 watchdog instance**를 지원해야 한다. (internal + external) |
| `SRS_ModeMgm_09233` | 각 watchdog instance에 **독립적인 trigger condition 값**을 지원해야 한다. |
| `SRS_ModeMgm_09232` | 감시 상태와 무관하게 **watchdog reset을 유발하는 서비스**를 제공해야 한다. (Dcm의 app/bootloader 전환 등) |

### 2.4 Configuration

| ID | 요구 내용 |
|---|---|
| `SRS_ModeMgm_09106` | 감시 대상 SE 목록은 **pre-compile time**에 설정 가능해야 한다. |
| `SRS_ModeMgm_09220` | SE 내부 transition과 **SE 간 global transition**을 모두 설정할 수 있어야 한다. |
| `SRS_ModeMgm_09158` | **post-build time + mode dependent** 설정 set을 지원해야 한다. (timing constraints 포함, runtime 전환 가능) |
| `SRS_ModeMgm_09223` | **post-build time + mode dependent** transition relation 설정을 지원해야 한다. |

### 2.5 Fault Operation

| ID | 요구 내용 |
|---|---|
| `SRS_ModeMgm_09159` | temporal/logical monitoring 실패를 **DEM에 보고**해야 한다. (설정 가능) |

---

## 3. 읽는 방법

1. 요구사항을 **"감시 서비스" / "실패 반응" / "설정" / "진단"** 4묶음으로 나눈다.
2. `09112`(Alive) / `09221`(Logical) / `09125`·`09222`(서비스)를 먼저 읽고,
   Deadline은 SWS 7.1.6에서 보완한다.
3. `09161` / `09226` / `09169` / `09162` / `09163`은 **하나의 실패 반응 체인**으로 읽는다.
4. `09158` / `09223`이 mode-dependent 설정의 근거다.
5. `09159`는 DEM 연동, `09160`/`09225`는 RTE 연동으로 구분한다.

---

## 4. 체크 질문

1. Alive와 Logical 감시는 각각 어떤 SRS 요구에서 나오나?
2. Deadline 감시는 SRS 어디에 명시되어 있나? (SWS에서 보완)
3. temporal 실패와 logical 실패의 tolerance 차이는?
4. `09169`(immediate reset)가 켜지면 RTE 통지는 어떻게 되나?
5. `09162`(upcoming reset 통지)와 `09163`(delay)은 왜 함께 필요한가?
6. `09143`(inactive monitoring에서도 trigger)이 없으면 어떤 문제가 생기나?
7. `09158`/`09223`이 "post-build"를 요구하는 이유는?
8. `09220`의 "global transition"은 SWS의 어떤 개념과 대응하나? (External Graph)
9. `09159`의 DEM 보고는 항상 켜져 있나?

---

## 5. 연결 문서

- 개념: [`../01_Concept/README.md`](../01_Concept/README.md)
- 구현 스펙: [`../03_WdgM_Spec/README.md`](../03_WdgM_Spec/README.md)
- 관련 모듈: [`../04_Related_Modules/README.md`](../04_Related_Modules/README.md)
