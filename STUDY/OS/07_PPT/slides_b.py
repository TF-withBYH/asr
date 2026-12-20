# -*- coding: utf-8 -*-
"""Slides 19-36: OS-Application & Protection, Multi-Core & IOC."""
from pptx.util import Inches, Pt
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE
from ppt_lib import *


def slide_osapp(D):
    s = D.new_slide("03 · OS-Application & Protection", "OS-Application — fault containment 단위",
                    "SWS OS 7.6 (p57~60), 10.2.9 · Core_and_Partition.md §4 · OS_Entities.md §3",
                    "OS-Application은 Task/ISR/Counter/Alarm/ScheduleTable/훅/TrustedFunction을 묶는 fault containment 단위입니다. "
                    "Partition의 OS 표현이며, ACCESSIBLE / RESTARTING / TERMINATED 세 가지 상태를 가집니다.")
    D.panel(s, 0.65, 1.55, 5.9, 3.3, fill=PANEL, accent=BLUE)
    D.text(s, 0.88, 1.66, 5.4, 0.3, "OS-Application이 담는 것", size=13.5, bold=True, color=NAVY)
    D.bullets(s, 0.88, 2.05, 5.45, 2.65, [
        ("**소속 객체**: Task, ISR, Counter, Alarm, ScheduleTable, TrustedFunction, app-specific hook(Startup/Shutdown/Error)", 0),
        ("**소속되지 않음**: Resource, Spinlock — OS-Application에 소유되지 않고 `Os*AccessingApplication`으로 접근 권한만 부여", 0),
        ("같은 OS-App 객체는 상호 접근 가능. 다른 OS-App 객체는 **설정으로 허용된 경우에만** 접근 (`E_OS_ACCESS`)", 0),
        ("Multi-Core에서는 **SC1/SC2 포함 항상 필수** · Single-Core에서는 SC3/SC4에서만 사용", 0),
        ("**Partition(`EcucPartition`)의 OS 표현** — `OsAppEcucPartitionRef`로 1:1 연결", 0),
    ], size=11.5, space_after=4)
    D.note(s, 0.65, 5.03, 5.9, 0.6,
           "`SWS_Os_00445`: OS-Application = Trusted Functions, Tasks, ISRs, Alarms, Schedule tables, Counters, hooks(startup/error/shutdown)의 설정 가능한 선택", kind="info", size=10)
    # state diagram
    D.panel(s, 6.8, 1.55, 5.85, 4.08, fill=PANEL, border=BORDER)
    D.text(s, 7.03, 1.65, 5.3, 0.3, "상태와 전이", size=13.5, bold=True, color=NAVY)
    D.box(s, 7.3, 2.05, 4.7, 0.55, "APPLICATION_ACCESSIBLE", fill=PALE_BLUE, border=BLUE, text_color=DEEP_BLUE, size=11.5, bold=True)
    D.box(s, 7.3, 3.75, 2.15, 0.55, "APPLICATION_RESTARTING", fill=PALE_AMBER, border=AMBER, text_color=rgb("7A4600"), size=9.6, bold=True)
    D.box(s, 10.15, 3.75, 2.15, 0.55, "APPLICATION_TERMINATED", fill=rgb("EEF2F7"), border=MUTED, text_color=GRAY, size=9.6, bold=True)
    # ACCESSIBLE -> RESTARTING
    D.arrow(s, 7.75, 2.6, 7.75, 3.75, color=AMBER, width=1.7)
    D.text(s, 7.86, 2.66, 1.42, 0.7, "TerminateApplication\n(RESTART)\nPRO_TERMINATEAPPL_RESTART", size=6.8, color=AMBER, align=PP_ALIGN.LEFT, spacing=1.0)
    # RESTARTING -> ACCESSIBLE
    D.arrow(s, 9.35, 3.75, 9.35, 2.6, color=BLUE, width=1.7)
    D.text(s, 9.45, 3.16, 1.15, 0.26, "AllowAccess()", size=7.6, color=DEEP_BLUE, bold=True)
    # ACCESSIBLE -> TERMINATED
    D.arrow(s, 10.75, 2.6, 10.75, 3.75, color=MUTED, width=1.7)
    D.text(s, 10.86, 2.66, 1.7, 0.7, "TerminateApplication\n(NO_RESTART)\nPRO_TERMINATEAPPL", size=6.8, color=GRAY)
    # RESTARTING -> TERMINATED
    D.arrow(s, 9.45, 4.02, 10.15, 4.02, color=MUTED, width=1.7)
    D.text(s, 9.1, 4.34, 1.35, 0.26, "restart 실패/중단", size=7.2, color=MUTED, align=PP_ALIGN.CENTER)
    D.bullets(s, 7.03, 4.72, 5.4, 0.95, [
        "ACCESSIBLE만 다른 OS-App의 접근 허용 (권한 범위)",
        "RESTARTING / TERMINATED 객체 접근 → `E_OS_ACCESS`",
        "StartOS 후 StartupHook 전에 모든 OS-App을 ACCESSIBLE로 설정",
    ], size=9.4, space_after=1)
    D.note(s, 0.65, 5.8, 12.0, 0.75,
           "**상태별 의미**: ACCESSIBLE = 정상 동작 · RESTARTING = restart 진행 중(OsRestartTask 활성화) · TERMINATED = 종료되어 재사용 불가. "
           "종료 시 OS는 소속 Task/ISR 종료, Alarm 취소, ScheduleTable 중지, Cat2 interrupt source 비활성화, 점유 spinlock 해제를 수행한다.", kind="info", size=10.3)
    s.notes_slide.notes_text_frame.text = (
        "OS-Application은 fault containment 단위이자 partition의 OS 표현입니다. "
        "Task/ISR/Counter/Alarm/ScheduleTable/TrustedFunction/app hook이 소속되지만 Resource와 Spinlock은 소속되지 않습니다. "
        "상태는 ACCESSIBLE, RESTARTING, TERMINATED 3가지이고 AllowAccess로 RESTARTING에서 ACCESSIBLE로 돌아옵니다.")


def slide_core_partition(D):
    s = D.new_slide("03 · OS-Application & Protection", "Core ↔ OS-Application ↔ Partition",
                    "SWS OS 7.6, 7.9.3~7.9.5 · Core_and_Partition.md · RTE SWS 4.3.4.4",
                    "OS-Application은 하나의 코어에만 바인딩되는 locatable entity이고, Partition의 OS 표현입니다. "
                    "Partition은 ECU 설정 관점의 기능/격리 단위이며 OsApplication과 1:1로 연결됩니다.")
    # core containers
    for ci, cx in enumerate([0.65, 3.35]):
        D.panel(s, cx, 1.55, 2.55, 3.85, fill=rgb("F1F5F9"), border=BORDER)
        D.badge(s, cx + 0.15, 1.68, 1.2, 0.32, f"Core {ci}", NAVY, WHITE, size=10)
        D.panel(s, cx + 0.15, 2.12, 2.25, 2.35, fill=PALE_BLUE, border=BLUE, accent=BLUE)
        D.text(s, cx + 0.33, 2.22, 2.0, 0.28, "OS-Application", size=10.5, bold=True, color=DEEP_BLUE)
        D.text(s, cx + 0.33, 2.48, 2.0, 0.24, "(= Partition)", size=8.8, color=MUTED)
        D.box(s, cx + 0.32, 2.85, 1.95, 0.48, "Task / ISR\nAlarm / ScheduleTable", fill=WHITE, border=BLUE, text_color=GRAY, size=8.6)
        D.box(s, cx + 0.32, 3.45, 1.95, 0.5, "TrustedFunction\napp-specific hooks", fill=WHITE, border=BLUE, text_color=GRAY, size=8.6)
        D.text(s, cx + 0.15, 4.62, 2.28, 0.6, ["OsApplicationCoreRef", "→ 이 코어에 바인딩"][0], size=8.5, color=MUTED, align=PP_ALIGN.CENTER)
    # partition outer
    D.box(s, 0.65, 5.55, 5.25, 0.55, "EcuC: EcucPartition  ↔  OsAppEcucPartitionRef  ↔  OsApplication", fill=PALE_GREEN, border=GREEN, text_color=GREEN, size=9.8, bold=True)
    D.bullets(s, 6.3, 1.55, 6.35, 5.1, [
        ("**Locatable entity**: OS-Application은 하나의 코어에만 바인딩(`OsApplicationCoreRef`), 같은 OS-App의 모든 Task/ISR은 그 코어에서 실행 (`SWS_Os_00570`, `00571`)", 0),
        ("**Partition의 OS 표현**: Partition(`EcucPartition`)은 ECU 설정(EcuC)의 기능/격리 단위, OS에서는 `OsApplication`으로 구현 — RTE SWS 4.3.4.4", 0),
        ("Multi-Core에서는 **SC1/SC2 포함 OS-Application 필수** (`SWS_Os_00764`), Single-Core에서는 SC3/SC4에서만 사용", 0),
        ("OS-App 경계를 넘는 통신은 **IOC** (같은 코어의 메모리 보호 파티션 경계 포함). 같은 OS-App 내부는 RTE가 직접 처리", 0),
        ("코어별 스케줄 독립 — 같은 우선순위라도 코어 간 실행 순서 보장 없음", 0),
        ("Partition restart 흐름은 ProtectionHook 문맥의 RTE 통지 → `OsRestartTask` → `AllowAccess()` → `Rte_RestartPartition`", 0),
    ], size=11.6, space_after=5)
    D.note(s, 6.3, 6.05, 6.35, 0.5, "체크: Core/Partition/OS-App은 같은 개념이 아니다 — 바인딩/표현/실행 단위가 각각 다르다", kind="info", size=10)
    s.notes_slide.notes_text_frame.text = (
        "Core는 물리/논리 실행 코어, OS-Application은 OS 객체 묶음이자 fault containment 단위, Partition은 ECU 설정 관점의 격리 단위입니다. "
        "OS-Application은 하나의 코어에만 바인딩되고 Partition의 OS 표현입니다.")


