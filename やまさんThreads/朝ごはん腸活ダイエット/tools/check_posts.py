"""投稿下書きの機械チェック(文字数・1行目・NG表現・空欄の有無)。

使い方: python tools/check_posts.py 投稿/2026-12-25_週間スケジュール.md
「### パターン」で始まる見出しごとに本文をチェックする。
"""
import re
import sys

NG = [
    "痩せる", "痩せた", "痩せます", "脂肪が落ち", "燃焼", "治る", "治った", "改善", "効く", "効果",
    "整う", "整え", "スッキリ", "すっきり", "解消", "代謝", "免疫", "デトックス",
    "必ず", "絶対", "100%", "誰でも", "確実", "これだけで", "たった", "知らないと損", "やばい",
]


def main(path):
    text = open(path, encoding="utf-8").read()
    day = ""
    ok = True
    for block in re.split(r"\n(?=## |### )", text):
        head, _, body = block.partition("\n")
        if head.startswith("## "):
            day = head[3:].strip()
            continue
        if not head.startswith("### パターン"):
            continue
        body = body.split("\n---")[0].strip()
        lines = [l for l in body.splitlines() if l.strip()]
        first = lines[0] if lines else ""
        length = len(body.replace("\n", ""))
        hits = [w for w in NG if w in body]
        blanks = body.count("【")
        problems = []
        if length > 500:
            problems.append("500字超")
        if len(first) > 30:
            problems.append("1行目30字超")
        if hits:
            problems.append("NG:" + "・".join(hits))
        ok = ok and not problems
        status = "OK" if not problems else " / ".join(problems)
        print(f"{day[:14]:<15}{head[4:24]:<22}{length:>4}字 1行目{len(first):>3}字 空欄{blanks} {status}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
