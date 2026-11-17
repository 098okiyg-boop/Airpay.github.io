---
name: youtube-research
description: "yt-dlp で YouTube を調べ、Threads 投稿のネタ案まで落とし込むリサーチスキル。市場調査（キーワード検索して伸びている動画を一覧化）、競合分析（指定チャンネルの動画一覧と伸びた動画の傾向）、ネタ発掘（字幕を取得して要点と投稿ネタ案に変換）の3モード。TRIGGER: 'YouTubeリサーチ', 'YouTubeで調べて', 'YouTubeで市場調査', '伸びてる動画を探して', 'このチャンネルを分析して', '競合チャンネル分析', 'この動画からネタ出して', '動画の字幕から投稿ネタ', '/youtube-research'. DO NOT TRIGGER: 動画ファイルのダウンロード・保存、字幕や動画の転載・再配布、YouTube 以外のサイトの調査。"
---

# YouTubeリサーチ（yt-dlp）

YouTube の公開情報（タイトル・再生数・投稿日・チャンネル登録者数・字幕）を yt-dlp で取得し、Threads 投稿のネタ案まで仕上げる。動画そのものはダウンロードしない。

## 0. 前提チェック（毎回最初に行う）

1. `yt-dlp --version` を実行する
   - 見つからない場合は作業を止め、次のインストール方法を案内する。インストールは利用者の許可を得てから行う
     - Mac: `brew install yt-dlp`。Homebrew（Mac にツールを入れる管理アプリ）が無い場合は、先に https://brew.sh/ja/ の1行コマンド `/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"` で Homebrew を入れてから `brew install yt-dlp` を実行する
     - Windows: `winget install yt-dlp.yt-dlp`（入れたあとは Claude Code を開き直す）
     - 上の方法がどちらも使えない時だけ、最後の手段として `python3 -m pip install -U yt-dlp`（Windows は `python -m pip install -U yt-dlp`）。pip で入れたあと `yt-dlp` コマンドが見つからない場合は、以下の手順の `yt-dlp` をすべて `python3 -m yt_dlp`（Windows は `python -m yt_dlp`）に置き換えて実行する
2. `python3 --version` を実行する（Windows は `python --version` または `py -3 --version`）
   - 集計と字幕の整形に使う。以下の手順の `python3` は環境に合わせて `python` や `py -3` に置き換える
   - Python が無い場合も調査はできる。その場合は集計と字幕整形を Claude が直接ファイルを読んで行う
3. 以下のコマンドは bash 形式で書いてある。`<<'PY'` の書き方が使えない環境（Windows の PowerShell など）では、`<<'PY'` と `PY` の間の Python を作業フォルダ内の一時ファイル（例: `rank.py`）に保存し、`python rank.py 入力ファイル > 出力ファイル` で実行する。`grep` が無い環境では、URL一覧から `watch?v=` か `/shorts/` を含む行だけを Claude が残す
4. 実行中に `older than 90 days` という警告が出たら、yt-dlp の更新を勧める（`brew upgrade yt-dlp`、`winget upgrade yt-dlp.yt-dlp`、`python3 -m pip install -U yt-dlp` のうち入れた方法に合わせる）。YouTube 側の仕様変更で古い版は動かなくなることがある

## 1. モードを決める

利用者の言葉から3つのモードのどれかを判断する。判断できない時だけ1回だけ聞く。

| モード | こんな依頼 | 必要な入力 |
|---|---|---|
| A. 市場調査 | 「〇〇で伸びてる動画を探して」「〇〇の市場調査して」 | キーワード（任意で件数・期間） |
| B. 競合分析 | 「このチャンネルを分析して」「@〇〇の伸びた動画を見せて」 | チャンネルURL、@ハンドル、またはチャンネル名 |
| C. ネタ発掘 | 「この動画からネタ出して」「さっきの1番と3番の字幕を読んで」 | 動画URL（1回3本まで） |

A や B の結果を見たあとに「〇番を深掘りして」と言われたら、その動画で C を続ける。

## 2. 作業フォルダを作る

今開いているプロジェクトのフォルダ直下に、調査ごとのフォルダを作る。

```
research/youtube/YYYY-MM-DD_テーマ/
```

