# -*- coding: utf-8 -*-
"""Slides 01-18: cover, TOC, overview, Core OS, Counter/Alarm/Schedule Table."""
from pptx.util import Inches, Pt
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE
from ppt_lib import *


def slide_cover(D):
    prs = D.prs
    s = prs.slides.add_slide(D.blank)
    bg = s.background.fill; bg.solid(); bg.fore_color.rgb = NAVY
    # decorative shapes
    c1 = s.shapes.add_shape(MSO_SHAPE.OVAL, Inches(9.9), Inches(-1.4), Inches(4.8), Inches(4.8))
    c1.fill.solid(); c1.fill.fore_color.rgb = rgb("1D3557"); c1.line.fill.background(); c1.shadow.inherit = False
    c2 = s.shapes.add_shape(MSO_SHAPE.OVAL, Inches(11.4), Inches(4.8), Inches(3.2), Inches(3.2))
    c2.fill.solid(); c2.fill.fore_color.rgb = rgb("274C77"); c2.line.fill.background(); c2.shadow.inherit = False
    bar = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.9), Inches(1.55), Inches(1.1), Inches(0.08))
    bar.fill.solid(); bar.fill.fore_color.rgb = rgb("5FA8E8"); bar.line.fill.background(); bar.shadow.inherit = False
    D.text(s, 0.9, 1.8, 10.5, 0.4, "AUTOSAR CLASSIC PLATFORM R4.4 · STUDY NOTE", size=13, bold=True, color=rgb("8FC3F2"))
    D.text(s, 0.9, 2.3, 11.0, 1.1, "AUTOSAR OS 정리", size=48, bold=True, color=WHITE)
    D.text(s, 0.9, 3.45, 10.8, 0.9, "Core OS부터 보호 · 멀티코어 · IOC · 심화 노트까지\n한 덱으로 정리한 OS 스터디 자료", size=18, color=rgb("C9D8EA"), spacing=1.25)
    # pills
    pills = ["Core OS", "Schedule Table", "Protection 3종", "Multi-Core / IOC", "Hooks / Generation", "심화 노트 10선"]
    x = 0.9
    for p in pills:
        w = 0.22 + 0.105 * len(p)
        D.pill(s, x, 4.85, w, 0.36, p, fill=rgb("1E3350"), color=rgb("BFD7EE"), size=10.5)
        x += w + 0.16
    D.text(s, 0.9, 6.75, 10.0, 0.3, "근거: SWS OS / SRS OS / EXP Interrupt Handling / SWS RTE · SWS OS R4.4", size=10, color=rgb("7FA1C4"))
    s.notes_slide.notes_text_frame.text = (
        "AUTOSAR Classic Platform R4.4 OS 스터디 문서를 발표/복습용으로 재구성한 덱입니다. "
        "대상 독자는 OS 기본 개념을 한 번 훑고 보호·멀티코어·심화 주제까지 연결해서 이해하려는 엔지니어입니다. "
        "모든 내용은 STUDY/OS 폴더의 기존 정리 문서에서만 가져왔고, 슬라이드 푸터에 원문 절/쪽을 표기했습니다.")


def slide_toc(D):
    s = D.new_slide("Contents", "목차", "STUDY/OS/05_Notes/README.md · 99_Cheatsheet",
                    "6개 파트 + 부록으로 구성했습니다. 1~5는 OS 본편, 6은 심화 노트 요약과 부록입니다.")
    items = [
        ("01", "OS 개요 & Core OS", "03–10", "계층 위치, OSEK↔AUTOSAR 관계, Task/ISR/스케줄링, Interrupt 처리와 책임"),
        ("02", "Counter · Alarm · Schedule Table", "11–18", "시간 소스, Alarm action, Schedule Table 구조·상태·동기화·제약"),
        ("03", "OS-Application & Protection", "19–29", "OS-App/Partition, Trusted, Memory/Timing/Service Protection, Stack Monitoring"),
        ("04", "Multi-Core & IOC", "30–36", "코어 기동·종료, cross-core 규칙, Spinlock, IOC semantic/API/callback"),
        ("05", "Hooks · Scalability · API/Config · Generation", "37–43", "Hook 순서, SC1~4, API 지도, 설정 컨테이너, OS 생성/일관성 검사"),
        ("06", "심화 노트 & 부록", "44–54", "ExclusiveArea↔SchM, Resource PCP, OSAL/RTE, OSEK↔AUTOSAR, 용어/오류코드/인덱스"),
    ]
    y = 1.55
    for i, (num, title, rng, desc) in enumerate(items):
        fill = PANEL if i % 2 == 0 else PALE_BLUE
        D.panel(s, 0.7, y, 11.95, 0.78, fill=fill, accent=BLUE if i % 2 == 0 else DEEP_BLUE, border=BORDER)
        D.badge(s, 0.88, y + 0.17, 0.62, 0.44, num, NAVY, WHITE, size=13)
        D.text(s, 1.68, y + 0.12, 5.9, 0.34, title, size=15, bold=True, color=NAVY)
        D.text(s, 1.68, y + 0.45, 7.4, 0.28, desc, size=10.5, color=MUTED)
        D.text(s, 10.85, y + 0.22, 1.55, 0.34, f"p.{rng}", size=12, bold=True, color=BLUE, align=PP_ALIGN.RIGHT)
        y += 0.885


def slide_os_position(D):
    s = D.new_slide("01 · OS 개요 & Core OS", "OS의 위치 — AUTOSAR 계층 구조",
                    "EXP Layered Software Architecture 2~4 · SWS OS 1, 2, 4.3",
                    "OS는 BSW의 시스템 서비스 계층 최하단에 있습니다. SWC는 OS API를 직접 호출하지 않고 RTE를 통해서만 실행 환경에 접근합니다.")
    layers = [
        ("Application SWC", "SWC / Runnable / Port", rgb("DCEAF7"), DEEP_BLUE),
        ("RTE", "VFB 구현 · Runnable ↔ OS Task 매핑 · 통신 · SchM 생성", rgb("E3EFFA"), BLUE),
        ("BSW", "Services · ECU Abstraction · Complex Drivers", rgb("EDEFF3"), GRAY),
        ("OS (Services)", "Task / ISR 스케줄링 · Event · Resource/Spinlock · Alarm · ScheduleTable · Protection · IOC", rgb("FCE9C8"), rgb("9A5B00")),
        ("MCAL", "MCU / Timer / Interrupt controller / Peripheral drivers", rgb("EDEFF3"), GRAY),
        ("Hardware", "CPU Core(s) · Memory · Peripherals", rgb("E2E8F0"), GRAY),
    ]
    y = 1.62
    heights = [0.62, 0.72, 0.58, 0.92, 0.58, 0.5]
    for (name, desc, fill, col), hh in zip(layers, heights):
        hl = name.startswith("OS")
        D.box(s, 0.75, y, 5.9, hh, "", fill=fill, border=rgb("9A5B00") if hl else BORDER, line_width=2.0 if hl else 1.0)
        D.text(s, 0.95, y + 0.06, 1.75, hh - 0.1, name, size=13 if hl else 12, bold=True, color=col if not hl else rgb("7A4600"),
               anchor=MSO_ANCHOR.MIDDLE)
        D.text(s, 2.75, y + 0.05, 3.78, hh - 0.08, desc, size=10.5 if hl else 10, color=GRAY if not hl else rgb("7A4600"),
               anchor=MSO_ANCHOR.MIDDLE)
        y += hh + 0.1
    D.bullets(s, 7.05, 1.62, 5.65, 5.1, [
        ("**OS는 BSW의 시스템 서비스** — Task/ISR 스케줄링, 동기화, 시간(Alarm/ScheduleTable), 보호, 통신(IOC)을 담당", 0),
        ("**SWC는 OS API를 직접 호출하지 않는다** — RTE가 Runnable을 OS Task/Event에 매핑", 0),
        ("RTE는 OS 서비스를 대신 호출해 Runnable을 실행하고, **SchM(BSW Scheduler)은 RTE가 함께 생성하는 BSW 통합 계층**", 0),
        ("**정적 설정** — Task/ISR/Resource/Spinlock/Alarm 등 모든 OS 객체는 빌드 타임에 정의(동적 생성·동적 메모리 없음)", 0),
        ("연계 정리: OSAL & OS↔RTE, Exclusive Area ↔ SchM", 0, {"color": DEEP_BLUE, "size": 12}),
    ], size=13.5)
    D.note(s, 7.05, 5.95, 5.65, 0.72,
           "키워드: **정적 설정 · 고정 우선순위 선점 · Protection 3종 · Multi-Core + IOC**", kind="info", size=11.5)
    s.notes_slide.notes_text_frame.text = (
        "AUTOSAR 아키텍처는 Application/SWC → RTE → BSW(OS 포함) → MCAL → HW 순입니다. "
        "OS는 BSW Services의 최하단 시스템 서비스로, RTE가 Runnable을 OS Task에 매핑하고 OS 서비스를 호출합니다. "
        "SWC는 OS API를 직접 부를 수 없고, 모든 OS 객체는 ECU 설정 시 정적으로 정의됩니다.")


