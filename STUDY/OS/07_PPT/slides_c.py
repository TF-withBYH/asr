# -*- coding: utf-8 -*-
"""Slides 37-54: Hooks, Scalability, API/Config, Generation, deep notes summary, appendix."""
from pptx.util import Inches, Pt
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE
from ppt_lib import *


def slide_hook_kinds(D):
    s = D.new_slide("05 · Hooks · Scalability · API/Config · Generation", "Hook Functions — 6종 + app-specific 3종",
                    "SWS OS 7.12 (p119~120), 8.7 (p188~190), 10.2.10/16 · Hook_Functions.md",
                    "system hook은 6종(Startup, Shutdown, Error, PreTask, PostTask, Protection)이고, OS-Application-specific hook은 Startup, Shutdown, Error 3종뿐입니다.")
    rows = [
        ["`StartupHook`", "system", "StartOS() 후, 스케줄링 시작 전", "모든 AUTOSAR 코어"],
        ["`ShutdownHook`", "system", "OS 종료 시", "종료 정책/코어별"],
        ["`ErrorHook`", "system", "OS 서비스 오류 시", "오류가 발생한 코어"],
        ["`PreTaskHook`", "system", "Task 실행 시작 직전", "system"],
        ["`PostTaskHook`", "system", "Task 종료 직후", "system (ShutdownOS 시 미호출)"],
        ["`ProtectionHook`", "system", "Protection error / fault 시", "system (OS와 같은 권한)"],
        ["`StartupHook_<App>`", "OS-App", "해당 OS-Application 시작 시", "OS-App이 바인딩된 코어 · OS-App 권한"],
        ["`ShutdownHook_<App>`", "OS-App", "OS 종료 시, 해당 OS-App", "OS-App 바인딩 코어 · OS-App 권한"],
        ["`ErrorHook_<App>`", "OS-App", "해당 OS-App에서 오류 시", "오류가 난 OS-App · OS-App 권한"],
    ]
    D.table(s, 0.65, 1.55, 8.25, 4.7, ["Hook", "구분", "호출 시점", "범위 / 비고"], rows,
            col_widths=[1.95, 0.9, 2.45, 2.95], font_size=9.8, header_size=10.3,
            row_heights=[0.36] + [0.46] * 9)
    D.panel(s, 9.15, 1.55, 3.5, 2.25, fill=PANEL, accent=BLUE)
    D.text(s, 9.38, 1.65, 3.1, 0.28, "설정 위치 (Ch10)", size=11.8, bold=True, color=NAVY)
    D.bullets(s, 9.38, 2.0, 3.15, 1.7, [
        "`OsHooks` (10.2.16): system 6종",
        "`OsApplicationHooks` (10.2.10): app-specific 3종",
        "`OSError…()` macro: global 설정으로 on/off (`SWS_Os_00439`)",
    ], size=9.8, space_after=4)
    D.note(s, 9.15, 3.95, 3.5, 1.45,
           "**app-specific hook은 Startup / Shutdown / Error 3종만 존재** (`SWS_Os_00445`).\n"
           "ProtectionHook / PreTaskHook / PostTaskHook은 system hook만 있다.", kind="info", size=9.8)
    D.note(s, 9.15, 5.55, 3.5, 0.7,
           "SC3/4는 extended status 강제 (`SWS_Os_00327`) — ErrorHook 동작에 필요", kind="warn", size=9.6)
    s.notes_slide.notes_text_frame.text = (
        "OS hook은 system hook 6종과 OS-Application-specific hook 3종이 있습니다. "
        "app-specific hook은 Startup, Shutdown, Error만 존재하고 ProtectionHook, PreTaskHook, PostTaskHook은 system hook만 있습니다. "
        "system hook은 OsHooks, app hook은 OsApplicationHooks에 설정합니다.")


def slide_hook_order(D):
    s = D.new_slide("05 · Hooks · Scalability · API/Config · Generation", "Hook 호출 순서 — Startup · Shutdown · Error",
                    "SWS OS 7.9.4, 7.9.7, 7.12, 9.2~9.5 · Hook_Functions.md §2~4",
                    "StartupHook은 system → app 순서이고, ShutdownHook은 app → system 순서로 방향이 반대입니다. "
                    "ErrorHook은 system → app 순서이며, ProtectionHook은 보호 fault 시 OS 권한으로 호출됩니다.")
    # Startup strip
    strips = [
        ("Startup", BLUE, PALE_BLUE, [
            ("StartOS(AppMode)", "모든 코어"),
            ("1차 동기화", "AppMode 일치 검사"),
            ("StartupHook()", "system · 모든 코어"),
            ("StartupHook_<App>()", "app · 바인딩 코어 · app 권한"),
            ("2차 동기화", "이후 스케줄링 시작"),
        ], 1.55, "OS-App 상태 → ACCESSIBLE (모든 StartupHook 전) · SWS_Os_00500 · 00579 · 00236"),
        ("Shutdown", AMBER, PALE_AMBER, [
            ("ShutdownAllCores()", "또는 종료 요청"),
            ("ShutdownHook_<App>()", "app · 바인딩 코어 · app 권한"),
            ("모든 코어 동기화", "global hook 전"),
            ("ShutdownHook()", "system · 모든 코어"),
            ("interrupt disable", "endless loop (SWS_Os_00425)"),
        ], 3.18, "app → system 순서 (SWS_Os_00237) · app hook은 OS-App 바인딩 코어 (SWS_Os_00586)"),
        ("Error", GREEN, PALE_GREEN, [
            ("OS service 호출", "extended status 오류"),
            ("ErrorHook(Status)", "system hook"),
            ("ErrorHook_<App>(Status)", "app · 오류 OS-App 권한"),
            ("StatusType 반환", "E_OS_xxx → 호출자"),
            ("또는 Asyn API", "반환 없이 global ErrorHook만"),
        ], 4.81, "system → app (SWS_Os_00246) · SWS_Os_00367 · 00816 · 00817"),
    ]
    for label, accent, fill, steps, y, foot in strips:
        D.badge(s, 0.65, y + 0.27, 1.0, 0.32, label, accent, WHITE, size=9.8)
        x = 1.8; bw = 2.0; gap = 0.2
        for i, (t, d) in enumerate(steps):
            hl = i in (2, 3)
            D.panel(s, x, y, bw, 0.86, fill=fill if hl else rgb("F5F8FC"), border=BORDER, accent=accent if hl else None, line_width=0.8)
            D.text(s, x + 0.12, y + 0.09, bw - 0.18, 0.28, t, size=8.9 if len(t) > 20 else 9.3, bold=True, color=NAVY)
            D.text(s, x + 0.12, y + 0.45, bw - 0.18, 0.36, d, size=7.9, color=GRAY, spacing=0.95)
            if i < len(steps) - 1:
                D.arrow(s, x + bw, y + 0.43, x + bw + gap, y + 0.43, color=accent, width=1.4)
            x += bw + gap
        D.text(s, 1.8, y + 0.9, 11.0, 0.24, foot, size=8.6, color=MUTED)
    D.note(s, 0.65, 6.18, 12.0, 0.5,
           "**방향 비교**: Startup = system → app · Error = system → app · **Shutdown = app → system (반대!)** · AppMode 불일치 시 어떤 StartupHook도 호출되지 않고 모든 코어 endless loop (`SWS_Os_00608`)",
           kind="warn", size=10.2)
    s.notes_slide.notes_text_frame.text = (
        "Startup은 system StartupHook 뒤에 app-specific StartupHook이 호출되고 두 번째 동기화 후 스케줄링이 시작됩니다. "
        "Shutdown은 반대로 app ShutdownHook이 바인딩 코어에서 먼저 호출되고, 모든 코어 동기화 후 global ShutdownHook이 모든 코어에서 호출됩니다. "
        "ErrorHook은 system ErrorHook 뒤에 app ErrorHook이 호출됩니다.")