- `YYYY-MM-DD` は今日の日付、`テーマ` はキーワードやチャンネル名を短くしたもの（空白は `-` に置き換える）
- 例: `research/youtube/2026-11-10_Threads-運用/`
- 同じ日に同じテーマで再調査する時は既存フォルダを使い、ファイルを上書きしてよい
- 以下の手順に出てくる `<作業フォルダ>` はこのフォルダのパスに置き換える

## 3. モードA: 市場調査

### 3-1. 検索して動画情報を取る

件数の初期値は20件。最大50件まで（多いほど時間がかかり、YouTube 側の制限にもかかりやすい。20件でおよそ20〜30秒）。

2段階で取る。

1段目: 検索結果から動画のURLだけを集める（数秒で終わる）

```bash
yt-dlp --flat-playlist -O "%(url)s" "ytsearch20:キーワード" 2> "<作業フォルダ>/errors.log" \
  | grep -E "watch\?v=|/shorts/" > "<作業フォルダ>/urls.txt"
```

2段目: 集めた動画1本ずつの詳しい情報を取る

```bash
yt-dlp --skip-download --ignore-errors --no-playlist -a "<作業フォルダ>/urls.txt" \
  -O "%(.{upload_date,view_count,duration_string,channel,channel_follower_count,webpage_url,title})j" \
  > "<作業フォルダ>/videos.jsonl" 2>> "<作業フォルダ>/errors.log"
```

- `ytsearch20:` の数字が件数
- 1段で済ませない理由: 検索結果にはチャンネルや再生リストが混ざることがあり、そのまま詳しい情報を取りにいくとチャンネルの全動画を読み始めて終わらなくなる。`grep` で動画URLだけに絞ってから2段目に進む
- 1段目の `--flat-playlist` だけでは投稿日と登録者数が取れない（再生数だけになる）。2段目が必要
- 1行1動画の JSON が保存される。項目が取れなかった動画はその項目が抜けるだけで、処理は続く

### 3-2. 伸びの指標を計算して並べる

次の集計を実行して `ranking.md` を作る（モードBでも同じものを使う）。

```bash
python3 - "<作業フォルダ>/videos.jsonl" > "<作業フォルダ>/ranking.md" <<'PY'
import json, sys, statistics, unicodedata
sys.stdout.reconfigure(encoding="utf-8")
from datetime import date, datetime
nfc = lambda s: unicodedata.normalize("NFC", str(s or "")).replace("|", "｜")
rows = []
for line in open(sys.argv[1], encoding="utf-8"):
    try:
        d = json.loads(line)
    except ValueError:
        continue
    v, s = d.get("view_count"), d.get("channel_follower_count")
    try:
        up = datetime.strptime(d.get("upload_date") or "", "%Y%m%d").date()
        days = max((date.today() - up).days, 1)
    except ValueError:
        up, days = None, None
    rows.append(dict(up=up, v=v, s=s, days=days, dur=d.get("duration_string") or "-",
                     ch=nfc(d.get("channel")), title=nfc(d.get("title")), url=d.get("webpage_url", ""),
                     per_day=round(v / days) if v is not None and days else None,
                     ratio=round(v / s, 2) if v is not None and s else None))
vals = [r["v"] for r in rows if r["v"] is not None]
med = statistics.median(vals) if vals else 0
f = lambda x: "-" if x is None else (f"{x:,}" if isinstance(x, int) else str(x))
print(f"取得日: {date.today()} / 件数: {len(rows)} / 再生数の中央値: {med:,.0f}\n")
print("| # | 投稿日 | 再生数 | 1日あたり | 登録者 | 登録者比 | 中央値比 | 尺 | チャンネル | タイトル | URL |")
print("|---|---|---|---|---|---|---|---|---|---|---|")
rows.sort(key=lambda r: r["per_day"] or 0, reverse=True)
for i, r in enumerate(rows, 1):
    mr = round(r["v"] / med, 1) if r["v"] is not None and med else None
    print(f'| {i} | {r["up"] or "-"} | {f(r["v"])} | {f(r["per_day"])} | {f(r["s"])} | {f(r["ratio"])} | {f(mr)} | {r["dur"]} | {r["ch"]} | {r["title"]} | {r["url"]} |')
PY
```

指標の読み方:

