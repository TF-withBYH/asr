# 03_HWTestManager_Spec — SWS HTMSS 읽기 지도

> 원본: [`AUTOSAR_SWS_HWTestManager.pdf`](AUTOSAR_SWS_HWTestManager.pdf) (R4.4, 36p)
> 요구사항/설정 요약: [`AUTOSAR_SWS_HWTestManager_Summary.xlsx`](AUTOSAR_SWS_HWTestManager_Summary.xlsx)
> 문서 ID 703

---

## 1. 챕터 지도

| 장 | 페이지 | 내용 | 우선순위 |
|---|---|---|---|
| 1 | p5~7 | 개요, HTMSS phase, 목적 | ★★★ |
| 4 | p10 | 제약/한계 (NVM/DEM out of scope) | ★★★ |
| 5 | p11~12 | EcuM/SWC/RTE/MSTP/MCU/Det 의존성 | ★★★ |
| 6 | p13~14 | 요구사항 추적성 | ★ |
| **7.1** | **p15** | **일반 동작 (4가지 기능 그룹)** | ★★★ |
| **7.2** | **p15~16** | **Hardware Test Management 요구/상태** | ★★★ |
| **7.3** | **p16~17** | **오류 분류 (DET)** | ★★ |
| **8.2** | **p18~19** | **타입 정의** | ★★★ |
| **8.3** | **p19~23** | **API 4종** | ★★★ |
| 8.6 | p23~24 | Mandatory/Optional interface | ★★ |
| 8.7 | p24 | `GetTestStatus` service interface | ★★ |
| **8.8** | **p24~25** | **Callout 2종** | ★★★ |
| **9** | **p26~32** | **시퀀스 7종** | ★★★ |
| 10 | p33~36 | 설정 컨테이너 | ★★ |

---

## 2. 먼저 읽을 순서

```text
1 → 7.1 → 7.2 → 8.2 → 8.3 → 8.8
  → 9.1.1 Init
  → 9.1.2 Startup
  → 9.1.3 Shutdown
  → 9.1.4~9.1.5 Reset 후 결과 수집
  → 9.1.6~9.1.7 EcuM/SWC 통합
  → 10 Configuration
```

> 9장 시퀀스는 그림만으로는 순서가 헷갈립니다. **EcuM phase와 reset reason**을
> 옆에 적으면서 읽으면 정확히 이해됩니다.

---

## 3. 기능 4그룹

| 그룹 | 함수/동작 | 설명 |
|---|---|---|
| 초기화 | `HTMSS_Init()` | HTMSS 변수 초기화 + MSTP 초기화/테스트 설정 + reset reason 확인 |
| 설정 | `HTMSS_Init()` 내부 | HTMSS 설정에 따라 startup/shutdown MSTP 테스트 구성 |
| 실행 trigger | `HTMSS_StartTest(GrpId)` | `HTMSS_STARTUP` 또는 `HTMSS_SHUTDOWN` 테스트 실행 |
| 결과 제공 | `HTMSS_GetTestStatus(GrpId, *Result)` | MSTP에서 결과를 읽어 out parameter + status 반환 |

---

## 4. 상태와 타입

### 4.1 모듈 상태

| 상태 | 의미 |
|---|---|
| `HTMSS_UNINIT` | 초기화 전 (default) |
| `HTMSS_INIT` | 초기화 완료 |
| `HTMSS_BUSY` | 요청한 테스트가 완료/진행/시작되지 않음 (running) |
| `HTMSS_IDLE` | 요청한 테스트 완료, 대기 중인 테스트 없음 |

주요 전이:
- `UNINIT → INIT`: `HTMSS_Init()` 성공
- `INIT/IDLE → BUSY`: `HTMSS_StartTest()` 성공
- `BUSY → IDLE`: `HTMSS_GetTestStatus()`가 완료 확인
- `INIT → UNINIT`: `HTMSS_Init()`에서 MSTP 설정 실패

### 4.2 Test Group

| 값 | 의미 |
|---|---|
| `HTMSS_STARTUP` | startup에서만 실행 |
| `HTMSS_SHUTDOWN` | shutdown에서만 실행 |
| `HTMSS_STARTUP_SHUTDOWN` | 양쪽에서 실행 |

### 4.3 Test Status

| 값 | 의미 |
|---|---|
| `HTMSS_STATUS_OK` | PASS |
| `HTMSS_STATUS_NOK` | FAIL |
| `HTMSS_STATUS_INVALID` | 결과 invalid |
| `HTMSS_STATUS_UNINIT` | 초기화되지 않음 |

