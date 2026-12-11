# gemini-nanobanana-rigging

완성된 일러스트 한 장을 픽셀이 맞는 RGBA 파츠(머리카락, 귀, 얼굴, 옷, 팔다리, 꼬리…)로 나누고, 리깅에 바로 쓸 폴더로 내보내는 Claude Code 플러그인입니다. Live2D식 리그, Spine, 패럴랙스, 퍼펫 애니메이션용입니다.

이미지 모델은 Google Gemini 이미지 모델("나노 바나나")입니다. 백엔드는 두 가지를 지원하고, 나머지 과정은 둘 다 같습니다.

| 백엔드 | 스크립트 | 비용 | 출력 | 특징 |
|---|---|---|---|---|
| **Vertex AI / AI Studio** | `run_vertex.py` | 장당 과금, 2K 기준 호출당 약 $0.05 | RGB JPG, 마젠타나 초록 배경을 키로 제거 | 안정적, 장당 40초쯤, 서비스 계정이나 API 키 필요 |
| **Antigravity CLI(`agy`)** | `run_agy.py` | 장당 과금 없음, agy 구독의 이미지 할당량 사용 | 요청하면 진짜 RGBA PNG | 할당량이 작음(몇 시간에 십여 장), 헤드리스 실행이 불안정할 때가 있음 |