def slide_scalability(D):
    s = D.new_slide("05 · Hooks · Scalability · API/Config · Generation", "Scalability Class 1~4",
                    "SWS OS 7.11 (p116~118), 11.2 · 03_OS_Spec §7.1 · 99_Cheatsheet §6",
                    "Scalability Class는 기능 묶음입니다. SC1은 기본, SC2는 Timing Protection과 global time sync, SC3는 Memory/Service Protection, SC4는 SC2+SC3입니다.")
    rows = [
        ["OSEK OS / Counter / SWFRT / ScheduleTable / StackMonitoring", "O", "O", "O", "O"],
        ["ProtectionHook", "—", "O", "O", "O"],
        ["Timing Protection", "—", "O", "—", "O"],
        ["Global time synchronization", "—", "O", "—", "O"],
        ["Memory Protection", "—", "—", "O", "O"],
        ["OS-Application / Service Protection / TrustedFunction", "—*", "—*", "O", "O"],
    ]
    D.table(s, 0.65, 1.6, 12.0, 3.35, ["기능", "SC1", "SC2", "SC3", "SC4"], rows,
            col_widths=[6.1, 1.15, 1.15, 1.15, 1.15], font_size=11.5, header_size=12,
            aligns=["l", "c", "c", "c", "c"], row_heights=[0.44] + [0.46] * 6)
    D.note(s, 0.65, 5.12, 5.85, 0.95,
           "***Multi-core에서는 SC1/SC2 포함 OS-Application이 항상 필수** (`SWS_Os_00764`). Single-core에서 OS-Application은 SC3/SC4에서만 사용.", kind="info", size=10.2)
    D.note(s, 6.72, 5.12, 5.93, 0.95,
           "**SC3 / SC4는 extended status 강제** (`SWS_Os_00327`) · `OsStatus=STANDARD`이면 일관성 검사 Error (`SWS_Os_00328`). SC1은 standard mode 가능 (`SWS_Os_00763`).",
           kind="warn", size=10.2)
    D.note(s, 0.65, 6.17, 12.0, 0.5,
           "**Alarm Callback은 SC1 전용** (`SWS_Os_00242`) — SC2/SC3/SC4에서 설정하면 일관성 검사 Error (`SWS_Os_00461`). SC2·SC4의 explicit sync API는 ScheduleTable synchronization 기능 제공.",
           kind="info", size=10.2)
    s.notes_slide.notes_text_frame.text = (
        "Scalability Class는 SC1 기본 OSEK+ScheduleTable, SC2는 ProtectionHook+Timing Protection+global time sync, "
        "SC3는 Memory/Service Protection+OS-Application+TrustedFunction, SC4는 SC2+SC3입니다. "
        "SC3/4는 extended status가 강제되고, 멀티코어에서는 SC1/2에서도 OS-Application이 필수입니다.")


def slide_api_map(D):
    s = D.new_slide("05 · Hooks · Scalability · API/Config · Generation", "API 지도 — OSEK 기반 vs AUTOSAR 확장",
                    "SWS OS 7.1.2, Ch8 (p128~193) · OSEK_vs_AUTOSAR_OS.md §2",
                    "SWS OS Ch8은 AUTOSAR 확장 API 중심입니다. ActivateTask, GetResource, SetRelAlarm 같은 OSEK 기본 API는 Ch8에 함수 정의가 없고 OSEK 명세 + SWS_Os_00001 backward compatibility 요구를 따릅니다.")
    D.panel(s, 0.65, 1.55, 5.85, 4.9, fill=PANEL, accent=AMBER)
    D.text(s, 0.88, 1.65, 5.35, 0.3, "OSEK 기반 API (Ch8에 함수 정의 없음)", size=12.8, bold=True, color=NAVY)
    D.bullets(s, 0.88, 2.05, 5.4, 4.25, [
        ("**Task**: `ActivateTask`, `TerminateTask`, `ChainTask`, `Schedule`, `GetTaskID`, `GetTaskState`", 0),
        ("**Event**: `SetEvent`, `ClearEvent`, `GetEvent`, `WaitEvent`", 0),
        ("**Resource**: `GetResource`, `ReleaseResource`", 0),
        ("**Alarm**: `SetRelAlarm`, `SetAbsAlarm`, `CancelAlarm`, `GetAlarm`, `GetAlarmBase`", 0),
        ("**Interrupt**: `DisableAllInterrupts`/`EnableAllInterrupts`, `SuspendAllInterrupts`/`ResumeAllInterrupts`, `SuspendOSInterrupts`/`ResumeOSInterrupts`", 0),
        ("**OS 제어**: `StartOS`, `ShutdownOS`", 0),
        ("정의: OSEK/VDX OS (ISO 17356-3) + `SWS_Os_00001`", 0, {"color": AMBER, "bold": True, "size": 10.5}),
    ], size=10.8, space_after=5)
    D.panel(s, 6.8, 1.55, 5.85, 4.9, fill=PALE_BLUE, accent=BLUE)
    D.text(s, 7.03, 1.65, 5.35, 0.3, "AUTOSAR 확장 API (SWS OS Ch8)", size=12.8, bold=True, color=NAVY)
    D.bullets(s, 7.03, 2.05, 5.4, 4.25, [
        ("**Application/Protection**: `GetApplicationID`, `GetCurrentApplicationID`, `TerminateApplication`, `AllowAccess`, `GetApplicationState`, `CallTrustedFunction`, `Check*`", 0),
        ("**ScheduleTable**: `StartScheduleTableAbs/Rel/Synchron`, `StopScheduleTable`, `NextScheduleTable`, `SyncScheduleTable`, `SetScheduleTableAsync`, `GetScheduleTableStatus`", 0),
        ("**Counter**: `IncrementCounter`, `GetCounterValue`, `GetElapsedValue`", 0),
        ("**Multi-Core**: `GetCoreID`, `StartCore`, `StartNonAutosarCore`, `GetNumberOfActivatedCores`, `ShutdownAllCores`, `ControlIdle`", 0),
        ("**Spinlock**: `GetSpinlock`, `ReleaseSpinlock`, `TryToGetSpinlock`", 0),
        ("**Peripheral / Interrupt source**: `Read/Write/ModifyPeripheralX`, `Enable/DisableInterruptSource`, `ClearPendingInterrupt`", 0),
        ("**비동기 / IOC**: `ActivateTaskAsyn`, `SetEventAsyn`, `Ioc*` (8.5)", 0),
    ], size=10.4, space_after=4)
    D.note(s, 0.65, 6.55, 12.0, 0.32, "호출 문맥/에러 코드는 각 API 정의(SWS OS 8.4)와 Service Protection(7.7.3)을 함께 확인", kind="info", size=9.8)
    s.notes_slide.notes_text_frame.text = (
        "SWS OS Ch8은 AUTOSAR 확장 API 중심입니다. OSEK 기본 API는 Ch8에 함수 정의가 없고 OSEK 명세 정의를 따르며, "
        "SWS_Os_00001이 OSEK API backward compatibility를 요구합니다. 이 구분을 기억하면 API 목록이 정리됩니다.")


def slide_config_map(D):
    s = D.new_slide("05 · Hooks · Scalability · API/Config · Generation", "설정 컨테이너 지도 (SWS OS Ch10)",
                    "SWS OS Ch10 (p202~261) · OS_Entities.md §5 · 03_OS_Spec §9",
                    "OS 설정 컨테이너는 Os 루트 아래 Task/ISR/Resource/Spinlock/Application/시간/통신/hook 설정으로 나뉩니다. 모든 객체는 빌드 타임에 정적으로 정의됩니다.")
    left = [
        ["`Os` / `OsOS`", "모듈 루트 · 전역 설정", "cores, SC, stack monitoring, hooks, status"],
        ["`OsTask`", "Task", "priority, schedule, activation, autostart, event/resource ref, timing"],
        ["`OsIsr`", "ISR", "category, priority, vector, resource ref, timing"],
        ["`OsEvent`", "Event", "event mask"],
        ["`OsResource`", "Resource", "property, linked resource, accessing application"],
        ["`OsSpinlock`", "Spinlock", "successor, accessing application, lock method"],
        ["`OsApplication`", "OS-Application", "trusted, core/partition ref, restart task, hooks, trusted function"],
        ["`OsHooks` / `OsApplicationHooks`", "Hook", "system 6종 / app 3종"],
    ]
    right = [
        ["`OsCounter`", "Counter", "max allowed, min cycle, ticks/base, type (+ `OsDriver`, `OsTimeConstant`)"],
        ["`OsAlarm`", "Alarm", "counter ref, action, autostart (+ `OsAlarmSetEvent` 등)"],
        ["`OsScheduleTable`", "Schedule Table", "duration, repeating, expiry point, sync, autostart"],
        ["`OsPeripheralArea`", "Peripheral", "start/end address, accessing application"],
        ["`OsIoc`", "IOC", "communication, sender/receiver/data properties"],
        ["`OsTaskTimingProtection` / `OsTaskResourceLock`", "Timing", "execution budget, time frame, interrupt lock budget, resource lock budget"],
        ["`OsIsrTimingProtection` / `OsIsrResourceLock`", "Timing(ISR)", "ISR용 execution budget, time frame, lock budgets"],
        ["`Arti*`", "ARTI (draft)", "HW/OS/task class·instance — 디버깅/트레이싱용"],
    ]
    D.table(s, 0.65, 1.55, 6.0, 5.05, ["컨테이너", "연결 entity", "주요 설정"], left,
            col_widths=[1.75, 1.1, 3.15], font_size=9.0, header_size=9.8,
            row_heights=[0.36] + [0.58] * 8)
    D.table(s, 6.78, 1.55, 5.87, 5.05, ["컨테이너", "연결 entity", "주요 설정"], right,
            col_widths=[1.9, 1.0, 2.97], font_size=9.0, header_size=9.8,
            row_heights=[0.36] + [0.58] * 8)
    D.text(s, 0.65, 6.66, 12.0, 0.3, "모든 컨테이너/파라미터는 빌드 타임 정적 설정 · 하위 구조(EP, action, hooks, sync 등)는 상위 컨테이너의 설정-only 자식 컨테이너", size=9.6, color=MUTED)
    s.notes_slide.notes_text_frame.text = (
        "SWS OS Ch10의 컨테이너 지도입니다. Os 루트 아래 OsOS, OsTask, OsIsr, OsResource, OsSpinlock, OsApplication, OsHooks가 있고, "
        "시간 쪽은 OsCounter, OsAlarm, OsScheduleTable, Timing Protection 설정이 있으며, 통신은 OsIoc, 주변장치는 OsPeripheralArea가 있습니다.")