def slide_trusted(D):
    s = D.new_slide("03 · OS-Application & Protection", "Trusted vs Non-Trusted OS-Application",
                    "SWS OS 7.6.1~7.6.2, 7.7 · Trusted_NonTrusted.md",
                    "Trusted/Non-trusted는 OS-Application의 integrity level입니다. "
                    "Non-trusted는 non-privileged mode와 MPU 보호로 fault containment 대상이 되고, trusted는 privileged 실행과 다른 OS-App 종료, TrustedFunction 제공이 가능합니다.")
    rows = [
        ["실행 모드", "privileged mode 가능 (HW 지원 시)", "non-privileged mode (HW 지원 시)"],
        ["Memory", "unrestricted. `OsTrustedApplicationWithProtection=TRUE`면 write 제한", "MPU 보호. 다른 OS-App의 data/stack/code write 차단"],
        ["Timing Protection", "선택 적용 가능 (`SWS_Os_00089`)", "모든 Task/Cat2 ISR에 필수 (`SWS_Os_00028`)"],
        ["OS API / Service", "unrestricted. 다른 OS-App 종료 가능", "제한. 자기 OS-App만 종료 가능. `ShutdownOS()` 무시 (`SWS_Os_00054`)"],
        ["Control register", "접근 가능", "접근 불가 (`SWS_Os_00096`)"],
        ["Peripheral", "직접 R/W 가능 (protection 설정 시 예외)", "할당된 peripheral만 `Read/Write/ModifyPeripheralX` API로"],
        ["Fault 처리", "memory fault 없음 가정. fault 시 shutdown 가능성", "fault 격리·복구 대상 (`ProtectionHook`)"],
        ["TrustedFunction", "제공 가능 + 호출 가능", "호출만 가능 (권한 필요)"],
        ["Cat1 ISR 소속", "가능", "불가"],
        ["주요 설정", "`OsTrusted=TRUE`, `OsTrustedApplicationWithProtection`, `OsTrustedApplicationDelayTimingViolationCall`", "`OsTrusted=FALSE`(기본), `OsRestartTask`, `OsApplicationHooks`"],
    ]
    D.table(s, 0.65, 1.55, 12.0, 5.25, ["항목", "Trusted", "Non-Trusted"], rows,
            col_widths=[1.7, 5.0, 5.3], font_size=9.8, header_size=11,
            row_heights=[0.38] + [0.46] * 10)
    D.note(s, 0.65, 6.55, 12.0, 0.36,
           "Trusted = 보호 항상 끄기 아님! `OsTrustedApplicationWithProtection=TRUE`면 trusted도 memory protection 대상 · ProtectionHook은 OS와 같은 권한의 trusted code",
           kind="warn", size=10.2)
    s.notes_slide.notes_text_frame.text = (
        "Trusted OS-Application은 privileged mode에서 실행되고 다른 OS-App을 종료할 수 있으며 TrustedFunction을 제공할 수 있습니다. "
        "Non-trusted는 non-privileged mode에서 실행되고 MPU 보호, 모든 Task/Cat2 ISR에 timing protection이 적용됩니다. "
        "다만 OsTrustedApplicationWithProtection을 켜면 trusted도 보호 대상이 됩니다.")


def slide_trusted_function(D):
    s = D.new_slide("03 · OS-Application & Protection", "TrustedFunction — CallTrustedFunction 흐름",
                    "SWS OS 7.7.5, 7.9.20, 8.4.4, 9.1 · Trusted_NonTrusted.md §3",
                    "TrustedFunction은 trusted OS-Application이 제공하는 서비스로, 다른 OS-App이 CallTrustedFunction으로 호출합니다. "
                    "OS가 제공하는 권한으로 실행되지만 current application은 호출자 OS-App으로 유지됩니다.")
    D.panel(s, 0.65, 1.55, 6.4, 4.75, fill=PANEL, accent=BLUE)
    D.text(s, 0.88, 1.65, 5.9, 0.3, "호출 흐름", size=13, bold=True, color=NAVY)
    flow = [
        ("Caller  Task / Cat2 ISR  (OS-App A)", BLUE, PALE_BLUE),
        ("CallTrustedFunction(FunctionIndex, FunctionParams)", DEEP_BLUE, rgb("E3EFFA")),
        ("OS: FunctionIndex 검사 · 제공 OS-App B의 mode / memory / service protection 설정으로 전환", PURPLE, PALE_PURPLE),
        ("TRUSTED_<name>(FunctionIndex, FunctionParams)", GREEN, PALE_GREEN),
        ("return → Caller  (E_OK, E_OS_SERVICEID)", BLUE, PALE_BLUE),
    ]
    y = 2.1
    for i, (t, accent, fill) in enumerate(flow):
        D.box(s, 0.95, y, 5.8, 0.6, t, fill=fill, border=accent, text_color=NAVY if i != 1 else DEEP_BLUE, size=10.3, bold=(i in (1, 3)))
        if i < len(flow) - 1:
            D.arrow(s, 3.85, y + 0.6, 3.85, y + 0.82, color=MUTED, width=1.6)
        y += 0.82
    D.bullets(s, 7.3, 1.6, 5.35, 4.55, [
        ("**Availability**: SC3 / SC4 (`SWS_Os_00516`)", 0),
        ("**호출 문맥**: Task / Cat2 ISR (Cat1 ISR 불가)", 0),
        ("**Provider**: trusted OS-Application만 TrustedFunction을 export 가능 (`SWS_Os_00451`); 호출자는 trusted/non-trusted 모두 가능", 0),
        ("**Cross-core 불가**: 대상이 다른 코어 OS-App 소속이면 `E_OS_ACCESS` (`SWS_Os_00623`)", 0),
        ("**실행 권한**: 제공 OS-App의 processor mode / memory / service protection 설정으로 실행", 0),
        ("**current application**: 호출자 OS-App 유지 → `GetCurrentApplicationID()`도 호출자 기준", 0),
        ("**Timing protection**: 호출자의 timing protection은 유지. trusted OS-App은 violation 통지를 `OsTrustedApplicationDelayTimingViolationCall` 정책에 따라 지연 가능", 0),
        ("**파라미터 검증**: 주소/권한 검사는 trusted function(및 RTE 경유 시 RTE) 책임", 0),
        ("**미정의 index**: ErrorHook에 `E_OS_SERVICEID` (`SWS_Os_00100`)", 0),
    ], size=10.7, space_after=4)
    D.note(s, 0.65, 6.42, 12.0, 0.48,
           "Prototype: `void TRUSTED_<name>(TrustedFunctionIndexType, TrustedFunctionParameterRefType)` (`SWS_Os_00312`) · Reentrant · 시퀀스 SWS OS 9.1",
           kind="info", size=10.3)
    s.notes_slide.notes_text_frame.text = (
        "TrustedFunction은 trusted OS-App이 export하는 서비스입니다. "
        "CallTrustedFunction을 호출하면 OS가 index를 검사하고 제공 OS-App의 protection 설정으로 전환해 실행합니다. "
        "current application은 호출자 OS-App으로 유지되고, 호출자의 timing protection도 유지됩니다. 다른 코어의 trusted function은 호출할 수 없습니다.")


def slide_memory_peripheral(D):
    s = D.new_slide("03 · OS-Application & Protection", "Memory Protection · Peripheral · Hardware 보호",
                    "SWS OS 7.7.1, 7.7.4, 7.13~7.13.2 (p61~64, p76~77, p120~121) · Trusted_NonTrusted.md §2.1",
                    "Memory Protection은 MPU로 다른 OS-Application의 데이터/스택/코드 write를 차단하고 위반 시 E_OS_PROTECTION_MEMORY로 ProtectionHook을 호출합니다. "
                    "Non-trusted OS-App은 할당된 peripheral에만 Read/Write/ModifyPeripheralX API로 접근할 수 있습니다.")
    D.panel(s, 0.65, 1.55, 5.9, 3.5, fill=PALE_BLUE, border=BORDER, accent=BLUE)
    D.text(s, 0.9, 1.67, 5.3, 0.32, "Memory Protection", size=14, bold=True, color=NAVY)
    D.bullets(s, 0.9, 2.08, 5.45, 2.85, [
        "**대상**: OS-Application private data, Task/ISR private stack, code section, peripheral 영역",
        "Non-trusted는 **non-privileged mode**에서 실행, OS private data/stack과 다른 OS-App의 private 영역 write 차단",
        "다른 non-trusted OS-App의 private stack 접근 차단 (`SWS_Os_00355`) · shared library code는 실행 가능 (`SWS_Os_00081`)",
        "Trusted OS-App도 `OsTrustedApplicationWithProtection=TRUE`면 동일하게 write 보호 (`SWS_Os_00795`)",
        "위반 → ProtectionHook(`E_OS_PROTECTION_MEMORY`) (`SWS_Os_00044`) · HW exception(div0 등) → `E_OS_PROTECTION_EXCEPTION` (`SWS_Os_00245`)",
        "OS control register(MPU, timer, interrupt controller)는 non-trusted 접근 불가 (`SWS_Os_00096`)",
    ], size=11, space_after=4)
    D.panel(s, 6.78, 1.55, 5.88, 3.5, fill=PALE_GREEN, border=BORDER, accent=GREEN)
    D.text(s, 7.02, 1.67, 5.2, 0.32, "Peripheral access (7.13)", size=14, bold=True, color=NAVY)
    D.bullets(s, 7.02, 2.08, 5.4, 2.85, [
        "`OsPeripheralArea`: `OsPeripheralAreaStartAddress`, `OsPeripheralAreaEndAddress`, `OsPeripheralAreaAccessingApplication`",
        "Non-trusted(또는 protection 적용 trusted)은 할당된 영역에만 `ReadPeripheral8/16/32`, `WritePeripheral8/16/32`, `ModifyPeripheral8/16/32`로 접근",
        "API는 **주소 범위 · Area 유효성 · 호출자 권한**을 검사 (`SWS_Os_00806`)",
        "오류 시 적절한 StatusType 반환 + ErrorHook 호출 (`SWS_Os_00807`)",
        "`OsTrustedApplicationWithProtection=FALSE`인 trusted OS-App은 peripheral 직접 read/write 가능 (`SWS_Os_00209`)",
        "권한 없는 peripheral 접근은 `E_OS_PROTECTION_MEMORY` — `PeripheralArea`는 접근 권한/주소 영역 모델",
    ], size=11, space_after=4)
    D.note(s, 0.65, 5.22, 12.0, 1.2,
           "**HW/Interrupt 보호와 연결**: interrupt controller·timer·MPU 등 OS가 쓰는 HW는 OS만 접근하게 보호된다(7.7.4). "
           "전체 인터럽트를 차단하는 코드(`SuspendAllInterrupts`)는 timing monitoring timer까지 막으므로 trusted여야 하며, "
           "Cat1 handler는 temporal/spatial protection을 적용할 수 없어 trusted여야 한다.", kind="info", size=10.5)
    s.notes_slide.notes_text_frame.text = (
        "Memory Protection은 MPU로 다른 OS-Application의 메모리 접근을 막고 위반 시 E_OS_PROTECTION_MEMORY를 ProtectionHook에 전달합니다. "
        "Peripheral은 OsPeripheralArea로 주소 범위와 접근 OS-App을 설정하고, non-trusted는 Read/Write/ModifyPeripheralX API로만 접근합니다. "
        "OS control register와 interrupt controller는 non-trusted가 접근할 수 없습니다.")