**[뷰어 열기](https://skylightstudio07.github.io/gemini-nanobanana-rigging/viewer/)**: 이 스킬의 결과물로 리깅한 캐릭터 다섯 명이 브라우저에서 바로 움직입니다. 템플릿 목록에서 고르면 됩니다.

[![샘플 리그와 뼈를 띄운 뷰어](showcase/viewer.ko.png)](https://skylightstudio07.github.io/gemini-nanobanana-rigging/viewer/)

뼈를 띄운 뷰어. 뼈에 붙은 이름이 각 파츠가 어떻게 움직일지를 정합니다.

[English README](README.md)

## 결과 예시

제작자의 게임에 들어간 캐릭터 다섯 명입니다. 모두 완성된 일러스트 한 장에서 시작해 이 스킬로 레이어를 나누고, 내보낸 폴더로 Unity에서 리깅했습니다. 숨쉬기, 눈 깜빡임, 머리카락 흔들림, 작은 몸짓이 들어 있습니다.

| 로비 | 무기고 |
|---|---|
| ![로비 화면의 리깅된 캐릭터](showcase/lobby.gif) | ![무기고 화면의 리깅된 캐릭터](showcase/armory.gif) |

| 상점 | 아카이브 |
|---|---|
| ![상점 화면의 리깅된 캐릭터](showcase/shop.gif) | ![아카이브 화면의 리깅된 캐릭터](showcase/archive.gif) |

![탐색 중 이벤트 화면의 리깅된 캐릭터](showcase/blessing.gif)

## "레이어 다 나눠 줘"와 다른 점

1. **레이어 묶음 하나에 이미지 호출 하나.** 매번 원본과 같은 캔버스에, 원본 한 장만 참조로 줍니다.
2. **보이는 곳은 원본 픽셀이 이깁니다.** 원본에서 그 파츠가 보이는 자리는 스크립트가 원본 픽셀을 그대로 옮겨 넣습니다. 모델이 그린 부분은 가려져 있던 곳(인페인팅)에만 남고, 보이는 부분 색에 맞춰 보정됩니다. 해상도 · 선 · 색은 원본 그대로입니다.
3. **스스로 검사합니다.** 모든 레이어를 다시 쌓아 원본과 비교하고(`diff.png`, 평균 차이), 레이어마다 "다시 그려졌나" 점수를 매깁니다.

4레이어 메카 테스트(agy 백엔드)에서 다시 쌓은 그림과 원본의 평균 차이는 0.2/255였습니다.

## 들어 있는 것

- `skills/layer-split/SKILL.md`: Claude Code가 따르는 스킬 본문(규칙, 작업 순서, 검수 표).
- `scripts/layer_tool.py`: `init`, `prompts`, `build`, `stack`. 픽셀 처리 담당입니다. 캔버스 맞춤, 배경 제거, 정렬, 묶음 분리, 원본 픽셀 보정, 재조립 검사, 콘택트 시트.
- `scripts/run_vertex.py`: Vertex AI나 AI Studio로 이미지 호출을 돌립니다. 먼저 예상 비용을 보여 주고 `--yes` 없이는 쓰지 않습니다.
- `scripts/run_agy.py`: Antigravity CLI로 이미지 호출을 돌립니다.
- `scripts/export_rigv2.py`: 나눈 레이어와 본 지도를 리그 폴더(`manifest.json`, `rig-v2.json`, `layers/`, `expressions/`)로 내보냅니다.
- `viewer/`: 내보낸 리그 폴더를 재생하는 브라우저 페이지(설치 · 빌드 없음).
- `references/`: 바로 쓸 레이어 계획(10파츠, Live2D 약 24파츠, 메카)과 프롬프트 틀, 실패 사례 모음.

## 필요한 것

- [Claude Code](https://claude.com/claude-code) (스킬이 그 안에서 돕니다. 스크립트만 따로 돌려도 됩니다)
- Python 3.10+, `Pillow`, `numpy`
- 백엔드 하나:
  - Vertex AI: `pip install google-genai`, 서비스 계정 JSON(`--credentials` 또는 `GOOGLE_APPLICATION_CREDENTIALS`). AI Studio를 쓰려면 `GEMINI_API_KEY`와 `--studio`.
  - agy: `PATH`에 있고 로그인된 Antigravity CLI.

## 설치

플러그인으로:

```
/plugin marketplace add SkylightStudio07/gemini-nanobanana-rigging
/plugin install gemini-nanobanana-rigging@gemini-nanobanana-rigging
```

또는 `skills/layer-split/`를 `~/.claude/skills/`(또는 프로젝트의 `.claude/skills/`)에 복사합니다.

## 쓰는 법

Claude Code에 "이 캐릭터 Live2D용으로 파츠 분리해 줘: path/to/art.png"처럼 말하면 됩니다. 스킬은:

1. 이미지 모델이 받는 비율로 캔버스를 맞추고 `plan.json`을 만들고,
2. 앞→뒤 레이어 계획과 이미지 호출 수(Vertex면 예상 비용도)를 보여 주고,
3. 고른 백엔드로 호출을 하나씩 돌리고(자동 재시도 없음),
4. 배경 제거 · 정렬 · 묶음 분리 · 원본 픽셀 보정을 하고,
5. `contact_sheet.png`와 재조립 수치를 보여 줍니다.

결과는 `work/<이름>/`에:

| 파일 | 내용 |
|---|---|
| `layers/*.png` | 레이어별 전체 캔버스 RGBA |
| `parts/*.png` | 같은 것을 잘라 낸 것(여백 8px) |
| `layers.json` | x, y, w, h, z(0 = 맨 뒤), 중심 피벗 |
| `restacked.png`, `diff.png` | 다시 쌓은 그림과 원본과의 차이 |
| `contact_sheet.png` | 모든 레이어를 체크무늬 위에 |
| `report.json` | 레이어별 · 재조립 수치 |

스크립트만 따로:

```
python skills/layer-split/scripts/layer_tool.py init art.png work/art
# work/art/plan.json 편집  (Vertex면 "background": "magenta" 또는 "green")
python skills/layer-split/scripts/layer_tool.py prompts work/art

# 백엔드 A: Vertex AI (유료)
python skills/layer-split/scripts/run_vertex.py work/art --credentials path/to/key.json          # 예상 비용만
python skills/layer-split/scripts/run_vertex.py work/art --credentials path/to/key.json --yes    # 실제 실행

# 백엔드 B: Antigravity CLI (구독 할당량)
python skills/layer-split/scripts/run_agy.py work/art

python skills/layer-split/scripts/layer_tool.py build work/art
```

### 리그 내보내기

`export_rigv2.py RIG_MAP.json OUT_DIR`는 전체 캔버스 레이어와 손으로 쓴 본 지도(캔버스 크기, 뒤→앞 순서의 파츠, 부모 · 위치 · 길이를 가진 본. `hips`, `spine`, `chest`, `neck`, `head`는 필수)를 받아 다음을 씁니다.

- `layers/`, `expressions/`: 알파 영역만큼 잘라 낸 레이어,
- `manifest.json`: 파츠 사각형, 그리는 순서, 표정 덧그림(예: 감은 눈),
- `rig-v2.json`: 본과 메시 설정.

이 폴더는 제작자의 Unity 패키지 Sprite Lab이 읽는 "Rigging V2" 형식입니다. 그 패키지는 [SpriteLab-Packages](https://github.com/SkylightStudio07/SpriteLab-Packages)에 있습니다. JSON이 단순해서 다른 임포터에서 읽기도 쉽습니다.

### 뷰어

`viewer/`는 내보낸 리그 폴더를 브라우저에서 재생하는 정적 페이지입니다. Unity 없이 리그를 확인하고 남에게 보여 줄 수 있습니다. [올려 둔 페이지](https://skylightstudio07.github.io/gemini-nanobanana-rigging/viewer/)를 쓰거나 `viewer/index.html`을 열고(더블클릭이면 됩니다), 리그 폴더나 그 폴더를 묶은 ZIP을 페이지에 끌어다 놓으세요.

- Unity 임포터가 만드는 것을 그대로 다시 만듭니다. 파츠마다 격자 메시 하나, 파츠 id로 고른 뼈 두 개의 스킨 가중치, 머리카락 · 꼬리 파츠마다 뿌리 뼈와 끝 뼈.
- 같은 움직임을 재생합니다. 숨쉬기, 몸과 머리 흔들림, 머리카락, 귀, 꼬리와 리본, 떠 있는 소품, 눈 깜빡임, 갸웃 · 들썩 몸짓.
- 뼈 · 메시 겹쳐 보기, 레이어별 체크박스, 움직임 크기 슬라이더가 있어 본 지도를 쓸 때 확인용으로 쓸 수 있습니다.
- 파일은 브라우저 안에서만 읽습니다. 어디에도 올라가지 않습니다.
- 웹 서버에 올리면 `?rig=<폴더 주소>`나 `?zip=<ZIP 주소>`로 올려 둔 리그를 불러옵니다. `viewer/templates/index.json`에 적힌 리그는 템플릿 버튼으로 나오고, 캐릭터마다 게임에서 쓰는 움직임 값이 같이 적용되며, 첫 번째 것은 알아서 불러옵니다(`?template=<id>`로 다른 것을 고름). 제작자의 게임 캐릭터들로, 형식과 리그 종류(선 자세, 앉은 자세, 꼬리, 리본, 떠 있는 소품)를 보여 주려고 넣은 것이며 가져다 쓸 수 있는 그림이 아닙니다.

슬라이더는 Unity 패키지의 기본값에서 시작합니다. Unity 씬에서 캐릭터마다 맞춘 값은 리그 폴더에 들어 있지 않아서 뷰어는 알지 못합니다.

## 한계

- Vertex AI는 알파 채널을 돌려주지 않아서, 그쪽 계획은 마젠타나 초록 단색 배경을 키로 뺍니다. 모델 ID는 프로젝트와 리전마다 달라서 첫 실행 전에 목록을 확인해야 합니다.
- agy 이미지 할당량이 작습니다. Live2D용 24파츠는 호출이 14번쯤이라 agy에서는 두 번에 나눠 돌립니다.
- agy 이미지 도구는 호출당 참조 이미지 3장까지 받습니다. 이 스킬은 1장만 씁니다.
- 어느 백엔드든 원본 이미지가 Google로 전송됩니다.
- PSD 저장은 아직 없습니다. `layers.json`과 PNG는 대부분의 툴이 읽습니다. PR 환영합니다.

## 안전 기본값

- Vertex: `--yes` 없이는 한 푼도 쓰지 않고, `--max-usd`(기본 5)를 넘는 실행은 거부합니다. 서비스 계정 키는 경로로만 넘깁니다. 스크립트는 키 파일을 열거나 출력하거나 복사하지 않고, `.gitignore`가 흔한 키 파일 이름을 막습니다.
- agy: 크레딧을 결제하지 않고, agy의 개인 폴더나 인증 파일을 읽지 않고, `--dangerously-skip-permissions`를 쓰지 않습니다. 도구 권한은 실행마다 `--settings`로만 넘기고 저장하지 않습니다.
- 공통: 한 번에 한 작업, 실패한 호출에서 멈추고, 자동 재시도는 없습니다.

## 라이선스

코드(스킬, 스크립트, 뷰어)는 [MIT 라이선스](LICENSE)입니다.

`viewer/templates/`의 템플릿 리그와 `showcase/`의 녹화는 제작자의 게임 그림입니다. MIT 라이선스 대상이 아니며 가져다 쓸 수 없습니다.
