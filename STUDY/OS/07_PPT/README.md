# 07_PPT — AUTOSAR OS 정리 PPT

- 결과물: [`AUTOSAR_OS_정리.pptx`](AUTOSAR_OS_정리.pptx) (16:9, 54장, 라이트 테마, 네이티브 도형/표)
- 내용 출처: `STUDY/OS/`의 기존 정리 문서만 사용 (`00_ROADMAP`, `01_Concept`, `03_OS_Spec`, `04_Related_Modules`, `05_Notes`, `06_Diagrams`, `99_Cheatsheet`)

## 구성

| 파트 | 슬라이드 |
|---|---|
| 표지·목차·OS 개요 / Core OS | 1–10 |
| Counter · Alarm · Schedule Table | 11–18 |
| OS-Application & Protection | 19–29 |
| Multi-Core & IOC | 30–36 |
| Hooks · Scalability · API/Config · Generation | 37–43 |
| 심화 노트 요약 (ExclusiveArea↔SchM, PCP, OSAL/RTE, OSEK↔AUTOSAR) | 44–48 |
| 헷갈리는 포인트 · 체크 질문 · 부록(용어/오류코드/페이지 지도) | 49–54 |

## 재생성 방법

```powershell
py -m pip install python-pptx
py STUDY\OS\07_PPT\build_os_ppt.py
```

- `ppt_lib.py`: 슬라이드/표/도형/텍스트 헬퍼 (`**bold**`, `` `code` `` 인라인 지원)
- `slides_a.py`: 슬라이드 01–18
- `slides_b.py`: 슬라이드 19–36
- `slides_c.py`: 슬라이드 37–54
- `build_os_ppt.py`: 전체 빌드 엔트리

각 슬라이드에는 스피커 노트(발표자 노트)와 원문 출처 푸터(SWS OS 절/페이지, 로컬 노트 파일)가 포함되어 있다.
