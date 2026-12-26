# HWTestManager (HTMSS) 스터디 로드맵

> ← [전체 모듈 인덱스](../README.md) | [BswM](../BswM/00_ROADMAP.md) | [EcuM](../EcuM/00_ROADMAP.md) | [ComM](../ComM/00_ROADMAP.md) | [WdgM](../WdgM/00_ROADMAP.md) | [OS](../OS/00_ROADMAP.md) | [RTE](../RTE/00_ROADMAP.md) | **HWTestManager**

> 대상 문서: AUTOSAR CP R4.4
> - 개념/통합: `01_Concept/AUTOSAR_TR_HWTestManagementIntegrationGuide.pdf` — Ch1~13 (p4~15)
> - 안전 배경: `01_Concept/AUTOSAR_EXP_FunctionalSafetyMeasures.pdf` — Ch2 (p24~36) 참고
> - 요구사항: `02_Requirements/AUTOSAR_SRS_HWTestManager.pdf` — Ch4 (p7~10)
> - 구현 스펙: `03_HWTestManager_Spec/AUTOSAR_SWS_HWTestManager.pdf` — 36p
>
> 권장 기간: **2~3일** (하루 2~3시간 기준)

---

## 0. 문서 3종의 역할

| 폴더 | 문서 | 성격 | 읽는 목적 |
|---|---|---|---|
| `01_Concept` | TR_HWTestManagementIntegrationGuide | 개념/통합 가이드 | HTMSS가 **왜** 필요한가, 어떤 테스트를 어디서 실행하는가 |
| `02_Requirements` | SRS_HWTestManager | 요구사항 | HTMSS가 **무엇을** 제공해야 하는가 |
| `03_HWTestManager_Spec` | SWS_HWTestManager | 구현 스펙 | **API/상태/설정/시퀀스**를 어떻게 구현하는가 |

> HTMSS는 테스트를 직접 구현하지 않습니다. **MSTP(Microcontroller Specific Test Package)** 를
> 설정·실행·결과 수집하고, 그 결과를 EcuM과 application SWC에 전달하는 **오케스트레이터**입니다.
> `MSTP wrapper`는 반도체 벤더별 구현이며 AUTOSAR 표준 밖입니다.

---

## 1. 한 장 요약 (시작 전에 이것만 기억)

- **HTMSS = Hardware Test Management startup/shutdown.** 서비스 계층의 BSW 모듈이다.
- **MSTP**가 실제 MCU BIST/진단 테스트를 수행하고, HTMSS는 다음 4가지를 담당한다.
  1. HTMSS/MSTP 초기화
  2. 설정된 startup/shutdown 테스트 구성
  3. 테스트 실행 trigger
  4. 테스트 결과/상태 수집 및 제공
- 테스트 구분:
  - `HTMSS_STARTUP` — startup에서만
  - `HTMSS_SHUTDOWN` — shutdown에서만
  - `HTMSS_STARTUP_SHUTDOWN` — 양쪽 모두
- 결과 상태: `HTMSS_STATUS_OK` / `NOK` / `INVALID` / `UNINIT`
- 모듈 상태: `HTMSS_UNINIT` → `HTMSS_INIT` → `HTMSS_BUSY` → `HTMSS_IDLE`
- API:
  - `HTMSS_Init(const HTMSS_TestCfgType*)`
  - `HTMSS_StartTest(HTMSS_TestGroupType)`
  - `HTMSS_GetTestStatus(HTMSS_TestGroupType, HTMSS_TestResultType*)`
  - `HTMSS_GetVersionInfo(Std_VersionInfoType*)`
- Callout:
  - `HTMSS_StartupTestErrorHook()`
  - `HTMSS_ShutdownTestErrorHook()`
- 통합 포인트:
  - **EcuM STARTUP**: `HTMSS_Init()` → `HTMSS_StartTest(STARTUP)` → `HTMSS_GetTestStatus()` → 실패 시 Startup hook
  - **EcuM SHUTDOWN**: `HTMSS_StartTest(SHUTDOWN)` → reset 후 다음 startup에서 결과 수집 → 실패 시 Shutdown hook
  - **BswM**: shutdown target에 `HWTEST_OFF`, `HWTEST_RESET` 추가
  - **Mcu**: `Mcu_ResetType`에 `MCU_HWTEST_RESET` 추가
