"""탐지 에이전트가 넘긴 JSON으로 사건 폴더를 만든다.

사용법: python scripts/new_case.py intake/example.json
성공하면 마지막 줄에 사건번호만 출력한다.
"""
import json
import re
import sys
from datetime import datetime, timedelta
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
sys.stderr.reconfigure(encoding="utf-8")

ROOT = Path(__file__).resolve().parent.parent
CASES = ROOT / "cases"
TYPES = {"user", "url", "host", "ip", "file"}

BOARD = """# 조사판

## 가설
상태: 열림 / 지지 / 반증 / 확인 불가

| 번호 | 가설 | 반증 조건 | 상태 | 근거 |
|---|---|---|---|---|
| H0 | 정상 업무였다 | | 열림 | |

## 확인할 경로
| 경로 | 쓸 로그 | 결과 |
|---|---|---|

## 남은 질문
- [ ]

## 잠정 결론
판정:

## 진행 기록
| 순서 | 한 일 | SPL 누적 횟수 |
|---|---|---|
"""


def parse_time(value, name):
    try:
        t = datetime.fromisoformat(str(value))
    except ValueError:
        raise ValueError(f"{name}: ISO 8601 시각이 아닙니다: {value!r}")
    if t.tzinfo is None:
        raise ValueError(f"{name}: 시간대가 없습니다. 예: 2026-12-29T09:10:00+09:00")
    return t


def one_line(value):
    """표와 목록이 깨지지 않도록 한 줄로 만든다. 원문은 handoff.json에 남는다."""
    return re.sub(r"\s+", " ", str(value)).replace("|", "\\|").replace("`", "'").strip()


def validate(data):
    if not isinstance(data, dict):
        raise ValueError("최상위가 JSON 객체여야 합니다")
    for key in ("source", "detected_at", "reason", "subjects"):
        if not data.get(key):
            raise ValueError(f"필수 필드가 없습니다: {key}")
    if not isinstance(data["subjects"], list):
        raise ValueError("subjects는 목록이어야 합니다")
    for s in data["subjects"]:
        if not isinstance(s, dict) or s.get("type") not in TYPES or not s.get("value"):
            raise ValueError(f"subjects 항목이 잘못됐습니다. type은 {sorted(TYPES)} 중 하나: {s!r}")
    detected = parse_time(data["detected_at"], "detected_at")
    period = data.get("period") or {}
    end = parse_time(period["to"], "period.to") if period.get("to") else detected
    start = parse_time(period["from"], "period.from") if period.get("from") else end - timedelta(days=30)
    if start >= end:
        raise ValueError("조사 기간의 시작이 끝보다 늦습니다")
    return start, end


def find_same(data):
    for p in sorted(CASES.glob("*/handoff.json")):
        if json.loads(p.read_text(encoding="utf-8")) == data:
            return p.parent.name
    return None


def create_folder(year):
    used = [int(p.name[5:]) for p in CASES.glob(f"{year}-*") if p.name[5:].isdigit()]
    n = max(used, default=0) + 1
    while True:
        folder = CASES / f"{year}-{n:03d}"
        try:
            folder.mkdir(parents=True)
            return folder
        except FileExistsError:  # 동시에 실행된 다른 접수가 먼저 만든 경우
            n += 1


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    try:
        data = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8-sig"))
        start, end = validate(data)
    except (OSError, ValueError) as e:
        sys.exit(f"접수 실패: {e}")

    same = find_same(data)
    if same:
        print("이미 접수된 데이터입니다. 기존 사건을 사용합니다.", file=sys.stderr)
        print(same)
        return

    folder = create_folder(datetime.now().year)
    (folder / "evidence").mkdir()
    (folder / "handoff.json").write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

    lines = [
        f"# 사건 {folder.name}", "",
        f"- 접수: {one_line(data['source'])}, 탐지 {data['detected_at']}",
        f"- 조사 기간: {start.isoformat()} ~ {end.isoformat()}",
        f"- 시작 이유(탐지 쪽 주장): {one_line(data['reason'])}", "",
        "## 대상", "| 종류 | 값 |", "|---|---|",
        *[f"| {s['type']} | `{one_line(s['value'])}` |" for s in data["subjects"]],
    ]
    signals = data.get("signals") or []
    if signals:
        lines += ["", "## 탐지 신호", "아직 확인하지 않은 주장이다. SPL은 `handoff.json`에 있다.", ""]
        lines += [f"- {one_line(s.get('summary', s) if isinstance(s, dict) else s)}" for s in signals]
    (folder / "case.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    (folder / "board.md").write_text(BOARD, encoding="utf-8")
    print(folder.name)


if __name__ == "__main__":
    main()