- 1日あたり: 再生数 ÷ 投稿からの日数。古い動画が有利にならないよう、この値の高い順に並ぶ
- 登録者比: 再生数 ÷ チャンネル登録者数。1.0 を超えた動画は、チャンネルの規模以上に外へ広がった動画。登録者1,000人未満のチャンネルは比率が跳ねやすいので参考扱いにする
- 中央値比: 今回取れた動画の再生数の中央値に対する倍率。2.0以上を「頭ひとつ抜けた動画」とみなす

「伸びている動画」は、1日あたり上位、登録者比1.0以上、中央値比2.0以上のどれかに当てはまる動画とする。直近の流れを見たい時は、投稿から180日以内の動画に絞った見方も添える。

### 3-3. 傾向を読む

伸びている動画のタイトルと数字から、次の4点を短くまとめる。

- 伸びているテーマ（同じ悩み・同じ切り口が複数並んでいるか）
- タイトルの型（数字入り、【】の使い方、問いかけ、実演・検証など）
- 尺と投稿時期の偏り
- まだ手薄なテーマ（検索結果に少ない、または古い動画しかない切り口）

ここで推測を事実のように書かない。数字から言えることと、タイトルから読み取った仮説を分けて書く。

→ 最後に「6. Threads 投稿のネタ案」を作る。

## 4. モードB: 競合分析

### 4-1. チャンネルを特定する

- `https://www.youtube.com/@ハンドル` や `https://www.youtube.com/channel/UC...` が来たらそのまま使う
- チャンネル名だけの時は検索して候補を出し、利用者にどれかを確かめてから進む

```bash
yt-dlp --flat-playlist -O "%(channel)s | %(channel_url)s" "ytsearch5:チャンネル名" 2>/dev/null | sort -u
```

この検索には必ず `--flat-playlist` を付ける（付けないと、検索結果に混ざったチャンネルの全動画を読み始めてしまう）。

### 4-2. 最近の動画を取る

初期値は最新30本（およそ40秒〜1分）。最大50本まで。

```bash
yt-dlp --skip-download --ignore-errors --playlist-end 30 \
  -O "%(.{upload_date,view_count,duration_string,channel,channel_follower_count,webpage_url,title})j" \
  "https://www.youtube.com/@ハンドル/videos" \
  > "<作業フォルダ>/videos.jsonl" 2> "<作業フォルダ>/errors.log"
```

- URL の末尾に `/videos` を付ける（通常の動画タブ）。ショート動画を見たい時は `/shorts` に変える
- このタブも `--flat-playlist` を付けると再生数と投稿日が取れないので付けない

続けて 3-2 の集計をそのまま実行して `ranking.md` を作る。

### 4-3. 伸びた動画の傾向を読む

- 中央値比2.0以上の動画を「伸びた動画」として抜き出す（無ければ上位5本）
- 伸びた動画と伸びていない動画で、テーマ・タイトルの型・尺・投稿間隔がどう違うかを並べて書く
- このチャンネルが繰り返し扱っているテーマと、反応が落ちているテーマを分ける
- 競合を批判する書き方はしない。自分の発信に取り入れられる点を中心にまとめる

→ 最後に「6. Threads 投稿のネタ案」を作る。

## 5. モードC: ネタ発掘（字幕から）

### 5-1. 字幕を取る

1回3本まで。動画ごとに実行する。

```bash
yt-dlp --skip-download --no-playlist --no-progress --write-subs --write-auto-subs --sub-langs "ja" --sub-format vtt \
  -o "<作業フォルダ>/subs/%(id)s.%(ext)s" "動画URL" 2>> "<作業フォルダ>/errors.log"
```

- `--write-subs` は投稿者が付けた字幕、`--write-auto-subs` は YouTube の自動字幕。両方指定すると投稿者の字幕が優先される
- `subs/` に `.ja.vtt` ができなければ `--sub-langs "ja-orig,ja-JP"` で1回だけ取り直す
- それでも無ければ、その動画は字幕なしとして利用者に伝え、別の動画を提案する
- タイトルや再生数も必要なら 3-1 と同じ `-O` の書式で、その動画URLを1本だけ指定して取る

### 5-2. 字幕を読みやすいテキストにする

自動字幕の VTT は時刻やタグ、重複行が多いので整形してから読む。

