"""사건 폴더의 형식과 근거 연결을 검사한다. 내용이 맞는지는 검증자와 사람이 본다.

사용법: python scripts/check_case.py 2026-001 [--stage investigate|report]
문제가 있으면 목록을 출력하고 종료 코드 1을 돌려준다.
"""
import argparse
import re
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")

ROOT = Path(__file__).resolve().parent.parent
VERDICTS = ("유출 확인", "유출 의심", "정상", "판단 불가")
STATES = {"열림", "지지", "반증", "확인 불가"}
SECTIONS = ("1. 결론", "2. 분석을 시작한 이유", "3. 분석 범위", "4. 타임라인", "5. 주요 발견",
            "6. 정상 업무 가능성", "7. 한계와 권고", "부록. 로그 세부 내역")
EVIDENCE_KEYS = ("가설", "인덱스", "기간", "건수", "잘림", "추정 필드")
INTENT = ("고의로", "고의적", "의도적으로", "빼돌", "작정하고", "악의적")
CITE = re.compile(r"E-\d{3,}")


def read(path):
    return path.read_text(encoding="utf-8-sig") if path.is_file() else ""


def section(text, title):
    m = re.search(rf"^##\s+{re.escape(title)}\s*$(.*?)(?=^##\s|\Z)", text, re.M | re.S)
    return m.group(1).strip() if m else None


def rows(text):
    """마크다운 표의 데이터 행. 머리글과 구분선은 뺀다."""
    out = []
    for line in (text or "").splitlines():
        if line.strip().startswith("|"):
            out.append([c.strip() for c in re.split(r"(?<!\\)\|", line.strip())[1:-1]])
    return [r for r in out[1:] if not all(re.fullmatch(r":?-+:?", c) for c in r)]


def verdict(text):
    m = re.search(r"^\W*판정\W*:\W*(.+?)\W*$", text or "", re.M)
    return m.group(1) if m else ""


def load_evidence(folder, errors):
    result = {}
    for p in sorted((folder / "evidence").glob("*.md")):
        if not re.fullmatch(r"E-\d{3,}", p.stem):
            errors.append(f"evidence/{p.name}: 파일 이름은 E-001.md 형식이어야 합니다")
            continue
        text = read(p)
        info = {}
        for key in EVIDENCE_KEYS:
            m = re.search(rf"^-[ \t]*{key}[ \t]*:[ \t]*(\S.*)$", text, re.M)
            if m:
                info[key] = m.group(1).strip()
            else:
                errors.append(f"{p.stem}: '{key}' 값이 없습니다")
        spl = re.search(r"^## SPL\s*\n```\w*[ \t]*\n(.*?)^```", text, re.M | re.S)
        if not spl or not spl.group(1).strip():
            errors.append(f"{p.stem}: SPL 코드 블록이 없습니다")
        result[p.stem] = info
    if not result:
        errors.append("evidence/: 증거 파일이 하나도 없습니다")
    return result


def check_cites(label, text, evidence, errors):
    cites = CITE.findall(text)
    if not cites:
        errors.append(f"{label}: 증거 번호가 없습니다")
    for c in cites:
        if c not in evidence:
            errors.append(f"{label}: {c} 파일이 없습니다")
    return [c for c in cites if c in evidence]


def check_board(folder, evidence, errors):
    board = read(folder / "board.md")
    if not board:
        errors.append("board.md가 없습니다")
        return ""
    hyps = [r for r in rows(section(board, "가설")) if r and re.fullmatch(r"H\d+", r[0])]
    if len(hyps) < 3:
        errors.append("board.md: 가설이 3개보다 적습니다")
    if not any(h[0] == "H0" for h in hyps):
        errors.append("board.md: 정상 업무 가설 H0이 없습니다")
    for h in hyps:
        h += [""] * (5 - len(h))
        if not h[2]:
            errors.append(f"board.md {h[0]}: 반증 조건이 없습니다")
        if h[3] not in STATES:
            errors.append(f"board.md {h[0]}: 상태가 잘못됐습니다: {h[3]!r}")
        elif h[3] == "열림":
            errors.append(f"board.md {h[0]}: 아직 '열림'입니다. 더 조사하거나 '확인 불가'와 이유를 적으세요")
        elif h[3] in ("지지", "반증"):
            check_cites(f"board.md {h[0]}", h[4], evidence, errors)
    paths = rows(section(board, "확인할 경로"))
    if not paths:
        errors.append("board.md: 확인할 경로 표가 비어 있습니다")
    for r in paths:
        if len(r) < 3 or not r[2]:
            errors.append(f"board.md 경로 '{r[0] if r else ''}': 결과가 비어 있습니다")
    v = verdict(section(board, "잠정 결론"))
    if v not in VERDICTS:
        errors.append(f"board.md: 잠정 결론의 판정은 {', '.join(VERDICTS)} 중 하나여야 합니다")
    return v


def check_report(folder, evidence, board_verdict, errors):
    review = read(folder / "review.md")
    if not review:
        errors.append("review.md가 없습니다. verifier에게 검증을 맡기세요")
    elif verdict(review) != "통과":
        errors.append("review.md: 검증을 통과하지 못했습니다")

    report = read(folder / "report.md")
    if not report:
        errors.append("report.md가 없습니다")
        return
    for title in SECTIONS:
        body = section(report, title)
        if body is None:
            errors.append(f"report.md: '## {title}' 제목이 없습니다")
        elif not body:
            errors.append(f"report.md: '{title}' 내용이 비어 있습니다")
    v = verdict(section(report, "1. 결론"))
    if v not in VERDICTS:
        errors.append(f"report.md: 판정은 {', '.join(VERDICTS)} 중 하나여야 합니다")
    elif v != board_verdict:
        errors.append(f"report.md: 판정({v})이 검증받은 잠정 결론({board_verdict})과 다릅니다")

    for r in rows(section(report, "4. 타임라인")):
        check_cites(f"report.md 타임라인 '{r[0]}'", " ".join(r), evidence, errors)
    facts = re.findall(r"^\s*[-*]\s*\**사실\**\s*:\**\s*(.+)$", section(report, "5. 주요 발견") or "", re.M)
    if not facts:
        errors.append("report.md: 주요 발견에 '- 사실:' 문장이 없습니다")
    for f in facts:
        cites = check_cites(f"report.md 사실 '{f[:30]}'", f, evidence, errors)
        if cites and all(evidence[c].get("추정 필드", "없음") != "없음" for c in cites):
            errors.append(f"report.md 사실 '{f[:30]}': 추정 필드가 들어간 증거에만 기대고 있습니다")
    body = report.split("## 부록.")[0]
    for word in INTENT:
        if word in body:
            errors.append(f"report.md: 의도를 단정하는 표현 '{word}'을 로그에 남은 행위로 바꾸세요")


def check(case_id, stage="report"):
    folder = ROOT / "cases" / case_id
    if not re.fullmatch(r"\d{4}-\d{3,}", case_id) or not folder.is_dir():
        return [f"사건 폴더가 없습니다: {case_id}"]
    errors = []
    evidence = load_evidence(folder, errors)
    v = check_board(folder, evidence, errors)
    if stage == "report":
        check_report(folder, evidence, v, errors)
    return errors


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("case_id")
    ap.add_argument("--stage", choices=("investigate", "report"), default="report")
    a = ap.parse_args()
    problems = check(a.case_id, a.stage)
    print("\n".join(f"- {p}" for p in problems) if problems else "통과")
    sys.exit(1 if problems else 0)
