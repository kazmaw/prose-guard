"""チャット回答のうち、Stop が差し戻す条件に当たる回答の割合を週ごとに出す。

~/.claude/projects の会話記録から、各ターンの最後の回答を今のリンタで検査し直す。
差し戻されて書き直した回答は数えないので、差し戻しを止めた期間と比べられる。

    python3 evals/stop_rate.py [--since 2026-11-01]

`~/.claude/.prose-guard-stop-off` で差し戻しを止める前後の違反率を比べるために使う。
"""

import argparse
import datetime
import glob
import json
import os
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "hooks"))
import prose_lint as pl  # noqa: E402

# hooks/prose_guard.py の handle_stop と同じ条件。prose_guard は import すると stdout を差し替えるので写す
MIN_CHARS = 200
CHAT_BLOCK_MIN = 2
FEEDBACK = "Stop hook feedback:"


def answers(since):
    """(日付, 回答, 実際に差し戻されたか) を返す。書き直した回答は返さない。"""
    for f in glob.glob(os.path.expanduser("~/.claude/projects/*/*.jsonl")):
        if datetime.date.fromtimestamp(os.path.getmtime(f)) < since:
            continue
        last, rewrite = None, False
        with open(f, encoding="utf-8", errors="replace") as fh:
            for line in fh:
                try:
                    r = json.loads(line)
                except ValueError:
                    continue
                if r.get("entrypoint") == "sdk-cli":
                    continue  # claude -p の会話は、利用者が読む回答ではない
                m = r.get("message") or {}
                if r.get("type") == "assistant":
                    for c in m.get("content") or []:
                        if isinstance(c, dict) and c.get("type") == "text" and c["text"].strip():
                            last = (r.get("timestamp") or "", c["text"])
                # 文字列の user メッセージでターンが区切れる。tool_result は区切りにしない
                elif r.get("type") == "user" and isinstance(m.get("content"), str):
                    sent_back = m["content"].startswith(FEEDBACK)
                    if last and not rewrite:
                        yield last[0], last[1], sent_back
                    last, rewrite = None, sent_back
        if last and not rewrite:
            yield last[0], last[1], False


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--since", default="2026-11-01", type=datetime.date.fromisoformat)
    args = ap.parse_args()

    total, hit, sent = Counter(), Counter(), Counter()
    for ts, text, sent_back in answers(args.since):
        if not ts or len(text) < MIN_CHARS:
            continue
        day = datetime.date.fromisoformat(ts[:10])
        if day < args.since:
            continue
        week = day - datetime.timedelta(days=day.weekday())
        total[week] += 1
        lines = {x.line for x in pl.lint(text) if x.severity == "block"}
        hit[week] += len(lines) >= CHAT_BLOCK_MIN
        sent[week] += sent_back

    print("週の始まり  回答数  条件に当たる  割合    実際の差し戻し")
    for week in sorted(total):
        print("%s  %6d  %12d  %5.1f%%  %14d" % (
            week, total[week], hit[week], hit[week] * 100 / total[week], sent[week]))


if __name__ == "__main__":
    main()