def slide_generation_1(D):
    s = D.new_slide("05 · Hooks · Scalability · API/Config · Generation", "OS Generation ① — 흐름과 일관성 검사",
                    "SWS OS Ch11 (p262~264), 7.9.30~31 · OS_Generation_Consistency.md",
                    "OS generator는 설정을 읽고(11.1) 일관성 검사를 수행한 뒤(11.2) 코드를 생성합니다(11.3). "
                    "일관성 검사에서 Error가 있으면 OS를 생성하지 않으며, Warning은 생성은 진행하지만 위험한 조합을 알려줍니다.")
    # pipeline
    steps = [("OS 설정 파일 (ECUC XML)", "RTE IOC configuration · HW description", BLUE, PALE_BLUE),
             ("11.1 설정 읽기", "SWS_Os_00172", BLUE, PALE_BLUE),
             ("11.2 일관성 검사", "SWS_Os_00173", AMBER, PALE_AMBER),
             ("Error 없음?", "Error 시 생성 중단 (SWS_Os_00179)", AMBER, PALE_AMBER),
             ("11.3 OS 코드 생성", "vector table · wrapper · macro …", GREEN, PALE_GREEN)]
    x = 0.65; bw = 2.22; gap = 0.22
    for i, (t, d, accent, fill) in enumerate(steps):
        D.panel(s, x, 1.55, bw, 0.85, fill=fill, border=BORDER, accent=accent)
        D.text(s, x + 0.14, 1.62, bw - 0.22, 0.3, t, size=10.2, bold=True, color=NAVY)
        D.text(s, x + 0.14, 1.94, bw - 0.22, 0.42, d, size=8.5, color=GRAY)
        if i < len(steps) - 1:
            D.arrow(s, x + bw, 1.98, x + bw + gap, 1.98, color=BLUE, width=1.5)
        x += bw + gap
    # two tables
    err_rows = [
        ["Service Protection 필요한데 `OsStatus != EXTENDED`", "`SWS_Os_00050`"],
        ["SC3/SC4인데 `OsStatus = STANDARD`", "`SWS_Os_00328`"],
        ["SC3/SC4인데 Task/Cat2 ISR/Counter/Alarm/ST가 정확히 하나의 OS-App 소속 아님", "`SWS_Os_00311`"],
        ["SC3/SC4인데 Cat1 ISR이 trusted OS-App 소속 아님", "`SWS_Os_00361`"],
        ["SC3/SC4인데 OS가 쓰는 interrupt source가 OS-App에 할당", "`SWS_Os_00177`"],
        ["SC2/3/4인데 Alarm Callback 설정", "`SWS_Os_00461`"],
        ["Implicit sync인데 duration ≠ MaxAllowedValue + 1", "`SWS_Os_00440`"],
        ["Spinlock cycle · 같은 코어 Spinlock 할당 · OS-App이 없는 코어에 바인딩", "`SWS_Os_00666`~`00667`, `00658`~`00659`"],
    ]
    warn_rows = [
        ["Timing Protection + Cat1 interrupt", "`SWS_Os_00045`"],
        ["Timing Protection + Pre/PostTaskHook", "`SWS_Os_00562`"],
        ["설정 속성이 Scalability Class와 불일치", "`SWS_Os_00320`"],
        ["`OsAlarmIncrementCounter` 순환 chain", "`SWS_Os_00303`"],
    ]
    D.table(s, 0.65, 2.62, 7.3, 4.05, ["Error 항목 (생성 중단)", "근거"], err_rows,
            col_widths=[5.9, 1.4], font_size=8.9, header_size=9.6, row_heights=[0.34] + [0.445] * 8,
            header_fill=RED)
    D.table(s, 8.15, 2.62, 4.5, 2.5, ["Warning 항목", "근거"], warn_rows,
            col_widths=[3.5, 1.0], font_size=8.9, header_size=9.6, row_heights=[0.34] + [0.5] * 4,
            header_fill=AMBER)
    D.note(s, 8.15, 5.25, 4.5, 1.42,
           "그 외 오프라인 검사(7.9.30~31): Alarm↔다른 코어 Counter, Alarm action의 다른 코어 Counter increment, ScheduleTable↔다른 코어 Counter, 존재하지 않는 코어 할당 → Error (`SWS_Os_00663`~`00667`)",
           kind="info", size=9.4)
    s.notes_slide.notes_text_frame.text = (
        "OS generator는 설정을 읽고 일관성 검사를 거쳐 코드를 생성합니다. "
        "Error가 있으면 생성하지 않습니다: service protection과 EXTENDED 불일치, SC3/4에서 STANDARD, OS-App 소속 문제, Alarm Callback 금지, implicit sync duration 조건, spinlock cycle 등이 대표적입니다. "
        "Timing protection과 Cat1/Pre/PostTaskHook 조합은 warning입니다.")


def slide_generation_2(D):
    s = D.new_slide("05 · Hooks · Scalability · API/Config · Generation", "OS Generation ② — 생성 산출물과 통합 체크리스트",
                    "SWS OS 11.3 (p264), 7.10.6 · OS_Generation_Consistency.md §5~6",
                    "생성 단계에서는 벡터 테이블, Cat2 ISR wrapper, tick-시간 변환 macro, MemMap 래핑, IOC 코드 등을 만듭니다. "
                    "통합자는 생성 로그의 warning과 링커/메모리 매핑 일치 여부를 확인해야 합니다.")
    cards = [
        ("Interrupt vector table", "relocatable memory section에 vector table 생성 (`SWS_Os_00336`)", BLUE, PALE_BLUE),
        ("내부 타이머 정보 출력", "OS가 내부적으로 쓰는 timer 정보를 생성 시 출력 (console/list) (`SWS_Os_00370`)", BLUE, PALE_BLUE),
        ("Tick ↔ 시간 변환 macro", "`OS_TICKS2<Unit>_<Counter>(ticks)` — Unit: NS/US/MS/SEC (`SWS_Os_00393`)", GREEN, PALE_GREEN),
        ("MemMap wrapping", "Task/ISR/Hook 선언을 `OS_START_SEC_<sadm>` / `OS_STOP_SEC_<sadm>` + `Os_MemMap.h`로 감쌈 (`SWS_Os_00815`)", PURPLE, PALE_PURPLE),
        ("IOC 코드", "RTE IOC config를 입력으로 `Ioc.h`와 IOC 통신 코드 생성 (7.10.6)", GREEN, PALE_GREEN),
        ("Os.c / Os.h · Cat2 wrapper", "Task body 호출, ISR wrapper, startup/shutdown 등 (구현/도구별)", AMBER, PALE_AMBER),
    ]
    for i, (t, d, accent, fill) in enumerate(cards):
        col = i % 2; row = i // 2
        x = 0.65 + col * 6.1; y = 1.55 + row * 1.08
        D.panel(s, x, y, 5.95, 0.96, fill=fill, border=BORDER, accent=accent)
        D.text(s, x + 0.22, y + 0.08, 5.55, 0.3, t, size=11.3, bold=True, color=NAVY)
        D.text(s, x + 0.22, y + 0.42, 5.55, 0.5, d, size=9.5, color=GRAY)
    D.panel(s, 0.65, 4.9, 12.0, 1.85, fill=PANEL, accent=BLUE)
    D.text(s, 0.88, 4.99, 8.0, 0.3, "통합자 체크리스트", size=12, bold=True, color=NAVY)
    checks_l = ["SC ↔ OsStatus ↔ OS-App 소속/바인딩 일치", "Cat1 ISR은 trusted OS-App 소속 · OS interrupt source 미할당", "Alarm Callback SC1 전용 · Implicit sync duration 조건"]
    checks_r = ["Spinlock successor chain / 같은 코어 할당 없음", "Timing Protection + Cat1 / Pre·PostTaskHook 경고 확인", "생성 로그 timer 정보 · MemMap/링커 스크립트 section 이름 일치"]
    D.bullets(s, 0.88, 5.36, 5.8, 1.3, checks_l, size=10.6, space_after=4)
    D.bullets(s, 6.78, 5.36, 5.75, 1.3, checks_r, size=10.6, space_after=4)
    s.notes_slide.notes_text_frame.text = (
        "생성 산출물은 vector table, 내부 timer 정보, OS_TICKS2 macro, MemMap wrapping, IOC 코드, Os.c/Os.h와 Cat2 wrapper 등입니다. "
        "통합자는 일관성 검사 결과와 생성 로그를 확인하고, 링커 스크립트와 MemMap section 이름이 일치하는지 점검해야 합니다.")