- `HTMSS_Init()`은 `Mcu_GetResetReason()`으로 마지막 reset 원인을 확인하고,
  `MCU_HWTEST_RESET`이면 shutdown test 결과 수집 경로로 간다.
- 테스트 결과의 NVM 저장과 DEM 보고는 **HTMSS 범위 밖**이다. Integrator/SWC가 담당한다.

---

## 2. 학습 순서 (5단계)

| 단계 | 주제 | 볼 문서 / 챕터 | 산출물 |
|---|---|---|---|
| **1** | 전체 그림과 용어 | SWS Ch1 (p5~7) → TR Ch1~5 (p4~8) | HTMSS/MSTP/EcuM 관계도 |
| **2** | 아키텍처와 의존성 | SWS Ch5 (p11~12) → TR Ch9~12 (p8~14) | 모듈별 인터페이스 표 |
| **3** | 설정과 상태 | SWS 7.1~7.3 (p15~17) → Ch10 (p33~36) → SRS 4.1.1 (p8~9) | TestGroup/상태 전이표 |
| **4** | Startup/Shutdown 시퀀스 | SWS Ch9 (p26~32) → TR 12.1 (p11~13) | 시퀀스 다이어그램 3종 |
| **5** | API / Callout / 통합 | SWS Ch8 (p18~25) → SRS 4.1.2~4.1.4 (p8~10) → TR 12.2~12.3 (p13~14) | API 치트시트 + 오류 반응표 |

> 3단계에서 **TestGroup과 상태**를 먼저 잡아야 4단계 시퀀스가 읽힙니다.
> 5단계에서 **EcuM/BswM/Mcu 확장**을 정리하면 실제 프로젝트 통합이 보입니다.

---

## 3. 단계별 상세

### Stage 1 — 전체 그림과 용어 (0.5일)

**읽기**
1. SWS 1 Introduction and functional overview (p5~7)
2. SWS 2 Acronyms (p8)
3. TR 1 Scope ~ 5 Use Case (p4~6)

**체크 질문**
1. HTMSS와 MSTP의 역할 차이는?
2. HTMSS가 서비스 계층에 있는 이유는?
3. Startup test와 shutdown test는 각각 언제 실행되는가?
4. 왜 shutdown test 결과를 다음 startup에서 수집하는가?
5. Destructive test와 non-destructive test의 차이는?
6. HTMSS가 테스트를 직접 구현하지 않는다는 의미는?
7. MSTP wrapper는 무엇이고 왜 필요한가?
8. HTMSS가 없으면 EcuM/SWC가 직접 MSTP를 호출하면 어떤 문제가 있는가?

**산출물:** `06_Diagrams/README.md`의 구조도 직접 그리기

---

### Stage 2 — 아키텍처와 의존성 (0.5일)

**읽기**
1. SWS 5 Dependencies to other modules (p11~12)
   - EcuM, Application SWC, RTE, MSTP, MCU, Det
2. TR 9 HTMSS AUTOSAR integration approach ~ 12.3 MCU driver (p8~14)

**체크 질문**
1. EcuM은 HTMSS API를 언제 호출하나?
2. HTMSS 결과는 어떤 경로로 SWC에 전달되나? (RTE service interface)
3. HTMSS가 Mcu에 요구하는 API는? (`Mcu_GetResetReason`)
4. BswM shutdown target 확장은 왜 필요한가?
5. `MCU_HWTEST_RESET`은 누가 설정하나?
6. HTMSS가 DEM/NvM을 직접 다루지 않는 이유는?
7. MSTP가 비동기일 때 HTMSS는 어떻게 결과를 수집하나?
8. HTMSS와 CDD/MSTP wrapper의 경계는 어디인가?

**산출물:** `04_Related_Modules/README.md`의 인터페이스 방향 표

---

### Stage 3 — 설정과 상태 (0.5~1일)

**읽기**
1. SWS 7.1 General behavior (p15)
2. SWS 7.2 Hardware Test Management (p15~16)
3. SWS 7.3 Error classification (p16~17)
4. SWS 10 Configuration specification (p33~36)
5. SRS 4.1.1 Configuration requirements (p8)

