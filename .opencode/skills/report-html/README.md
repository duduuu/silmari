기존 HTML 보고서 스킬의 `SKILL.md`와 관련 파일을 이 폴더에 넣으세요.

- 입력은 `cases/<사건번호>/report.md`, 출력은 `cases/<사건번호>/report.html`로 맞춥니다.
- 스크립트를 실행하는 스킬이면 `.opencode/agents/investigator.md`의 permissions에
  그 명령만 추가로 허용하세요. `*>*` 차단 규칙보다 **위에** 넣어야 합니다.
  예: `{ action: shell, resource: "python .opencode/skills/report-html/build.py ????-???", effect: allow }`
