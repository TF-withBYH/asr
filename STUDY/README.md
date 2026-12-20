# AUTOSAR Classic Platform 스터디

> 대상 문서: AUTOSAR CP R4.4 (EXP / SRS / SWS)
> 모듈별로 동일한 8단 구조(`00_ROADMAP` + `01_Concept` ~ `99_Cheatsheet`)로 정리했습니다.
> Mode Management 4개 모듈 + OS/RTE + HWTestManager까지 같은 방식으로 확장했습니다.

---

## 1. 모듈별 스터디

| 모듈 | 로드맵 | 다루는 내용 | 요구사항/설정 Excel |
|---|---|---|---|
| **BswM** | [`BswM/00_ROADMAP.md`](BswM/00_ROADMAP.md) | Mode Arbitration(rule) + Mode Control(action list) | [`BswM/03_BswM_Spec/...Summary.xlsx`](BswM/03_BswM_Spec/AUTOSAR_SWS_BSWModeManager_Summary.xlsx) |
| **EcuM** | [`EcuM/00_ROADMAP.md`](EcuM/00_ROADMAP.md) | ECU 상태/전원/STARTUP/SHUTDOWN/SLEEP/WAKEUP | [`EcuM/03_EcuM_Spec/...Summary.xlsx`](EcuM/03_EcuM_Spec/AUTOSAR_SWS_ECUStateManager_Summary.xlsx) |
| **ComM** | [`ComM/00_ROADMAP.md`](ComM/00_ROADMAP.md) | 통신 모드(NO/SILENT/FULL), Channel, PNC, Nm 연동 | [`ComM/03_ComM_Spec/...Summary.xlsx`](ComM/03_ComM_Spec/AUTOSAR_SWS_COMManager_Summary.xlsx) |
| **WdgM** | [`WdgM/00_ROADMAP.md`](WdgM/00_ROADMAP.md) | Alive/Deadline/Logical 감시, Watchdog trigger, 오류 반응 | [`WdgM/03_WdgM_Spec/...Summary.xlsx`](WdgM/03_WdgM_Spec/AUTOSAR_SWS_WatchdogManager_Summary.xlsx) |
| **OS** | [`OS/00_ROADMAP.md`](OS/00_ROADMAP.md) | Task/ISR 스케줄링, Counter/Alarm/ScheduleTable, OS-Application/보호, Multi-Core/IOC | [`OS/03_OS_Spec/AUTOSAR_SWS_OS_Summary.xlsx`](OS/03_OS_Spec/AUTOSAR_SWS_OS_Summary.xlsx) |
| **RTE** | [`RTE/00_ROADMAP.md`](RTE/00_ROADMAP.md) | VFB, RTE 생성, Runnable/RTEEvent/Task, S/R·C/S, Mode/Trigger, SchM | [`RTE/03_RTE_Spec/AUTOSAR_SWS_RTE_Summary.xlsx`](RTE/03_RTE_Spec/AUTOSAR_SWS_RTE_Summary.xlsx) |
| **HWTestManager** | [`HWTestManager/00_ROADMAP.md`](HWTestManager/00_ROADMAP.md) | HTMSS, MSTP 연동, Startup/Shutdown 테스트, EcuM/BswM/Mcu 확장 | [`HWTestManager/03_HWTestManager_Spec/AUTOSAR_SWS_HWTestManager_Summary.xlsx`](HWTestManager/03_HWTestManager_Spec/AUTOSAR_SWS_HWTestManager_Summary.xlsx) |

> **권장 순서:** `BswM → EcuM/ComM → WdgM → OS → RTE → HWTestManager`
> - BswM이 Mode Management의 중심이고, EcuM/ComM/WdgM은 BswM과 맞물리는 주변 모듈입니다.
> - OS는 RTE의 실행 기반이고, RTE는 SWC/BSW 통신의 중심입니다.
> - HWTestManager는 EcuM/BswM/Mcu와 만나는 **optional safety service**이므로 마지막에 읽는 것이 좋습니다.

---

## 2. 공통 폴더 구조