def slide_timing_1(D):
    s = D.new_slide("03 · OS-Application & Protection", "Timing Protection ① — 3요소",
                    "SWS OS 7.7.2 (p64~69) · 10.2.18/19/33/34 · TimingProtection.md",
                    "Timing Protection은 deadline monitoring이 아니라 CPU 실행 시간(Execution Budget), 최소 도착 간격(Time Frame), Resource/Interrupt 잠금 시간(Lock Budget)을 감시합니다. "
                    "Non-trusted OS-App의 모든 Task/Cat2 ISR에는 필수이고, Cat1 ISR은 대상이 아닙니다.")
    cards = [
        ("Execution Budget", "CPU 실행 시간 제한", BLUE, PALE_BLUE, [
            "`OsTaskExecutionBudget`, `OsIsrExecutionBudget`",
            "RUNNING 상태에서 소비 (선점된 시간은 소비 X)",
            "Task: SUSPENDED/WAITING 전이 시 reset (`SWS_Os_00473`)",
            "ISR: 제어 반환/종료 시 reset (`SWS_Os_00474`)",
            "초과 → ProtectionHook(`E_OS_PROTECTION_TIME`)",
        ]),
        ("Time Frame", "최소 도착 간격 (inter-arrival)", GREEN, PALE_GREEN, [
            "`OsTaskTimeFrame`, `OsIsrTimeFrame`",
            "Task: time frame당 1회 초과 activate 불가",
            "시작: activation/release 성공 시점 (Task) · OS wrapper 인식 시점 (ISR)",
            "위반 → activation/release 미수행(ISR은 user handler 미실행) + ProtectionHook(`E_OS_PROTECTION_ARRIVAL`)",
            "Cat2 ISR: `SWS_Os_00048`, Task: `SWS_Os_00466`/`00467`",
        ]),
        ("Lock Budget", "Resource · Interrupt 잠금 시간", AMBER, PALE_AMBER, [
            "Resource Lock Budget: OSEK Resource 보유 시간",
            "Interrupt Lock Budget: `Disable/SuspendAllInterrupts` / `SuspendOSInterrupts` 시간",
            "`Os[Task|Isr]ResourceLockBudget`, `Os[Task|Isr][All|OS]InterruptLockBudget`",
            "초과 → ProtectionHook(`E_OS_PROTECTION_LOCKED`)",
            "`SWS_Os_00033`, `SWS_Os_00037`",
        ]),
    ]
    x = 0.65
    for title, sub, accent, fill, items in cards:
        D.panel(s, x, 1.55, 3.9, 4.25, fill=fill, border=BORDER, accent=accent)
        D.text(s, x + 0.24, 1.67, 3.45, 0.32, title, size=14.5, bold=True, color=NAVY)
        D.text(s, x + 0.24, 2.02, 3.45, 0.28, sub, size=10.2, bold=True, color=accent)
        D.bullets(s, x + 0.2, 2.42, 3.55, 3.25, items, size=11, space_after=5)
        x += 4.12
    D.note(s, 0.65, 5.95, 12.0, 0.78,
           "**적용 대상**: Non-trusted OS-App → 모든 Task/Cat2 ISR에 의무 (`SWS_Os_00028`) · Trusted OS-App → 선택 (`SWS_Os_00089`) · OS-App 미설정 → 적용 가능 (`SWS_Os_00397`). "
           "**Cat1 ISR은 대상 아님** (OS wrapper를 거치지 않음).", kind="info", size=10.8)
    s.notes_slide.notes_text_frame.text = (
        "Timing Protection의 3요소는 Execution Budget, Time Frame, Lock Budget입니다. "
        "Execution Budget은 RUNNING일 때만 소모되고 Task는 SUSPENDED/WAITING 전이 시 reset됩니다. "
        "Time Frame 위반 시 activation 또는 ISR 실행이 취소되고 E_OS_PROTECTION_ARRIVAL이 발생합니다. "
        "Resource를 오래 잡거나 인터럽트를 오래 막으면 E_OS_PROTECTION_LOCKED입니다.")


def slide_timing_2(D):
    s = D.new_slide("03 · OS-Application & Protection", "Timing Protection ② — 위반 처리와 주의사항",
                    "SWS OS 7.7.2, 11.2 · TimingProtection.md · ServiceProtection_ErrorHandling.md",
                    "Timing violation은 모두 ProtectionHook으로 전달됩니다. ProtectionHook이 없으면 ShutdownOS가 호출됩니다. "
                    "Cat1 ISR, Pre/PostTaskHook, SC 불일치 조합은 일관성 검사에서 경고가 나옵니다.")
    D.panel(s, 0.65, 1.55, 6.0, 2.6, fill=PANEL, accent=BLUE)
    D.text(s, 0.88, 1.65, 5.5, 0.3, "위반 시나리오 → ProtectionHook", size=12.5, bold=True, color=NAVY)
    D.table(s, 0.88, 2.02, 5.55, 1.95,
            ["상황", "status", "ProtectionHook 반환"],
            [["실행 시간 > Execution Budget", "E_OS_PROTECTION_TIME", "PRO_TERMINATETASKISR / APPL / RESTART / SHUTDOWN"],
             ["Time Frame 내 재 activate/발생", "E_OS_PROTECTION_ARRIVAL", "PRO_IGNORE 또는 PRO_SHUTDOWN만 유효"],
             ["Resource/Interrupt lock 시간 초과", "E_OS_PROTECTION_LOCKED", "PRO_TERMINATETASKISR / APPL / RESTART / SHUTDOWN"]],
            col_widths=[1.55, 1.95, 2.05], font_size=8.5, header_size=9.4, row_heights=[0.34, 0.45, 0.45, 0.45])
    D.note(s, 0.65, 4.22, 6.0, 0.98,
           "`PRO_IGNORE`는 `E_OS_PROTECTION_ARRIVAL`에서만 유효 (`SWS_Os_00506`) — Time/Locked에서 PRO_IGNORE를 반환하면 ShutdownOS. "
           "ProtectionHook이 없으면 모든 protection error는 ShutdownOS (`SWS_Os_00107`).", kind="warn", size=10.2)
    # right: warnings + caveats
    D.panel(s, 6.85, 1.55, 5.8, 2.6, fill=PANEL, accent=AMBER)
    D.text(s, 7.08, 1.65, 5.3, 0.3, "일관성 검사(11.2) 경고", size=12.5, bold=True, color=NAVY)
    D.bullets(s, 7.08, 2.05, 5.35, 1.95, [
        "Timing Protection + **Cat1 interrupt** → warning (`SWS_Os_00045`) — Cat1은 보호 불가",
        "Timing Protection + **PreTaskHook/PostTaskHook** → warning (`SWS_Os_00562`)",
        "설정 속성이 **Scalability Class와 불일치** (예: SC1인데 Execution Budget) → warning (`SWS_Os_00320`)",
        "Alarm `OsAlarmIncrementCounter` 순환 chain → warning (`SWS_Os_00303`)",
    ], size=10.7, space_after=4)
    D.card(s, 0.65, 5.35, 6.0, 1.3, "인터럽트 차단과의 관계", [
        "SuspendAllInterrupts는 timing monitoring timer까지 막을 수 있음 → 그 코드는 trusted",
        "인터럽트를 오래 막으면 Interrupt Lock Budget 위반(`E_OS_PROTECTION_LOCKED`)",
    ], accent=AMBER, fill=PALE_AMBER, title_size=11.8, body_size=10.2)
    D.card(s, 6.85, 4.3, 5.8, 1.15, "Exclusive Area / SchM과의 관계", [
        "OS_RESOURCE Exclusive Area 길이 → Resource Lock Budget 직결",
        "ALL_INTERRUPT_BLOCKING / OS_INTERRUPT_BLOCKING → Interrupt Lock Budget 영향",
    ], accent=BLUE, fill=PALE_BLUE, title_size=11.8, body_size=10.2)
    D.text(s, 6.85, 5.62, 5.8, 0.75,
           "Timing Protection은 WdgM의 deadline monitoring(Supervision)과 역할이 다르다 — OS는 CPU/도착/잠금의 상한을 강제한다.",
           size=10, color=MUTED)
    s.notes_slide.notes_text_frame.text = (
        "Time/Lock 위반 시 PRO_IGNORE는 허용되지 않습니다. ARRIVAL에서만 PRO_IGNORE 또는 PRO_SHUTDOWN이 유효합니다. "
        "Timing protection과 Cat1 ISR, Pre/PostTaskHook을 함께 쓰면 일관성 검사 경고가 나옵니다. "
        "인터럽트 차단은 timing monitoring timer를 막을 수 있고 Interrupt Lock Budget 위반과도 연결됩니다.")


