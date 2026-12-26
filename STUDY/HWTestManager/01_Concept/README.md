# 01_Concept — HTMSS 개념 (TR + Safety)

> 이 폴더의 원본
> - [`AUTOSAR_TR_HWTestManagementIntegrationGuide.pdf`](AUTOSAR_TR_HWTestManagementIntegrationGuide.pdf) — **주 개념/통합 문서**
> - [`AUTOSAR_EXP_FunctionalSafetyMeasures.pdf`](AUTOSAR_EXP_FunctionalSafetyMeasures.pdf) — 안전 메커니즘 배경 (선택)

---

## 1. 먼저 읽을 부분

| 순서 | 위치 | 주제 | 왜 읽나 |
|---|---|---|---|
| 1 | **TR Ch1~5 (p4~6)** | Scope / Objective / Goal / Motivation / Use Case | HTMSS가 왜 생겼는가 |
| 2 | **TR Ch9~11 (p8~10)** | integration approach / feature / architecture | MSTP와 BSW 사이의 위치 |
| 3 | **TR Ch12.1 (p11~13)** | EcuM STARTUP/SHUTDOWN 통합 | 실제 호출 순서 |
| 4 | TR Ch12.2 (p13~14) | BswM shutdown target 확장 | shutdown test를 어디에 끼우나 |
| 5 | TR Ch12.3 (p14) | Mcu reset reason 확장 | shutdown 결과를 어떻게 넘기나 |
| 6 | EXP FS Ch2 (p24~36) | timing/logical monitoring | 안전 메커니즘의 일반 배경 |

> HTMSS SWS는 API와 상태가 중심입니다. "왜 startup/shutdown에 테스트를 넣는가"는
> **TR 통합 가이드**가 더 잘 설명합니다. TR → SRS → SWS 순서를 권장합니다.

---

## 2. 이 문서에서 가져갈 것

1. HTMSS의 목적은 **MCU 벤더별 startup/shutdown 테스트(MSTP)를 AUTOSAR 표준 인터페이스로 통합**하는 것이다.
2. HTMSS는 테스트를 구현하지 않는다. **설정, 실행 trigger, 결과 수집/중계**만 한다.
3. 테스트는 ECU 동작 단계에 따라 나뉜다.
   - **Phase 1**: MCU reset ~ `StartOS()` 전 — destructive/BIST 테스트 가능
   - **Phase 2**: OS/SWC 초기화 — HTMSS가 완전히 사용 가능해지는 시점
   - **Phase 3**: 정상 동작 — runtime test는 HTMSS 범위 밖, 이전 결과만 제공
   - **Phase 4**: shutdown — 시간이 오래 걸리는 테스트를 실행하고 reset 후 결과를 넘김
4. 테스트는 **destructive / non-destructive**로 나뉜다.
   - destructive: 실행 후 재초기화 없이는 이전 상태로 돌아갈 수 없음
   - non-destructive: 테스트 후 원상 복구 가능
5. **치명적 fault(core/RAM/ROM)** 는 시스템 시작 자체를 무의미하게 만들 수 있다.
   이 경우 continuous reset 또는 silent mode가 safe state가 될 수 있다.
6. 결과의 **NVM 저장과 DEM 보고는 HTMSS 책임이 아니다.** Integrator/SWC가 담당한다.
7. 통합은 **EcuM 중심**이다. BswM은 shutdown target을, Mcu는 reset reason을 확장한다.

---

## 3. 읽기 질문

1. HTMSS가 없으면 각 ECU가 MSTP를 직접 호출하면 어떤 문제가 생기는가?
2. Startup test와 shutdown test를 굳이 나누는 이유는?
3. Shutdown test 결과를 즉시 읽을 수 없는 경우는 언제인가?
4. Destructive test를 Phase 1/4에 배치하는 이유는?
5. HTMSS가 결과를 "판단"하지 않고 "제공"만 하는 이유는?
6. 실패 시 reset/halt/safe state 중 무엇을 선택할지는 누가 결정하나?
7. MSTP wrapper를 AUTOSAR 방법론으로 생성/설정한다는 의미는?
8. HTMSS 통합이 ECU startup/shutdown 시간에 미치는 영향은?

---

## 4. 그림으로 정리

- `../06_Diagrams/README.md` — HTMSS/MSTP/EcuM/SWC 전체 구조
- `../06_Diagrams/S2_Architecture_architecture.md` — 계층과 인터페이스
- `../06_Diagrams/S4_StartupShutdown_startup_sequence.md` — startup test
- `../06_Diagrams/S4_StartupShutdown_shutdown_sequence.md` — shutdown test + reset + 결과 수집
- `../06_Diagrams/S5_API_error_hook.md` — 실패 → hook → safe state

---

## 5. 연결 문서

- 요구사항: [`../02_Requirements/README.md`](../02_Requirements/README.md) → SRS Ch4 (p7~10)
- 구현 스펙: [`../03_HWTestManager_Spec/README.md`](../03_HWTestManager_Spec/README.md) → SWS Ch7~10
- 관련 모듈: [`../04_Related_Modules/README.md`](../04_Related_Modules/README.md)
- EcuM 로드맵: [`../../EcuM/00_ROADMAP.md`](../../EcuM/00_ROADMAP.md)
- BswM 로드맵: [`../../BswM/00_ROADMAP.md`](../../BswM/00_ROADMAP.md)