def slide_exclusive_1(D):
    s = D.new_slide("06 · 심화 노트 & 부록", "Exclusive Area ↔ SchM ① — 보호 구간을 OS primitive로",
                    "SWS RTE 4.2.5.5, 6.5.1~6.5.2, 8.9.2.1 · ExclusiveArea_SchM.md",
                    "Exclusive Area는 OS 객체가 아니라 RTE/BSW가 정의하는 보호 구간 추상화입니다. "
                    "SchM은 BSW 모듈용 SchM_Enter/Exit를 RTE Generator가 생성하는 계층이고, 본문이 OS 서비스 호출로 채워집니다.")
    # flow diagram left
    D.panel(s, 0.65, 1.55, 6.05, 4.35, fill=PANEL, border=BORDER)
    D.text(s, 0.88, 1.65, 5.5, 0.3, "BSW 쪽 흐름", size=11.8, bold=True, color=NAVY)
    D.box(s, 0.9, 2.05, 2.65, 0.8, "BSW 개발자\nBswInternalBehavior\nExclusiveArea 선언", fill=PALE_BLUE, border=BLUE, text_color=DEEP_BLUE, size=9.3)
    D.box(s, 3.85, 2.05, 2.6, 0.8, "BSW 코드\nSchM_Enter_<bsnp>_<name>()\nSchM_Exit_<bsnp>_<name>()", fill=PALE_GREEN, border=GREEN, text_color=GREEN, size=9.0)
    D.arrow(s, 3.55, 2.45, 3.85, 2.45, color=BLUE, width=1.6)
    D.box(s, 0.9, 3.25, 2.65, 0.8, "Integrator\nRteExclusiveAreaImplementation\nRteExclusiveAreaImplMechanism", fill=PALE_AMBER, border=AMBER, text_color=rgb("7A4600"), size=8.8)
    D.box(s, 3.85, 3.25, 2.6, 0.8, "RTE Generator (SchM)\nSchM_<bsnp>.c\nEnter/Exit 본문 생성", fill=PALE_PURPLE, border=PURPLE, text_color=PURPLE, size=9.2)
    D.arrow(s, 2.22, 2.85, 2.22, 3.25, color=BLUE, width=1.5)
    D.arrow(s, 3.55, 3.65, 3.85, 3.65, color=AMBER, width=1.6)
    D.box(s, 0.9, 4.55, 5.55, 0.8, "OS 서비스: SuspendAllInterrupts / SuspendOSInterrupts / GetResource / GetSpinlock / (NONE)", fill=WHITE, border=BLUE, text_color=DEEP_BLUE, size=9.5, bold=True)
    D.arrow(s, 5.15, 4.05, 5.15, 4.55, color=PURPLE, width=1.6)
    D.text(s, 0.9, 5.42, 5.55, 0.35, "SWC 쪽: `Rte_Enter_[<re_>]<name>()` / `Rte_Exit_...` (같은 메커니즘 집합)", size=9.5, color=MUTED)
    # right bullets
    D.bullets(s, 6.95, 1.58, 5.7, 4.5, [
        ("**API 이름**: `SchM_Enter_<bsnp>[_<vi>_<ai>]_[<me>_]<name>()` · `<me>_`는 `BswExclusiveAreaPolicy.apiPrinciple = perExecutable`일 때", 0),
        ("**`canEnterExclusiveArea`**: 코드가 `SchM_Enter/Exit`를 명시 호출", 0),
        ("**`runsInsideExclusiveArea`**: RTE가 함수(Entity) 앞뒤에 자동 삽입 — BSW는 `BswSchedulableEntity`만 허용 (`SWS_Rte_07524`), WaitPoint가 있으면 설정 거부 (`SWS_Rte_07005`)", 0),
        ("**같은 Area 재진입 금지** → DET `RTE_E_DET_ILLEGAL_NESTED_EXCLUSIVE_AREA` (`SWS_Rte_07675`)", 0),
        ("**다른 Area 중첩은 LIFO Exit** (`SWS_Rte_07252`, `SWS_Rte_01122`)", 0),
        ("**호출 문맥**: Task / Cat1 ISR / Cat2 ISR 모두 가능 (`SWS_Rte_07579`) · OS 초기화 후~SchM 초기화 전에도 호출 가능 (`SWS_Rte_07578`)", 0),
        ("**대기 불가**: Exclusive Area 안에서 blocking API → `RTE_E_IN_EXCLUSIVE_AREA` (`SWS_Rte_02739`)", 0),
    ], size=11.1, space_after=5)
    D.note(s, 0.65, 6.05, 12.0, 0.62,
           "**SchM은 별도 스케줄러가 아니다**: RTE Generator가 RTE와 함께 생성하는 BSW 통합 계층이며, OS만 사용한다(자체 task/stack 없음). "
           "Job: BSW main function 스케줄링 · BSW 간 통신 wrapper · exclusive area(`SchM_Enter/Exit`) · per-instance data(`SchM_CData`/`SchM_Pim`).", kind="info", size=10)
    s.notes_slide.notes_text_frame.text = (
        "Exclusive Area는 RTE/BSW가 정의하는 보호 구간 추상화입니다. BSW 개발자는 Exclusive Area를 선언하고 SchM_Enter/Exit를 호출하며, "
        "integrator가 RteExclusiveAreaImplMechanism을 선택하면 RTE Generator가 그 본문을 OS 서비스 호출로 생성합니다. "
        "SchM은 별도 스케줄러가 아니라 RTE Generator가 함께 만드는 BSW 통합 계층입니다.")


def slide_exclusive_2(D):
    s = D.new_slide("06 · 심화 노트 & 부록", "Exclusive Area ↔ SchM ② — 메커니즘 5종과 제약",
                    "SWS RTE 4.2.5.5 (p161~165) · ExclusiveArea_SchM.md §2, §4~5",
                    "RteExclusiveAreaImplMechanism 값에 따라 Exclusive Area가 OS의 어떤 동작으로 구현되는지가 결정됩니다. "
                    "ALL_INTERRUPT_BLOCKING, OS_INTERRUPT_BLOCKING, OS_RESOURCE, OS_SPINLOCK, NONE이 있습니다.")
    rows = [
        ["`ALL_INTERRUPT_BLOCKING`", "`SuspendAllInterrupts` / `ResumeAllInterrupts`", "같은 코어 모든 인터럽트(Cat1 포함) 차단 · 짧은 구간 · Cat1 문맥 OK · 타이밍 보호 타이머까지 차단 가능", "`SWS_Rte_03504`"],
        ["`OS_INTERRUPT_BLOCKING`", "`SuspendOSInterrupts` / `ResumeOSInterrupts`", "Cat2 ISR만 차단 · Cat1 ISR은 보호 못 함", "`SWS_Rte_05164`"],
        ["`OS_RESOURCE`", "`GetResource` / `ReleaseResource`", "PCP · 같은 코어 Task/Cat2 ISR · Cat1 불가 · System ceiling·LIFO 규칙 따름", "`SWS_Rte_03595`"],
        ["`OS_SPINLOCK`", "`GetSpinlock` / `ReleaseSpinlock`", "코어 간 busy-wait · 같은 코어 할당 오류 · successor 순서/`E_OS_SPINLOCK` 제약", "`SWS_Rte_08419`"],
        ["`NONE`", "빈 구현 (함수/매크로)", "동시 접근 가능성이 없을 때만 (같은 Task 내 직렬 실행 등)", "`SWS_Rte_03999`"],
    ]
    D.table(s, 0.65, 1.55, 12.0, 4.35, ["Mechanism (RteExclusiveAreaImplMechanism)", "OS 동작", "보호 범위 / 제약", "근거"], rows,
            col_widths=[2.45, 2.2, 6.15, 1.2], font_size=9.7, header_size=9.4,
            row_heights=[0.42, 0.75, 0.6, 0.65, 0.65, 0.6])
    D.note(s, 0.65, 6.08, 5.2, 0.62,
           "설정: `RteExclusiveAreaImplementation`의 `RteExclusiveAreaImplMechanism` + OS_RESOURCE/SPINLOCK이면 `OsResource`/`OsSpinlock` 참조",
           kind="info", size=9.6)
    D.note(s, 6.05, 6.08, 6.6, 0.62,
           "선택 가이드: 같은 코어 장시간 → OS_RESOURCE · Cat1 공유/초단기 → ALL_INTERRUPT_BLOCKING · Cat2만 → OS_INTERRUPT_BLOCKING · 코어 간 → OS_SPINLOCK · 경합 없음 → NONE",
           kind="ok", size=9.6)
    s.notes_slide.notes_text_frame.text = (
        "RteExclusiveAreaImplMechanism 값별로 OS 동작이 결정됩니다. "
        "ALL_INTERRUPT_BLOCKING은 SuspendAllInterrupts/ResumeAllInterrupts, OS_INTERRUPT_BLOCKING은 SuspendOSInterrupts, OS_RESOURCE는 GetResource/ReleaseResource, "
        "OS_SPINLOCK은 GetSpinlock/ReleaseSpinlock, NONE은 빈 구현입니다.")