```text
STUDY/
├── README.md                       ← 이 문서 (전체 모듈 인덱스)
├── BswM/                           ← Mode Arbitration / Control
│   ├── 00_ROADMAP.md
│   ├── 01_Concept/                 ← EXP 개념 + 읽기 가이드
│   ├── 02_Requirements/            ← SRS 요구사항 + 요구사항 ID 표
│   ├── 03_BswM_Spec/               ← SWS 구현 스펙 + Summary.xlsx
│   ├── 04_Related_Modules/         ← 관련 모듈 링크 + 인터페이스
│   ├── 05_Notes/                   ← 노트 템플릿
│   ├── 06_Diagrams/                ← Mermaid 상태도/시퀀스
│   └── 99_Cheatsheet/              ← API/설정/용어/셀프테스트
├── EcuM/                           ← BswM과 동일한 8단 구조
├── ComM/                           ← BswM과 동일한 8단 구조
├── WdgM/                           ← BswM과 동일한 8단 구조
├── OS/                             ← BswM과 동일한 8단 구조
│   ├── 01_Concept/                 ← EXP Layered Architecture / Interrupt Handling + Core & Partition
│   ├── 02_Requirements/            ← SRS OS
│   ├── 03_OS_Spec/                 ← SWS OS + Summary.xlsx
│   ├── 04_Related_Modules/         ← RTE/COM/BswM/EcuM/WdgM/IOC/MCAL
│   ├── 05_Notes/
│   ├── 06_Diagrams/                ← Task/ScheduleTable/Protection/Multi-Core
│   └── 99_Cheatsheet/
├── RTE/                            ← BswM과 동일한 8단 구조
│   ├── 01_Concept/                 ← EXP VFB / Layered Architecture
│   ├── 02_Requirements/            ← SRS RTE
│   ├── 03_RTE_Spec/                ← SWS RTE + Summary.xlsx
│   ├── 04_Related_Modules/         ← OS/COM/LdCom/NvM/IOC/BswM/ComM/EcuM
│   ├── 05_Notes/
│   ├── 06_Diagrams/                ← Generation/Runnable/Communication/Mode
│   └── 99_Cheatsheet/
└── HWTestManager/                  ← BswM과 동일한 8단 구조
    ├── 01_Concept/                 ← TR 통합 가이드 + Functional Safety
    ├── 02_Requirements/            ← SRS HTMSS
    ├── 03_HWTestManager_Spec/      ← SWS HTMSS + Summary.xlsx
    ├── 04_Related_Modules/         ← EcuM/BswM/Mcu/RTE/Det/MSTP
    ├── 05_Notes/
    ├── 06_Diagrams/                ← Startup/Shutdown/Error Hook
    └── 99_Cheatsheet/
```

---

## 3. 사용 방법

1. 모듈 폴더의 `00_ROADMAP.md`를 연다.
2. 로드맵의 **단계별 학습 순서**를 따라 EXP → SRS → SWS를 번갈아 읽는다.
3. 단계별 **체크 질문**에 답하고 `05_Notes/_TEMPLATE.md`를 복사해 노트를 채운다.
4. `06_Diagrams`의 Mermaid를 직접 다시 그려본다.
5. `99_Cheatsheet`의 빈칸/셀프테스트로 복습한다.
6. `03_*_Spec/*_Summary.xlsx`의 **Requirements / Requirements_KO / ConfigParameters** 시트로
   요구사항과 설정을 검색한다.

> 모든 Summary는 SWS PDF에서 요구사항을 자동 추출했습니다.
> BswM/EcuM/ComM/WdgM/OS/RTE의 `Requirements_KO`는 스터디용 전체 번역이며,
> OS/RTE의 핵심 행은 수동 요약을 유지하고 나머지 행은 기계 번역 보조로 채웠습니다.
> HWTestManager의 `Requirements_KO`는 핵심 요구사항 요약입니다.
> 정확한 규범 해석은 항상 원문 PDF와 대조하세요.

---

## 4. 문서 구성 원칙

| 폴더 | 성격 | 활용 |
|---|---|---|
| `01_Concept` | EXP/TR 개념 가이드 | 전체 그림, 용어, 왜 이렇게 동작하는가 |
| `02_Requirements` | SRS 요구사항 | 무엇을 보장해야 하는가 |
| `03_*_Spec` | SWS 구현 스펙 | 어떻게 구현/설정하는가 (API, state, config) |
| `04_Related_Modules` | 관련 모듈 링크 | 모듈 간 인터페이스와 읽을 챕터 |
| `05_Notes` | 노트 템플릿 | 주제별 복사해서 사용 |
| `06_Diagrams` | Mermaid | 상태도/시퀀스 직접 그리기 |
| `99_Cheatsheet` | 요약 | API/설정/용어/셀프테스트 |

---

## 5. 모듈 간 연결 지도

```text
BswM ── mode request/arbitration ──▶ EcuM / ComM / WdgM / RTE
EcuM ── StartOS/ShutdownOS ────────▶ OS
EcuM ── Rte_Start/SchM_Init ───────▶ RTE
EcuM ── HTMSS_Init/StartTest ──────▶ HWTestManager
BswM ── HWTEST_OFF/RESET target ───▶ EcuM ──▶ HWTestManager
RTE  ── ActivateTask/Event/Alarm ──▶ OS
RTE  ── IocSend/IocReceive ────────▶ OS(IOC)
WdgM ── checkpoint/timestamp ──────▶ OS
HWTestManager ── Mcu_GetResetReason ▶ Mcu
```

> Mode Management(BswM/EcuM/ComM/WdgM)을 먼저 익히고, OS/RTE로 실행 기반을 잡은 뒤,
> HWTestManager로 safety service 통합을 마무리하는 흐름을 권장합니다.

---

## 6. 참고

- 각 `03_*_Spec`에는 원본 SWS PDF와 `*_Summary.xlsx`가 함께 있습니다.
- Summary Excel의 `Requirements`는 SWS PDF의 `[SWS_...]` 정의를 자동 추출한 것입니다.
  섹션/페이지 매핑은 근사값이므로 정확한 위치는 원문 PDF로 확인하세요.
- `Requirements_KO`는 요구사항 전체의 한국어 스터디 번역입니다. 핵심 행은 수동 검수했고, 나머지 행은 기계 번역 보조이므로 정확한 규범 해석은 원문 PDF와 대조하세요.
- `STUDY.7z`는 이전 구조의 백업 아카이브입니다.