def slide_service_protection(D):
    s = D.new_slide("03 · OS-Application & Protection", "Service Protection — 5개 범주",
                    "SWS OS 7.7.3 (p70~76) · ServiceProtection_ErrorHandling.md §1",
                    "Service Protection은 잘못된 API 사용을 OS가 막고 오류 코드/ErrorHook으로 알려주는 기능입니다. "
                    "파라미터/문맥/미정의 동작/non-trusted 제약/다른 OS-Application 객체 접근 5개 범주가 있습니다.")
    rows = [
        ["1. Invalid parameter / value", "잘못된 ID, 범위 밖 tick 값, NULL pointer, 쓸 수 없는 out-param 주소",
         "`E_OS_ID`, `E_OS_VALUE`, `E_OS_PARAM_POINTER`(extended), `E_OS_ILLEGAL_ADDRESS`"],
        ["2. Wrong context", "Task 전용 API를 ISR/Hook에서 호출 · Task가 TerminateTask/ChainTask 없이 반환 · Cat2 ISR이 interrupt/Resource 원복 없이 종료",
         "`E_OS_CALLEVEL` · OS가 누락 원복 수행 + ErrorHook(`E_OS_MISSINGEND`, `E_OS_DISABLEDINT`, `E_OS_RESOURCE`)"],
        ["3. Undefined behaviour", "대응 disable 없이 enable/resume · 인터럽트 금지 상태에서 다른 OS 서비스 호출",
         "no-op (`SWS_Os_00092`) · 서비스 무시 + `E_OS_DISABLEDINT` (`SWS_Os_00093`)"],
        ["4. non-trusted 제한", "non-trusted가 `ShutdownOS()` 호출 · 다른 OS-App 종료 시도",
         "무시 (`SWS_Os_00054`) · `E_OS_ACCESS` / 무시"],
        ["5. 다른 OS-App 객체 접근", "접근 권한 없는 객체 · ACCESSIBLE 아닌 OS-App 객체 · cross-core 불가 API를 cross-core 대상에 호출",
         "`E_OS_ACCESS` (`SWS_Os_00056`, `00509`) · `E_OS_CORE` (`SWS_Os_00589`, CallTrustedFunction은 `E_OS_ACCESS`)"],
    ]
    D.table(s, 0.65, 1.55, 12.0, 4.45, ["범주 (7.7.3)", "대표 상황", "OS 반응 / 오류"], rows,
            col_widths=[2.1, 5.35, 4.55], font_size=9.8, header_size=10.5,
            row_heights=[0.38, 0.72, 0.95, 0.7, 0.62, 0.78])
    D.note(s, 0.65, 6.15, 12.0, 0.6,
           "**전제**: Service Protection을 쓰려면 `OsStatus = EXTENDED`가 필요(`SWS_Os_00050` — 아니면 일관성 검사 Error). "
           "SC3/SC4는 extended status 강제(`SWS_Os_00327`). 오류 코드 전체 표는 부록 B 참조.", kind="info", size=10.5)
    s.notes_slide.notes_text_frame.text = (
        "Service Protection은 5개 범주로 나뉩니다. 잘못된 파라미터/값, 잘못된 문맥, undefined behaviour, non-trusted 제한, 다른 OS-Application 객체 접근입니다. "
        "잘못된 문맥에서는 아무 동작도 하지 않고 E_OS_CALLEVEL을 반환하며, Cat2 ISR이 원복을 빠뜨리면 OS가 대신 원복하고 ErrorHook에 통지합니다.")


def slide_error_vs_protection(D):
    s = D.new_slide("03 · OS-Application & Protection", "ErrorHook vs ProtectionHook — 역할 구분",
                    "SWS OS 7.8, 7.12.2, 8.7, 9.2~9.3 · ServiceProtection_ErrorHandling.md §3~5 · Hook_Functions.md",
                    "ErrorHook은 서비스 호출이 실패했을 때, ProtectionHook은 보호 위반(fault)이 발생했을 때 호출됩니다. "
                    "ErrorHook은 system hook 뒤에 app-specific hook이 호출되고, ProtectionHook은 OS와 같은 권한으로 실행됩니다.")
    D.panel(s, 0.65, 1.55, 5.6, 3.4, fill=PANEL, accent=BLUE)
    D.text(s, 0.88, 1.65, 5.1, 0.3, "ErrorHook 호출 흐름 (SWS OS 9.2)", size=12.5, bold=True, color=NAVY)
    boxes = [("Task / ISR / Hook  →  OS service 호출", BLUE, PALE_BLUE),
             ("extended status 오류 감지", DEEP_BLUE, rgb("E3EFFA")),
             ("ErrorHook(Status)   [system hook]", PURPLE, PALE_PURPLE),
             ("ErrorHook_<App>(Status)   [app hook, 해당 OS-App 권한]", GREEN, PALE_GREEN),
             ("StatusType 반환 (E_OS_xxx)  →  호출자", BLUE, PALE_BLUE)]
    y = 2.08
    for i, (t, accent, fill) in enumerate(boxes):
        D.box(s, 0.95, y, 5.0, 0.47, t, fill=fill, border=accent, text_color=NAVY, size=9.8, bold=(i in (2, 3)))
        if i < len(boxes) - 1:
            D.arrow(s, 3.45, y + 0.47, 3.45, y + 0.6, color=MUTED, width=1.4)
        y += 0.6
    D.note(s, 0.65, 5.1, 5.6, 0.9,
           "StatusType을 반환하지 않는 서비스는 원칙적으로 ErrorHook을 호출하지 않음. 예외: `ActivateTaskAsyn` / `SetEventAsyn`은 (global) ErrorHook만 호출 (`SWS_Os_00367`, `00816`, `00817`).",
           kind="info", size=9.8)
    rows = [
        ["언제", "OS 서비스 호출 실패/오류", "보호 위반(fault) 감지"],
        ["원인", "호출자 코드의 API 오용", "비정상 동작·버그·메모리/타이밍 위반"],
        ["목적", "오류 통지·로깅, 호출자는 StatusType으로 결과 확인", "복구 정책 결정(무시/종료/재시작/Shutdown)"],
        ["권한", "system hook / app hook(해당 OS-App 접근 권한)", "OS와 같은 권한 (trusted)"],
        ["반환값", "없음 (void)", "`ProtectionReturnType`"],
        ["없을 때", "오류는 호출자 반환값으로 전달", "protection error 시 `ShutdownOS()`"],
    ]
    D.table(s, 6.48, 1.55, 6.18, 4.45, ["구분", "ErrorHook", "ProtectionHook"], rows,
            col_widths=[0.98, 2.6, 2.6], font_size=9.8, header_size=10.3, row_heights=[0.36] + [0.68] * 6)
    D.note(s, 6.48, 6.15, 6.18, 0.6,
           "ErrorHook 순서: **system ErrorHook → app ErrorHook_<App>** (`SWS_Os_00246`). "
           "OSError…() macro는 global 설정으로 on/off (`SWS_Os_00439`).", kind="ok", size=10)
    s.notes_slide.notes_text_frame.text = (
        "ErrorHook은 서비스 호출 오류를 통지하는 hook이고, ProtectionHook은 보호 fault 발생 후 복구 정책을 결정하는 hook입니다. "
        "ErrorHook은 system hook이 먼저, app-specific hook이 나중에 호출됩니다. ProtectionHook은 OS와 같은 권한으로 실행되고 ProtectionReturnType을 반환합니다.")