def slide_pcp(D):
    s = D.new_slide("06 · 심화 노트 & 부록", "Resource & Priority Ceiling Protocol",
                    "SWS OS 7.1, 7.7.2, 7.9.22 · Resource_PriorityCeiling.md · Core_and_Partition.md §3.5",
                    "Resource는 같은 코어 Task/Cat2 ISR 간 mutual exclusion을 Priority Ceiling Protocol로 보장합니다. "
                    "ceiling만큼만 우선순위가 올라가므로 관련 없는 더 높은 우선순위는 계속 실행될 수 있습니다.")
    D.panel(s, 0.65, 1.55, 6.4, 4.7, fill=PANEL, accent=BLUE)
    D.text(s, 0.88, 1.65, 5.9, 0.3, "PCP 동작 예 — R ceiling = 3", size=12.5, bold=True, color=NAVY)
    # lane diagram
    lanes = [("High  prio 4", 2.25, PALE_BLUE, BLUE), ("R ceiling 3", 3.05, PALE_AMBER, AMBER), ("Med  prio 2", 3.85, PALE_GREEN, GREEN), ("Low  prio 1", 4.65, rgb("EEF2F7"), MUTED)]
    for name, y, fill, col in lanes:
        D.text(s, 0.88, y + 0.02, 1.25, 0.28, name, size=8.8, bold=True, color=col if col != MUTED else GRAY)
        D.arrow(s, 2.2, y + 0.16, 6.85, y + 0.16, color=BORDER, width=0.8, head=False)
    # blocks
    D.box(s, 2.25, 4.55, 1.5, 0.42, "Low 실행", fill=rgb("E2E8F0"), border=MUTED, text_color=GRAY, size=8.8)
    D.box(s, 3.75, 3.75, 1.0, 0.42, "Med READY\n(선점 못 함)", fill=PALE_GREEN, border=GREEN, text_color=GREEN, size=7.6)
    D.box(s, 3.75, 2.15, 1.25, 0.42, "High 실행", fill=PALE_BLUE, border=BLUE, text_color=DEEP_BLUE, size=8.8)
    D.box(s, 4.75, 4.55, 1.25, 0.42, "Low 재개", fill=rgb("E2E8F0"), border=MUTED, text_color=GRAY, size=8.8)
    D.box(s, 6.0, 3.75, 0.85, 0.42, "Med 실행", fill=PALE_GREEN, border=GREEN, text_color=GREEN, size=8.2)
    D.text(s, 2.25, 5.2, 1.55, 0.3, "GetResource(R)\n→ 우선순위 1→3", size=8.3, color=AMBER, bold=True)
    D.text(s, 4.75, 5.2, 1.55, 0.3, "Release(R)\n→ 3→1 복원", size=8.3, color=AMBER, bold=True)
    D.arrow(s, 3.75, 2.35, 3.75, 2.35, color=AMBER, width=1.0, head=False)
    D.text(s, 2.25, 5.65, 4.8, 0.5, "High(4)는 ceiling(3)보다 높으므로 선점 가능 · Med(2)는 ceiling 3에 막혀 Low가 자원을 놓을 때까지 대기", size=8.8, color=GRAY)
    # right bullets
    D.bullets(s, 7.25, 1.58, 5.4, 4.6, [
        ("**Ceiling priority** = 그 Resource에 접근 권한이 있는 Task/Cat2 ISR 중 **가장 높은 우선순위**", 0),
        ("**System ceiling** = 현재 점유 중인 모든 Resource ceiling의 최댓값", 0),
        ("Task는 **자기 우선순위 > system ceiling**일 때만 `GetResource()` 가능", 0),
        ("점유 성공 시 우선순위를 ceiling까지 상승, `ReleaseResource()` 시 이전 우선순위로 복원", 0),
        ("**Resource는 OS-App 소유 아님** — `OsResourceAccessingApplication`으로 접근 권한 부여 · `STANDARD`/`LINKED`/`INTERNAL`", 0),
        ("**LIFO strict** — 순서 위반 시 `ReleaseResource()`가 `E_OS_NOFUNC` (`SWS_Os_00801`) · 미보유 해제도 `E_OS_NOFUNC`", 0),
        ("인터럽트 금지 상태에서 `GetResource()` 호출 → 무시 + `E_OS_DISABLEDINT` (`SWS_Os_00093`)", 0),
        ("**Lock Budget** 초과 → `ProtectionHook(E_OS_PROTECTION_LOCKED)` (`SWS_Os_00033`) · **Multi-core에서는 사용 불가** → Spinlock", 0),
    ], size=10.8, space_after=5)
    D.note(s, 0.65, 6.38, 12.0, 0.42,
           "`RES_SCHEDULER`: OSEK 시스템 Resource — AUTOSAR OS에서는 `OsUseResScheduler` 설정/마이그레이션 지침(12.7)과 함께 검토. "
           "ExclusiveArea `OS_RESOURCE`는 이 Resource 메커니즘으로 매핑된다.", kind="info", size=10)
    s.notes_slide.notes_text_frame.text = (
        "Priority Ceiling Protocol에서는 Resource를 점유한 Task의 우선순위가 ceiling까지 올라갑니다. "
        "예를 들어 ceiling이 3이면 prio 2 Task는 실행될 수 없지만 prio 4 Task는 자유롭게 선점합니다. "
        "Task는 자기 우선순위가 system ceiling보다 높을 때만 GetResource할 수 있고, 해제는 반드시 LIFO 순서여야 합니다.")


def slide_osal_rte(D):
    s = D.new_slide("06 · 심화 노트 & 부록", "OSAL & OS ↔ RTE 상호작용",
                    "SWS OS 4.3~4.4 (p20~21), 7.10.6 · SWS RTE 4.1.8/4.2.2/4.2.4/4.6.1 · OSAL_RTE_Interaction.md",
                    "OSAL은 AUTOSAR OS가 아닌 OS 위에서도 AUTOSAR SWC/BSW를 실행할 수 있게 하는 이식성 계층이며 인터페이스는 AUTOSAR OS API와 동일합니다. "
                    "AUTOSAR OS 환경에서는 RTE가 SWC를 대신해 OS 서비스를 호출합니다.")
    D.panel(s, 0.65, 1.55, 4.75, 2.35, fill=PALE_BLUE, border=BORDER, accent=BLUE)
    D.text(s, 0.88, 1.65, 4.3, 0.3, "OSAL (SWS OS 4.4)", size=13, bold=True, color=NAVY)
    D.bullets(s, 0.88, 2.02, 4.35, 1.8, [
        "AUTOSAR OS가 아닌 OS를 쓰는 시스템에서 SWC/BSW 실행 플랫폼 제공",
        "OSAL 인터페이스 = AUTOSAR OS가 정의한 인터페이스와 **정확히 동일**",
        "새 OS 서비스가 아니라 **이식성 계층** — API 의미는 그대로",
        "요구사항 ID 없이 배경/제약으로 설명(4.4)",
    ], size=10.2, space_after=4)
    D.panel(s, 0.65, 4.05, 4.75, 2.15, fill=PANEL, accent=GREEN)
    D.text(s, 0.88, 4.15, 4.3, 0.3, "SWS OS 4.3 — RTE와의 관계", size=12, bold=True, color=NAVY)
    D.bullets(s, 0.88, 4.5, 4.35, 1.6, [
        "AUTOSAR 시스템 설정이 SWC Runnable을 OS Task(1개 이상)에 매핑",
        "같은 Task에 매핑된 runnable은 같은 Task 문맥(우선순위/상태) 공유",
        "SWC는 OS API 직접 호출 금지 — `Rte_*` API만 사용",
        "RTE가 Task body/이벤트 처리 코드를 생성하고 OS 서비스를 호출",
    ], size=9.9, space_after=3)
    # right mapping table
    D.table(s, 5.62, 1.55, 7.03, 4.65,
            ["Actor", "담당", "OS 접점"],
            [["SWC", "`Rte_*` API만 호출", "OS API 직접 호출 금지"],
             ["RTE Generator", "RTE 코드·Task body·SchM 생성", "ActivateTask, SetEvent, Alarm, ScheduleTable API, Resource/Spinlock, IOC 호출 코드 생성"],
             ["SchM (BSW Scheduler)", "BSW용 스케줄링/통합 계층", "SchM_Enter/Exit 본문 → OS 서비스 · `SchM_Init/Start/StartTiming/Deinit`"],
             ["BSW module", "SchM API / OS 서비스 사용", "`Os.h`, `SchM_<bsnp>.h`, `Ioc.h`"],
             ["OS Generator", "OS 코드·vector table·wrapper·IOC 코드", "RTE IOC config를 입력으로 `Ioc.h`/IOC 코드 생성"],
             ["OS", "스케줄링·보호·동기화·통신 primitive", "Task/ISR/Event/Alarm/ScheduleTable/Resource/Spinlock/IOC"]],
            col_widths=[1.55, 2.1, 3.38], font_size=8.9, header_size=9.8, row_heights=[0.34] + [0.71] * 6)
    D.note(s, 0.65, 6.35, 12.0, 0.45,
           "핵심 제약: SWC Runnable은 interrupt context에서 실행되지 않음 (ISR → RTE callback → ActivateTask/SetEvent) · Cat1 ISR은 RTE 접근 불가 · lifecycle `SchM_Init → Rte_Start → Rte_Stop → SchM_Deinit`",
           kind="info", size=9.9)
    s.notes_slide.notes_text_frame.text = (
        "OSAL은 AUTOSAR OS가 아닌 OS 위에서 AUTOSAR 소프트웨어를 실행하기 위한 abstraction layer이고, 인터페이스는 AUTOSAR OS와 동일합니다. "
        "AUTOSAR OS 환경에서는 RTE가 SWC 대신 OS 서비스를 호출하고, SWC는 OS API를 직접 호출하지 않습니다. "
        "RTE generator, OS generator, SchM의 역할 분담을 표로 정리했습니다.")


