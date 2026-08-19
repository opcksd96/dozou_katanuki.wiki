#!/usr/bin/env python3
# File: update_part2_01_boot_sequence.py
# -*- coding: utf-8 -*-
"""
part2_01_administration_and_recovery.md 更新スクリプト
- 1.8節（ブートシーケンス・パイプ監視・インメモリプロキシ仕様）を末尾ナビゲーション直前に安全に追記
"""

import sys
from pathlib import Path

TARGET_FILE = Path("part2_01_administration_and_recovery.md")

BT = chr(96) * 3

SECTION_1_8_TEMPLATE = """## 1.8 Wails キメラデスクトップ・ブートシーケンスと Stash プロセス統治仕様

本システムが単一のデスクトップアプリケーション（`dozou_katanuki.exe`）として起動し、内包する `stash-win.exe` を安全にヘッドレス起動・監視・インメモリプロキシ中継するための**「ブートシーケンスおよびプロセス統治仕様」**を規定します。

### 1. ブートシーケンス＆ライフライン統合フロー

@BT@mermaid
sequenceDiagram
    autonumber
    participant OS as OS / Process Manager
    participant Wails as Wails Core (Go :OnStartup)
    participant Pipe as Stdout/Stderr Scanner
    participant Stash as Stash Engine (stash-win.exe)
    participant Proxy as In-Memory Proxy (AssetHandler)
    participant UI as Frontend (Vue 3 Dumb Frame)

    Note over Wails, OS: 1. 起動時ゾンビプロセスの事前クレンジング
    Wails->>OS: taskkill /F /IM stash-win.exe (残留プロセス強制パージ)

    Note over Wails, Stash: 2. ヘッドレス子プロセスのキックスタート
    Wails->>Stash: exec.Command("./bin/stash-win.exe", "--config", "stash.yml")<br/>(CREATE_NO_WINDOW: ウィンドウ完全非表示)
    Wails->>Pipe: StdoutPipe / StderrPipe アタッチ

    Note over Pipe, Stash: 3. 標準出力・エラー出力の常時監視
    loop 起動ログスキャン
        Stash-->>Pipe: Stdout/Stderr ログストリーム
        Pipe->>Pipe: "Server started on :9999" / エラー検知
    end

    Note over Wails, Stash: 4. GraphQL 内部ヘルスチェック
    Wails->>Stash: POST http://127.0.0.1:9999/graphql (Ping Query)
    Stash-->>Wails: 200 OK (GraphQL Ready)

    Note over Wails, Proxy: 5. インメモリ・リバースプロキシ展開
    Wails->>Proxy: AssetHandler に /stash-proxy/* 内部中継ルーティングを登録<br/>(外部TCPポート9998は一切開放せずメモリ内閉塞)

    Note over Wails, UI: 6. 接続完了通知と画面描画開始
    Wails->>UI: Wails Event: "stash:ready" (ステータス: ONLINE)
    UI->>UI: StatusBanner を緑色 [接続完了] に更新し、タイムライン取得開始
@BT@

### 2. `stash-win.exe` のキックスタートとゾンビパージ規約
*   **起動時ゾンビパージ (Pre-launch Zombie Purge)**:
    Wailsの起動フック（`OnStartup`）の最初期段階において、OSのプロセス一覧をスキャンし、前回の強制終了等で残留している `stash-win.exe` を `taskkill` 等で強制終了します。これにより、ポート `9999` のバインド競合や設定ファイルの排他ロックエラーを未然に100%遮断します。
*   **非表示ヘッドレス起動 (Headless Execution)**:
    `config.json` の `storage.stash_enabled` が有効な場合、OSのコンソールウィンドウを一切生成しないフラグ（Windows: `CREATE_NO_WINDOW` / `HideWindow: true`）を付与して `./bin/stash-win.exe` を非同期サブプロセスとして起動します。これにより、ユーザーには余計な黒い画面（コマンドプロンプト）を一切見せず、完全なネイティブGUIアプリとしての体験を維持します。
*   **道連れ終了（Lifeline Synchronization）**:
    Wailsデスクトップのメインウィンドウが閉じられた際（`OnShutdown` フック）、保持しているプロセスハンドルに対して `Process.Kill()` を発行し、親プロセスと運命を共にして完全終了させます。

### 3. Stdout / Stderr のリアルタイムパイプ監視とヘルスチェック
*   **パイプインターセプトとログバッファリング**:
    起動した `stash-win.exe` の `StdoutPipe` および `StderrPipe` にスキャナー（Goroutine）を常駐させ、出力されるログメッセージをリアルタイムでインターセプトします。
*   **起動完了トリガーの検知**:
    出力ログから `Server started on` または `GraphQL engine ready` などの初期化完了キーワードを検知した瞬間、Wails内部のヘルスチェッカーをキックします。
*   **GraphQL 疎通確認（Loopback Ping）**:
    ポート `9999`（`127.0.0.1:9999/graphql`）に向けて軽量なバージョン取得クエリを発行し、`200 OK` の正常応答が得られたことを確認して「Stash起動完了」と判定します。
*   **異常終了・パニック検知**:
    もし Stderr に致命的エラー（ポート衝突、YAML破損等）が出力されたり、プロセスが予期せず終了した場合は、即座にエラーログをメモリに退避し、フロントエンドへ障害アラートを発行します。

### 4. インメモリ展開によるリバースプロキシ隠蔽ポリシー（外部閉塞）
*   **外部プロキシポート（:9998等）の完全廃止**:
    従来の設計に存在したプロキシ用TCPポートの外部開放を全廃し、Wailsの `AssetHandler` を用いて **Goのメモリ内部でリバースプロキシを展開** します。外部からの不正アクセスやローカルポート競合のリスクをゼロにします。
*   **インメモリ・ルーティングとCORS透過無効化**:
    フロントエンド（Vue 3）から要求される `/stash-proxy/*` 形式のメディアストリーム要求を Go の内部メモリでインターセプトし、`http://127.0.0.1:9999/*` へ透過中継します。ブラウザの Same-Origin Policy を満たすHTTPヘッダーを内部で自動付与するため、CORSエラーを起こさずにゼロレイテンシで動画・画像をストリーミング可能です。

### 5. 接続完了通知とUIステータス表示プロトコル
*   **ライフラインイベント発行**:
    ヘルスチェック完了と同時に、Wailsランタイムイベント（`stash:status`）を通じて、フロントエンドへ `{ status: "CONNECTED", port: 9999 }` のシグナルを一方向（UDF）にプッシュします。
*   **フロントエンド（StatusBanner.vue）の宣言的表示**:
    フロントエンドは受信したシグナルに基づき、ヘッダー上部のステータスインジケーターを `[CONNECTING]`（黄）から `[ONLINE: Stash Ready]`（緑）へと切り替え、タイムラインの初回データフェッチを開始します。"""

