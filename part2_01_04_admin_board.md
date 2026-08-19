[[← 前の章: 第1編第4章：実装規約・制約原則|part1_04_implementation_principles]] | [[📚 目次 (Home)|Home]] | [[次の章: 第2編第2章：プラグインアーキテクチャとサイドカー →|part2_02_plugin_architecture]]

# SPEC-ADMINBOARD-001: Settings UI (7大制御ビュー) ＆ Scraper View 仕様

## 1. Dumb UI原則に基づく責務
Vue 3 フロントエンドは状態ロジックを持たず、Actionイベント発行と表示に徹します。

## 2. 管理画面の「7大制御ビュー」
1. **Job コントローラー ＆ Scraper View**: サルベージキック、StdoutPipeによるリアルタイム進捗ログ疑似端末。
2. **Whitelist 管理ビュー**: 対象アカウント・キーワードのCRUDおよびトグル。
3. **個別記事編集ビュー**: 3言語翻訳テキスト（`full_text_ja/en/zh`）の手動微調整・保存。
4. **Stashスマート別窓導線**: `http://127.0.0.1:9999/scenes/{stash_scene_id}` への `_blank` 誘導。
5. **デフォルトCSSエディタ**: `plugins/{platform}/skin/design.css` のブラウザ直接編集・上書き。
6. **フォント微調整パネル**: 日・英・中の優先フォントをCSSカスタム変数へ動的シグナル同期。
7. **「Stash使わんし！」モードトグル**: `storage.stash_enabled` のワンクリック切り替え。

## 3. Python サイドカー連携シーケンス

```mermaid
sequenceDiagram
    autonumber
    participant UI as Settings UI (:5173)
    participant Go as Wails Go Core
    participant Py as Python Sidecar (main.py)
    
    UI->>Go: POST /api/jobs/salvage
    Go->>Py: exec.CommandContext() (並行数1排他キック)
    loop リアルタイム進捗
        Py-->>Go: PROGRESS 標準出力フラッシュ
        Go-->>UI: StdoutPipe中継 ➔ Scraper View ログ追加
    end
    Py->>Go: 共通中間JSON登録 ＆ 完了通知
```

---

[[← 前の章: 第1編第4章：実装規約・制約原則|part1_04_implementation_principles]] | [[📚 目次 (Home)|Home]] | [[次の章: 第2編第2章：プラグインアーキテクチャとサイドカー →|part2_02_plugin_architecture]]