def slide_osek_summary(D):
    s = D.new_slide("06 · 심화 노트 & 부록", "OSEK OS ↔ AUTOSAR OS — 제한 · 확장 · 마이그레이션",
                    "SWS OS 7.1.2 (p36~39), 12.6~12.7 (p269~270) · OSEK_vs_AUTOSAR_OS.md",
                    "AUTOSAR OS는 OSEK OS API와 backward compatible이면서 확장을 추가하고 일부 OSEK 동작을 제한합니다. "
                    "OIL에서 AUTOSAR XML로의 마이그레이션과 RES_SCHEDULER 마이그레이션 지침이 별도로 제공됩니다.")
    D.panel(s, 0.65, 1.55, 3.9, 4.75, fill=PALE_AMBER, border=BORDER, accent=AMBER)
    D.text(s, 0.88, 1.66, 3.45, 0.3, "제한 · 명확화 (7.1.2.1~2)", size=12.3, bold=True, color=NAVY)
    D.bullets(s, 0.88, 2.05, 3.5, 4.1, [
        "Alarm Callback은 **SC1 전용** (`SWS_Os_00242`)",
        "`SetRelAlarm` increment=0 → `E_OS_VALUE` (`SWS_Os_00304`)",
        "첫 `StartOS()`는 반환하지 않음 (`SWS_Os_00424`)",
        "`ShutdownOS()` → ShutdownHook 반환 후 interrupt disable + endless loop (`SWS_Os_00425`)",
        "StartOS 전/ShutdownOS 후에도 interrupt 서비스 제공 (`SWS_Os_00299`)",
        "OSEK undefined behaviour를 명시적으로 규정",
        "`OsUseResScheduler`/RES_SCHEDULER 처리",
    ], size=10.3, space_after=4)
    D.panel(s, 4.72, 1.55, 3.9, 4.75, fill=PALE_GREEN, border=BORDER, accent=GREEN)
    D.text(s, 4.95, 1.66, 3.45, 0.3, "확장 (7.1.2.3 이후)", size=12.3, bold=True, color=NAVY)
    D.bullets(s, 4.95, 2.05, 3.5, 4.1, [
        "Schedule Table + Implicit/Explicit Sync",
        "OS-Application & Protection 3종",
        "TrustedFunction (`CallTrustedFunction`)",
        "Multi-Core (StartCore, ShutdownAllCores, Spinlock)",
        "IOC (Inter OS-Application Communicator)",
        "Stack Monitoring, SWFRT",
        "Peripheral / Interrupt source API",
        "`ActivateTaskAsyn`, `SetEventAsyn`, ControlIdle",
        "app-specific Startup/Shutdown/Error hook",
    ], size=10.3, space_after=4)
    D.panel(s, 8.79, 1.55, 3.86, 4.75, fill=PALE_BLUE, border=BORDER, accent=BLUE)
    D.text(s, 9.02, 1.66, 3.4, 0.3, "마이그레이션 (12.6~12.7)", size=12.3, bold=True, color=NAVY)
    D.bullets(s, 9.02, 2.05, 3.45, 4.1, [
        "**12.6 OIL → XML**: OSEK OIL 설정 파일을 AUTOSAR ECU configuration(ECUC XML)으로 전환",
        "OIL → XML 전환 후 OS generator 입력/일관성 검사/MemMap wrapping이 AUTOSAR 툴체인 기준으로 동작",
        "**12.7 RES_SCHEDULER**: OSEK `RES_SCHEDULER`를 AUTOSAR OS에서 어떻게 다룰지 마이그레이션 지침",
        "RES_SCHEDULER를 그대로 쓰지 말고 SuspendAllInterrupts/Resource/Spinlock 중 무엇으로 대체할지 설계",
        "상세 절차/표는 SWS OS 12.6~12.7 원문 확인",
    ], size=10.3, space_after=5)
    D.note(s, 0.65, 6.42, 12.0, 0.4,
           "“OSEK OS 상위 호환” = API backward compatibility이지 OSEK 동작/설정을 100% 그대로 허용한다는 뜻이 아니다 — 제한과 확장이 함께 있다.",
           kind="warn", size=10.2)
    s.notes_slide.notes_text_frame.text = (
        "OSEK OS와 AUTOSAR OS의 차이를 제한, 확장, 마이그레이션 세 관점에서 정리했습니다. "
        "Alarm Callback은 SC1 전용이고, 첫 StartOS는 반환하지 않으며, ShutdownOS 이후에는 hook 반환 후 인터럽트를 막고 endless loop에 들어갑니다. "
        "확장으로는 ScheduleTable 동기화, Protection, TrustedFunction, Multi-Core, IOC, Stack Monitoring 등이 있고, OIL→XML 및 RES_SCHEDULER 마이그레이션 절이 있습니다.")


def slide_confusing(D):
    s = D.new_slide("06 · 심화 노트 & 부록", "헷갈리는 포인트 Top 10",
                    "99_Cheatsheet §10 · 03_OS_Spec · 전체 심화 노트 요약",
                    "시험/실무에서 자주 헷갈리는 10가지 포인트를 한 장에 모았습니다.")
    items = [
        ("01", "AUTOSAR OS = OSEK OS 상위 호환 + 확장 + 제한", "API backward compatible이지만 동작/설정이 100% 같은 것은 아니다 (Alarm Callback SC1, StartOS/ShutdownHook 등)"),
        ("02", "Cat1 ISR은 보호 대상이 아니다", "Cat2 ISR 종료 시 OS가 재진입해 Task activation 확인 후 dispatch · SWC는 interrupt context에서 실행되지 않음"),
        ("03", "Resource = 같은 코어 PCP · Spinlock = 코어 간 busy-wait", "Spinlock은 같은 코어 Task/ISR에 할당되면 오류 · Resource/Spinlock 모두 OS-App 소유가 아니고 접근 권한만 부여"),
        ("04", "ScheduleTable은 Counter 하나에만 연결", "Implicit sync: Duration = MaxAllowedValue + 1 · start는 Abs만 · Explicit sync: 별도 sync counter · WAITING → sync count"),
        ("05", "Timing Protection ≠ deadline monitoring", "Execution/Time Frame/Lock Budget의 상한 강제 · Cat1 ISR 미적용 · non-trusted는 의무"),
        ("06", "OS-Application = Partition의 OS 표현", "Multi-core에서는 SC1/2 포함 필수 · 하나의 코어에만 바인딩 · 상태 ACCESSIBLE/RESTARTING/TERMINATED"),
        ("07", "Trusted라도 보호가 완전히 꺼지는 것은 아니다", "`OsTrustedApplicationWithProtection=TRUE`면 memory protection 대상 · TrustedFunction은 같은 코어만"),
        ("08", "ProtectionHook이 없으면 ShutdownOS", "`PRO_IGNORE`는 ARRIVAL에서만 유효 · `PRO_TERMINATEAPPL_RESTART`는 OsRestartTask 없으면 ShutdownOS"),
        ("09", "Startup은 system → app, Shutdown은 app → system", "ErrorHook은 system → app · ShutdownAllCores는 app hook → 동기화 → global hook → disable/loop"),
        ("10", "IOC는 OS의 일부 · 다른 OS-App 경계 전용", "Sender/Receiver만 지원(C/S는 RTE 변환) · data vs event semantic · RTE gen → OS gen · non-reentrant"),
    ]
    for i, (num, head, body) in enumerate(items):
        col = i % 2; row = i // 2
        x = 0.65 + col * 6.1; y = 1.55 + row * 1.04
        D.panel(s, x, y, 5.95, 0.94, fill=PANEL if i % 2 == 0 else PALE_BLUE, border=BORDER, accent=BLUE if col == 0 else DEEP_BLUE)
        D.badge(s, x + 0.16, y + 0.14, 0.5, 0.34, num, NAVY, WHITE, size=10.5)
        D.text(s, x + 0.78, y + 0.09, 5.05, 0.3, head, size=11.2, bold=True, color=NAVY)
        D.text(s, x + 0.78, y + 0.42, 5.1, 0.5, body, size=8.9, color=GRAY, spacing=0.98)
    s.notes_slide.notes_text_frame.text = (
        "핵심 암기 포인트 10가지입니다. 특히 ProtectionHook이 없을 때 ShutdownOS, PRO_IGNORE는 ARRIVAL만, Shutdown 순서는 app→system(Startup은 반대), "
        "IOC는 OS 일부이면서 다른 OS-App 경계 전용이라는 점을 기억하면 됩니다.")


