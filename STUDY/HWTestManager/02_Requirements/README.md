# 02_Requirements — HTMSS 요구사항 (SRS Ch4)

> 원본: [`AUTOSAR_SRS_HWTestManager.pdf`](AUTOSAR_SRS_HWTestManager.pdf)
> 요구사항/설정 Excel: [`../03_HWTestManager_Spec/AUTOSAR_SWS_HWTestManager_Summary.xlsx`](../03_HWTestManager_Spec/AUTOSAR_SWS_HWTestManager_Summary.xlsx)
> 읽을 범위: **4 Functional Overview + 4.1 Functional Requirements (p7~10)**
> 추적성: 5 Requirements Tracing (p11)

---

## 1. SRS 구조

| 절 | 페이지 | 내용 | 읽는 포인트 |
|---|---|---|---|
| 4 Functional Overview | p7 | 목적/기본 기능 | MSTP 결과를 AUTOSAR로 가져오는 infrastructure |
| 4.1.1 Configuration | p8 | 테스트 설정 | startup/shutdown, 개별 hardware resource |
| 4.1.2 Main functionalities | p8~9 | 결과 수집/공유 | service, RTE, application SWC |
| 4.1.3 ECUM integration | p9 | 초기화/실행 trigger | EcuM startup/shutdown phase |
| 4.1.4 Fault Operation | p10 | 실패 처리 | callout/error hook |
| 5 Requirements Tracing | p11 | 추적성 | `FS_HTMSS_00001`이 모든 SRS를 cover |

---

## 2. 핵심 요구사항 ID / 내용

### 2.1 Configuration

| ID | 요구 내용 |
|---|---|
| `SRS_HTMSS_00001` | HTMSS는 startup 및 shutdown 테스트를 **설정**할 수 있어야 한다. MCU specific 테스트를 integrator 요구에 맞게 선택/구성한다. |
| `SRS_HTMSS_00002` | HTMSS는 **개별 hardware resource 수준**에서 테스트를 설정할 수 있어야 한다. (예: ADC unit 0/1, module/channel ID) 사용하지 않는 resource도 테스트 대상이 될 수 있다. |

### 2.2 Main functionalities

| ID | 요구 내용 |
|---|---|
| `SRS_HTMSS_00003` | HTMSS는 실행된 모든 MSTP 테스트의 **결과를 수집/제공**하는 서비스를 제공해야 한다. |
| `SRS_HTMSS_00004` | HTMSS는 현재 테스트 결과를 **application layer software와 공유**하는 메커니즘을 제공해야 한다. (runtime) SWC는 결과를 평가해 safe state/degradation을 결정한다. |

### 2.3 ECUM integration

| ID | 요구 내용 |
|---|---|
| `SRS_HTMSS_00005` | HTMSS는 **EcuM startup phase**에서 MSTP 테스트를 설정/초기화하는 서비스를 제공해야 한다. |
| `SRS_HTMSS_00006` | HTMSS는 **테스트 실행을 trigger**하는 서비스를 제공해야 한다. Startup test는 EcuM startup, shutdown test는 EcuM shutdown에서 호출된다. |

### 2.4 Fault Operation

| ID | 요구 내용 |
|---|---|
| `SRS_HTMSS_00007` | HTMSS는 테스트 실패 조건을 처리할 **callout/error hook** 옵션을 제공해야 한다. Integrator는 reset, halt, safe state 등을 선택할 수 있다. |

> SRS에는 **HTMSS가 테스트 결과를 저장(NVM)하거나 DEM에 보고**하라는 요구가 없다.
> 이는 application SWC/integrator의 책임이다. (SWS 4.1 Limitations 참고)

---

## 3. Feature / Tracing

| Feature | 설명 | Satisfied by |
|---|---|---|
| `FS_HTMSS_00001` | AUTOSAR는 MCU specific hardware test를 통합하는 표준 safety mechanism을 제공해야 한다. Startup/shutdown 테스트를 수집·평가해 stakeholder SWC에 제공한다. | `SRS_HTMSS_00001` ~ `SRS_HTMSS_00007` |

> `FS_HTMSS_00001`은 TR_HWTestManagementIntegrationGuide에 정의되어 있다.
> SRS는 self-contained이며 다른 AUTOSAR 문서를 직접 참조하지 않는다.

---

## 4. 읽는 방법

1. 요구사항을 **"설정" / "수집·공유" / "EcuM 통합" / "실패 처리"** 4묶음으로 나눈다.
2. `00001`+`00002`는 설정, `00003`+`00004`는 데이터 경로, `00005`+`00006`은 시간축, `00007`은 실패 경로다.
3. `00004`의 "application layer"가 SWS의 `GetTestStatus` service interface(RTE)와 대응됨을 확인한다.
4. `00007`은 SWS의 `HTMSS_StartupTestErrorHook` / `HTMSS_ShutdownTestErrorHook`과 대응된다.
5. SRS에 없는 것(NVM/DEM)을 명시적으로 체크한다.

---

## 5. 체크 질문

1. HTMSS 설정 요구사항 2개는 각각 무엇을 설정하나?
2. "개별 hardware resource 수준" 테스트란 무엇인가?
3. 테스트 결과를 application SWC와 공유하는 경로는?
4. Startup/shutdown 초기화·trigger는 어느 EcuM phase에 들어가나?
5. 실패 시 reset/halt/safe state를 결정하는 주체는?
6. SRS에 NVM/DEM 요구가 없는 이유는?
7. `FS_HTMSS_00001`은 어디에 정의되어 있나?
8. SRS 4.1.3의 두 요구사항을 시간 순서로 나열하면?

---

## 6. 연결 문서

- 개념: [`../01_Concept/README.md`](../01_Concept/README.md)
- 구현 스펙: [`../03_HWTestManager_Spec/README.md`](../03_HWTestManager_Spec/README.md)
- 관련 모듈: [`../04_Related_Modules/README.md`](../04_Related_Modules/README.md)
