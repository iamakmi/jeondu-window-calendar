# 🗓️ 전두 유니버스 윈도우 달력

> 작업 표시줄 시계 자리의 **전두 유니버스 7남매 캐릭터 날짜칸**을 누르면 열리는 달력.
> 음력·공휴일·D-day·오늘 할 일·집중 타이머·알림 말풍선·7남매 스킨까지 한 곳에!

- 🖥️ **웹 미리보기 (바로 실행)**: <https://iamakmi.github.io/jeondu-window-calendar/>
- ⬇️ **윈도우 앱 다운로드 (EXE)**: [Releases — 최신 버전](https://github.com/iamakmi/jeondu-window-calendar/releases/latest)
- 📁 **저장소**: <https://github.com/iamakmi/jeondu-window-calendar>

| 웹 미리보기 (PC) | 윈도우 팝업 달력 |
| --- | --- |
| ![웹 미리보기](screenshots/web-desktop.png) | ![윈도우 팝업](screenshots/windows-popup.png) |

| 윈도우 작업 표시줄 시계 자리 위젯 | 알림 말풍선 |
| --- | --- |
| ![시계 위젯](screenshots/windows-clock.png) | ![알림 말풍선](screenshots/windows-toast.png) |

| 모바일 | 시온 스킨 (다크) |
| --- | --- |
| ![모바일](screenshots/web-mobile.png) | ![다크 모드](screenshots/web-desktop-dark.png) |

---

## ✨ 기능

- **작업 표시줄 캐릭터 날짜칸** — 작업 표시줄 오른쪽 아래(시계 자리)에 전두 캐릭터가 날짜·시간·가장 가까운 D-day 배지와 함께 떠 있습니다. 클릭하면 바로 위에 달력이 열려요.
- **월간 달력 (2026 ~ 2028)** — 자유롭게 이동, `오늘` 버튼. 각 날짜 칸에 **음력**과 **한국 공휴일·대체공휴일·선거일**을 함께 표시합니다.
- **D-day** — 추가·수정·삭제, 가장 가까운 D-day에 `가장 가까운` 배지와 `D-3` 형식 표시. 달력에 주황 점으로도 표시됩니다.
- **오늘 할 일** — 체크리스트, 완료 카운트(`2/4`)와 진행 막대. 날짜별로 저장됩니다.
- **집중 타이머** — 포모도로 25분 / 5분 휴식 / 직접 설정(1~180분), 시작·일시정지·리셋, 링 진행 표시. 완료 시 말풍선 알림.
- **알림 말풍선** — +1분/+5분/+25분 또는 원하는 시각에 말풍선(토스트) 알림. 미리보기 버튼 포함.
- **스킨** — 전두·편이·해미·강이·소미·시온·간이 **7남매 스킨**(각 캐릭터 색감 + 공식 3D 클레이 이미지), **내 스킨**(배경색·포인트색·사진 올리기), **다크 모드**.
- **칸 접기** — D-day / 오늘 할 일 / 집중 타이머 / 알림 말풍선 / 꾸미기 각 칸을 접고 펼칠 수 있고, 상태가 자동 저장됩니다.

---

## 🌐 웹 미리보기

<https://iamakmi.github.io/jeondu-window-calendar/>

- 설치 없이 브라우저에서 바로 동작합니다. 외부 라이브러리·CDN 없이 순수 HTML/CSS/JS로 만들어 오프라인에서도 열립니다.
- PC에서는 윈도우 11 데스크톱 목업의 작업 표시줄 오른쪽 아래 캐릭터 날짜칸을 누르거나, 바탕화면의 7남매를 눌러 스킨을 바꿀 수 있어요.
- 모바일에서는 달력이 화면 하단 시트처럼 열리고, 닫으면 소개 카드가 보입니다.
- 입력한 내용은 브라우저 `localStorage`에만 저장됩니다.

---

## 💻 윈도우 앱 (EXE)

### 다운로드

- **GitHub Releases**: <https://github.com/iamakmi/jeondu-window-calendar/releases/latest> → `JeonduWindowCalendar.exe` (단일 파일, 설치 불필요)
- **Actions Artifact**: [Build Windows EXE 워크플로](https://github.com/iamakmi/jeondu-window-calendar/actions/workflows/build-windows.yml)의 최근 실행 → `JeonduWindowCalendar-Windows-x64`

### 실행 및 사용

1. `JeonduWindowCalendar.exe`를 실행하면 **작업 표시줄 오른쪽 아래**에 캐릭터 날짜칸이 나타납니다.
2. 날짜칸을 **클릭**하면 위에 달력이 열리고, 다시 클릭하거나 바깥을 클릭하면 닫힙니다.
3. 날짜칸을 **드래그**하면 위치를 옮길 수 있고, 위치는 자동 저장됩니다.
4. **트레이 아이콘(전두)** 우클릭: `달력 열기` · `위치 초기화` · `윈도우 시작 시 자동 실행` · `종료` (왼쪽 클릭으로도 열고 닫기)
5. 모든 데이터는 `%APPDATA%\JeonduWindowCalendar\data.json` 에 자동 저장됩니다.

### ⚠️ 실제 윈도우에서 쓸 때 유의사항

- **SmartScreen 경고** — 개인용으로 만든 서명 없는 실행 파일이라 처음 실행할 때 *"Windows의 PC 보호"* 파란 창이 뜰 수 있습니다. **추가 정보 → 실행**을 누르면 됩니다.
- **작업 표시줄 위치** — 기본 위치는 주 화면의 작업 표시줄 바로 위 오른쪽(시계 자리)입니다. 드래그로 옮기고, 트레이 메뉴의 `위치 초기화`로 되돌릴 수 있어요. (작업 표시줄 자체 위에 겹쳐 놓아도 항상 위에 유지됩니다.)
- **알림 말풍선·타이머** — 프로그램이 실행 중일 때 알림이 울립니다. 트레이 메뉴에서 `윈도우 시작 시 자동 실행`을 켜 두면 편해요.
- **다중 모니터 / 배율** — Qt6 DPI 대응으로 배율이 달라도 깨지지 않으며, 날짜칸의 저장된 위치가 어느 화면에도 안 보이면 자동으로 기본 위치로 돌아옵니다.
- `windows_app/README-WINDOWS.txt`에도 같은 안내가 들어 있습니다. (EXE와 함께 배포)

---

## 📅 달력 데이터 (2026 ~ 2028)

- **음력**: 한국천문연구원 달력자료(2026·2027·2028)와 `korean-lunar-calendar`로 생성, 월 시작일을 KASI 표와 교차 검증(`tools/generate_data.py`). 2028년 **윤5월** 반영.
- **공휴일·대체공휴일**: 한국천문연구원 달력자료 + 2026년 개정된 「공휴일에 관한 법률」·「관공서의 공휴일에 관한 규정」 반영.
  - 2026년: 노동절(5/1), 제헌절(7/17) 공휴일 지정, 대체공휴일 4일(3/2, 5/25, 8/17, 10/5), 전국동시지방선거(6/3)
  - 2027년: 대체공휴일 7일(2/9 설날, 5/3 노동절, 7/19 제헌절, 8/16 광복절, 10/4 개천절, 10/11 한글날, 12/27 성탄절)
  - 2028년: 국회의원선거일(4/12), 추석·개천절 겹침으로 대체공휴일(10/5)
- 임시공휴일은 정부 발표에 따라 달라질 수 있어요.
- 웹앱(`calendar-data.js`)과 윈도우 앱(`windows_app/jeondu_data.py`)이 같은 생성기 `tools/generate_data.py`의 데이터를 함께 씁니다.

---

## 🧱 저장소 구조

```
.
├── index.html / styles.css / app.js / calendar-data.js   # 웹 미리보기 (GitHub Pages)
├── assets/characters/                                    # 공식 3D 클레이 캐릭터 7종 (웹용)
├── windows_app/
│   ├── main.py            # 진입점: 트레이, 클릭/드래그, 팝업 위치, 포커스 아웃 닫기
│   ├── widgets.py         # CharacterClockWidget · PopupCalendar · DayCell · RingWidget · Toast
│   ├── calendar_core.py   # 음력·공휴일·D-day 계산 (순수 파이썬)
│   ├── theme.py           # 스킨 팔레트·QSS
│   ├── store.py           # JSON 저장소, 자동 실행(레지스트리)
│   ├── jeondu_data.py     # 생성된 달력 데이터
│   └── assets/            # 캐릭터 7종(256px), icon.ico, icon.png
├── tools/
│   ├── generate_data.py   # 달력 데이터 생성 + KASI 교차 검증
│   ├── prepare_assets.py  # 공식 3D 클레이 PNG → 캐릭터 에셋·아이콘
│   ├── qa_web.py          # Playwright 검수 + 스크린샷
│   └── qa_windows.py      # PyQt6 오프스크린 검수 + 스크린샷 (CI에서도 실행)
├── screenshots/           # 검수 스크린샷
└── .github/workflows/build-windows.yml                   # windows-latest EXE 빌드·릴리스
```

## 🛠️ 직접 빌드 / 실행

```bash
# 웹 미리보기: 정적 서버로 열기
python3 -m http.server 8000   # → http://localhost:8000/

# 윈도우 앱 소스 실행
pip install PyQt6
python windows_app/main.py

# 데이터/에셋 재생성 (원본 캐릭터 PNG가 downloads/adobe_stock_brain/ 에 있을 때)
python3 tools/generate_data.py
python3 tools/prepare_assets.py
```

EXE 빌드는 `main` 브랜치에 푸시하면 GitHub Actions(`windows-latest`)가 자동으로 수행하고, `v*` 태그를 푸시하면 같은 빌드를 GitHub Release에 첨부합니다.

---

## 🧠 전두 유니버스 7남매

| 캐릭터 | 색 · 소품 | 뇌 부위 | MBTI | 한마디 |
| --- | --- | --- | --- | --- |
| 전두 | 노랑 · 전구 | 전두엽 | ENTP | 아이디어부터 펼쳐요 |
| 편이 | 분홍 · 리본 | 편도체 | ISFJ | 계획표를 차근차근 |
| 해미 | 파랑 · 물음표 | 해마 | INTP | 왜?를 끝까지 파고들어요 |
| 강이 | 빨강 · 불꽃 | 전대상피질 | ESTJ | 목표를 정하고 바로 시작! |
| 소미 | 주황 · 아령 | 소뇌 | ESTP | 직접 해보며 익혀요 |
| 시온 | 연보라 · 더듬이 | 시상 | ENFP | 친구와 이야기하며 배워요 |
| 간이 | 연두 · 새싹 | 시상하부 | ISFP | 내 속도로 조용히 집중해요 |

캐릭터 이미지는 공식 3D 클레이 원본 PNG를 그대로 사용했습니다. · 전두 유니버스 © 이대희