def slide_questions(D):
    s = D.new_slide("06 · 심화 노트 & 부록", "핵심 체크 질문 12선",
                    "99_Cheatsheet §11 · 심화 노트 체크 질문 종합",
                    "덱을 덮고 답해 보는 복습용 질문입니다. 정답은 발표자 노트에 요약했습니다.")
    qs = [
        "Basic Task와 Extended Task의 차이는?",
        "Cat1 ISR과 Cat2 ISR의 차이 4가지는?",
        "Schedule Table의 expiry point / offset / duration / final delay는?",
        "Implicit sync와 Explicit sync의 차이와 duration 조건은?",
        "OS-Application 상태 3가지와 허용되는 전이는?",
        "Timing Protection 3요소와 각 위반 status는?",
        "ErrorHook과 ProtectionHook의 차이는?",
        "ProtectionHook 반환값 5가지와 허용 조건은?",
        "SC1~SC4 기능 차이와 SC3/SC4의 extended status 요구는?",
        "Cross-core 가능 API 3개와 불가능 API 3개는?",
        "Exclusive Area 구현 메커니즘 5종과 OS 서비스 매핑은?",
        "Trusted OS-App과 Non-trusted OS-App의 차이 4가지는?",
    ]
    for i, q in enumerate(qs):
        col = i % 3; row = i // 3
        x = 0.65 + col * 4.1; y = 1.55 + row * 0.92
        D.panel(s, x, y, 3.95, 0.82, fill=PANEL, border=BORDER, accent=BLUE if col == 0 else (PURPLE if col == 1 else GREEN))
        D.badge(s, x + 0.14, y + 0.23, 0.46, 0.36, f"Q{i+1}", DEEP_BLUE if col == 0 else (PURPLE if col == 1 else GREEN), WHITE, size=9.2)
        D.text(s, x + 0.68, y + 0.08, 3.18, 0.66, q, size=10.6, bold=True, color=NAVY, anchor=MSO_ANCHOR.MIDDLE)
    D.note(s, 0.65, 5.42, 12.0, 1.05,
           "정답은 각 심화 노트의 체크 질문/발표자 노트와 치트시트 §11 self-test 참고.\n"
           "답변이 막히는 질문이 있으면 해당 슬라이드(예: Q1→Task, Q3→ScheduleTable, Q6→Timing Protection, Q8→ProtectionHook, Q11→Exclusive Area)로 돌아가 복습.",
           kind="info", size=10.8)
    s.notes_slide.notes_text_frame.text = (
        "체크 질문 정답 요약: "
        "Q1 Basic은 block/event 불가, Extended는 WaitEvent 가능. "
        "Q2 Cat1 OS bypass/보호 불가/낮은 latency, Cat2 OS wrapper/보호 대상/OS 지원·이식성. "
        "Q3 EP=action 시점, offset=시작 기준 tick, duration=modulus, final delay=마지막 EP~logical end. "
        "Q4 Implicit=drive counter 자체가 sync source·duration=max+1·Abs만, Explicit=별도 sync counter·duration=sync counter modulus·StartSynchron→WAITING→SyncScheduleTable. "
        "Q5 ACCESSIBLE↔RESTARTING→ACCESSIBLE, ACCESSIBLE→TERMINATED, RESTARTING→TERMINATED. "
        "Q6 Execution Budget→E_OS_PROTECTION_TIME, Time Frame→ARRIVAL, Lock Budget→LOCKED. "
        "Q7 ErrorHook=서비스 오류 통지 void, ProtectionHook=보호 fault 복구 정책 반환, OS 권한. "
        "Q8 PRO_IGNORE(ARRIVAL만), PRO_TERMINATETASKISR, PRO_TERMINATEAPPL, PRO_TERMINATEAPPL_RESTART(OsRestartTask 필요), PRO_SHUTDOWN. "
        "Q9 SC1 기본, SC2 +Timing+global sync, SC3 +Memory/Service/OS-App/TrustedFunction, SC4=SC2+SC3; SC3/4 extended 필수. "
        "Q10 가능: ActivateTask/ChainTask/SetEvent/Alarm·ScheduleTable 조작/TerminateApplication, 불가: Counter 조작/CallTrustedFunction/Resource·interrupt 제어. "
        "Q11 ALL_INTERRUPT_BLOCKING→SuspendAll, OS_INTERRUPT_BLOCKING→SuspendOS, OS_RESOURCE→GetResource, OS_SPINLOCK→GetSpinlock, NONE→빈 구현. "
        "Q12 privileged/non-privileged, memory protection, timing protection 의무/선택, 서비스 제한(ShutdownOS 무시 등), TrustedFunction 제공 여부.")


def slide_glossary(D):
    s = D.new_slide("부록", "부록 A — 용어집",
                    "SWS OS 2 Glossary, 7.x · OS_Entities.md · 99_Cheatsheet §1",
                    "핵심 용어를 한 장에 정리했습니다.")
    left = [
        ["Task", "실행 단위. Basic(block 불가) / Extended(WaitEvent 가능)"],
        ["ISR Cat1", "OS bypass. enable/disable all interrupts만 가능. trusted OS-App 소속"],
        ["ISR Cat2", "OS wrapper. 대부분의 OS call 가능. 보호 대상"],
        ["Event", "Extended Task의 대기/해제 동기화. Task에 귀속"],
        ["Resource", "같은 코어 Task/Cat2 ISR 간 mutual exclusion (PCP)"],
        ["Spinlock", "코어 간 mutual exclusion (busy-wait)"],
        ["Counter", "시간 기준 tick source. Hardware/Software"],
        ["Alarm", "Counter 만료 시 action(activate/event/callback/increment)"],
        ["ScheduleTable", "정적 expiry point 집합. Counter 하나에 연결"],
        ["Expiry Point", "offset + task activation + event setting 시점"],
    ]
    right = [
        ["OS-Application", "OS 객체 묶음 · fault containment 단위 · Partition의 OS 표현"],
        ["Partition (EcucPartition)", "ECU 설정 관점의 기능/격리 단위. OsApplication과 1:1"],
        ["TrustedFunction", "trusted OS-App이 제공하는 서비스. CallTrustedFunction으로 호출"],
        ["ProtectionHook", "Protection error 시 OS 같은 권한으로 호출되는 복구 정책 hook"],
        ["ErrorHook", "OS 서비스 오류 시 호출되는 system/app hook"],
        ["Timing Protection", "Execution Budget · Time Frame · Lock Budget 감시"],
        ["Stack Monitoring", "Task/Cat2 ISR stack fault 감지 → E_OS_STACKFAULT"],
        ["IOC", "다른 OS-Application 경계의 Sender/Receiver 통신 (OS의 일부)"],
        ["Scalability Class", "SC1~SC4 기능 묶음 (Protection/Timing/Memory 등)"],
        ["SchM", "BSW Scheduler — RTE Generator가 생성하는 BSW 통합 계층"],
    ]
    D.table(s, 0.65, 1.55, 6.0, 5.15, ["용어", "의미"], left,
            col_widths=[1.55, 4.45], font_size=9.6, header_size=10.2, row_heights=[0.35] + [0.48] * 10)
    D.table(s, 6.78, 1.55, 5.87, 5.15, ["용어", "의미"], right,
            col_widths=[1.65, 4.22], font_size=9.6, header_size=10.2, row_heights=[0.35] + [0.48] * 10)
    s.notes_slide.notes_text_frame.text = "핵심 용어 20개를 정리했습니다. OSAL은 '비-AUTOSAR OS에서도 AUTOSAR OS API와 동일한 인터페이스를 제공하는 이식성 계층'입니다."