def slide_osek_vs_autosar(D):
    s = D.new_slide("01 · OS 개요 & Core OS", "OSEK OS ↔ AUTOSAR OS — 상위 호환 + 확장 + 제한",
                    "SWS OS 1 (p12), 7.1 (p36~39), 12.6~12.7 (p269~270) · 05_Notes/OSEK_vs_AUTOSAR_OS.md",
                    "AUTOSAR OS는 OSEK/VDX OS API와 backward compatible해야 합니다(SWS_Os_00001). "
                    "동시에 AUTOSAR 확장이 추가되고, 일부 OSEK 동작은 제한되거나 명확화되었습니다.")
    cards = [
        ("OSEK/VDX OS (ISO 17356-3)", "Backward compatible API", BLUE, PALE_BLUE, [
            "`SWS_Os_00001`: OSEK OS API와 backward compatible",
            "Task (Basic/Extended), ISR (Cat1/Cat2)",
            "Event, Resource (PCP), Counter, Alarm",
            "Interrupt services (Disable/Suspend …)",
            "SWS OS Ch8에 함수 정의가 없는 API가 다수",
        ]),
        ("AUTOSAR 확장", "OS가 추가로 제공하는 것", GREEN, PALE_GREEN, [
            "Schedule Table + 동기화 (Implicit/Explicit)",
            "OS-Application & Protection 3종, TrustedFunction",
            "Multi-Core (StartCore, ShutdownAllCores, Spinlock)",
            "IOC, Stack Monitoring, SWFRT",
            "Peripheral/Interrupt source API, app hooks, Asyn API",
        ]),
        ("제한 · 명확화", "OSEK과 다르게 동작하는 지점", AMBER, PALE_AMBER, [
            "Alarm Callback은 **SC1 전용** (`SWS_Os_00242`)",
            "SetRelAlarm increment=0 → `E_OS_VALUE`",
            "첫 StartOS()는 반환하지 않음 (`SWS_Os_00424`)",
            "ShutdownHook 반환 후 interrupt disable + endless loop",
            "OSEK undefined behaviour를 명시적으로 규정",
        ]),
    ]
    x = 0.7
    for title, sub, accent, fill, bodies in cards:
        D.panel(s, x, 1.55, 3.9, 3.85, fill=fill, border=BORDER, accent=accent)
        D.text(s, x + 0.24, 1.68, 3.45, 0.34, title, size=14.5, bold=True, color=NAVY)
        D.text(s, x + 0.24, 2.02, 3.45, 0.28, sub, size=10.5, bold=True, color=accent)
        D.bullets(s, x + 0.2, 2.42, 3.55, 2.9, bodies, size=11.5, space_after=5)
        x += 4.12
    D.note(s, 0.7, 5.62, 11.95, 0.95,
           "**SWS OS Ch8은 AUTOSAR 확장 API 중심**: `ActivateTask`, `GetResource`, `SetRelAlarm` 등 OSEK 기본 API는 Ch8 함수 정의에 없고 "
           "OSEK/ISO 17356-3 정의 + SWS OS 7.1.2의 backward compatibility 요구를 따른다.", kind="info", size=11.5)
    s.notes_slide.notes_text_frame.text = (
        "AUTOSAR OS는 OSEK/VDX OS를 기반으로 API 호환성을 유지합니다. "
        "그러나 OSEK과 100% 동일한 것은 아니고, Alarm Callback은 SC1에서만 허용되는 등 제한이 있고, ScheduleTable 동기화·Protection·Multi-Core·IOC 같은 확장이 추가됩니다. "
        "SWS OS Ch8을 보면 ActivateTask나 GetResource가 없는 이유도 OSEK API를 다시 정의하지 않기 때문입니다.")


def slide_task(D):
    s = D.new_slide("01 · OS 개요 & Core OS", "Task — Basic vs Extended, 상태 전이",
                    "SWS OS 7.1 (p36~39), 7.6 · SRS OS 4.2 · 06_Diagrams/01_task_states.md",
                    "Task는 OS 스케줄링의 기본 단위입니다. Basic은 스스로 block할 수 없고, Extended는 WaitEvent로 WAITING 상태가 될 수 있습니다.")
    D.table(s, 0.65, 1.58, 5.9, 3.2,
            ["항목", "Basic Task", "Extended Task"],
            [["WaitEvent / block", "불가", "가능"],
             ["Event 사용", "불가", "가능"],
             ["상태", "SUSPENDED / READY / RUNNING", "3개 + WAITING"],
             ["전형적 매핑", "Cat1 runnable, BSW main function", "Cat2 runnable, 복잡한 시퀀스"],
             ["종료", "TerminateTask()", "TerminateTask() 또는 event 대기"]],
            col_widths=[1.35, 2.2, 2.35], font_size=10.5, header_size=11,
            row_heights=[0.42, 0.5, 0.5, 0.5, 0.55, 0.55])
    D.note(s, 0.65, 5.05, 5.9, 0.86,
           "Task 우선순위·스케줄 방식·activation 수·autostart는 `OsTask` 설정(Ch10)에서 정적으로 정의", kind="info", size=11)
    # state diagram
    D.box(s, 7.2, 2.2, 1.75, 0.62, "SUSPENDED", fill=rgb("EEF2F7"), border=MUTED, text_color=NAVY, size=11, bold=True)
    D.box(s, 10.05, 2.2, 1.75, 0.62, "READY", fill=PALE_BLUE, border=BLUE, text_color=DEEP_BLUE, size=11, bold=True)
    D.box(s, 10.05, 4.35, 1.75, 0.62, "RUNNING", fill=rgb("FCE9C8"), border=AMBER, text_color=rgb("7A4600"), size=11, bold=True)
    D.box(s, 7.2, 4.35, 1.75, 0.62, "WAITING", fill=PALE_GREEN, border=GREEN, text_color=GREEN, size=11, bold=True)
    D.arrow(s, 8.95, 2.51, 10.05, 2.51, color=BLUE, width=1.8)
    D.text(s, 8.92, 2.12, 1.2, 0.28, "ActivateTask", size=9, color=DEEP_BLUE, align=PP_ALIGN.CENTER)
    D.arrow(s, 10.88, 2.82, 10.88, 4.35, color=BLUE, width=1.8)
    D.text(s, 10.05, 3.32, 0.8, 0.28, "dispatch", size=9, color=DEEP_BLUE, align=PP_ALIGN.CENTER)
    D.arrow(s, 11.45, 4.35, 11.45, 2.82, color=AMBER, width=1.8)
    D.text(s, 11.5, 3.32, 0.95, 0.28, "preempt", size=9, color=AMBER, align=PP_ALIGN.CENTER)
    D.arrow(s, 10.05, 4.66, 8.95, 4.66, color=GREEN, width=1.8)
    D.text(s, 9.0, 4.27, 1.05, 0.28, "WaitEvent", size=9, color=GREEN, align=PP_ALIGN.CENTER)
    D.arrow(s, 8.45, 4.35, 10.3, 2.82, color=GREEN, width=1.8)
    D.text(s, 8.55, 3.28, 1.15, 0.28, "SetEvent", size=9, color=GREEN, align=PP_ALIGN.CENTER)
    # terminate path around bottom-left
    D.arrow(s, 11.3, 4.97, 11.3, 5.45, color=MUTED, width=1.6, head=False)
    D.arrow(s, 11.3, 5.45, 6.55, 5.45, color=MUTED, width=1.6, head=False)
    D.arrow(s, 6.55, 5.45, 6.55, 2.51, color=MUTED, width=1.6, head=False)
    D.arrow(s, 6.55, 2.51, 7.2, 2.51, color=MUTED, width=1.6)
    D.text(s, 7.35, 5.58, 3.9, 0.3, "TerminateTask() / ChainTask()", size=9.5, color=MUTED)
    D.text(s, 6.95, 1.78, 5.3, 0.3, "Extended Task만 WAITING 가능 · Waiting은 event 대기", size=9.5, color=MUTED, align=PP_ALIGN.CENTER)
    s.notes_slide.notes_text_frame.text = (
        "Basic Task는 스스로 block할 수 없고 Event를 사용할 수 없으며, Extended Task는 WaitEvent로 WAITING 상태에 들어갔다가 SetEvent로 READY가 됩니다. "
        "실행 중 TerminateTask/ChainTask로 종료하거나 선점되면 READY로 돌아갑니다. "
        "상태는 SUSPENDED, READY, RUNNING, WAITING 4가지입니다.")