SECTION_1_8_CONTENT = SECTION_1_8_TEMPLATE.replace("@BT@", BT)


def update_file(dry_run: bool):
    if not TARGET_FILE.exists():
        print(f"❌ ファイルが存在しません: {TARGET_FILE}")
        return

    content = TARGET_FILE.read_text(encoding="utf-8")

    footer_nav = "[[← 前の章: 第1編第4章：実装規約・制約原則|part1_04_implementation_principles]] | [[📚 目次 (Home)|Home]] | [[次の章: 第2編第2章：プラグインアーキテクチャとサイドカー →|part2_02_plugin_architecture]]"

    if "## 1.8 " in content:
        parts = content.split("## 1.8 ")
        base_body = parts[0].strip()
    else:
        base_body = content.replace(footer_nav, "").strip()
        while base_body.endswith("---"):
            base_body = base_body[:-3].strip()

    new_content = (
        base_body
        + "\n\n---\n\n"
        + SECTION_1_8_CONTENT.strip()
        + "\n\n---\n\n"
        + footer_nav
        + "\n"
    )

    if not dry_run:
        TARGET_FILE.write_text(new_content, encoding="utf-8")
        print(
            f"🎉 {TARGET_FILE.name} に1.8節（ブートシーケンス仕様・Mermaid完全準拠）を反映いたしました！"
        )
    else:
        print(
            f"💡 Dry-Run完了: {TARGET_FILE.name} への追記準備が完了しています。`--run` を付けて実行してください。"
        )


if __name__ == "__main__":
    dry_run = "--run" not in sys.argv
    update_file(dry_run)