def slide_error_codes(D):
    s = D.new_slide("부록", "부록 B — 오류 코드(StatusType) 한눈에",
                    "SWS OS 8.1~8.3 · ServiceProtection_ErrorHandling.md §2",
                    "본문에 등장하는 주요 오류 코드를 정리했습니다. 일부 코드는 extended status에서만 반환됩니다.")
    left = [
        ["`E_OK`", "성공"],
        ["`E_OS_ACCESS`", "접근 권한 없음 / 허용되지 않은 조작"],
        ["`E_OS_CALLEVEL`", "호출 문맥 오류"],
        ["`E_OS_ID`", "잘못된 객체 ID (extended)"],
        ["`E_OS_VALUE`", "파라미터 범위 오류"],
        ["`E_OS_PARAM_POINTER`", "NULL pointer (extended)"],
        ["`E_OS_ILLEGAL_ADDRESS`", "out-param 주소 쓰기 불가"],
        ["`E_OS_NOFUNC`", "해당 동작 수행 불가 (LIFO 위반 등)"],
        ["`E_OS_STATE`", "객체 상태 불일치"],
        ["`E_OS_LIMIT`", "activation/queue 한도 초과"],
        ["`E_OS_RESOURCE`", "Resource 미해제 종료 (ErrorHook)"],
    ]
    right = [
        ["`E_OS_DISABLEDINT`", "인터럽트 금지 상태에서 서비스 호출 / ISR 원복 누락"],
        ["`E_OS_MISSINGEND`", "Task가 TerminateTask/ChainTask 없이 반환"],
        ["`E_OS_CORE`", "cross-core 불가 서비스를 다른 코어 대상에 호출 (extended)"],
        ["`E_OS_SPINLOCK`", "Spinlock 보유 중 금지된 서비스 호출 (extended)"],
        ["`E_OS_SERVICEID`", "정의되지 않은 Trusted Function index (ErrorHook)"],
        ["`E_OS_STACKFAULT`", "Stack Monitoring fault"],
        ["`E_OS_PROTECTION_MEMORY`", "Memory protection 위반"],
        ["`E_OS_PROTECTION_TIME`", "Execution Budget 초과"],
        ["`E_OS_PROTECTION_ARRIVAL`", "Time Frame(최소 도착 간격) 위반"],
        ["`E_OS_PROTECTION_LOCKED`", "Resource/Interrupt Lock Budget 초과"],
        ["`E_OS_PROTECTION_EXCEPTION`", "HW exception (div0, illegal instruction 등)"],
    ]
    D.table(s, 0.65, 1.55, 6.0, 4.62, ["코드", "의미"], left,
            col_widths=[2.35, 3.65], font_size=9.0, header_size=9.8, row_heights=[0.32] + [0.39] * 11)
    D.table(s, 6.78, 1.55, 5.87, 4.62, ["코드", "의미"], right,
            col_widths=[2.45, 3.42], font_size=9.0, header_size=9.8, row_heights=[0.32] + [0.39] * 11)
    D.note(s, 0.65, 6.42, 12.0, 0.42,
           "E_OS_PROTECTION_* / E_OS_STACKFAULT / E_OS_SERVICEID 등은 ProtectionHook·ErrorHook의 인자(status)로 전달되는 경우가 많다 — 서비스 반환값과 구분",
           kind="info", size=9.8)
    s.notes_slide.notes_text_frame.text = (
        "주요 StatusType 코드입니다. E_OS_ACCESS, E_OS_CALLEVEL, E_OS_ID, E_OS_VALUE, E_OS_NOFUNC, E_OS_STATE, E_OS_LIMIT는 자주 나오고, "
        "E_OS_DISABLEDINT, E_OS_MISSINGEND, E_OS_RESOURCE, E_OS_SPINLOCK, E_OS_CORE는 서비스 보호/멀티코어 맥락에서 중요합니다. "
        "E_OS_PROTECTION_* 계열은 ProtectionHook의 status 인자입니다.")


def slide_reference(D):
    s = D.new_slide("부록", "부록 C — 스펙/페이지 지도 & 심화 노트",
                    "STUDY/OS 문서 인덱스 · SWS OS R4.4",
                    "이 덱의 내용이 어느 스펙 절과 로컬 문서에서 왔는지 정리했습니다. 더 깊이 볼 때 참고하세요.")
    D.table(s, 0.65, 1.55, 6.7, 5.15,
            ["주제", "SWS OS / SRS 위치"],
            [["Core OS / Task / ISR / Resource", "SWS 7.1 (p36~39), SRS 4.2 (p12~14)"],
             ["Counter / Alarm / ScheduleTable", "SWS 7.2~7.4 (p39~56), 8.4.9~8.4.19"],
             ["Stack Monitoring / Protection", "SWS 7.5~7.8 (p56~81)"],
             ["OS-Application / TrustedFunction", "SWS 7.6, 7.7.5, 8.4.4, 9.1"],
             ["Multi-Core / Spinlock", "SWS 7.9 (p82~108), 8.4.24~8.4.31"],
             ["IOC", "SWS 7.10 (p108~116), 8.5 (p173~185), 9.6"],
             ["Hook / Scalability / Generation", "SWS 7.11~7.13 (p116~121), 11 (p262~264)"],
             ["API / 설정 컨테이너", "SWS Ch8 (p128~193), Ch10 (p202~261)"],
             ["OSEK 제한 / 마이그레이션", "SWS 7.1.2, 12.6~12.7 (p269~270)"],
             ["Timing / Service Protection", "SWS 7.7.2~7.7.3 (p64~76), 11.2"]],
            col_widths=[2.55, 4.15], font_size=9.2, header_size=9.8, row_heights=[0.34] + [0.475] * 10)
    notes = [
        "ExclusiveArea_SchM.md — OS ↔ SchM Exclusive Area",
        "Resource_PriorityCeiling.md — PCP · Resource · RES_SCHEDULER",
        "TimingProtection.md — Execution/Time Frame/Lock Budget",
        "ServiceProtection_ErrorHandling.md — 5범주 · E_OS_* · Hook",
        "StackMonitoring.md — E_OS_STACKFAULT · MPU 비교",
        "Hook_Functions.md — Hook 순서 · 시퀀스 · 권한",
        "OS_Generation_Consistency.md — Ch11 · 일관성 검사",
        "OSEK_vs_AUTOSAR_OS.md — 제한·확장·마이그레이션",
        "IOC_Detail.md — API · semantic · callback",
        "OSAL_RTE_Interaction.md — OSAL · OS↔RTE 경계",
    ]
    D.panel(s, 7.55, 1.55, 5.1, 5.15, fill=PANEL, accent=BLUE)
    D.text(s, 7.8, 1.65, 4.6, 0.3, "심화 노트 (`STUDY/OS/05_Notes/`)", size=12, bold=True, color=NAVY)
    D.bullets(s, 7.78, 2.05, 4.65, 4.4, notes, size=10.2, space_after=7)
    D.text(s, 0.65, 6.72, 12.0, 0.26, "SWS OS PDF: SWS/OS_RTE/AUTOSAR_SWS_OS.pdf · 요구사항 요약: STUDY/OS/03_OS_Spec/AUTOSAR_SWS_OS_Summary.xlsx", size=8.8, color=MUTED)
    s.notes_slide.notes_text_frame.text = "페이지 지도와 심화 노트 목록입니다. 덱의 각 슬라이드 푸터에도 원문 절과 쪽수를 표기했습니다."


def slide_closing(D):
    prs = D.prs
    s = prs.slides.add_slide(D.blank)
    bg = s.background.fill; bg.solid(); bg.fore_color.rgb = NAVY
    c1 = s.shapes.add_shape(MSO_SHAPE.OVAL, Inches(10.2), Inches(-1.2), Inches(4.4), Inches(4.4))
    c1.fill.solid(); c1.fill.fore_color.rgb = rgb("1D3557"); c1.line.fill.background(); c1.shadow.inherit = False
    c2 = s.shapes.add_shape(MSO_SHAPE.OVAL, Inches(11.7), Inches(4.9), Inches(3.0), Inches(3.0))
    c2.fill.solid(); c2.fill.fore_color.rgb = rgb("274C77"); c2.line.fill.background(); c2.shadow.inherit = False
    D.text(s, 0.9, 1.9, 9.5, 0.4, "AUTOSAR OS STUDY DECK", size=12, bold=True, color=rgb("8FC3F2"))
    D.text(s, 0.9, 2.35, 10.0, 0.9, "감사합니다", size=44, bold=True, color=WHITE)
    D.text(s, 0.9, 3.35, 9.8, 0.5, "질문과 토론을 환영합니다 · Q & A", size=18, color=rgb("C9D8EA"))
    bar = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.9), Inches(4.2), Inches(1.0), Inches(0.06))
    bar.fill.solid(); bar.fill.fore_color.rgb = rgb("5FA8E8"); bar.line.fill.background(); bar.shadow.inherit = False
    D.text(s, 0.9, 4.45, 10.5, 1.2,
           "참고 문서: SWS OS R4.4 · SRS OS · EXP Interrupt Handling Explanation · SWS RTE\n"
           "로컬 정리: STUDY/OS (ROADMAP · 01_Concept · 03_OS_Spec · 04_Related_Modules · 05_Notes · 06_Diagrams · 99_Cheatsheet)",
           size=11, color=rgb("A9C1DB"), spacing=1.35)
    D.text(s, 0.9, 6.8, 9.0, 0.3, "AUTOSAR Classic Platform Release 4.4 기준", size=9.5, color=rgb("7FA1C4"))
    s.notes_slide.notes_text_frame.text = "마무리 슬라이드입니다. 참고 문서와 로컬 정리 폴더를 안내합니다."