def slide_scheduling(D):
    s = D.new_slide("01 · OS 개요 & Core OS", "스케줄링 — 고정 우선순위 선점",
                    "SWS OS 7.1, 7.9.3 · 06_Diagrams/01_task_states.md",
                    "AUTOSAR OS는 고정 우선순위 기반 선점 스케줄링입니다. 같은 우선순위는 같은 코어 안에서 activation 순서대로 실행되고, 코어 간 순서는 보장되지 않습니다.")
    D.bullets(s, 0.7, 1.6, 5.6, 4.9, [
        ("**고정 우선순위 선점**: 더 높은 우선순위 Task가 READY가 되면 즉시 실행 중인 낮은 우선순위 Task를 선점", 0),
        ("**같은 우선순위**: 같은 코어에서는 activation 순서(FIFO)로 실행. 다른 코어 간 실행 순서는 보장되지 않음", 0),
        ("**Non-preemptive Task**: 같은 코어에서 선점되지 않음. 다른 코어의 Task와는 병렬 실행 가능", 0),
        ("**`Schedule()`**: 명시적 재스케줄 지점. Non-preemptive Task도 Schedule을 호출하면 더 높은 우선순위 Task에 양보", 0),
        ("**Static configuration**: 우선순위·preemptive/non-preemptive·activation 횟수·autostart는 `OsTask`에 정적으로 설정", 0),
        ("OS는 코어별로 독립 스케줄 — 다른 코어의 우선순위는 내 스케줄에 영향을 주지 않음", 0),
    ], size=13)
    # timeline
    D.text(s, 6.55, 1.62, 6.0, 0.3, "선점(preemption) 타임라인", size=12.5, bold=True, color=NAVY)
    # time axis
    D.arrow(s, 6.7, 5.0, 12.55, 5.0, color=MUTED, width=1.2)
    D.text(s, 11.95, 5.08, 0.6, 0.26, "time", size=9, color=MUTED)
    # Low first
    D.box(s, 6.8, 3.55, 2.15, 0.5, "Low 실행", fill=rgb("E2E8F0"), border=MUTED, size=10.5, bold=True, text_color=GRAY)
    # High preempts
    D.box(s, 8.95, 2.45, 2.05, 0.5, "High 실행", fill=rgb("FCE9C8"), border=AMBER, size=10.5, bold=True, text_color=rgb("7A4600"))
    # Low resumes
    D.box(s, 11.0, 3.55, 1.5, 0.5, "Low 재개", fill=rgb("E2E8F0"), border=MUTED, size=10.5, bold=True, text_color=GRAY)
    # dashed preempt lines
    D.arrow(s, 8.95, 2.05, 8.95, 4.95, color=AMBER, width=1.3, dashed=True, head=False)
    D.arrow(s, 11.0, 2.05, 11.0, 4.95, color=BLUE, width=1.3, dashed=True, head=False)
    D.text(s, 8.7, 1.72, 1.6, 0.28, "ActivateTask(High)", size=8.5, color=AMBER, align=PP_ALIGN.CENTER)
    D.text(s, 10.25, 1.72, 1.45, 0.28, "High 종료", size=8.5, color=BLUE, align=PP_ALIGN.CENTER)
    D.badge(s, 6.9, 4.25, 1.9, 0.32, "Low  prio 1", rgb("E2E8F0"), GRAY, size=9.5)
    D.badge(s, 9.1, 3.15, 1.75, 0.32, "High  prio 3", PALE_AMBER, AMBER, size=9.5)
    D.badge(s, 11.08, 4.25, 1.55, 0.32, "Low 재개", PALE_BLUE, DEEP_BLUE, size=9.5)
    D.note(s, 6.55, 5.45, 6.0, 0.72,
           "Ready 상태의 우선순위 순으로 스케줄 · 같은 우선순위 FIFO · Non-preemptive는 양보 시점까지 계속 실행", kind="info", size=10.5)
    s.notes_slide.notes_text_frame.text = (
        "AUTOSAR OS는 고정 우선순위 선점 스케줄링을 사용합니다. 높은 우선순위 Task가 READY가 되면 즉시 낮은 우선순위 Task를 선점합니다. "
        "같은 우선순위는 같은 코어에서 FIFO로 스케줄되며, 멀티코어에서는 코어별로 독립적입니다.")


def slide_isr_compare(D):
    s = D.new_slide("01 · OS 개요 & Core OS", "ISR — Category 1 vs Category 2",
                    "EXP Interrupt Handling Explanation Ch5.1 (p9~10) · SWS OS 7.1 · 01_Concept §4.2",
                    "Category 1 ISR은 OS를 거치지 않아 latency가 낮지만 보호와 이식성이 없고, Category 2 ISR은 OS가 vector table과 wrapper를 관리하며 보호 대상입니다.")
    rows = [
        ["OS 개입", "없음 (OS bypass)", "OS wrapper (종료 시 OS 재진입)"],
        ["OS 상호작용", "enable/disable all interrupts만 가능", "대부분의 OS call 가능 (일부 illegal)"],
        ["Latency", "일반적으로 낮음 (주요 장점)", "일반적으로 높음"],
        ["OS 지원", "없음 · target/compiler 의존", "`ISR(name)` macro, vector table/wrapper 코드 생성 (주요 장점)"],
        ["Interrupt logic 제어", "target 의존", "OS가 제어"],
        ["보호", "불가 → handler는 trusted여야 함", "Memory / Timing / Service Protection 대상"],
        ["다른 thread와 보호", "TASK 쪽 `SuspendAllInterrupts`로 전체 차단", "OS RESOURCE / interrupt disable"],
        ["Runtime 비용", "낮음", "wrapper 비용↑ · OS RAM/ROM 사용↑"],
        ["사용 사례", "제한적: 도착률↑, Cat2로 부족한 latency, 낮은 jitter", "일반 peripheral interrupt (기본/선호)"],
    ]
    D.table(s, 0.65, 1.55, 12.0, 4.9, ["항목", "Category 1", "Category 2"], rows,
            col_widths=[1.65, 4.25, 4.75], font_size=10.5, header_size=11.5,
            row_heights=[0.4] + [0.45] * 9)
    D.note(s, 0.65, 6.52, 12.0, 0.4, "Cat1은 예외적 선택 · Cat1 handler와 전체 interrupt 차단 코드는 trusted여야 하며, 보호가 필요한 시스템에서는 Cat2를 기본으로 사용",
           kind="warn", size=10.5)
    s.notes_slide.notes_text_frame.text = (
        "Category 1 ISR은 OS가 개입하지 않습니다. Interrupt frame만 있고 enable/disable all interrupts 외에는 OS 서비스를 호출할 수 없습니다. "
        "Category 2 ISR은 OS가 vector table과 wrapper를 만들고 memory/timing/service protection을 받습니다.")
    s.shapes[-1].text_frame.paragraphs[0].alignment = PP_ALIGN.LEFT