**체크 질문**
1. `HTMSS_TestGroupType` 3가지 값은?
2. `HTMSS_TestStatusType` 4가지 값은?
3. `HTMSS_TestResultType`의 필드는?
4. HTMSS 상태 4개(`UNINIT`, `INIT`, `BUSY`, `IDLE`)의 전이 조건은?
5. 개별 hardware resource를 어떻게 지정하나? (`TestSignature`)
6. 하나의 모듈에 여러 테스트를 설정할 수 있나?
7. `HTTMSSGeneral`과 `HTTMSSConfigSet`의 역할은?
8. `HTMSSDevErrorDetect`, `HTMSSVersionInfoApi`의 의미는?
9. 설정이 잘못되면 `HTMSS_Init()`은 어떤 상태로 가나?
10. 테스트 결과 저장/NVM/DEM은 왜 HTMSS 설정에 없나?

**산출물:** TestGroup/상태 전이표 + `03_HWTestManager_Spec` Summary.xlsx의 ConfigParameters 확인

---

### Stage 4 — Startup/Shutdown 시퀀스 (0.5~1일)

**읽기**
1. SWS 9.1.1 HTMSS initialization (p26)
2. SWS 9.1.2 Startup test execution (p27)
3. SWS 9.1.3 Shutdown test execution (p28)
4. SWS 9.1.4 Shutdown result immediately after MSTP reset (p29)
5. SWS 9.1.5 Collecting shutdown results (p30)
6. SWS 9.1.6 ECU shutdown with HTMSS (p31)
7. SWS 9.1.7 Application SWC collecting results (p32)
8. TR 12.1 EcuM integration (p11~13)

**체크 질문**
1. Startup 시 `HTMSS_Init()`은 언제 호출되나?
2. `HTMSS_Init()`이 reset reason을 확인하는 이유는?
3. Startup test의 trigger → status 수집 → hook 호출 순서는?
4. Shutdown test는 어느 시점에 trigger되나?
5. Shutdown test가 reset을 유발하면 결과는 어디에 남나?
6. 다음 startup에서 `MCU_HWTEST_RESET`을 어떻게 활용하나?
7. `HTMSS_GetTestStatus()`는 언제 호출해야 유효한가?
8. `HTMSS_STATUS_NOK`일 때 EcuM은 무엇을 하나?
9. Application SWC는 언제 결과를 읽나?
10. Shutdown target `HWTEST_OFF`와 `HWTEST_RESET`의 차이는?

**산출물:** `06_Diagrams/S4_StartupShutdown_startup_sequence.md`, `S4_StartupShutdown_shutdown_sequence.md` 직접 그리기

---

### Stage 5 — API / Callout / 통합 (1일)

**읽기**
1. SWS 8.2 Type definitions (p18~19)
2. SWS 8.3 Function definitions (p19~23)
3. SWS 8.4~8.5 Callback/Scheduled functions (p23)
4. SWS 8.6 Expected interfaces (p23~24)
5. SWS 8.7 Service interface (p24)
6. SWS 8.8 Callout definitions (p24~25)
7. SRS 4.1.2 Main functionalities (p8~9)
8. SRS 4.1.3 ECUM integration (p9)
9. SRS 4.1.4 Fault operation (p10)
10. TR 12.2 BswM, 12.3 Mcu (p13~14)

**체크 질문**
1. `HTMSS_Init()`의 ConfigPtr는 Variant PB/PC에서 각각 어떻게 쓰나?
2. `HTMSS_StartTest()`가 `E_NOT_OK`를 반환하는 조건은?
3. `HTMSS_GetTestStatus()`의 OUT pointer가 NULL이면?
4. DET error 4개(`NOT_INIT`, `NULL_POINTER`, `PARAM_INVALID`, `BUSY`)는 언제 발생하나?
5. `HTMSS_StartupTestErrorHook()`은 누가 호출하나?
6. Hook에서 reset/halt/safe state를 결정하는 것은 누구인가?
7. `GetTestStatus` service interface는 어떤 SWC에 연결되나?
8. `HTMSS_Init()`이 실패하면 시스템은 어떻게 동작해야 하나?
9. Startup test와 shutdown test의 오류 반응이 다른 이유는?
10. HTMSS 통합이 ECU startup/shutdown 시간에 미치는 영향은?

