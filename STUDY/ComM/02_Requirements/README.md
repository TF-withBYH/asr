# 02_Requirements — ComM 요구사항 (SRS 4.3)

> 원본: [`AUTOSAR_SRS_ModeManagement.pdf`](AUTOSAR_SRS_ModeManagement.pdf)
> 요구사항/설정 Excel: [`../03_ComM_Spec/AUTOSAR_SWS_COMManager_Summary.xlsx`](../03_ComM_Spec/AUTOSAR_SWS_COMManager_Summary.xlsx)
> 읽을 범위: **4.3 Communication Manager (p46~58)**
> 추적성: 5 Requirements Tracing (p70~73)

---

## 1. SRS 4.3 구조

| 절 | 페이지 | 내용 | 읽는 포인트 |
|---|---|---|---|
| 4.3.1 Functional Overview | p46 | ComM의 역할 개요 | user/channel/PNC 개념 |
| 4.3.2.1 Normal Operation | p46~55 | 정상 동작 요구 | 중재, PNC, channel, mode 조회 |
| 4.3.2.2 Configuration | p55~58 | 설정 요구 | user-channel 매핑, PNC, Nm |

---

## 2. 핵심 요구사항 ID (ComM)

### 2.1 Normal Operation (p46~55)

| ID | 한 줄 요약 | SWS에서 확인할 곳 |
|---|---|---|
| `SRS_ModeMgm_09078` | ComM은 통신 모드를 관리해야 한다 | 7.2 Channel state machine |
| `SRS_ModeMgm_09246` | User 요청을 중재해야 한다 | 7.2, `ComM_GetMaxComMode` |
| `SRS_ModeMgm_09247` | PNC별 독립 상태 머신 | 7.1.3 |
| `SRS_ModeMgm_09248` | internal/external request 구분 | 7.1.2, 7.2.2 |
| `SRS_ModeMgm_00049` | Nm에 network request를 해야 한다 | 7.2.4.1, 7.5 |
| `SRS_ModeMgm_09080` | 각 physical channel은 BusSM이 제어 | 7.4, 7.2 |
| `SRS_ModeMgm_09081` | 현재/요청 mode 조회 API | 8.3.6~8.3.8 |
| `SRS_ModeMgm_09083` | mode limitation 지원 | 7.3.1.2 |
| `SRS_ModeMgm_09084` | requested mode 조회 | 8.3.7 |

### 2.2 Configuration (p55~58)

| ID | 한 줄 요약 | SWS에서 확인할 곳 |
|---|---|---|
| `SRS_ModeMgm_09090` | user와 physical channel의 관계 설정 | `ComMUser`, `ComMUserPerChannel` |
| `SRS_ModeMgm_09133` | physical channel에 Nm 할당 | `ComMChannel`, `ComMNetworkManagement` |
| `SRS_ModeMgm_09132` | Nm interface 할당 | `ComMNetworkManagement` |
| `SRS_ModeMgm_09141` | PNC 설정 | `ComMPnc` |
| `SRS_ModeMgm_09243` | PNC 관련 추가 설정 | `ComMPncComSignal` |
| `SRS_ModeMgm_09244` | 지원 PNC 개수 | `ComMPnc` (최대 56) |
| `SRS_ModeMgm_09245` | partial network enable/disable (post-build) | `ComMPncSupport` |
| `SRS_ModeMgm_09207` | bus-specific 추가 설정 | `ComMChannel` |

---

## 3. 읽는 방법

1. 요구사항을 **"중재" / "상태" / "설정" / "인터페이스"** 4가지로 분류한다.
2. `SRS_ModeMgm_09078`(mode 관리)를 기준으로, 나머지 요구가 어떤 세부를 보완하는지 본다.
3. PNC 요구(09247, 09248, 09141, 09243~45)는 **한 묶음**으로 읽는다.
4. 설정 요구는 SWS Ch10의 컨테이너와 1:1로 매핑한다.
5. "사용자가 요청할 수 있는 mode"와 "ComM 내부 상태"를 구분한다.

---

## 4. 체크 질문

1. ComM의 중재 요구(`09246`)는 "highest wins"를 요구하는가?
2. `09248`의 internal/external request는 각각 무엇인가?
3. PNC 요구가 일반 channel 요구와 다른 점은?
4. mode limitation 요구(`09083`)는 어떤 상황을 위한 것인가?
5. user-channel 매핑이 N:1일 때 `ComM_GetMaxComMode()`는 무엇을 반환해야 하나?
6. Configuration 요구 중 post-build로 가능해야 하는 것은?

---

## 5. 연결 문서

- 개념: [`../01_Concept/README.md`](../01_Concept/README.md)
- 구현 스펙: [`../03_ComM_Spec/README.md`](../03_ComM_Spec/README.md)
- 관련 모듈: [`../04_Related_Modules/README.md`](../04_Related_Modules/README.md)