def slide_protection_hook(D):
    s = D.new_slide("03 · OS-Application & Protection", "ProtectionHook — 반환값과 OS-Application 강제 종료",
                    "SWS OS 7.8.2 (p80~81) · 9.3 · ServiceProtection_ErrorHandling.md §4",
                    "ProtectionHook의 반환값은 PRO_IGNORE, PRO_TERMINATETASKISR, PRO_TERMINATEAPPL, PRO_TERMINATEAPPL_RESTART, PRO_SHUTDOWN 다섯 가지입니다. "
                    "ProtectionHook이 없으면 protection error는 ShutdownOS로 이어집니다.")
    rows = [
        ["`PRO_IGNORE`", "**E_OS_PROTECTION_ARRIVAL만**", "사용자에게 제어 반환. 다른 status에서 반환하면 ShutdownOS (`SWS_Os_00475`, `00506`)"],
        ["`PRO_TERMINATETASKISR`", "대부분", "오류 Task/Cat2 ISR 강제 종료. Resource 해제·인터럽트 원복. 대상이 없으면 OS-App 종료, 그것도 없으면 ShutdownOS"],
        ["`PRO_TERMINATEAPPL`", "대부분", "오류 OS-Application 강제 종료. 연결 OS-App이 없으면 ShutdownOS (`SWS_Os_00244`)"],
        ["`PRO_TERMINATEAPPL_RESTART`", "OsRestartTask 설정 필요", "OS-App 종료 후 재시작. OsRestartTask가 없으면 ShutdownOS (`SWS_Os_00557`)"],
        ["`PRO_SHUTDOWN`", "모든 경우", "ShutdownOS() 호출"],
    ]
    D.table(s, 0.65, 1.55, 7.55, 3.55, ["반환값", "허용 조건", "OS 동작"], rows,
            col_widths=[2.0, 1.9, 3.65], font_size=8.8, header_size=10.0, row_heights=[0.36, 0.56, 0.8, 0.56, 0.6, 0.45])
    D.note(s, 0.65, 5.22, 7.55, 1.1,
           "ProtectionHook은 **OS와 같은 권한**으로 실행 (`SWS_Os_00211`) → trusted code 필수. "
           "ProtectionHook이 설정되지 않았거나 hook이 반환 불가한 값을 내면 `ShutdownOS()` (`SWS_Os_00107`). "
           "OS-App 강제 종료 후 재시작 시 `OsRestartTask` 활성화 (`SWS_Os_00111`).", kind="info", size=10.2)
    D.panel(s, 8.45, 1.55, 4.2, 4.78, fill=PANEL, accent=RED)
    D.text(s, 8.68, 1.66, 3.75, 0.32, "OS-Application 강제 종료 시", size=12.5, bold=True, color=NAVY)
    D.bullets(s, 8.68, 2.05, 3.8, 4.1, [
        "소속 **모든 Task/ISR 강제 종료**",
        "소속 **모든 Alarm 취소**",
        "소속 **모든 ScheduleTable 중지**",
        "소속 **Cat2 ISR의 interrupt source 비활성화**",
        "점유 중 **Spinlock 해제** (`SWS_Os_00613`/`00614`)",
        "상태 → `APPLICATION_RESTARTING`(재시작 요청) 또는 `APPLICATION_TERMINATED`",
        "재시작: `OsRestartTask` 활성화 (`SWS_Os_00111`) → `AllowAccess()` → `Rte_RestartPartition`",
    ], size=10.8, space_after=4)
    D.text(s, 0.65, 6.42, 7.55, 0.3, "관련: 7.6.2 OS-Application 요구사항, 7.8.2 Protection Error Handling, 9.3 sequence diagram", size=9.3, color=MUTED)
    s.notes_slide.notes_text_frame.text = (
        "ProtectionHook 반환값 5가지와 각각의 동작, 허용 조건을 표로 정리했습니다. "
        "ARRIVAL에서만 PRO_IGNORE가 허용되고, PRO_TERMINATEAPPL_RESTART는 OsRestartTask가 없으면 ShutdownOS로 이어집니다. "
        "OS-Application을 강제 종료할 때 OS는 Task/ISR 종료, Alarm 취소, ScheduleTable 중지, Cat2 interrupt 비활성화, Spinlock 해제를 수행합니다.")


def slide_stack_hw(D):
    s = D.new_slide("03 · OS-Application & Protection", "Stack Monitoring · Interrupt source API · HW 보호",
                    "SWS OS 7.5 (p56), 7.7.4 (p76~77), 7.14 (p121~123) · StackMonitoring.md",
                    "Stack Monitoring은 Task/Cat2 ISR의 stack fault를 감지해 E_OS_STACKFAULT로 ProtectionHook 또는 ShutdownOS를 호출합니다. "
                    "MPU stack protection과 달리 소프트웨어 감지이며 탐지가 늦을 수 있습니다. Interrupt source API는 Cat2 interrupt source를 제어합니다.")
    # left stack monitoring
    D.panel(s, 0.65, 1.55, 6.0, 4.9, fill=PANEL, accent=BLUE)
    D.text(s, 0.88, 1.65, 5.5, 0.3, "Stack Monitoring (7.5)", size=13.5, bold=True, color=NAVY)
    D.bullets(s, 0.88, 2.05, 5.55, 2.0, [
        "대상: **Task / Category 2 ISR** (Cat1은 대상 아님)",
        "`OsOS`의 `OsStackMonitoring` 설정으로 활성화 — 모든 SC(SC1~SC4)에서 사용 가능",
        "stack fault 감지 시:\n  – ProtectionHook 설정 → `ProtectionHook(E_OS_STACKFAULT)` (`SWS_Os_00396`)\n  – 미설정 → `ShutdownOS(E_OS_STACKFAULT)` (`SWS_Os_00068`)",
        "감지 알고리즘(경계 비교/패턴 등)은 스펙이 강제하지 않고 구현에 맡김",
    ], size=11, space_after=4)
    D.table(s, 0.88, 4.55, 5.55, 1.72,
            ["비교", "Stack Monitoring", "MPU Stack Protection"],
            [["원리", "OS 소프트웨어 감시", "MPU 하드웨어 접근 차단"],
             ["탐지 시점", "context switch/서비스 시점 (지연 가능)", "접근 즉시"],
             ["상태 코드", "`E_OS_STACKFAULT`", "`E_OS_PROTECTION_MEMORY`"]],
            col_widths=[1.15, 2.25, 2.15], font_size=9.2, header_size=9.5, row_heights=[0.32, 0.36, 0.36, 0.32])
    # right interrupt source / hw
    D.panel(s, 6.85, 1.55, 5.8, 2.55, fill=PALE_BLUE, border=BORDER, accent=BLUE)
    D.text(s, 7.08, 1.65, 5.3, 0.3, "Interrupt source API (7.14)", size=13.5, bold=True, color=NAVY)
    D.bullets(s, 7.08, 2.05, 5.35, 1.95, [
        "Cat2 interrupt source용 `EnableInterruptSource`, `DisableInterruptSource`, `ClearPendingInterrupt`",
        "Enable은 interrupt controller에서 enable + pending flag clear (`SWS_Os_00811`)",
        "이미 disabled인데 Disable / 이미 enabled인데 Enable → extended에서 `E_OS_NOFUNC` (`SWS_Os_00809`)",
        "오류 시 적절한 StatusType + ErrorHook 호출 (`SWS_Os_00810`)",
        "interrupt controller 레지스터를 OS API로 제어",
    ], size=10.6, space_after=4)
    D.panel(s, 6.85, 4.28, 5.8, 2.17, fill=PALE_AMBER, border=BORDER, accent=AMBER)
    D.text(s, 7.08, 4.38, 5.3, 0.3, "OS Hardware 보호 (7.7.4) · Peripheral 요약", size=12.5, bold=True, color=NAVY)
    D.bullets(s, 7.08, 4.76, 5.35, 1.6, [
        "OS가 쓰는 interrupt controller·timer·MPU control register는 non-trusted OS-App 접근 불가 (`SWS_Os_00096`)",
        "Cat1 handler와 전체 interrupt 차단 코드는 trusted여야 함 (timing monitoring timer 보호 관점)",
        "Peripheral: `OsPeripheralArea` 범위/권한 검사 + `Read/Write/ModifyPeripheralX`",
    ], size=10.4, space_after=3)
    s.notes_slide.notes_text_frame.text = (
        "Stack Monitoring은 Task/Category 2 ISR의 stack fault를 감지해 E_OS_STACKFAULT로 ProtectionHook을 호출하고, hook이 없으면 ShutdownOS(E_OS_STACKFAULT)를 호출합니다. "
        "MPU stack protection은 하드웨어가 접근을 즉시 차단하는 반면 Stack Monitoring은 소프트웨어 감지라 늦을 수 있습니다. "
        "Interrupt source API로 Cat2 interrupt를 enable/disable/clear pending할 수 있고, 중복 호출은 E_OS_NOFUNC입니다.")


def slide_mc_startup(D):
    s = D.new_slide("04 · Multi-Core & IOC", "Multi-Core 기동 — StartCore · StartOS 2회 동기화",
                    "SWS OS 7.9.4 (p84~86), 8.4.25~26 · 06_Diagrams/04_multicore_ioc.md §1",
                    "Master core가 StartCore로 다른 코어를 활성화하고, 모든 AUTOSAR 코어는 StartOS를 호출해야 합니다. "
                    "StartOS는 두 번 동기화하며, global StartupHook 전과 후에 각각 동기화가 있습니다.")
    # two core lifelines
    D.panel(s, 0.65, 1.55, 8.0, 4.6, fill=PANEL, border=BORDER)
    D.badge(s, 0.95, 1.72, 1.9, 0.34, "Master core", NAVY, WHITE, size=10)
    D.badge(s, 6.25, 1.72, 1.9, 0.34, "Slave core(s)", DEEP_BLUE, WHITE, size=10)
    # master column steps
    m_steps = [("main()", 2.2), ("StartCore(Core1, &rv)", 2.85), ("StartOS(AppMode)", 3.5)]
    for t, y in m_steps:
        D.box(s, 0.95, y, 2.65, 0.42, t, fill=PALE_BLUE, border=BLUE, text_color=DEEP_BLUE, size=9.8)
    # slave steps
    D.box(s, 5.75, 2.2, 2.65, 0.42, "main()", fill=PALE_BLUE, border=BLUE, text_color=DEEP_BLUE, size=9.8)
    D.box(s, 5.75, 3.5, 2.65, 0.42, "StartOS(AppMode)", fill=PALE_BLUE, border=BLUE, text_color=DEEP_BLUE, size=9.8)
    D.arrow(s, 3.6, 3.06, 5.75, 2.41, color=AMBER, width=1.6)
    D.text(s, 4.1, 2.55, 1.4, 0.26, "코어 활성화", size=8.5, color=AMBER, align=PP_ALIGN.CENTER)
    # sync lines
    for sy, label, col in [(4.08, "1차 동기화 — AppMode 일치 검사", BLUE), (5.55, "2차 동기화 — 스케줄링 시작", GREEN)]:
        D.arrow(s, 0.9, sy, 8.4, sy, color=col, width=1.3, dashed=True, head=False)
        D.text(s, 3.35, sy - 0.25, 2.7, 0.24, label, size=8.6, color=col, bold=True, align=PP_ALIGN.CENTER)
    D.box(s, 0.95, 4.22, 2.65, 0.42, "global StartupHook", fill=PALE_GREEN, border=GREEN, text_color=GREEN, size=9.8)
    D.box(s, 5.75, 4.22, 2.65, 0.42, "global StartupHook", fill=PALE_GREEN, border=GREEN, text_color=GREEN, size=9.8)
    D.box(s, 0.95, 4.72, 2.65, 0.42, "app StartupHook_<App>", fill=PALE_GREEN, border=GREEN, text_color=GREEN, size=9.5)
    D.box(s, 5.75, 4.72, 2.65, 0.42, "app StartupHook_<App>", fill=PALE_GREEN, border=GREEN, text_color=GREEN, size=9.5)
    D.box(s, 0.95, 5.68, 7.45, 0.36, "스케줄링 시작 (autostart Task / Alarm / ScheduleTable)", fill=rgb("E3EFFA"), border=BLUE, text_color=DEEP_BLUE, size=9.8, bold=True)
    D.bullets(s, 8.9, 1.6, 3.78, 4.5, [
        ("**StartCore(CoreID, &rv)**: AUTOSAR OS가 제어할 코어 활성화 · **StartNonAutosarCore**는 비-AUTOSAR 코어", 0),
        ("Master/slave 부팅 (또는 병렬 부팅으로 master-slave 에뮬레이션) — slave는 StartCore로 깨워져야 main 진입", 0),
        ("모든 코어가 **StartOS()** 호출해야 함 · `StartOS` 후 `StartCore` 호출 시 `E_OS_ACCESS` (`SWS_Os_00606`)", 0),
        ("**AppMode**: 둘 이상 코어가 `DONOTCARE`가 아닌 서로 다른 mode면 1차 동기화에서 감지 → 스케줄링·hook 없이 endless loop (`SWS_Os_00608`)", 0),
        ("`DONOTCARE` 코어는 다른 코어의 AppMode 사용 · 최소 1개 코어는 실제 mode (`SWS_Os_00609`/`00610`)", 0),
    ], size=10.5, space_after=4)
    D.note(s, 0.65, 6.28, 12.0, 0.48,
           "IOC가 설정돼 있으면 `StartOS()`가 IOC 데이터 구조도 초기화 (`SWS_Os_00611`). 모든 OS-App은 어떤 StartupHook보다 먼저 APPLICATION_ACCESSIBLE로 설정 (`SWS_Os_00500`).",
           kind="info", size=10)
    s.notes_slide.notes_text_frame.text = (
        "Master core가 StartCore로 slave core를 활성화하고, 모든 코어가 StartOS를 호출합니다. "
        "StartOS는 첫 번째 동기화 후 global StartupHook을 모든 코어에서 호출하고, app-specific StartupHook은 OS-App이 바인딩된 코어에서 호출됩니다. "
        "두 번째 동기화 후 스케줄링이 시작됩니다. AppMode가 코어 간 불일치하면 1차 동기화에서 감지되어 아무 hook도 호출하지 않고 endless loop에 빠집니다.")