```bash
python3 - "<作業フォルダ>/subs/動画ID.ja.vtt" > "<作業フォルダ>/subs/動画ID.txt" <<'PY'
import re, sys, unicodedata
sys.stdout.reconfigure(encoding="utf-8")
prev = ""
for line in open(sys.argv[1], encoding="utf-8"):
    line = unicodedata.normalize("NFC", re.sub(r"<[^>]+>", "", line)).strip()
    if not line or "-->" in line or line.startswith(("WEBVTT", "Kind:", "Language:")):
        continue
    if line != prev:
        print(line)
        prev = line
PY
```

整形できたら `.vtt` は削除してよい（`.txt` だけ残す）。

### 5-3. 要点をまとめる

`.txt` を読み、動画ごとに次をまとめる。

- 動画全体の主張（1〜2行）
- 要点（5〜7個。手順・数字・注意点を優先）
- 動画内で語られた具体例や数字（誰の話か分かる形で。動画の話者の実績であって、利用者の実績ではない）
- 視聴者が抱えていそうな悩み（動画の話し方から読み取れる範囲で。コメント欄は取得しない）

自動字幕は聞き間違いが入る。固有名詞や数字が怪しい箇所は「字幕の誤りの可能性あり」と添える。

→ 最後に「6. Threads 投稿のネタ案」を作る。

## 6. Threads 投稿のネタ案（全モード共通の仕上げ）

調査結果を、利用者が自分の Threads で書ける投稿ネタに変換する。

1. プロジェクト内に利用者のプロフィール・発信ジャンル・文体ルールのファイルがあれば先に読み、ジャンルと口調を合わせる。無ければ調査テーマに沿って作る
2. ネタ案を5本作る。1本ごとに次の形で書く

```
### ネタ案1: （切り口を一言で）
- 元にした調査結果: （ranking.md の何番、または動画タイトル）
- フック案（1行目）: 
- 本文の骨子: （3〜5行分の流れを箇条書き）
- 自分の体験で埋める所: （利用者自身の経験・数字を入れるべき箇所）
- 元動画と差をつける点: 
```

ネタ案のルール:

- 動画の文章や言い回しを写さない。主張を自分の言葉で言い直せる形にする
- 動画に出てきた実績・数字を、利用者の実績として書かない。使う時は「YouTube で〇〇さんが話していた」のように出典を添える
- 「誰でも稼げる」「必ず伸びる」のような保証表現は使わない
- 利用者の体験が必要な箇所は空欄のまま残し、Claude が作り話で埋めない

## 7. レポートを保存して報告する

`<作業フォルダ>/report.md` に次の順でまとめる。

1. 調査の条件（モード、キーワードやチャンネル、件数、取得日）
2. 一覧（ranking.md の上位10本。モードCは対象動画のタイトルとURL）
3. 傾向、または要点
4. Threads 投稿のネタ案5本

チャットには、伸びている動画の上位5本、傾向の要約3行、ネタ案のフック5本だけを表示し、詳細は report.md のパスを伝える。

## 困った時

- `Sign in to confirm you're not a bot`、`HTTP Error 429` が出た: 短時間に取りすぎ。数十分あけてから件数を減らして再実行する。yt-dlp が古い場合は更新する
- 値が `-` になる: その項目を YouTube が返していない。登録者数を非公開にしているチャンネルもある
- 結果が0件: キーワードを短くする、英語表記も試す（例: スレッズ と Threads）
- タイトルが英語になる: `--flat-playlist` で取ったタイトルを使っている時に起きる。タイトルは2段目（`--flat-playlist` なし）の結果を使う
- 検索が何分も終わらない: 検索結果のチャンネルを丸ごと読んでいる。止めて、3-1 の2段階の手順でやり直す
- `errors.log` に `WARNING` だけが出ているなら、多くの場合そのまま使える（例: `No supported JavaScript runtime` の WARNING は、このスキルの用途では無視してよい）

## 守ること

- 個人のリサーチ用途に限る。取得した字幕や文字起こしを、ブログ・SNS・教材などにそのまま載せたり、他人に配ったりしない
- 動画ファイルはダウンロードしない。このスキルは `--skip-download` を必ず付ける
- 短時間に大量の取得をしない（1回の調査は50件まで）
- 再生数や登録者数は取得した時点の値。古いレポートを使う時は取得日を確認する
- YouTube の利用規約と、各動画の権利者の意向を尊重する
