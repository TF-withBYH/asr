# -*- coding: utf-8 -*-
"""Build the AUTOSAR OS study deck."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from ppt_lib import Deck
import slides_a as A
import slides_b as B
import slides_c as C


def main(out_path):
    D = Deck()
    # 01-18
    A.slide_cover(D)
    A.slide_toc(D)
    A.slide_os_position(D)
    A.slide_osek_vs_autosar(D)
    A.slide_task(D)
    A.slide_scheduling(D)
    A.slide_isr_compare(D)
    A.slide_isr_flow(D)
    A.slide_int_config(D)
    A.slide_event_api(D)
    A.slide_counter(D)
    A.slide_alarm(D)
    A.slide_schedule_structure(D)
    A.slide_schedule_state_api(D)
    A.slide_schedule_sync(D)
    A.slide_explicit_sync(D)
    A.slide_sched_example(D)
    A.slide_sched_constraints(D)
    # 19-36
    B.slide_osapp(D)
    B.slide_core_partition(D)
    B.slide_trusted(D)
    B.slide_trusted_function(D)
    B.slide_memory_peripheral(D)
    B.slide_timing_1(D)
    B.slide_timing_2(D)
    B.slide_service_protection(D)
    B.slide_error_vs_protection(D)
    B.slide_protection_hook(D)
    B.slide_stack_hw(D)
    B.slide_mc_startup(D)
    B.slide_mc_shutdown(D)
    B.slide_locatable(D)
    B.slide_cross_core(D)
    B.slide_spinlock(D)
    B.slide_ioc_concept(D)
    B.slide_ioc_api(D)
    # 37-54
    C.slide_hook_kinds(D)
    C.slide_hook_order(D)
    C.slide_scalability(D)
    C.slide_api_map(D)
    C.slide_config_map(D)
    C.slide_generation_1(D)
    C.slide_generation_2(D)
    C.slide_exclusive_1(D)
    C.slide_exclusive_2(D)
    C.slide_pcp(D)
    C.slide_osal_rte(D)
    C.slide_osek_summary(D)
    C.slide_confusing(D)
    C.slide_questions(D)
    C.slide_glossary(D)
    C.slide_error_codes(D)
    C.slide_reference(D)
    C.slide_closing(D)

    D.save(out_path)
    print(f"saved: {out_path}")
    print(f"slides: {len(D.prs.slides)}")


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "AUTOSAR_OS_정리.pptx")
    main(out)