def slide_mc_shutdown(D):
    s = D.new_slide("04 · Multi-Core & IOC", "Multi-Core 종료 — ShutdownOS vs ShutdownAllCores",
                    "SWS OS 7.9.7 (p88~89), 7.9.16~7.9.18, 8.4.30 · 06_Diagrams/04_multicore_ioc.md · Hook_Functions.md",
                    "ShutdownOS는 호출한 코어만 종료하고, ShutdownAllCores는 모든 코어를 동기화해 종료합니다. "
                    "ShutdownAllCores는 app ShutdownHook → 모든 코어 동기화 → global ShutdownHook 순서로 실행합니다.")
    D.card(s, 0.65, 1.55, 3.75, 2.25, "ShutdownOS(Status)", [
        "호출한 **코어만** 종료 (`SWS_Os_00617`)",
        "각 코어에서 호출 가능 · 다중 코어에서 병렬 호출 가능",
        "호출 코어가 점유한 Spinlock 해제 (`SWS_Os_00620`)",
        "ShutdownHook 반환 후 interrupt disable + endless loop (`SWS_Os_00425`)",
    ], accent=BLUE, fill=PALE_BLUE, title_size=14, body_size=10.8)
    D.card(s, 4.58, 1.55, 3.75, 2.25, "ShutdownAllCores(Status)", [
        "모든 코어 동기 종료 (`SWS_Os_00587`, `00588`)",
        "각 코어에서 호출 가능 (`SWS_Os_00621`)",
        "fatal internal error 감지 시 모든 코어 shutdown (`SWS_Os_00762`)",
        "AppMode/ShutdownHook가 코어·OS-App 바인딩에 따라 호출",
    ], accent=GREEN, fill=PALE_GREEN, title_size=14, body_size=10.8)
    D.note(s, 8.52, 1.55, 4.13, 2.25,
           "R4.x mode management 관점에서 `ShutdownOS`는 해당 코어만 종료하므로, 시스템 전체 종료는 일반적으로 EcuM이 `ShutdownAllCores`를 호출하는 흐름으로 구성한다.\n\n"
           "`ShutdownOS()` 호출 시 PostTaskHook은 호출되지 않는다 (`SWS_Os_00071`).", kind="info", size=10.2)
    # flow ShutdownAllCores
    D.panel(s, 0.65, 4.05, 12.0, 2.35, fill=PANEL, accent=BLUE)
    D.text(s, 0.88, 4.15, 6.0, 0.3, "ShutdownAllCores 흐름", size=12.5, bold=True, color=NAVY)
    steps = [("app ShutdownHook_<App>", "OS-App 바인딩 코어에서 · 해당 OS-App 권한", AMBER, PALE_AMBER),
             ("모든 코어 동기화", "global ShutdownHook 전", BLUE, PALE_BLUE),
             ("global ShutdownHook", "모든 코어에서 호출", GREEN, PALE_GREEN),
             ("interrupt disable + endless loop", "hook 반환 후 (`SWS_Os_00425`)", MUTED, rgb("EEF2F7"))]
    x = 0.95; bw = 2.62; gap = 0.3
    for i, (t, d, accent, fill) in enumerate(steps):
        D.panel(s, x, 4.55, bw, 1.0, fill=fill, border=BORDER, accent=accent)
        D.text(s, x + 0.15, 4.65, bw - 0.25, 0.3, t, size=10.2, bold=True, color=NAVY)
        D.text(s, x + 0.15, 4.98, bw - 0.25, 0.45, d, size=8.7, color=GRAY)
        if i < len(steps) - 1:
            D.arrow(s, x + bw, 5.05, x + bw + gap, 5.05, color=BLUE, width=1.6)
        x += bw + gap
    D.text(s, 0.95, 5.75, 11.5, 0.45,
           "순서 규칙: app-specific ShutdownHook → system(global) ShutdownHook (`SWS_Os_00237`) · 단, StartupHook은 반대로 system → app (`SWS_Os_00236`)",
           size=10.3, color=DEEP_BLUE, bold=True)
    s.notes_slide.notes_text_frame.text = (
        "ShutdownOS는 호출한 코어만 종료하고, ShutdownAllCores는 모든 코어를 동기화해 종료합니다. "
        "ShutdownAllCores에서는 app ShutdownHook이 바인딩된 코어에서 먼저 호출되고, 모든 코어 동기화 후 global ShutdownHook이 모든 코어에서 호출됩니다. "
        "hook이 반환되면 interrupt를 disable하고 endless loop에 들어갑니다.")


def slide_locatable(D):
    s = D.new_slide("04 · Multi-Core & IOC", "Locatable Entity · 코어 바인딩 · 독립 스케줄",
                    "SWS OS 7.9.2~7.9.3, 7.9.10~7.9.12 · Core_and_Partition.md §3",
                    "멀티코어에서 OS-Application은 하나의 코어에만 바인딩되는 locatable entity입니다. "
                    "코어별 스케줄은 독립적이며, 같은 우선순위 Task라도 다른 코어 간 실행 순서는 보장되지 않습니다.")
    # diagram
    D.panel(s, 0.65, 1.55, 5.7, 3.2, fill=rgb("F1F5F9"), border=BORDER)
    for ci, cx in enumerate([0.9, 3.25]):
        D.panel(s, cx, 1.8, 2.15, 2.7, fill=PALE_BLUE, border=BLUE, accent=BLUE)
        D.badge(s, cx + 0.14, 1.92, 1.15, 0.3, f"Core {ci}", NAVY, WHITE, size=9.5)
        D.text(s, cx + 0.16, 2.32, 1.85, 0.26, "OS-Application", size=10, bold=True, color=DEEP_BLUE)
        D.box(s, cx + 0.22, 2.68, 1.7, 0.48, "Task A\nprio 3", fill=WHITE, border=BLUE, text_color=GRAY, size=9)
        D.box(s, cx + 0.22, 3.28, 1.7, 0.48, "Task B\nprio 1", fill=WHITE, border=BLUE, text_color=GRAY, size=9)
        D.text(s, cx + 0.15, 3.92, 1.9, 0.45, "Task/ISR은 모두\n이 코어에서 실행", size=8.3, color=MUTED, align=PP_ALIGN.CENTER)
    D.text(s, 0.65, 4.85, 5.7, 0.6, "`OsApplicationCoreRef`로 OS-App ↔ 코어 바인딩 · 코어별 독립 스케줄", size=9.8, color=DEEP_BLUE, align=PP_ALIGN.CENTER)
    D.bullets(s, 6.55, 1.6, 6.1, 4.77, [
        ("**Locatable entity (LE)**: 각 코어는 TASK/ISR을 독립적으로 병렬 실행. OS-App은 하나의 코어에 바인딩 (`OsApplicationCoreRef`)", 0),
        ("같은 OS-App의 **모든 Task/ISR은 같은 코어**에서 실행 (`SWS_Os_00570`, `00571`) — 스케줄링 알고리즘으로 코어를 옮길 수 없음", 0),
        ("**코어별 독립 스케줄**: 다른 코어의 우선순위/실행은 내 스케줄에 영향 없음 · 같은 우선순위라도 다른 코어에서는 activation 순서 보장 없음", 0),
        ("Non-preemptive Task는 **자기 코어에서만** 선점되지 않음 (다른 코어는 병렬)", 0),
        ("모든 ID(TASKID, RESOURCEID 등)는 코어 공통 단일 설정에서 unique (`SWS_Os_00567`)", 0),
        ("**인터럽트 제어는 로컬 코어에만** 영향 — `DisableAllInterrupts`, `SuspendAllInterrupts`, `SuspendOSInterrupts` 등 (`SWS_Os_00590`~`00595`)", 0),
        ("Multi-Core에서는 **SC1/SC2 포함 OS-Application 필수** (`SWS_Os_00764`)", 0),
    ], size=11.4, space_after=5)
    s.notes_slide.notes_text_frame.text = (
        "OS-Application은 하나의 코어에만 바인딩되는 locatable entity입니다. 같은 OS-Application의 Task와 ISR은 모두 그 코어에서 실행됩니다. "
        "코어별 스케줄은 독립적이고, 인터럽트 제어는 호출한 코어에만 영향을 줍니다.")


