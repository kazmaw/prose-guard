# prose-guard

Claude Code に、読みやすい日本語の文章を書かせるプラグインです。

文章の書き方をセッションのたびに指示し、行やバレットの長さを数値で判定します。
違反した文章は、hook が差し戻して書き直させます。

## 何をするか

5つの層で文章を整えます。

| 層 | 中身 | 効き方 |
| --- | --- | --- |
| 文章スタイル | 敬体、1文1主張、段落の区切り方、穴埋めの禁止 | セッション開始時に注入 |
| 承認サマリー | spec と plan の冒頭に置く要約の項目 | スキル `prose-guard:approval-summary` |
| PR 本文 | 変更点を段落から書く、2段の箇条書き | セッション開始時に注入 |
| 出力の既定 | 簡潔さ、平易な指摘、コピペ用のコードブロック | セッション開始時に注入 |
| 文章リンタ | 行、バレット、段落の長さの判定 | hook が違反を差し戻す |

## 入れ方

Claude Code に次の文を貼ると、Python 3 の確認から導入まで進めます。

```text
prose-guard（https://github.com/kazmaw/prose-guard）を入れてください。

1. `python3 --version` を実行して、Python 3 が動くか確かめてください。
   動かなければ、入れ方を私に確認してから入れてください。
   macOS なら `xcode-select --install` か `brew install python` です。
2. 次の2つを実行してください。
   - `claude plugin marketplace add kazmaw/prose-guard`
   - `claude plugin install prose-guard@prose-guard`
3. `claude plugin list` で、prose-guard が有効になったか確かめてください。
4. 最後に、新しいセッションを始めるよう私に伝えてください。
```

自分で入れるときは、Claude Code の中で次を実行します。

```text
/plugin marketplace add kazmaw/prose-guard
/plugin install prose-guard@prose-guard
```

入れたあとの新しいセッションから効きます。

前提として Python 3 が要ります。外部ライブラリは使いません。

## 使える場所

| 場所 | 使えるか |
| --- | --- |
| Claude Code（ターミナル、IDE 拡張） | すべて効きます |
| Claude Desktop の Code タブ | すべて効きます。CLI と設定とプラグインを共有します |
| Claude Desktop の Cowork | ほぼ効きます。制限は下に書きます |
| claude.ai と Desktop の通常チャット | hook が動かないので、ルールの注入も検査も効きません |

Desktop の Code タブは、`+` ボタンの「Plugins」からも入れられます。

Cowork では、プラグインの hook は5種類とも動きます。
ただし、次の2点が CLI と違います。

- **起動直後はルールが届かないことがある**
  - セッションを再開すると届きます。
  - 届く前の回答や書き込みも、Stop と PostToolUse の検査は受けます。
- **Mac の `~/.claude/prose-guard.json` は読まれない**
  - Cowork はサンドボックスの中で動くためです。
  - `watch_dirs` の検査は効きません。
  - MCP の投稿前チェックは、既定のツールだけで動きます。

## 設定しなくても効くもの

- `*pr-body*.md` と `*pr_body*.md` への書き込みの検査
- `gh pr`・`gh issue`・`gh api` で送る本文の、送信前の検査
- Slack と ClickUp の主な投稿ツールで送る本文の、送信前の検査
  - 対象のツールは、下の「既定で検査するツール」の表のとおりです。
- チャット回答の検査
- 文章ルールの注入と、承認サマリーのスキル

## 設定

`~/.claude/prose-guard.json` に書きます。
ファイルが無ければ、上の「設定しなくても効くもの」だけで動きます。

```json
{
  "watch_dirs": ["~/Documents/ObsidianVault"],
  "skip_globs": ["*/maps/取り込みダイジェスト.md"],
  "post_tools": ["slack_send_message", "clickup_create_task_comment", "clickup_update_task"],
  "replacing_tools": ["clickup_update_task"]
}
```

同じ内容を `prose-guard.example.json` に置いています。

| キー | 意味 |
| --- | --- |
| `watch_dirs` | 配下の `.md` をすべて検査するディレクトリ。絶対パスか `~` 始まりで書きます |
| `skip_globs` | 検査しないファイルの glob。絶対パスと照合し、`*` は `/` もまたぎます |
| `post_tools` | 送信前に検査して止める MCP ツールの名前。省くと下の表のツールすべてになります |
| `replacing_tools` | `post_tools` のうち、本文を丸ごと置き換えるもの。省くと下の表の置き換えの列になります |

- **`watch_dirs` の除外**
  - 配下のドット始まりのフォルダ（`.obsidian` や `.trash`）は検査しません。
- **`post_tools` の書き方**
  - MCP ツール名の最後の `__` より後ろを書きます。
  - `mcp__claude_ai_Slack__slack_send_message` なら `slack_send_message` です。
  - 書くと既定のツールと置き換わります。足したいときは、既定のツールも並べて書きます。
  - `[]` と書くと、MCP の投稿前チェックを止められます。
- **`replacing_tools` の効き方**
  - 会話の中で読み込んだ既存の行は、検査から外します。
  - 他の人が書いた文を理由に、差し戻さないためです。