def slide_isr_flow(D):
    s = D.new_slide("01 · OS 개요 & Core OS", "Interrupt 처리 흐름 — Cat1 vs Cat2",
                    "EXP Interrupt Handling Explanation Ch6.1~6.2 (p11~14) · 06_Diagrams/05_interrupt_flow.md",
                    "Cat1은 Interrupt Frame 안에서 user handler가 바로 실행되고 OS가 개입하지 않습니다. "
                    "Cat2는 vector → OS wrapper → ISR 순으로 실행되고, ISR 종료 후 OS로 재진입해 더 높은 우선순위 Task를 dispatch합니다.")
    # Cat1 row
    D.badge(s, 0.65, 1.55, 1.55, 0.34, "Category 1", rgb("EEF2F7"), NAVY, size=10.5)
    D.text(s, 2.3, 1.58, 6.0, 0.3, "Interrupt Frame Entry → User handler → Frame Exit (OS 개입 없음)", size=10.5, color=MUTED)
    items1 = ["Device\nIRQ", "Interrupt Logic\n+ CPU state", "Vector →\nInterrupt Frame", "User handler\n(dismiss, OS call 불가)", "Frame Exit\nRETI", "Interrupted\nthread 복원"]
    x = 0.65; bw = 1.82; gap = 0.25
    for i, t in enumerate(items1):
        hl = i == 3
        D.box(s, x, 2.02, bw, 0.74, t, fill=rgb("FCE9C8") if hl else rgb("EEF2F7"), border=AMBER if hl else BORDER,
              text_color=rgb("7A4600") if hl else GRAY, size=9.5, bold=hl)
        if i < len(items1) - 1:
            D.arrow(s, x + bw, 2.39, x + bw + gap, 2.39, color=MUTED, width=1.6)
        x += bw + gap
    # Cat2 row
    D.badge(s, 0.65, 3.15, 1.55, 0.34, "Category 2", PALE_BLUE, DEEP_BLUE, size=10.5)
    D.text(s, 2.3, 3.18, 8.0, 0.3, "Vector → OS wrapper → ISR(name) → OS 재진입(Task activation 확인·dispatch) → RETI", size=10.5, color=MUTED)
    items2 = ["Device\nIRQ", "Interrupt Logic\n+ CPU state", "OS wrapper\n(register save)", "ISR(name)\n(dismiss, OS call 가능)", "OS 재진입\nTask activation 확인", "Dispatch\n→ OS exit / RETI"]
    x = 0.65
    for i, t in enumerate(items2):
        hl = i in (2, 4, 5)
        D.box(s, x, 3.62, bw, 0.74, t, fill=PALE_BLUE if hl else rgb("EEF2F7"), border=BLUE if hl else BORDER,
              text_color=DEEP_BLUE if hl else GRAY, size=9.5, bold=hl)
        if i < len(items2) - 1:
            D.arrow(s, x + bw, 3.99, x + bw + gap, 3.99, color=BLUE, width=1.6)
        x += bw + gap
    # takeaway cards
    D.card(s, 0.65, 4.75, 3.85, 1.45, "Cat1 = 빠르지만 OS가 모른다", [
        "Cat1 handler는 trusted OS-Application 소속 필수",
        "보호 불가 → 임계 구역 최소화, 빠른 decouple",
    ], accent=AMBER, fill=PALE_AMBER, title_size=12.5, body_size=10.5)
    D.card(s, 4.72, 4.75, 3.85, 1.45, "Cat2 = OS가 관리·보호", [
        "종료 시 OS 재진입 → Task activation 확인 후 dispatch",
        "memory/timing/service protection 대상",
    ], accent=BLUE, fill=PALE_BLUE, title_size=12.5, body_size=10.5)
    D.card(s, 8.79, 4.75, 3.86, 1.45, "SWC는 interrupt context에서 실행되지 않음", [
        "ISR → RTE callback → ActivateTask / SetEvent",
        "Cat1 ISR은 RTE에 접근 불가 (SWS RTE 4.2.4)",
    ], accent=GREEN, fill=PALE_GREEN, title_size=12.5, body_size=10.5)
    s.notes_slide.notes_text_frame.text = (
        "Cat1은 Interrupt Frame 안에서 handler가 바로 실행되고 OS가 전혀 개입하지 않습니다. "
        "Cat2는 OS wrapper를 거쳐 ISR(name)이 실행되고, ISR 종료 시 OS로 재진입해 Task activation을 확인한 뒤 더 높은 우선순위 Task를 dispatch합니다. "
        "SWC Runnable은 interrupt context에서 실행되지 않고 RTE callback을 통해 task context로 전환됩니다.")


def slide_int_config(D):
    s = D.new_slide("01 · OS 개요 & Core OS", "Interrupt 설정 책임과 Critical Section",
                    "EXP Interrupt Handling Ch4, Ch7.3, Ch8 (p7~8, p15~22) · 01_Concept §4.3, §4.6~4.7",
                    "Interrupt 설정은 OS, BSW Scheduler(SchM), Device driver가 나눠 맡습니다. "
                    "critical section 보호는 Suspend/Resume all interrupts 방식과 OS Resource 방식이 있고, 각각 장단점이 있습니다.")
    cards = [
        ("OS", "vector · priority · category · name", BLUE, PALE_BLUE, [
            "허용 조합(priority/vector/category)을 보장",
            "vector table + Cat2 wrapper + interrupt logic 코드 생성",
            "RESOURCE를 참조하는 모든 TASK/ISR을 알아야 함",
            "Cat1은 target/compiler 의존",
        ]),
        ("BSW Scheduler (SchM)", "critical section enter/exit 코드 생성", GREEN, PALE_GREEN, [
            "정의된 interrupt OS object ref",
            "critical section을 쓰는 다른 TASK/ISR ref",
            "필요 시 RESOURCE를 생성해 OS config로 전달",
            "OS object의 priority/type을 알아야 적절한 코드 생성",
        ]),
        ("Device driver", "handler C 코드 직접 작성", AMBER, PALE_AMBER, [
            "C handler의 name/category가 OS XML과 일치해야 함",
            "Cat1은 vector address가 필요할 수 있음",
            "Device interrupt enable bit 설정",
            "interrupt handler는 driver 안에 두고 thunk 금지",
        ]),
    ]
    x = 0.65
    for title, sub, accent, fill, items in cards:
        D.panel(s, x, 1.55, 3.9, 2.85, fill=fill, border=BORDER, accent=accent)
        D.text(s, x + 0.22, 1.67, 3.45, 0.32, title, size=14, bold=True, color=NAVY)
        D.text(s, x + 0.22, 2.0, 3.45, 0.28, sub, size=9.8, bold=True, color=accent)
        D.bullets(s, x + 0.2, 2.36, 3.55, 1.95, items, size=10.8, space_after=3)
        x += 4.12
    D.text(s, 0.65, 4.58, 6.0, 0.32, "BSW Scheduler의 Critical Section 구현 선택지", size=13, bold=True, color=NAVY)
    D.table(s, 0.65, 4.98, 8.3, 1.5,
            ["방식", "장점", "단점 / 제약"],
            [["Suspend/Resume all interrupts", "설정 단순 · app 지식 거의 불필요", "critical section 길면 high-priority blocking time↑"],
             ["OS RESOURCE", "high-priority가 보내는 시간↓", "TASK/ISR/RESOURCE 정보 필요 · OS에 전달"],
             ["Suspend/Resume OS interrupts", "RESOURCE 지식 불필요", "모든 critical section에서 모든 TASK/Cat2 차단"]],
            col_widths=[2.15, 2.5, 3.65], font_size=9.8, header_size=10, row_heights=[0.36, 0.38, 0.38, 0.38])
    D.note(s, 9.15, 4.98, 3.5, 1.5,
           "Cat1 decouple에 BSW Scheduler를 쓰면 **Suspend/Resume all interrupts만 허용**.\n\n"
           "SuspendAllInterrupts는 timing monitoring timer까지 막으므로 해당 코드는 **trusted**여야 한다.", kind="warn", size=10.2)
    D.text(s, 0.65, 6.55, 12.0, 0.3, "Cat2 ↔ TASK 보호는 OS RESOURCE가 최선 · 같은 우선순위 Cat2끼리는 동시 실행되지 않으므로 보호 불필요", size=10.2, color=MUTED)
    s.notes_slide.notes_text_frame.text = (
        "Interrupt 설정 책임은 OS(vector/priority/category/name, 코드 생성), BSW Scheduler(critical section enter/exit), Device driver(handler C 코드와 device 설정)로 나뉩니다. "
        "BSW Scheduler의 critical section은 Suspend/Resume all interrupts 또는 OS Resource로 구현할 수 있고, Cat1 decouple 용도라면 all interrupts 방식만 허용됩니다.")