**산출물:** `99_Cheatsheet/README.md` + 오류 반응표

---

## 4. 스터디 방법 (효율 팁)

1. **"누가 테스트를 실행하고, 누가 결과를 판단하는가"** 를 항상 분리해서 정리한다.
   - 실행: MSTP
   - orchestration/수집: HTMSS
   - 시스템 반응 결정: EcuM + integrator callout + application SWC
2. Startup과 shutdown을 **대칭**으로 표로 만든다.

   | 구분 | Startup | Shutdown |
   |---|---|---|
   | trigger | EcuM STARTUP | EcuM SHUTDOWN / BswM target |
   | 결과 수집 | 같은 startup | 다음 startup (reset reason) |
   | 실패 hook | `StartupTestErrorHook` | `ShutdownTestErrorHook` |

3. Reset reason(`MCU_HWTEST_RESET`)을 **상태 전이의 열쇠**로 생각한다.
4. API는 **호출자(EcuM)** 기준으로 외운다.
5. 마지막에 "ADC 2개, RAM, Flash에 대해 startup/shutdown 테스트를 설정"하는 미니 설정을 만들어 본다.

---

## 5. 산출물 체크리스트

- [ ] HTMSS / MSTP / EcuM / BswM / Mcu 관계도
- [ ] Startup test 시퀀스
- [ ] Shutdown test + reset + 다음 startup 결과 수집 시퀀스
- [ ] HTMSS 상태 전이표
- [ ] TestGroup / TestStatus / TestResult 표
- [ ] API 4종 + Hook 2종 정리
- [ ] DET error 4종 정리
- [ ] EcuM/BswM/Mcu 확장 포인트 표
- [ ] NVM/DEM이 HTMSS 범위 밖이라는 경계 정리
- [ ] Summary.xlsx Requirements/ConfigParameters 검색

---

## 6. 미리 알아두면 덜 헷갈리는 포인트

1. **HTMSS는 테스트 라이브러리가 아니다.** MSTP를 호출하고 결과를 중계한다.
2. **MSTP는 AUTOSAR 모듈이 아닐 수 있다.** wrapper를 통해 표준 인터페이스로 감싼다.
3. **Startup 결과는 즉시, shutdown 결과는 reset 후** 수집한다.
4. **Shutdown test는 reset을 전제로 하는 경우가 많다.** 그래서 `MCU_HWTEST_RESET`이 필요하다.
5. **HTMSS는 NVM/DEM을 직접 처리하지 않는다.** 결과 저장/보고는 SWC/integrator 책임이다.
6. **실패 시 시스템 반응은 callout에서 결정한다.** HTMSS는 reset/halt를 강제하지 않는다.
7. **TestSignature는 테스트 대상 resource 식별자**다. 결과의 의미는 integrator가 정의한다.
8. **`HTMSS_STATUS_INVALID`와 `UNINIT`을 구분**해야 DET/초기화 문제를 찾을 수 있다.
9. **BswM shutdown target 확장**은 shutdown test를 정상 shutdown 흐름에 넣기 위해서다.
10. **EcuM이 모든 orchestration의 중심**이다. HTMSS는 EcuM이 호출하는 서비스다.

---

## 7. 폴더 구조

```text
HWTestManager/
├── 00_ROADMAP.md                    ← 이 문서
├── 01_Concept/                      ← TR 통합 가이드 + Functional Safety 배경
├── 02_Requirements/                 ← SRS HTMSS + 요구사항 ID 표
├── 03_HWTestManager_Spec/           ← SWS HTMSS + Requirements/Config Summary.xlsx
├── 04_Related_Modules/              ← EcuM/BswM/Mcu/RTE/Det/MSTP 링크
├── 05_Notes/                        ← 노트 템플릿
├── 06_Diagrams/                     ← Mermaid 구조도/시퀀스
└── 99_Cheatsheet/                   ← API/설정/용어/셀프테스트
```
