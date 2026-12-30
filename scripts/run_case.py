"""사건을 끝까지 조사한다. 검사를 통과할 때까지 새 세션으로 이어서 실행한다.

사용법: python scripts/run_case.py 2026-001 [--rounds 3]
"""
import argparse
import shutil
import subprocess
import sys

from check_case import ROOT, check

sys.stdout.reconfigure(encoding="utf-8")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("case_id")
    ap.add_argument("--rounds", type=int, default=3)
    a = ap.parse_args()

    exe = shutil.which("opencode")
    if not exe:
        sys.exit("opencode를 찾을 수 없습니다")
    if not (ROOT / "cases" / a.case_id / "case.md").is_file():
        sys.exit(f"사건 폴더가 없습니다: {a.case_id}")

    problems = check(a.case_id)
    for n in range(1, a.rounds + 1):
        if not problems:
            break
        # 문제 목록은 길 수 있으므로 넘기지 않고, 에이전트가 검사 명령으로 직접 확인하게 한다.
        prompt = f"사건 {a.case_id} 을 조사해줘. 이미 진행된 내용이 있으면 이어서 해줘."
        if n > 1:
            prompt += f" 먼저 python scripts/check_case.py {a.case_id} 를 실행해서 남은 문제를 확인해줘."
        print(f"[{n}/{a.rounds}] {a.case_id} 조사 중 (남은 문제 {len(problems)}개)", flush=True)
        # 표준 입력이 열려 있으면 opencode가 입력을 기다리며 멈춘다.
        r = subprocess.run([exe, "run", "--standalone", "--agent", "investigator", "--title", a.case_id, prompt],
                           cwd=ROOT, stdin=subprocess.DEVNULL)
        if r.returncode:
            sys.exit(f"opencode가 오류로 끝났습니다 (코드 {r.returncode})")
        problems = check(a.case_id)

    if problems:
        print("\n".join(["완료하지 못했습니다. 사람이 확인해야 합니다.", *[f"- {p}" for p in problems]]))
        sys.exit(1)
    print(f"완료: cases/{a.case_id}/report.md")


if __name__ == "__main__":
    main()