設定を読めないときや `watch_dirs` に絶対パスでも `~` 始まりでもない
エントリがあるときは、stderr に警告を出して既定値で動きます。
警告はセッション開始時にも表示します。

既定で検査するツールは次のとおりです。
`post_tools` を自分で書くときの参考にもなります。

| サービス | 投稿 | 本文の置き換え |
| --- | --- | --- |
| ClickUp | `clickup_create_task_comment`、`clickup_create_comment`、`clickup_send_chat_message`、`clickup_create_task`、`clickup_create_document`、`clickup_create_document_page` | `clickup_update_comment`、`clickup_update_task`、`clickup_update_document_page` |
| Slack | `slack_send_message`、`slack_send_message_draft`、`slack_schedule_message` | なし |

自分で書くときは、置き換えの列のツールを `post_tools` と `replacing_tools` の両方に書きます。

## 判定ルール

| ルール | 条件 | 重さ |
| --- | --- | --- |
| `long_line` | 散文の1行が100字を超える | warn |
| `long_line` | 散文の1行が140字を超える | block |
| `fat_bullet` | 1つのバレットが100字を超える | block |
| `multi_sentence_bullet` | 100字以上のバレットに3文以上ある | block |
| `arrow_reason` | バレットで `←` を使って理由をつなぐ | block |
| `inline_labels` | `**ラベル**:` が1行に2つ以上ある | block |
| `long_paragraph` | 散文が4行以上続く | warn |

- 日本語が3割に満たない行は、上限を1.6倍に緩めます。
- コードブロック・表・引用・見出し・frontmatter は数えません。
- URL を含む行は、長さを数えません。
- インラインコードは4字として数え、リンクは表示される文字だけを数えます。

差し戻すかどうかは、経路ごとに決まっています。

| 経路 | 差し戻す条件 |
| --- | --- |
| Write と Edit | 書いた箇所に block が1件以上ある |
| Bash | コマンドで書いた行に block が1件以上ある |
| MCP の投稿と `gh` | 本文に block が1件以上ある（送信前に止めます） |
| チャット回答 | 200字以上で、block が出た行が2行以上ある（1ターンに1回まで） |

## 一時停止

```sh
touch ~/.claude/.prose-guard-off   # 止める
rm ~/.claude/.prose-guard-off      # 再開する
```

止めている間は、指示の注入も検査もしません。

チャット回答の差し戻しだけを止めるときは、別のファイルを置きます。

```sh
touch ~/.claude/.prose-guard-stop-off   # 止める
rm ~/.claude/.prose-guard-stop-off      # 再開する
```

- 文章ルールの注入と、ファイルや投稿の検査はそのまま続けます。
- 差し戻しがないと違反がどれだけ増えるかは、`evals/stop_rate.py` で前後を比べます。

## 更新

```sh
claude plugin marketplace update prose-guard
claude plugin update prose-guard@prose-guard
```

そのあと新しいセッションを始めます。

## テスト

```sh
python3 -m unittest discover -s tests
```

## 評価

差し戻しの文言や語彙のルールを変えるときは、変える前後で次を回します。
どちらも `claude` コマンドで Claude を呼ぶか、手元の会話記録を読みます。

```sh
python3 evals/rewrite_eval.py --candidate "新しい直し方の注意"
python3 evals/vocab_count.py
python3 evals/false_positive.py
python3 evals/stop_rate.py
```

- **`rewrite_eval.py`**
  - 差し戻された文章を、今の注意と候補の注意でそれぞれ書き直させます。
  - 元の文章から意味がずれた箇所を、どちらの案かを伏せて別の呼び出しで数えます。
  - 同じ文言でも回ごとの件数が大きく揺れるので、2つの案は必ず同じ回で比べます。
- **`evals/samples.json`**
  - 架空の題材で作った、差し戻される文章の例です。
  - 実際の差し戻しより崩れ方が大きいので、手元の実例があれば `--samples` で渡します。
- **`vocab_count.py`**
  - 「AI 特有の言い回し」の語が、回答に週ごとにどれだけ出たかを数えます。
- **`false_positive.py`**
  - 直近の Stop の差し戻しを抜き出し、元のままで読めた箇所（誤検知）の割合を見積もります。
  - 判定は Claude が行います。利用者の手判定とは、20件中17件で一致しました。

- **`stop_rate.py`**
  - チャット回答のうち、差し戻す条件に当たる回答の割合を週ごとに出します。
  - 書き直した回答は数えないので、差し戻しを止めた期間とそのまま比べられます。

## バージョン

1.0.0 からは、次の3つを壊す変更だけをメジャーバージョンで出します。

- `~/.claude/prose-guard.json` のキーと意味
- 判定ルールの名前としきい値
  - 今まで通っていた文章が、更新したあとに差し戻されないようにします。
- 差し戻す経路と条件（上の「差し戻すかどうか」の表）

検査する場所や warn のルールを足す変更は、マイナーバージョンで出します。
文言の調整や不具合の修正は、パッチバージョンで出します。

## ライセンス

MIT です。詳しくは `LICENSE` を見てください。

言い回しのルールと書き直しの注意は、[nanaism/yomiyasu](https://github.com/nanaism/yomiyasu)（MIT）を元にしています。