def slide_event_api(D):
    s = D.new_slide("01 · OS 개요 & Core OS", "Event & 기본 API 요약",
                    "SWS OS 7.1.2 · 06_Diagrams/01_task_states.md §4 · OSEK_vs_AUTOSAR_OS.md",
                    "Event는 Extended Task만 사용할 수 있고 Task에 귀속됩니다. OSEK 기본 API는 SWS OS Ch8에 함수 정의가 없고 OSEK 명세와 backward compatibility 요구를 따릅니다.")
    D.card(s, 0.65, 1.55, 3.9, 2.55, "Task API", [
        "`ActivateTask`, `TerminateTask`, `ChainTask`",
        "`Schedule`, `GetTaskID`, `GetTaskState`",
        "autostart · activation 수 · 우선순위는 `OsTask` 설정",
        "Return: `E_OK`, `E_OS_LIMIT`(activation 한도) 등",
    ], accent=BLUE, fill=PALE_BLUE, title_size=14, body_size=11.3)
    D.card(s, 4.72, 1.55, 3.9, 2.55, "Event API", [
        "`SetEvent(Task, Mask)`, `WaitEvent(Mask)`",
        "`ClearEvent(Mask)`, `GetEvent(Task, &Mask)`",
        "Extended Task만 사용 · event mask",
        "Event는 Task에 귀속 → Task 접근권이 있으면 Event도 접근 가능",
    ], accent=GREEN, fill=PALE_GREEN, title_size=14, body_size=11.3)
    D.card(s, 8.79, 1.55, 3.86, 2.55, "Interrupt 서비스", [
        "`DisableAllInterrupts` / `EnableAllInterrupts`",
        "`SuspendAllInterrupts` / `ResumeAllInterrupts`",
        "`SuspendOSInterrupts` / `ResumeOSInterrupts`",
        "Multi-core에서도 호출한 코어에만 영향",
    ], accent=AMBER, fill=PALE_AMBER, title_size=14, body_size=11.3)
    D.panel(s, 0.65, 4.35, 12.0, 2.15, fill=PANEL, accent=PURPLE)
    D.text(s, 0.9, 4.48, 11.5, 0.32, "API 위치 구분 — SWS OS Ch8에 무엇이 있나?", size=13.5, bold=True, color=NAVY)
    D.table(s, 0.9, 4.9, 11.5, 1.4,
            ["구분", "대표 API", "정의 위치"],
            [["OSEK 기반 (Ch8에 함수 정의 없음)", "ActivateTask, TerminateTask, ChainTask, Schedule, SetEvent, WaitEvent, GetResource, ReleaseResource, SetRelAlarm, SetAbsAlarm, Disable/SuspendAllInterrupts, StartOS, ShutdownOS …", "OSEK/VDX OS (ISO 17356-3) + `SWS_Os_00001`"],
             ["AUTOSAR 확장 (Ch8에 명시)", "GetApplicationID, CallTrustedFunction, StartScheduleTable*, GetSpinlock*, StartCore, ControlIdle, Read/WritePeripheralX, ActivateTaskAsyn, Ioc* …", "SWS OS Ch8 (p128~193)"]],
            col_widths=[2.55, 6.4, 2.55], font_size=9.5, header_size=10, row_heights=[0.34, 0.5, 0.5])
    s.notes_slide.notes_text_frame.text = (
        "Event는 Extended Task 전용이고 SetEvent/WaitEvent/ClearEvent/GetEvent API를 제공합니다. "
        "Task API와 Event API, 인터럽트 서비스의 기본 동작을 기억하고, SWS OS Ch8에는 OSEK 기본 API가 함수 정의로 다시 나오지 않는다는 점을 이해하는 것이 중요합니다.")


def slide_counter(D):
    s = D.new_slide("02 · Counter · Alarm · Schedule Table", "Counter — 시간의 기준",
                    "SWS OS 7.2, 7.9.25, 8.4.17~19 · OS_Entities.md §2 · 03_OS_Spec §3.3",
                    "Counter는 Alarm과 ScheduleTable의 시간 기준(tick source)입니다. Hardware counter와 software counter가 있고, OS-Application 소속 코어에서만 증가합니다.")
    D.bullets(s, 0.7, 1.6, 6.2, 4.9, [
        ("**정의**: tick/count 소스. modulus = `OsCounterMaxAllowedValue + 1`", 0),
        ("**HARDWARE**: timer 기반 (OS internal timer 또는 GPT를 `OsDriver`로 바인딩)", 0),
        ("**SOFTWARE**: `IncrementCounter()`로 증가. alarm action으로 software counter를 증가시키는 cascade 가능", 0),
        ("**설정** (`OsCounter`): `OsCounterMaxAllowedValue`, `OsCounterMinCycle`, `OsCounterTicksPerBase`, `OsCounterType`, `OsCounterSecondsPerTick`", 0),
        ("**API**: `GetCounterValue`, `GetElapsedValue`, `IncrementCounter`", 0),
        ("**Multi-Core**: 소속 OS-App의 코어에서만 증가. 다른 코어에서 조회/증가 불가 → `E_OS_CORE`. Alarm/ScheduleTable은 같은 코어의 Counter에만 바인딩", 0),
    ], size=12.8)
    D.note(s, 0.7, 5.95, 6.2, 0.74, "Software Free Running Timer(SWFRT, 7.2): OS가 timer를 직접 관리하는 자유 실행 counter — `OsTimeConstant` 등 시간 변환과 연결", kind="info", size=10.5)
    # diagram
    D.panel(s, 7.25, 1.6, 5.4, 3.7, fill=PANEL, border=BORDER)
    D.text(s, 7.45, 1.7, 5.0, 0.3, "Counter가 쓰이는 곳", size=12.5, bold=True, color=NAVY)
    D.box(s, 7.5, 2.25, 2.15, 0.72, "HW Timer / GPT\n`OsDriver`", fill=rgb("EEF2F7"), border=BORDER, text_color=GRAY, size=10.5)
    D.box(s, 9.95, 2.25, 2.35, 0.72, "IncrementCounter()\n(Software Counter)", fill=rgb("EEF2F7"), border=BORDER, text_color=GRAY, size=10.5)
    D.box(s, 7.9, 3.4, 4.1, 0.7, "Counter\nmodulus = MaxAllowedValue + 1", fill=PALE_BLUE, border=BLUE, text_color=DEEP_BLUE, size=11.5, bold=True)
    D.arrow(s, 8.55, 2.97, 8.75, 3.4, color=BLUE, width=1.7)
    D.arrow(s, 11.1, 2.97, 10.75, 3.4, color=BLUE, width=1.7)
    D.box(s, 7.45, 4.5, 2.3, 0.55, "Alarm", fill=PALE_AMBER, border=AMBER, text_color=rgb("7A4600"), size=11.5, bold=True)
    D.box(s, 10.15, 4.5, 2.3, 0.55, "Schedule Table", fill=PALE_GREEN, border=GREEN, text_color=GREEN, size=11.5, bold=True)
    D.arrow(s, 9.25, 4.1, 8.6, 4.5, color=BLUE, width=1.6)
    D.arrow(s, 10.65, 4.1, 11.3, 4.5, color=BLUE, width=1.6)
    D.text(s, 7.25, 5.45, 5.4, 0.55, "Alarm: 선택된 Counter에 연결\nScheduleTable: 정확히 하나의 Counter로 구동", size=10.5, color=MUTED)
    s.notes_slide.notes_text_frame.text = (
        "Counter는 시간의 기준입니다. HARDWARE는 timer 기반이고 SOFTWARE는 IncrementCounter로 증가합니다. "
        "Counter modulus는 OsCounterMaxAllowedValue + 1이며, Alarm과 ScheduleTable은 반드시 같은 코어의 Counter에 바인딩됩니다.")


def slide_alarm(D):
    s = D.new_slide("02 · Counter · Alarm · Schedule Table", "Alarm — Counter 만료 시 동작",
                    "SWS OS 7.1.2, 7.9.27, 8.4 · OS_Entities.md §2 · 05_Notes/OSEK_vs_AUTOSAR_OS.md",
                    "Alarm은 Counter 값이 특정 지점에 도달하면 네 가지 action 중 하나를 수행합니다. "
                    "Alarm Callback은 SC1에서만 허용되고, SetRelAlarm의 increment가 0이면 E_OS_VALUE를 반환합니다.")
    actions = [
        ("ActivateTask", "Task 활성화", BLUE, PALE_BLUE),
        ("SetEvent", "Task event 설정", GREEN, PALE_GREEN),
        ("Callback", "callback 함수 실행 (SC1 전용)", AMBER, PALE_AMBER),
        ("IncrementCounter", "다른 Counter 증가 (cascade)", PURPLE, PALE_PURPLE),
    ]
    x = 0.65
    for name, desc, accent, fill in actions:
        D.panel(s, x, 1.55, 2.85, 0.95, fill=fill, border=BORDER, accent=accent)
        D.text(s, x + 0.2, 1.63, 2.55, 0.32, name, size=13, bold=True, color=NAVY)
        D.text(s, x + 0.2, 1.98, 2.55, 0.3, desc, size=10, color=GRAY)
        x += 2.98
    D.panel(s, 0.65, 2.75, 5.85, 2.4, fill=PANEL, accent=BLUE)
    D.text(s, 0.88, 2.86, 5.4, 0.3, "Relative vs Absolute", size=13, bold=True, color=NAVY)
    D.box(s, 0.9, 3.28, 5.35, 0.62, "SetRelAlarm(Alarm, increment, cycle)  — now 기준 상대", fill=PALE_BLUE, border=BLUE, text_color=DEEP_BLUE, size=11, bold=True)
    D.box(s, 0.9, 4.0, 5.35, 0.62, "SetAbsAlarm(Alarm, start, cycle)  — 절대 counter value 기준", fill=PALE_BLUE, border=BLUE, text_color=DEEP_BLUE, size=11, bold=True)
    D.text(s, 0.9, 4.7, 5.35, 0.3, "CancelAlarm · GetAlarm · GetAlarmBase", size=10.5, color=MUTED)
    D.panel(s, 6.75, 2.75, 5.9, 2.4, fill=PANEL, accent=AMBER)
    D.text(s, 6.98, 2.86, 5.5, 0.3, "제약 · 주의사항", size=13, bold=True, color=NAVY)
    D.bullets(s, 6.95, 3.25, 5.55, 1.85, [
        "Alarm은 **같은 코어의 Counter**에만 바인딩 (다른 코어 Counter → 오프라인 오류)",
        "만료 시 다른 코어의 Task activation / Event set은 가능",
        "**Alarm Callback은 SC1 전용** (`SWS_Os_00242`) — SC2~4에서 설정 시 일관성 검사 Error",
        "`SetRelAlarm`의 `increment == 0` → `E_OS_VALUE` (`SWS_Os_00304`)",
        "autostart absolute alarm 지원 (`SWS_Os_00476`) · IncrementCounter 순환 chain은 warning",
    ], size=10.5, space_after=3)
    D.note(s, 0.65, 5.42, 12.0, 0.95,
           "**다른 코어 Alarm 조작**: `SetRelAlarm`, `SetAbsAlarm`, `CancelAlarm`, `GetAlarm`, `GetAlarmBase`는 다른 코어의 Alarm에도 사용 가능 (`SWS_Os_00636`~`00640`). "
           "Alarm 자체는 소속 코어에서 처리되고, 만료 action만 다른 코어 Task/Event를 대상으로 할 수 있다.", kind="info", size=10.8)
    s.notes_slide.notes_text_frame.text = (
        "Alarm은 Counter 만료 시 ActivateTask, SetEvent, Callback, IncrementCounter 중 하나를 수행합니다. "
        "Alarm Callback은 SC1에서만 허용되고 SC2 이상에서 설정하면 일관성 검사 오류입니다. SetRelAlarm의 increment가 0이면 E_OS_VALUE입니다.")


