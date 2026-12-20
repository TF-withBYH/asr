# 02_Requirements — EcuM 요구사항 (SRS 4.1)

> 원본: [`AUTOSAR_SRS_ModeManagement.pdf`](AUTOSAR_SRS_ModeManagement.pdf)
> 요구사항/설정 Excel: [`../03_EcuM_Spec/AUTOSAR_SWS_ECUStateManager_Summary.xlsx`](../03_EcuM_Spec/AUTOSAR_SWS_ECUStateManager_Summary.xlsx)
> 읽을 범위: **4.1 ECU State Manager (p12~34)**
> 추적성: 5 Requirements Tracing (p70~73)

---

## 1. SRS 4.1 구조

| 절 | 페이지 | 내용 | 읽는 포인트 |
|---|---|---|---|
| 4.1.1 Common | p12~21 | 모든 EcuM에 공통인 요구 | user/wakeup source/shutdown target/sleep mode |
| 4.1.2 Fixed | p21~28 | 고정형(레거시) 동작 | main function, shutdown 동기화 |
| 4.1.3 Flex | p28~34 | 유연형 동작 | RUN/POST_RUN, alarm clock, multi-core |
| 4.2 Watchdog Manager | p35~45 | WdgM 요구 | WdgM 스터디에서 사용 |
| 4.3 Communication Manager | p46~58 | ComM 요구 | ComM 스터디에서 사용 |

> R4.4 SWS는 Flex 기준으로 쓰여 있습니다. SRS의 Fixed 요구는 "레거시/호환" 관점으로 읽고,
> Flex 설정으로 어떻게 만족하는지 SWS 7장에서 확인하세요.

---

## 2. 핵심 요구사항 ID (EcuM)

### 2.1 Common (p12~21)

| ID | 한 줄 요약 | SWS에서 확인할 곳 |
|---|---|---|
| `SRS_ModeMgm_09122` | ECU user 목록을 설정할 수 있어야 한다 | `EcuM_UserType`, `EcuMGoDownAllowedUsers` |
| `SRS_ModeMgm_09100` | wakeup source를 선택/설정할 수 있어야 한다 | `EcuMWakeupSource` |
| `SRS_ModeMgm_09104` | EcuM은 ECU 상태를 관리해야 한다 | 7.1 Phases |
| `SRS_ModeMgm_09128` | 여러 shutdown target을 지원해야 한다 | 7.7 Shutdown Targets |
| `SRS_ModeMgm_09119` | 여러 sleep mode를 지원해야 한다 | `EcuMSleepMode` |
| `SRS_ModeMgm_09102` | sleep mode를 선택하는 API가 있어야 한다 | `EcuM_SelectShutdownTarget` |
| `SRS_ModeMgm_09270` / `09271` | shutdown target 선택/조회 | 8.3.4 Shutdown Management |
| `SRS_ModeMgm_09272` | shutdown target에 따라 동작이 달라져야 한다 | 7.4 / 7.5 |
| `SRS_ModeMgm_09072` | 강제 shutdown이 가능해야 한다 | 7.4, `EcuM_GoDownHaltPoll` |
| `SRS_ModeMgm_09017` | (shutdown 관련) | 7.4 |

### 2.2 Fixed (p21~28) — 레거시 관점

| ID | 한 줄 요약 |
|---|---|
| `SRS_ModeMgm_09120` | initialization 설정 |
| `SRS_ModeMgm_09147` | de-initialization 설정 |
| `SRS_ModeMgm_09146` | time-triggered 동작 설정 |
| `SRS_ModeMgm_09001` | main function 개수/이름 |
| `SRS_ModeMgm_09173` | RUN state 유지 |
| `SRS_ModeMgm_09114` | shutdown 시작 |
| `SRS_ModeMgm_09113` | BSW 초기화 |
| `SRS_ModeMgm_09164` | shutdown 동기화 |
| `SRS_ModeMgm_09165` | (shutdown 동기화) |

### 2.3 Flex (p28~34)

| ID | 한 줄 요약 | SWS에서 확인할 곳 |
|---|---|---|
| `SRS_ModeMgm_09234` | EcuM이 ECU 상태를 처리 | 7.10 EcuM Mode Handling |
| `SRS_ModeMgm_09235` | shutdown target 선택 API | 8.3.4 |
| `SRS_ModeMgm_09185` | persistent alarm clock | 7.8 Alarm Clock |
| `SRS_ModeMgm_09186` | sleep 중 alarm clock 동작 | 7.8.2 |
| `SRS_ModeMgm_09187` / `09188` | wakeup/startup 시 alarm 처리 | 7.8.1 |
| `SRS_ModeMgm_09189` | 연속 alarm 요청 처리 | 7.8 |
| `SRS_ModeMgm_09190` / `09199` / `09194` / `09277` | alarm clock service 세부 | 8.3.6 |
| `SRS_ModeMgm_09236` | core당 EcuM 인스턴스 1개 | 7.9.1 |
| `SRS_ModeMgm_09237` | 각 core에서 RTE_Start | 7.9.4 |
| `SRS_ModeMgm_09238` | 상태 변경은 ECU 전역 | 7.9.3 |
| `SRS_ModeMgm_09239` | shutdown 시 ShutdownAllCores | 7.9.6 |
| `SRS_ModeMgm_09254` | multi-core wakeup validation | 7.9.5 |

---

## 3. 읽는 방법

1. **요구사항 → SWS traceability**로 바로 넘어간다.
   - SWS Ch6 Requirements traceability (p21~26)에서 `SRS_ModeMgm_xxxxx`를 검색.
2. 요구사항 문장에서 **"shall"의 주체**를 표시한다.
   - EcuM이 하는 것 / integrator가 설정하는 것 / BswM이 하는 것.
3. Fixed 요구는 "지금도 필요한가?"를 표시한다.
   - R4.4 SWS 설정에 Fixed 전용 컨테이너가 있는지 확인.
4. Alarm clock 요구는 **시간 계산**이므로 API와 함께 읽는다.

---

## 4. 체크 질문

1. Common 요구 중 "설정"에 해당하는 것과 "동작"에 해당하는 것은?
2. Fixed와 Flex의 차이를 요구사항 3개로 설명하면?
3. Alarm clock 요구가 일반 wakeup source와 다른 점은?
4. Multi-core 요구에서 "ECU global"이 의미하는 것은?
5. `SRS_ModeMgm_09072`(forced shutdown)는 어떤 상황을 위한 것인가?
6. SRS에만 있고 SWS R4.4 설정에는 없는 요구가 있다면 무엇인가?

---

## 5. 연결 문서

- 개념: [`../01_Concept/README.md`](../01_Concept/README.md)
- 구현 스펙: [`../03_EcuM_Spec/README.md`](../03_EcuM_Spec/README.md)
- 관련 모듈: [`../04_Related_Modules/README.md`](../04_Related_Modules/README.md)
