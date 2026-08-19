[[← 前の章: 第1編第4章：実装規約・制約原則|part1_04_implementation_principles]] | [[📚 目次 (Home)|Home]] | [[次の章: 第2編第2章：プラグインアーキテクチャとサイドカー →|part2_02_plugin_architecture]]

# SPEC-LIFECYCLE-001: Wails-Stash プロセスライフサイクル制御仕様

## 1. 起動・終了シーケンス (Lifeline Sync)

```mermaid
sequenceDiagram
    autonumber
    participant OS as OS / Process
    participant Wails as Wails Core (Go)
    participant Pipe as Stdout/Stderr Pipe
    participant Stash as Stash (stash-win.exe)
    participant UI as Frontend (Vue 3)

    Wails->>OS: 1. taskkill /F /IM stash-win.exe (ゾンビ事前パージ)
    Wails->>Stash: 2. exec.Command() (CREATE_NO_WINDOW ヘッドレス起動)
    Wails->>Pipe: 3. Stdout/StderrPipe 常時監視開始
    Stash-->>Pipe: 4. "Server started on :9999" ログ送出
    Wails->>Stash: 5. POST /graphql (内部疎通ヘルスチェック)
    Stash-->>Wails: 6. 200 OK (Ready)
    Wails->>UI: 7. Wails Event: stash:ready (ONLINE表示へ移行)
    Note over Wails, Stash: --- Wails終了時 ---
    Wails->>Stash: 8. Process.Kill() (Stash道連れ完全終了)
```

## 2. プロセス制御規約
* **ゾンビパージ**: `OnStartup` 時に前回の残存プロセスを強制終了し、ポート衝突を防止。
* **ヘッドレス起動**: OSウィンドウを一切生成せず、完全バックグラウンドで起動。
* **道連れ終了**: 親ウィンドウ終了時（`OnShutdown`）に確実に `Process.Kill()` を発行。

---

[[← 前の章: 第1編第4章：実装規約・制約原則|part1_04_implementation_principles]] | [[📚 目次 (Home)|Home]] | [[次の章: 第2編第2章：プラグインアーキテクチャとサイドカー →|part2_02_plugin_architecture]]