def slide_schedule_structure(D):
    s = D.new_slide("02 · Counter · Alarm · Schedule Table", "Schedule Table — 구조",
                    "SWS OS 7.3.1~7.3.2 (p40~46) · 06_Diagrams/02_schedule_table.md",
                    "ScheduleTable은 offset으로 정의된 Expiry Point 집합과 Duration으로 구성됩니다. "
                    "각 Expiry Point에서 Task activation을 먼저 수행하고 event를 setting합니다.")
    # timeline
    D.panel(s, 0.65, 1.55, 12.0, 2.55, fill=PANEL, border=BORDER)
    D.text(s, 0.9, 1.64, 6.0, 0.28, "Schedule Table T  (Duration = 50 tick)", size=12, bold=True, color=NAVY)
    axis_y = 3.55
    D.arrow(s, 0.95, axis_y, 12.35, axis_y, color=MUTED, width=1.5)
    D.text(s, 11.95, 3.6, 0.6, 0.24, "tick", size=8.5, color=MUTED)
    eps = [(4, "EP1", "Task A"), (12, "EP2", "Event : Task C"), (20, "EP3", "Task A, E"), (32, "EP4", "Event : Task C, E"), (40, "EP5", "Task B, F")]
    # scale: tick 0 at x=1.05, tick 50 at x=11.45 -> 0.208 in/tick
    def tx(t): return 1.05 + 0.208 * t
    for off, name, act in eps:
        x = tx(off)
        D.arrow(s, x, axis_y - 0.03, x, axis_y, color=BLUE, width=1.5, head=False)
        c = s.shapes.add_shape(MSO_SHAPE.OVAL, Inches(x - 0.09), Inches(axis_y - 0.09), Inches(0.18), Inches(0.18))
        c.fill.solid(); c.fill.fore_color.rgb = BLUE; c.line.fill.background(); c.shadow.inherit = False
        D.box(s, x - 0.75, 2.02, 1.5, 0.72, f"{name}  offset {off}\n{act}", fill=PALE_BLUE, border=BLUE, text_color=DEEP_BLUE, size=9.0, bold=False)
        D.text(s, x - 0.5, 3.72, 1.0, 0.24, str(off), size=9, color=DEEP_BLUE, bold=True, align=PP_ALIGN.CENTER)
    xe = tx(40); xend = tx(50)
    # final delay bracket
    D.arrow(s, xe, 2.9, xend, 2.9, color=AMBER, width=1.3, head=False)
    D.arrow(s, xend, 2.9, xe, 2.9, color=AMBER, width=1.3, head=False)
    D.text(s, xe + 0.02, 2.63, xend - xe - 0.04, 0.24, "Final Delay 10", size=8.5, color=AMBER, bold=True, align=PP_ALIGN.CENTER)
    D.text(s, xend - 0.35, 3.96, 1.2, 0.24, "logical end 50", size=9, color=AMBER, bold=True)
    D.arrow(s, xend, axis_y, xend, 3.9, color=AMBER, width=1.2, dashed=True, head=False)
    D.text(s, 1.05, 2.82, 2.2, 0.24, "Initial Offset = 4", size=9, color=BLUE, bold=True)
    # term table
    D.table(s, 0.65, 4.28, 12.0, 2.25,
            ["용어", "의미", "비고"],
            [["Expiry Point (EP)", "Task activation / Event setting을 수행하는 시점", "EP는 task activation 또는 event setting을 최소 1개 포함"],
             ["Offset", "Schedule Table 시작 기준 tick", "0 ~ MaxAllowedValue"],
             ["Duration", "Schedule Table의 modulus (한 주기 tick 수)", "repeating이면 한 주기"],
             ["Initial Offset", "첫 Expiry Point의 offset", "0 또는 MinCycle ~ MaxAllowedValue"],
             ["Final Delay", "마지막 EP ~ logical end 사이 tick", "single-shot: 0~Max / repeating: MinCycle~Max"],
             ["Delay", "인접 Expiry Point 사이 tick", "MinCycle ~ MaxAllowedValue"]],
            col_widths=[1.9, 5.3, 4.8], font_size=10, header_size=10.5,
            row_heights=[0.34, 0.33, 0.3, 0.3, 0.3, 0.3, 0.3])
    s.notes_slide.notes_text_frame.text = (
        "ScheduleTable은 Expiry Point 집합으로 구성됩니다. 각 EP는 offset과 Task activation, Event setting을 가집니다. "
        "Duration은 table modulus이고, 마지막 EP 이후 Final Delay가 지나면 logical end에 도달합니다.")


def slide_schedule_state_api(D):
    s = D.new_slide("02 · Counter · Alarm · Schedule Table", "Schedule Table — 상태와 제어 API",
                    "SWS OS 7.3.2.3~7.3.2.5 (p42~46) · 8.4.9~8.4.16 (p142~152) · 06_Diagrams/02_schedule_table.md",
                    "ScheduleTable 상태는 STOPPED, RUNNING, NEXT와 explicit sync용 WAITING, RUNNING_AND_SYNCHRONOUS가 있습니다. "
                    "제어 API는 시작/정지/전환과 explicit sync용 API로 나뉩니다.")
    # state diagram boxes
    D.panel(s, 0.65, 1.55, 6.1, 3.15, fill=PANEL, border=BORDER)
    D.text(s, 0.88, 1.65, 5.5, 0.3, "상태 전이 (기본)", size=12, bold=True, color=NAVY)
    D.box(s, 0.95, 2.45, 1.65, 0.58, "STOPPED", fill=rgb("EEF2F7"), border=MUTED, text_color=GRAY, size=10.5, bold=True)
    D.box(s, 3.05, 2.45, 1.65, 0.58, "RUNNING", fill=PALE_BLUE, border=BLUE, text_color=DEEP_BLUE, size=10.5, bold=True)
    D.box(s, 5.05, 2.45, 1.45, 0.58, "NEXT", fill=PALE_GREEN, border=GREEN, text_color=GREEN, size=10.5, bold=True)
    D.arrow(s, 2.6, 2.65, 3.05, 2.65, color=BLUE, width=1.6)
    D.text(s, 2.15, 2.17, 1.5, 0.24, "StartAbs/Rel", size=8.2, color=DEEP_BLUE, align=PP_ALIGN.CENTER)
    D.arrow(s, 3.05, 2.88, 2.6, 2.88, color=MUTED, width=1.6)
    D.text(s, 2.15, 2.93, 1.45, 0.24, "Stop / single-shot", size=8, color=MUTED, align=PP_ALIGN.CENTER)
    D.arrow(s, 4.7, 2.65, 5.05, 2.65, color=GREEN, width=1.6)
    D.text(s, 4.55, 2.2, 1.0, 0.24, "Next", size=8.2, color=GREEN, align=PP_ALIGN.CENTER)
    D.arrow(s, 5.05, 2.88, 4.7, 2.88, color=GREEN, width=1.4, dashed=True)
    D.text(s, 4.45, 2.98, 1.25, 0.24, "current 종료", size=8, color=GREEN, align=PP_ALIGN.CENTER)
    D.text(s, 0.88, 3.52, 5.6, 0.26, "Explicit synchronization 추가 상태", size=10.5, bold=True, color=NAVY)
    D.box(s, 0.95, 3.92, 1.5, 0.5, "WAITING", fill=PALE_AMBER, border=AMBER, text_color=rgb("7A4600"), size=9.8, bold=True)
    D.box(s, 2.9, 3.92, 2.55, 0.5, "RUNNING_AND_SYNCHRONOUS", fill=PALE_BLUE, border=BLUE, text_color=DEEP_BLUE, size=9.2, bold=True)
    D.arrow(s, 2.45, 4.1, 2.9, 4.1, color=AMBER, width=1.5)
    D.text(s, 2.25, 3.70, 0.9, 0.22, "SyncScheduleTable", size=7.5, color=AMBER, align=PP_ALIGN.CENTER)
    D.text(s, 0.95, 4.48, 5.55, 0.25, "StartScheduleTableSynchron → WAITING · deviation ≤ precision → SYNCHRONOUS", size=8.7, color=MUTED)
    # API table
    api_rows = [
        ["StartScheduleTableAbs(Tbl, Start)", "absolute counter value에서 시작"],
        ["StartScheduleTableRel(Tbl, Offset)", "now + Offset에서 시작 (implicit sync 불가)"],
        ["StopScheduleTable(Tbl)", "즉시 중지"],
        ["NextScheduleTable(Cur, Next)", "현재 table 종료 후 next로 전환"],
        ["GetScheduleTableStatus(Tbl, &St)", "현재 상태 조회"],
        ["StartScheduleTableSynchron(Tbl)", "explicit sync: WAITING으로 시작"],
        ["SyncScheduleTable(Tbl, Value)", "sync count 제공 → deviation 보정"],
        ["SetScheduleTableAsync(Tbl)", "explicit sync 중단 (table은 계속 처리)"],
    ]
    D.table(s, 6.98, 1.55, 5.67, 5.25, ["API", "역할"], api_rows,
            col_widths=[2.55, 3.12], font_size=10, header_size=10.5,
            row_heights=[0.38] + [0.6] * 8)
    s.notes_slide.notes_text_frame.text = (
        "ScheduleTable의 상태 5가지와 API를 연결해서 기억합니다. StopScheduleTable은 즉시 STOPPED로 만들고, "
        "NextScheduleTable은 현재 table의 Final Expiry Point까지 처리한 뒤 Final Delay 후 next table로 넘어갑니다.")


