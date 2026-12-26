# 01_Concept — WdgM 개념 (EXP)

> 이 폴더의 원본
> - [`AUTOSAR_EXP_FunctionalSafetyMeasures.pdf`](AUTOSAR_EXP_FunctionalSafetyMeasures.pdf) — **주 개념 문서**
> - [`AUTOSAR_EXP_ModeManagementGuide.pdf`](AUTOSAR_EXP_ModeManagementGuide.pdf) — mode 개념 보조

---

## 1. 먼저 읽을 부분

| 순서 | 위치 | 주제 | 왜 읽나 |
|---|---|---|---|
| 1 | **EXP FS 2.2 (p24~31)** | **Timing Monitoring** | Alive/Deadline 감시의 배경 |
| 2 | **EXP FS 2.3 (p32~36)** | **Logical Supervision** | 순서 감시(graph)의 배경 |
| 3 | EXP FS 2.2.1 / 2.3.1 | Fault Models | 어떤 고장을 잡으려는 것인가 |
| 4 | EXP FS 2.2.3 / 2.3.3 | Detection and Reaction | 감지 후 무엇을 하나 |
| 5 | EXP ModeManagementGuide Ch2 (p9~17) | mode 개념 | WdgM mode / RTE mode switch 이해 |
| 6 | EXP FS 3.7 (p61~85) | Safety Use Case | 실제 통합 관점 |

> WdgM SWS는 알고리즘이 자세하지만, "왜 이렇게 감시하는가"는 EXP FS 문서가 더 잘 설명합니다.
> **EXP로 뼈대 → SWS로 알고리즘** 순서가 효율적입니다.

---

## 2. 이 챕터에서 가져갈 것

1. **Timing Monitoring**은 "정해진 시간 안에 정해진 일이 일어났는가"를 본다.
   - Alive: 일정 시간 안에 **몇 번** 실행되었는가 (빈도)
   - Deadline: 두 지점 사이의 **경과 시간**이 허용 범위 안인가
2. **Logical Supervision**은 "코드가 허용된 순서로 실행되었는가"를 본다.
   - Control flow graph의 checkpoint/transition으로 표현
3. 감시는 **소프트웨어적으로** 수행되고, 최종 반응은 **워치독 reset**으로 이어진다.
4. 감시 실패는 **국소 복구(partition reset, RTE notification)** 부터
   **전체 reset**까지 단계적으로 반응할 수 있다.
5. WdgM은 감시 결과를 **status**로 유지하고, mode에 따라 감시 파라미터를 바꾼다.
6. Safety mechanism은 **fault model → detection → reaction → limitation** 순서로 읽어야 한다.

---

## 3. 읽기 질문

1. Timing Monitoring이 잡으려는 fault model은 무엇인가?
2. Alive와 Deadline은 같은 timing monitoring인데 무엇이 다른가?
3. Logical Supervision이 잡으려는 fault model은 무엇인가?
4. 감지 후 반응이 "즉시 reset"이 아닌 이유는?
5. WdgM mode를 바꾸면 감시 파라미터가 왜 바뀌어야 하나?
6. Safety mechanism의 limitation은 무엇인가? (WdgM이 못 잡는 것)

---

## 4. 그림으로 정리

- `../06_Diagrams/README.md` — WdgM/WdgIf/Wdg 관계
- `../06_Diagrams/S3_Alive_supervision_cycle.md` — Alive supervision cycle
- `../06_Diagrams/S4_DeadlineLogical_alive_deadline_logical.md` — 3종 감시 비교
- `../06_Diagrams/S5_FailureAPI_failure_to_reset.md` — 실패 → reset

---

## 5. 연결 문서

- 요구사항: [`../02_Requirements/README.md`](../02_Requirements/README.md) → SRS 4.2 (p35~45)
- 구현 스펙: [`../03_WdgM_Spec/README.md`](../03_WdgM_Spec/README.md) → SWS Ch7 (p29~65)
- 관련 모듈: [`../04_Related_Modules/README.md`](../04_Related_Modules/README.md)
- BswM 로드맵: [`../../BswM/00_ROADMAP.md`](../../BswM/00_ROADMAP.md)