def slide_cross_core(D):
    s = D.new_slide("04 · Multi-Core & IOC", "Cross-core 호출 규칙",
                    "SWS OS 7.9.8 (p90~92), 7.9.10~7.9.22 · Core_and_Partition.md §3.4",
                    "Cross-core로 호출할 수 있는 API와 없는 API가 정해져 있습니다. "
                    "Counter 증가/조회, CallTrustedFunction, Resource 사용 등은 다른 코어에서 사용할 수 없고, 호출 시 E_OS_CORE 또는 E_OS_ACCESS를 반환합니다.")
    rows = [
        ["Cross-core 가능 (동기)", "`ActivateTask`, `ChainTask`, `SetEvent`, `GetTaskState`, `GetApplicationState`, `TerminateApplication`",
         "권한 허용 시 · 원격 코어에서 처리 완료 후 반환 · 오류 시 ErrorHook은 **호출한 코어**에서 실행 (`SWS_Os_00598`, `00599`, `00604`, `00605`)"],
        ["Cross-core 가능 (Alarm)", "`SetRelAlarm`, `SetAbsAlarm`, `CancelAlarm`, `GetAlarm`, `GetAlarmBase`", "Alarm은 같은 코어 Counter에 바인딩 · 만료 action은 다른 코어 Task/Event 가능"],
        ["Cross-core 가능 (ScheduleTable)", "`StartScheduleTableAbs/Rel`, `StopScheduleTable`, `NextScheduleTable`, `GetScheduleTableStatus`", "ScheduleTable은 같은 코어 Counter에 바인딩 · 만료 action은 다른 코어 Task/Event 가능"],
        ["Cross-core 불가", "`GetCounterValue`, `GetElapsedValue`, `IncrementCounter` · `CallTrustedFunction` · Resource 사용 · `AllowAccess`, `GetTaskID`",
         "cross-core 호출 시 extended에서 `E_OS_CORE` (`SWS_Os_00589`) · `CallTrustedFunction`은 `E_OS_ACCESS` (`SWS_Os_00623`) · Resource는 OS generator가 오프라인 거부"],
        ["같은 코어만", "`Disable/Enable/Suspend/ResumeAllInterrupts`, `Suspend/ResumeOSInterrupts`, `AllowAccess`, `GetTaskID`",
         "interrupt 제어는 호출 코어에만 영향"],
        ["비동기 변형", "`ActivateTaskAsyn`, `SetEventAsyn`", "호출자에 오류를 반환하지 않고 (global) ErrorHook만 호출 (`SWS_Os_00816`, `00817`)"],
    ]
    D.table(s, 0.65, 1.55, 12.0, 5.0, ["구분", "API", "규칙 / 오류"], rows,
            col_widths=[2.0, 4.55, 5.45], font_size=9.8, header_size=10.5,
            row_heights=[0.38, 0.85, 0.55, 0.65, 0.95, 0.55, 0.55])
    D.note(s, 0.65, 6.7, 12.0, 0.3,
           "핵심: Counter/Resource/CallTrustedFunction/interrupt 제어는 코어 경계를 넘지 못한다 · 반대 방향(다른 코어→내 코어)도 동일한 규칙 적용", kind="warn", size=10)
    s.notes_slide.notes_text_frame.text = (
        "Cross-core API 규칙입니다. ActivateTask, ChainTask, SetEvent는 다른 코어의 Task에 대해 동기 호출로 동작하고, 오류 시 ErrorHook은 호출한 코어에서 실행됩니다. "
        "Counter 증감/조회, CallTrustedFunction, Resource는 다른 코어에서 사용할 수 없습니다.")


def slide_spinlock(D):
    s = D.new_slide("04 · Multi-Core & IOC", "Spinlock vs Resource",
                    "SWS OS 7.9.22, 7.9.29~30 · Core_and_Partition.md §3.5 · Resource_PriorityCeiling.md §7",
                    "Resource는 같은 코어 Task/Cat2 ISR 간 PCP로 보호하고, Spinlock은 코어 간 busy-wait mutual exclusion입니다. "
                    "Spinlock은 OsSpinlockSuccessor로 점유 순서를 정의하고, 같은 코어 Task/ISR에 할당된 spinlock을 점유하면 오류입니다.")
    D.table(s, 0.65, 1.55, 7.35, 3.95,
            ["항목", "Resource", "Spinlock"],
            [["보호 범위", "같은 코어 Task / Cat2 ISR", "다른 코어 Task / Cat2 ISR"],
             ["대기 방식", "Priority Ceiling Protocol (우선순위 일시 상승)", "busy-wait (polling)"],
             ["API", "`GetResource`, `ReleaseResource`", "`GetSpinlock`, `ReleaseSpinlock`, `TryToGetSpinlock`"],
             ["호출 문맥", "Task / Cat2 ISR (Cat1 불가)", "Task / Cat2 ISR (Cat1에서 호출 시 정의 안 됨)"],
             ["중첩/순서", "엄격 LIFO · 위반 시 `E_OS_NOFUNC`", "`OsSpinlockSuccessor` 순서로만 중첩 · cycle 금지(오프라인) · strict LIFO"],
             ["같은 코어", "대상", "**금지** — 같은 코어 Task/ISR에 할당된 Spinlock 점유 시 오류 (`SWS_Os_00658`, `00659`)"],
             ["소유/권한", "OS-Application 소유 아님 · `OsResourceAccessingApplication`", "OS-Application 소유 아님 · `OsSpinlockAccessingApplication`"],
             ["Multi-core", "사용 불가 (다른 코어 공유 불가)", "코어 간 보호용 (필수)"]],
            col_widths=[1.2, 2.75, 3.4], font_size=9.2, header_size=10,
            row_heights=[0.36] + [0.43] * 8)
    # Right panels
    D.panel(s, 8.25, 1.55, 4.4, 2.35, fill=PALE_BLUE, border=BORDER, accent=BLUE)
    D.text(s, 8.48, 1.65, 3.95, 0.28, "OsSpinlockLockMethod (lock 방식)", size=11.2, bold=True, color=NAVY)
    meths = [("LOCK_NOTHING", "lock만"), ("LOCK_ALL_INTERRUPTS", "모든 interrupt 차단"), ("LOCK_CAT2_INTERRUPTS", "Cat2 interrupt 차단"), ("LOCK_WITH_RES_SCHEDULER", "scheduler resource 연계")]
    yy = 2.02
    for m, d in meths:
        D.pill(s, 8.5, yy, 1.95, 0.28, m, fill=WHITE, color=DEEP_BLUE, size=8.3)
        D.text(s, 10.52, yy + 0.02, 1.95, 0.24, d, size=8.8, color=GRAY)
        yy += 0.41
    D.panel(s, 8.25, 4.05, 4.4, 2.4, fill=PALE_AMBER, border=BORDER, accent=AMBER)
    D.text(s, 8.48, 4.15, 3.95, 0.28, "Spinlock 보유 중 제약", size=11.5, bold=True, color=NAVY)
    D.bullets(s, 8.48, 4.5, 4.0, 1.85, [
        "`WaitEvent`, `Schedule`, `TerminateTask`, `ChainTask` 호출 → `E_OS_SPINLOCK` (`SWS_Os_00622`, `00624`, `00612`)",
        "오프라인 검사: same core 할당 · successor cycle · successor 아닌 순서 → 오류",
        "강제 종료/`ShutdownOS` 시 점유 중 Spinlock 자동 해제 (`SWS_Os_00613`/`00614`/`00620`)",
    ], size=9.8, space_after=3)
    D.text(s, 0.65, 5.62, 7.35, 1.0,
           "Exclusive Area 매핑: 같은 코어 보호는 `OS_RESOURCE`(PCP), 코어 경계를 넘는 보호는 `OS_SPINLOCK`으로 매핑된다. "
           "Spinlock + Resource를 섞어 중첩할 때도 strict LIFO를 지켜야 한다 (`SWS_Os_00801`).",
           size=10.3, color=DEEP_BLUE, bold=True)
    s.notes_slide.notes_text_frame.text = (
        "Resource는 같은 코어 Task/Cat2 ISR 간 PCP로 보호하고, Spinlock은 코어 간 busy-wait로 보호합니다. "
        "Spinlock은 같은 코어 Task/ISR에 할당되면 오류가 나고, OsSpinlockSuccessor로 정한 순서로만 중첩할 수 있습니다. "
        "Spinlock을 잡은 상태에서 WaitEvent, Schedule, TerminateTask, ChainTask를 호출하면 E_OS_SPINLOCK입니다.")