def slide_schedule_sync(D):
    s = D.new_slide("02 · Counter · Alarm · Schedule Table", "Schedule Table — Implicit vs Explicit 동기화",
                    "SWS OS 7.4 (p47~56) · 06_Diagrams/02_schedule_table.md §4",
                    "Implicit synchronization은 drive counter 자체를 sync source로 사용하고, explicit synchronization은 별도 sync counter를 사용합니다.")
    D.table(s, 0.65, 1.58, 12.0, 4.4,
            ["항목", "Implicit Synchronization", "Explicit Synchronization"],
            [["Sync source", "drive counter 자체가 sync counter", "별도의 synchronization counter"],
             ["Duration 조건", "`OsCounterMaxAllowedValue + 1`과 동일 (`SWS_Os_00429`)", "`≤ drive counter modulus` (`SWS_Os_00431`) + `= sync counter modulus` (`SWS_Os_00462`)"],
             ["Tick resolution", "drive counter tick과 동일", "sync counter와 drive counter가 같은 해상도 (`SWS_Os_00463`)"],
             ["시작 방식", "`StartScheduleTableAbs`만 허용 (`StartRel` → E_OS_ID)", "`StartScheduleTableSynchron` → `SyncScheduleTable(Value)`"],
             ["초기 상태", "`RUNNING_AND_SYNCHRONOUS`로 시작", "`StartScheduleTableSynchron` 호출 시 `WAITING`"],
             ["Drift 보정", "counter 자체가 기준을 맞춤", "deviation 계산 → precision 비교 · adjustable EP의 `MaxShorten`/`MaxLengthen`"],
             ["주요 사용", "FlexRay/TTP 등 시간 기반 버스", "주기적 global time sync (sync counter 제공)"],
             ["API 가용 SC", "모든 SC", "explicit sync API는 SC2 / SC4 (`SWS_Os_00525`~`00527`)"],
             ["보조 API", "—", "`SetScheduleTableAsync`로 sync 중단 (table은 계속 처리)"]],
            col_widths=[1.55, 4.35, 6.1], font_size=10.2, header_size=11,
            row_heights=[0.4, 0.42, 0.5, 0.42, 0.42, 0.42, 0.42, 0.36, 0.4, 0.4])
    D.note(s, 0.65, 6.15, 12.0, 0.55,
           "**Implicit**: Duration = counter modulus · 절대 시작만 가능 · 시작 직후 이미 동기 상태. "
           "**Explicit**: 동기 counter 값이 올 때까지 WAITING → deviation이 precision 이내면 RUNNING_AND_SYNCHRONOUS.", kind="info", size=10.5)
    s.notes_slide.notes_text_frame.text = (
        "Implicit sync는 drive counter 자체가 sync source입니다. Duration이 counter 최대값+1이어야 하고 absolute start만 허용합니다. "
        "Explicit sync는 별도 sync counter를 쓰며 StartScheduleTableSynchron으로 WAITING 상태가 된 뒤 SyncScheduleTable로 값을 받아 동기화합니다.")


def slide_explicit_sync(D):
    s = D.new_slide("02 · Counter · Alarm · Schedule Table", "Explicit Sync 동작 — deviation과 보정",
                    "SWS OS 7.4.2.2~7.4.2.3 (p50~55) · 8.4.13~8.4.15",
                    "SyncScheduleTable로 sync count가 제공되면 OS는 현재 table과 sync counter의 deviation을 계산합니다. "
                    "deviation이 precision 이하면 RUNNING_AND_SYNCHRONOUS, 크면 RUNNING 상태로 두고 adjustable expiry point를 shorten/lengthen해 보정합니다.")
    # flow boxes
    steps = [
        ("StartScheduleTableSynchron", "state = WAITING", AMBER, PALE_AMBER),
        ("SyncScheduleTable(Tbl, Value)", "sync count 제공", AMBER, PALE_AMBER),
        ("deviation 계산", "table vs sync counter", BLUE, PALE_BLUE),
        ("deviation ≤ precision?", "Yes → RUNNING_AND_SYNCHRONOUS\nNo → RUNNING", GREEN, PALE_GREEN),
        ("adjustable EP 보정", "behind: shorten min(MaxShorten, dev)\nahead: lengthen min(MaxLengthen, dev)", BLUE, PALE_BLUE),
    ]
    x = 0.65; bw = 2.22; gap = 0.22
    for i, (t, desc, accent, fill) in enumerate(steps):
        D.panel(s, x, 1.6, bw, 0.95, fill=fill, border=BORDER, accent=accent)
        D.text(s, x + 0.15, 1.67, bw - 0.25, 0.3, t, size=9.4, bold=True, color=NAVY)
        D.text(s, x + 0.15, 1.99, bw - 0.25, 0.5, desc, size=8.5, color=GRAY, spacing=0.98)
        if i < len(steps) - 1:
            D.arrow(s, x + bw, 2.07, x + bw + gap, 2.07, color=BLUE, width=1.5)
        x += bw + gap
    # formula panel
    D.panel(s, 0.65, 2.8, 5.85, 2.65, fill=PANEL, accent=BLUE)
    D.text(s, 0.88, 2.9, 5.4, 0.3, "보정 규칙 (`SWS_Os_00420`, `SWS_Os_00421`)", size=12.5, bold=True, color=NAVY)
    D.bullets(s, 0.88, 3.3, 5.45, 2.05, [
        "table이 sync counter보다 **behind** (`TableTicksAhead ≤ TableTicksBehind`) → 다음 adjustable EP를 `delay - min(MaxShorten, Deviation)`",
        "table이 sync counter보다 **ahead** → 다음 adjustable EP를 `delay + min(MaxLengthen, Deviation)`",
        "보정은 **adjustable expiry point**에만 적용",
        "보정이 끝나 deviation ≤ `OsScheduleTblExplicitPrecision`이면 `RUNNING_AND_SYNCHRONOUS`",
        "`SetScheduleTableAsync` → sync 중단, table은 계속 처리 (`RUNNING`)",
    ], size=10.3, space_after=3)
    # constraints table
    D.table(s, 6.72, 2.8, 5.93, 2.65,
            ["구분", "조건 / 오류"],
            [["Precision", "0 ~ Duration 범위 (`SWS_Os_00438`)"],
             ["MaxShorten", "(Offset − MaxShorten) > 이전 EP Offset + MinCycle (`SWS_Os_00436`)"],
             ["MaxLengthen", "< Duration (`SWS_Os_00559`) · 보정 후 < MaxAllowedValue (`SWS_Os_00437`)"],
             ["SyncScheduleTable", "Value ≥ Duration → E_OS_VALUE · STOPPED/NEXT → E_OS_STATE · not EXPLICIT → E_OS_ID"],
             ["SetScheduleTableAsync", "STOPPED/NEXT/WAITING → E_OS_STATE · not EXPLICIT → E_OS_ID"],
             ["NextScheduleTable", "From/To의 `OsScheduleTblSyncStrategy`가 다르면 E_OS_ID (`SWS_Os_00484`)"]],
            col_widths=[1.75, 4.18], font_size=9.6, header_size=10, row_heights=[0.34, 0.32, 0.4, 0.44, 0.45, 0.36, 0.4])
    D.note(s, 0.65, 5.65, 12.0, 0.85,
           "**핵심**: `StartScheduleTableSynchron`이 반환될 때 table은 반드시 `WAITING`(`SWS_Os_00435`). "
           "명시적 동기화 table은 `duration = sync counter modulus`이고, drive/sync counter tick resolution이 같아야 한다.", kind="info", size=10.8)
    s.notes_slide.notes_text_frame.text = (
        "Explicit sync에서는 SyncScheduleTable로 sync count가 들어오면 deviation을 계산합니다. "
        "deviation이 precision 이하이면 RUNNING_AND_SYNCHRONOUS, 아니면 RUNNING 상태에서 adjustable expiry point를 shorten 또는 lengthen해서 점차 맞춰갑니다.")