### 4.4 Test Result

| 필드 | 의미 |
|---|---|
| `TestResult` | pass/fail/invalid (uint8) |
| `TestSignature` | 테스트 대상 resource 식별자 (uint8) |

---

## 5. API 지도

| API | 역할 | 페이지 |
|---|---|---|
| `HTMSS_Init(const HTMSS_TestCfgType *ConfigPtr)` | HTMSS/MSTP 초기화, 테스트 설정, reset reason 확인 | p19~20 |
| `HTMSS_StartTest(HTMSS_TestGroupType GrpId)` | MSTP 테스트 trigger, `E_OK/E_NOT_OK` 반환 | p20~21 |
| `HTMSS_GetTestStatus(HTMSS_TestGroupType GrpId, HTMSS_TestResultType *Ptr)` | MSTP 결과 수집/반환 | p21~22 |
| `HTMSS_GetVersionInfo(Std_VersionInfoType *versioninfo)` | 버전 정보 | p23 |
| `HTMSS_StartupTestErrorHook(void)` | startup 결과 FAIL 시 EcuM이 호출 | p25 |
| `HTMSS_ShutdownTestErrorHook(void)` | shutdown 결과 FAIL 시 EcuM이 호출 | p25 |

> `HTMSS_GetTestStatus()`는 **호출 시점에 유효한 결과가 준비되어 있어야** 한다.
> 비동기 MSTP라면 integrator가 완료 시점을 보장해야 한다.

---

## 6. 설정 컨테이너 지도 (Ch10)

| 컨테이너 | 페이지 | 역할 |
|---|---|---|
| `HTTMS` | p34 | 모듈 루트 (VARIANT-PRE-COMPILE) |
| `HTTMSSGeneral` | p34~35 | `HTMSSDevErrorDetect`, `HTMSSVersionInfoApi` |
| `HTTMSSConfigSet` | p35 | 설정 set의 base container (구현별 하위 파라미터) |

> SWS 10.1은 "예시"이며 실제 파라미터는 구현/벤더별로 확장된다.
> 특히 테스트 대상 resource, startup/shutdown 테스트 선택은 `HTTMSSConfigSet` 아래에
> integrator가 정의한다.

---

## 7. 시퀀스 지도 (Ch9)

| 그림 | 페이지 | 핵심 |
|---|---|---|
| 9.1.1 Initialization | p26 | EcuM → `HTMSS_Init()` → MSTP init/config |
| 9.1.2 Startup execution | p27 | `StartTest(STARTUP)` → `GetTestStatus()` → hook |
| 9.1.3 Shutdown execution | p28 | `StartTest(SHUTDOWN)` → MSTP → reset |
| 9.1.4 Last shutdown result after reset | p29 | reset 직후 `GetTestStatus()` |
| 9.1.5 Collecting shutdown results | p30 | `MCU_HWTEST_RESET` 확인 후 결과 수집 |
| 9.1.6 ECU shutdown with HTMSS | p31 | BswM shutdown target과 연결 |
| 9.1.7 SWC collecting results | p32 | RTE service interface로 SWC가 결과 조회 |

---

## 8. 이 챕터에서 답할 것

- [ ] HTMSS와 MSTP의 책임 경계
- [ ] Startup/shutdown 테스트 설정 방법
- [ ] `HTMSS_Init()`이 reset reason을 확인하는 이유
- [ ] `HTMSS_StartTest()` 성공/실패 조건
- [ ] `HTMSS_GetTestStatus()`의 OUT pointer NULL 처리
- [ ] `HTMSS_UNINIT/INIT/BUSY/IDLE` 전이
- [ ] `HTMSS_STATUS_OK/NOK/INVALID/UNINIT` 차이
- [ ] Startup/Shutdown error hook 호출 주체
- [ ] DET error 4종
- [ ] EcuM/BswM/Mcu 확장 포인트
- [ ] NVM/DEM이 범위 밖인 이유

---

## 9. 연결 문서

- 개념: [`../01_Concept/README.md`](../01_Concept/README.md)
- 요구사항: [`../02_Requirements/README.md`](../02_Requirements/README.md)
- 다이어그램: [`../06_Diagrams/README.md`](../06_Diagrams/README.md)
- 치트시트: [`../99_Cheatsheet/README.md`](../99_Cheatsheet/README.md)
