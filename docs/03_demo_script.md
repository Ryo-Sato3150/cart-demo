# 手順③：発表デモ台本（約9分）

スライド（ステップ1〜5）に沿った当日の進行台本です。
実演するのはステップ1〜4。ステップ5（coding agent）はスライドでの説明のみ。
操作の詳細は `01_copilot_local_test_gen.md` / `02_copilot_coding_agent.md` を参照。

| 時間 | ステップ | 対応スライド | 見せるもの |
|---|---|---|---|
| 1分 | 1. ロジックを見せる | 5・6 | `pricing.py` と Before のカバレッジ（72%） |
| 3分 | 2. Copilot でテスト生成 | 6 | `/tests` で一括生成 → カバレッジ 100% 近く |
| 1.5分 | 3. PR 作成 | 7 | ブランチ → コミット → push → PR |
| 2分 | 4. CI 自動実行 | 4・7 | PR の Checks が緑になる / Summary のカバレッジ |
| 1分 | 5. （応用）coding agent | 8 | スライドで説明のみ（実演なし） |
| 0.5分 | まとめ | 9 | — |

---

## 0. 事前準備（前日〜直前）

- [ ] `main` に push 済みで、CI が一度緑になっている（pip キャッシュで本番の CI 待ちが短くなる）
- [ ] バックアップブランチ `demo/backup-tests` がある（下記「トラブル時」参照）
- [ ] `gh auth status` が OK
- [ ] VS Code に `pricing.py` / `test_pricing.py` / ターミナルを開き、フォントを拡大
- [ ] `main` の `tests/test_pricing.py` が最小サンプル（4テスト）に戻っている
- [ ] 前回のデモで作った `add-tests` ブランチ・PR が残っていれば削除しておく

---

## ステップ1：ロジックを見せる（1分）

1. `src/cart/pricing.py` の `calculate_total` を開き、docstring の計算順序
   （小計 → 割引 → 税 → 送料）を見せる。
2. 「割引・税・送料の組み合わせ」の例として、
   **送料は割引前の小計で判定される**というクセのある仕様を紹介する。
3. Before を見せる:

   ```bash
   pytest --cov=cart --cov-report=term-missing
   ```

   ```
   4 passed
   src\cart\pricing.py   72%   Missing: 59, 61, 80, 85-88, 93, 110, 112, 128
   ```

   > 💬「赤い行番号は、テストが一度も通っていない分岐です」

## ステップ2：Copilot Chat でテスト自動生成（3分）

Copilot Chat に入力:

```
/tests #file:src/cart/pricing.py の全関数について、正常系・異常系・境界値を
parametrize で網羅して。特に以下を必ず含めて:
- shipping_fee の送料無料境界（4999 / 5000 / 5001）
- calculate_tax の切り捨て（109円 → 10円）
- 5000円の商品に10%クーポン → 送料無料のまま 4950円
```

- `.github/copilot-instructions.md` のおかげで、指示しなくても
  **AAA パターン・日本語テスト名**で出てくることを見せる。
- 生成結果を `tests/test_pricing.py` に貼り付けて再実行:

  ```bash
  ruff check .
  pytest --cov=cart --cov-report=term-missing
  ```

  → **72% → 100% 近く**（バックアップ版は 38 テスト / 100%）
- 期待値が間違ったテストが出たら隠さず見せる。
  > 💬「Copilot を鵜呑みにせず、仕様と実装のどちらが正しいか人が判断する」

## ステップ3：PR を作る（1.5分）

```bash
git switch -c add-tests
git add tests/          # -A は使わない
git commit -m "test: pricing の正常系/異常系/境界値を追加"
git push -u origin add-tests
gh pr create --fill
```

## ステップ4：CI が自動実行（2分）

- PR の **Checks** を開き、実行中 → 緑を見せる。
  待ち時間に `.github/workflows/ci.yml` を開き、Lint → pytest → カバレッジの流れを説明。
- 緑になったらジョブの **Summary** に出るカバレッジ%を見せる。

### （任意）わざと赤にする

スライド4「問題はマージ前に検知できる！」を実演する場合:

```bash
# テストファイルの先頭に未使用 import を1行足す（例: import os）
git commit -am "chore: わざと Lint エラー" && git push
# → ruff で赤 → 行を消して再 push → 緑
```

## ステップ5（応用）：Copilot coding agent（1分・スライドのみ）

実演はせず、スライド8に沿って説明する。

1. **Issue に Copilot をアサイン** — 作業内容（例: 「pricing.py のテストカバレッジを上げる」）を
   Issue に書き、Assignees で Copilot を選ぶだけ。
2. **ドラフト PR が自動作成** — しばらくすると、テストを追加した PR が届く。
3. **CI の結果を見てレビュー・マージ** — ステップ4と同じ CI が PR で自動で回る。
   追加の依頼は PR に `@copilot ...` とコメントすればよい。

> 💬「今日手元でやったテスト生成から PR 作成までを、Issue を書くだけで任せられます」

試したい人向けの手順は `02_copilot_coding_agent.md` のパート3を案内する。

## まとめ（30秒）

> 💬「人はロジックと仕様の判断に集中、テストは Copilot、品質ゲートは CI」

---

## トラブル時

**Copilot の生成が崩れた / 時間が押した**
バックアップの完成版テストに差し替える:

```bash
git checkout demo/backup-tests -- tests/test_pricing.py
pytest --cov=cart --cov-report=term-missing
```

**CI が遅い**
事前に緑になった過去の Actions 実行画面を別タブで開いておき、そちらを見せる。

---

## デモ後のリセット

```bash
git switch main
git checkout -- tests/test_pricing.py
git branch -D add-tests
git push origin --delete add-tests   # PR を閉じてから
```