def slide_sched_example(D):
    s = D.new_slide("02 · Counter · Alarm · Schedule Table", "Schedule Table — 수치 계산 예제",
                    "06_Diagrams/02_schedule_table.md §5 · SWS OS 7.3.2, 8.4.9~8.4.12",
                    "Duration 50, InitialOffset 4, FinalDelay 10인 표를 예로 시작 시점과 반복 시점을 계산합니다. "
                    "StartRel의 Offset은 '지금부터 초기 offset까지'가 아니라 'Offset + InitialOffset' 뒤에 첫 EP가 처리됩니다.")
    D.panel(s, 0.65, 1.55, 4.35, 4.65, fill=PANEL, accent=BLUE)
    D.text(s, 0.88, 1.66, 3.9, 0.32, "예제 설정", size=14, bold=True, color=NAVY)
    D.bullets(s, 0.9, 2.08, 3.9, 3.9, [
        "Duration = **50** tick",
        "Initial Offset = **4**",
        "Final Delay = **10**",
        "EP offsets: 4, 12, 20, 32, 40",
        "repeating schedule table",
        "EP1(4) Task A · EP2(12) Event Task C",
        "EP3(20) Task A,E · EP4(32) Event Task C,E",
        "EP5(40) Task B,F",
    ], size=11.5, space_after=6)
    D.table(s, 5.25, 1.55, 7.4, 3.35,
            ["호출 / 상황", "계산", "결과"],
            [["StartAbs(Tbl, 0)", "counter = 0에서 시작 → EP1 = 0 + InitialOffset 4", "EP1은 counter 4에서 처리"],
             ["StartRel(Tbl, 6) at now=100", "시작 기준 = now + Offset = 106 → EP1 = 106 + InitialOffset 4", "EP1은 counter 110에서 처리"],
             ["EP5(offset 40) 이후", "Final Delay 10 → logical end = 40 + 10 = 50", "logical end에서 도달"],
             ["repeating 다음 주기 EP1", "EP5(40) + Final Delay 10 + InitialOffset 4", "offset 54 (= 4 + 50)에서 다음 EP1"],
             ["NextScheduleTable(Cur, Next)", "Cur Final EP + Cur FinalDelay 후, Next InitialOffset 뒤 Next EP1", "FinalDelay + Next.InitialOffset"]],
            col_widths=[2.15, 3.35, 1.9], font_size=9.8, header_size=10.2,
            row_heights=[0.36, 0.52, 0.52, 0.55, 0.55, 0.55])
    D.note(s, 0.65, 5.15, 12.0, 1.1,
           "**주의**: `StartRel(Tbl, Offset)`에서 Offset은 now로부터의 지연이지만, 첫 Expiry Point는 `Offset + InitialOffset` ticks 후에 처리된다 (`SWS_Os_00278`). "
           "반복 주기는 `Duration`(50)이며, EP1 기준으로 4 → 54 → 104 … 마다 EP1이 처리된다. single-shot이면 Final Delay 후 STOPPED.", kind="info", size=11)
    s.notes_slide.notes_text_frame.text = (
        "예제 계산입니다. StartRel에서 Offset은 now 기준 상대 시작 값이지만, 첫 EP는 Offset + InitialOffset 뒤에 처리됩니다. "
        "반복 주기 table은 마지막 EP 뒤 Final Delay + InitialOffset 후 첫 EP가 다시 처리됩니다.")


def slide_sched_constraints(D):
    s = D.new_slide("02 · Counter · Alarm · Schedule Table", "Schedule Table — 제약과 오류 응답",
                    "SWS OS 7.3.2, 7.4.2, 8.4.9~8.4.16 · OS_Generation_Consistency.md",
                    "ScheduleTable API의 주요 오류 조건과 일관성 검사 조건을 정리합니다. "
                    "특히 implicit sync duration 조건과 implicit table에 StartScheduleTableRel 호출 금지가 핵심입니다.")
    rows = [
        ["구성", "EP 최소 1개 · 각 EP는 task activation 또는 event setting 최소 1개 · Delay/InitialOffset/MinCycle 범위 준수", "`SWS_Os_00401`~`00408`, `00443`"],
        ["Single-shot / repeating", "Final Delay: single-shot 0~MaxAllowedValue · repeating MinCycle~MaxAllowedValue", "`SWS_Os_00427`, `00444`"],
        ["Implicit sync", "Duration = OsCounterMaxAllowedValue + 1 (아니면 일관성 검사 Error) · `StartScheduleTableRel` 호출 시 `E_OS_ID`", "`SWS_Os_00440`, `00429`, `00452`"],
        ["StartScheduleTableRel", "Offset = 0 → `E_OS_VALUE` · Offset > MaxAllowedValue − InitialOffset → `E_OS_VALUE` · 이미 시작됨 → `E_OS_STATE`", "`SWS_Os_00332`, `00276`, `00277`"],
        ["StartScheduleTableAbs", "Start > MaxAllowedValue → `E_OS_VALUE` · STOPPED가 아님 → `E_OS_STATE` · implicit이면 RUNNING_AND_SYNCHRONOUS로 시작", "`SWS_Os_00349`, `00350`, `00351`"],
        ["StopScheduleTable", "invalid ID → `E_OS_ID` · 이미 STOPPED → `E_OS_NOFUNC`", "`SWS_Os_00279`, `00280`"],
        ["NextScheduleTable", "From이 STOPPED/NEXT → `E_OS_NOFUNC` · To가 STOPPED 아님 → `E_OS_STATE` · 다른 counter 또는 다른 sync strategy → `E_OS_ID`", "`SWS_Os_00283`, `00309`, `00330`, `00484`"],
        ["SyncScheduleTable", "not EXPLICIT/invalid → `E_OS_ID` · Value ≥ Duration → `E_OS_VALUE` · STOPPED/NEXT → `E_OS_STATE`", "`SWS_Os_00454`~`00456`"],
        ["SetScheduleTableAsync", "not EXPLICIT/invalid → `E_OS_ID` · STOPPED/NEXT/WAITING → `E_OS_STATE` · RUNNING_AND_SYNCHRONOUS → RUNNING", "`SWS_Os_00458`, `00483`, `00300`"],
        ["GetScheduleTableStatus", "STOPPED → SCHEDULETABLE_STOPPED · NEXT · WAITING(explicit, sync count 없음) · RUNNING_AND_SYNCHRONOUS · RUNNING", "`SWS_Os_00289`~`00291`, `00353`, `00354`"],
    ]
    D.table(s, 0.65, 1.55, 12.0, 5.1, ["상황", "조건 / 반환", "근거"], rows,
            col_widths=[2.55, 7.25, 2.2], font_size=9.5, header_size=10.3,
            row_heights=[0.36] + [0.47] * 10)
    D.note(s, 0.65, 6.72, 12.0, 0.28, "핵심 3가지: implicit duration = counter max + 1 · implicit에는 StartRel 금지 · Next는 sync strategy/ counter가 같아야 함", kind="warn", size=10)
    s.notes_slide.notes_text_frame.text = (
        "ScheduleTable 제약과 오류 반환을 정리한 슬라이드입니다. 특히 implicit sync는 Duration이 counter modulus와 같아야 하고 StartScheduleTableRel을 사용할 수 없습니다. "
        "NextScheduleTable은 두 table의 counter와 sync strategy가 같아야 하고, To table은 STOPPED 상태여야 합니다.")
