# 실마리(silmari): 내부정보 유출 분석 에이전트

opencode 2.x에서 Splunk 로그를 조사하고 보고서를 만든다.
설계 이유, 전체 구조, 서버 자동화 계획은 `DESIGN.md`에 있다.

## 처음 설정

1. `opencode.jsonc`의 `CHANGE_ME` 두 곳을 사내 프로바이더 ID로, `model-id`를 모델 ID로 바꾼다.
   바꾸기 전에는 실행되지 않는다. 로그가 다른 모델로 나가지 않게 막아 둔 것이다.
2. 환경 변수를 설정한다. 토큰은 읽기 전용 Splunk 계정으로 발급한다.
   - `SPLUNK_MCP_URL`: Splunk MCP 주소
   - `SPLUNK_MCP_TOKEN`: 토큰
3. 이 폴더에서 `opencode --standalone`을 실행하고 `/mcps`에서 `splunk`가 연결됐는지 본다.
   `--standalone` 없이 실행하면 이미 켜져 있던 opencode 서버에 붙는데, 그 서버는 새로 넣은 환경 변수를
   모른다. 이때 `Invalid MCP URL` 오류가 난다.
4. Splunk 도구 이름이 `opencode.jsonc`의 허용 목록과 같은지 확인한다. 앱 버전에 따라 다를 수 있다.
5. 기존 HTML 보고서 스킬을 `.opencode/skills/report-html/`에 넣는다.

`python` 명령으로 Python 3.11 이상이 실행되어야 한다. 추가 패키지는 필요 없다.

## 로컬에서 사건 하나 조사하기

1. `intake/example.json`을 복사해 `intake/`에 새 파일로 저장하고 내용을 바꾼다.
2. 접수한다. 사건번호가 출력된다.
   ```
   python scripts/new_case.py intake/case1.json
   ```
3. 같은 폴더에서 opencode를 켠다.
   ```
   opencode --standalone
   ```
4. 조사를 시킨다. 끝나면 `cases/<사건번호>/report.md`를 본다.
   ```
   /investigate 2026-001
   ```

## 명령 모음

| 할 일 | 명령 |
|---|---|
| 인덱스 카탈로그 초안 | opencode에서 `/catalog <인덱스>` |
| 사건 접수 | `python scripts/new_case.py <탐지 결과.json>` |
| 화면을 보며 조사 | opencode에서 `/investigate 2026-001` |
| 자동으로 끝까지 조사 | `python scripts/run_case.py 2026-001` |
| 형식과 근거 검사 | `python scripts/check_case.py 2026-001` |

탐지 에이전트가 넘길 형식은 `intake/README.md`에, 탐지 에이전트에 넣을 스킬은 `intake/skill/`에 있다.

## 무엇을 고치면 되나

| 바꾸고 싶은 것 | 파일 |
|---|---|
| 항상 지킬 규칙 | `AGENTS.md` |
| 조사 순서, 종료 조건, 조회 한도 | `.opencode/skills/investigate/SKILL.md` |
| 시나리오별 조사 방향 | `.opencode/skills/investigate/playbooks/` |
| 보고서 목차, 판정 기준 | `.opencode/skills/report-content/` (제목을 바꾸면 `scripts/check_case.py`의 `SECTIONS`도 수정) |
| 검증 강도 | `.opencode/agents/verifier.md` |
| 필드 뜻 | `catalog/` (`확인됨`은 사람만 표시) |

`cases/`에는 개인정보가 들어가므로 git에 올라가지 않게 해 두었다. 폴더 접근 권한도 따로 제한한다.