def slide_ioc_concept(D):
    s = D.new_slide("04 · Multi-Core & IOC", "IOC — Inter-OS-Application Communicator",
                    "SWS OS 7.10 (p108~116), 7.9.15 · Core_and_Partition.md §5 · IOC_Detail.md",
                    "IOC는 OS의 일부로, 다른 OS-Application(같은 코어의 메모리 보호 파티션 또는 다른 코어) 사이의 Sender/Receiver 통신을 담당합니다. "
                    "Sender는 데이터를 쓰거나 보내고, Receiver는 읽거나 받습니다. Client/Server는 RTE가 S/R로 변환해 IOC를 사용합니다.")
    # diagram
    D.panel(s, 0.65, 1.55, 6.9, 3.6, fill=PANEL, border=BORDER)
    D.panel(s, 0.95, 1.95, 2.15, 2.75, fill=PALE_BLUE, border=BLUE, accent=BLUE)
    D.text(s, 1.12, 2.05, 1.9, 0.28, "OS-Application A", size=10.5, bold=True, color=DEEP_BLUE)
    D.text(s, 1.12, 2.32, 1.9, 0.24, "(Sender)", size=8.8, color=MUTED)
    D.box(s, 1.12, 2.75, 1.8, 0.55, "IocWrite / IocRead\n(data semantic)", fill=WHITE, border=BLUE, text_color=GRAY, size=8.5)
    D.box(s, 1.12, 3.45, 1.8, 0.55, "IocSend / IocReceive\n(event semantic)", fill=WHITE, border=BLUE, text_color=GRAY, size=8.5)
    D.box(s, 1.12, 4.12, 1.8, 0.4, "RTE / SWC / BSW", fill=rgb("EEF2F7"), border=BORDER, text_color=MUTED, size=8.5)
    # IOC center
    D.panel(s, 3.45, 1.95, 2.1, 2.75, fill=PALE_GREEN, border=GREEN, accent=GREEN)
    D.text(s, 3.6, 2.05, 1.85, 0.28, "IOC (OS 일부)", size=10.5, bold=True, color=GREEN)
    D.box(s, 3.62, 2.5, 1.75, 0.62, "buffer / queue\n+ data integrity", fill=WHITE, border=GREEN, text_color=GRAY, size=8.5)
    D.box(s, 3.62, 3.25, 1.75, 0.62, "notification\nOsIocReceiverPullCB", fill=WHITE, border=GREEN, text_color=GRAY, size=8.2)
    D.text(s, 3.6, 3.98, 1.82, 0.6, "cross-core /\ncross-partition", size=8.5, color=MUTED, align=PP_ALIGN.CENTER)
    D.panel(s, 5.9, 1.95, 1.4, 2.75, fill=PALE_BLUE, border=BLUE, accent=BLUE)
    D.text(s, 6.02, 2.05, 1.2, 0.28, "OS-App B", size=10, bold=True, color=DEEP_BLUE)
    D.text(s, 6.02, 2.32, 1.2, 0.24, "(Receiver)", size=8.5, color=MUTED)
    D.text(s, 6.02, 2.75, 1.22, 1.7, "IocRead\nIocReceive\nIocEmptyQueue\n\npull callback", size=8.8, color=GRAY, spacing=1.15)
    D.arrow(s, 3.1, 3.2, 3.45, 3.2, color=GREEN, width=1.8)
    D.arrow(s, 5.55, 3.2, 5.9, 3.2, color=GREEN, width=1.8)
    # right notes
    D.bullets(s, 7.75, 1.6, 4.9, 4.55, [
        ("**IOC는 OS의 일부** (`SWS_Os_00671`) — 별도 미들웨어가 아니라 OS가 제공", 0),
        ("**Sender/Receiver만** 직접 지원. Client/Server는 RTE가 S/R로 변환", 0),
        ("**다른 OS-Application 경계 전용** — 같은 OS-App 내부는 RTE가 직접 처리", 0),
        ("경계: (1) 같은 코어의 메모리 보호 파티션 경계 (2) 서로 다른 코어 경계", 0),
        ("**RTE generator가 IOC 설정을 만들고 → OS generator가 `Ioc.h`/코드 생성**", 0),
        ("`StartOS()` 시 IOC 설정이 있으면 데이터 구조 초기화 (`SWS_Os_00611`)", 0),
        ("IOC API는 data-specific generated API (`IocSend_<Id>`, `IocReceive_<Id>` …)", 0),
    ], size=11, space_after=5)
    D.panel(s, 0.65, 5.35, 6.9, 1.3, fill=PANEL, accent=PURPLE)
    D.text(s, 0.88, 5.44, 6.5, 0.28, "두 가지 Semantic", size=11, bold=True, color=NAVY)
    D.table(s, 0.88, 5.76, 6.45, 0.8,
            ["Semantic", "송신/수신", "동작"],
            [["data (last-is-best)", "IocWrite / IocRead", "가장 최근 값 1개 — 이전 값 덮어씀"],
             ["event (queued)", "IocSend / IocReceive", "보낼 때마다 queue에 저장 — 순서 보장"]],
            col_widths=[1.5, 1.85, 3.1], font_size=9.0, header_size=9.2, row_heights=[0.28, 0.26, 0.26])
    D.note(s, 7.75, 5.75, 4.9, 0.9,
           "RTE 4.3.4.4: \"The OS representation of a partition is an OS Application\" — 파티션 경계 통신은 IOC가 책임진다.", kind="info", size=10)
    s.notes_slide.notes_text_frame.text = (
        "IOC는 OS의 일부로, 다른 OS-Application 사이의 통신을 담당합니다. 같은 코어의 메모리 보호 파티션 경계와 다른 코어 경계 모두에서 동작합니다. "
        "Sender/Receiver만 지원하며 Client/Server는 RTE가 S/R로 변환합니다. "
        "data semantic(IocWrite/IocRead, last-is-best)과 event semantic(IocSend/IocReceive, queued)이 있습니다.")


def slide_ioc_api(D):
    s = D.new_slide("04 · Multi-Core & IOC", "IOC API · Queue · Notification",
                    "SWS OS 8.5 (p173~185), 8.6.2 (p186), 9.6 (p198~201), 10.3 · IOC_Detail.md",
                    "IOC API는 sender/receiver별로 생성되며, IocSend는 event semantic, IocWrite는 data semantic입니다. "
                    "queue가 가득 차면 송신 측 IOC_E_LIMIT, 수신 측 IOC_E_LOST_DATA가 발생하고, pull callback은 수신 코어에서 호출됩니다.")
    D.table(s, 0.65, 1.55, 7.45, 4.45,
            ["API", "Semantic", "Return"],
            [["`IocSend_<Id>[_<SenderId>](Data IN, [bytes])`", "event (queued)", "`IOC_E_OK`, `IOC_E_LIMIT`, `IOC_E_LENGTH`"],
             ["`IocWrite_<Id>[_<SenderId>](Data IN, [bytes])`", "data (last-is-best)", "`IOC_E_OK`, `IOC_E_LENGTH`"],
             ["`IocReceive_<Id>(Data OUT, [bytes])`", "event (queued)", "`IOC_E_OK`, `IOC_E_NO_DATA`, `IOC_E_LOST_DATA`"],
             ["`IocRead_<Id>(Data OUT, [bytes])`", "data (last-is-best)", "`IOC_E_OK` (마지막 값 제공)"],
             ["`IocSendGroup` / `IocWriteGroup` / `IocReceiveGroup` / `IocReadGroup`", "그룹 (1:1)", "단일 API와 동일한 semantic/error"],
             ["`IocEmptyQueue_<Id>(void)`", "event (queued)", "`IOC_E_OK` · queue 비움 · non-reentrant"]],
            col_widths=[3.55, 1.65, 2.25], font_size=9.5, header_size=10, row_heights=[0.36, 0.55, 0.55, 0.55, 0.45, 0.6, 0.45])
    D.note(s, 0.65, 6.18, 7.45, 0.58,
           "`IocSend`/`IocWrite`는 비동기 semantic(수신자를 기다리지 않음)이지만, 함수가 반환할 때 데이터가 공유 RAM/매체에 완전히 복사된 것이 보장된다 (`SWS_Os_00719`/`00720`).",
           kind="info", size=9.6)
    D.panel(s, 8.35, 1.55, 4.3, 5.2, fill=PANEL, accent=GREEN)
    D.text(s, 8.58, 1.65, 3.85, 0.3, "Queue · Callback · 제약", size=12.5, bold=True, color=NAVY)
    D.bullets(s, 8.58, 2.05, 3.9, 4.6, [
        "**queue full** → 송신 `IOC_E_LIMIT` (데이터 미저장) → 수신 측 다음 receive에서 `IOC_E_LOST_DATA` overlayed error",
        "**queue empty** → `IocReceive`가 `IOC_E_NO_DATA` · `IocRead`는 항상 마지막 값",
        "queue 크기: `OsIocBufferLength` · queued 통신에는 `IocEmptyQueue` 필수 (`SWS_Os_00755`)",
        "**Pull callback**: `OsIocReceiverPullCB`에 함수명 설정 → 수신 코어에서 전송마다 호출 · 수신 OS-App 권한 · queued/unqueued 모두 지원 · 예: `Rte_IocReceiveCB_<IocId>`",
        "**Reentrancy**: 같은 sender/receiver의 함수는 non-reentrant(동시 호출 금지), 다른 sender/receiver 함수는 병렬 가능",
        "파라미터는 반환 후 재사용 안전 · primitive by value, array는 base pointer, 기타 by reference",
        "시퀀스: SWS OS 9.6.1 LastIsBest · 9.6.2 Queued(no pull) · 9.6.3 Queued(with pull)",
    ], size=9.9, space_after=4)
    s.notes_slide.notes_text_frame.text = (
        "IOC API의 semantic과 반환값을 정리했습니다. event semantic은 queue가 핵심이고, full이면 송신 IOC_E_LIMIT, 수신 시 IOC_E_LOST_DATA가 나옵니다. "
        "data semantic은 마지막 값만 유지합니다. ReceiverPullCB는 수신 코어에서 매 데이터 전송마다 호출되고, 수신 OS-App의 권한으로 실행됩니다.")
