[[← 前の章: 第1編第4章：実装規約・制約原則|part1_04_implementation_principles]] | [[📚 目次 (Home)|Home]] | [[次の章: 第2編第2章：プラグインアーキテクチャとサイドカー →|part2_02_plugin_architecture]]

# SPEC-CONFIG-001: 一元設定ポータル (config.json) 仕様

## 1. 設定構造ハイエラルキー (Single Source of Truth)
従来散逸していたYAMLや個別環境変数を全廃し、ルート直下の `config.json` をシステム唯一の設定の源泉（SSOT）とします。

* **system**: 実行環境（`env`）、デフォルトプラットフォーム、UI言語（`ja/en/zh`）。
* **network**: ポート定義（内部閉塞 `stash_port: 9999` 等）、バインドアドレス。
* **storage**: DBパス（`db_path`）、`stash_enabled`、物理メディア保存先。
* **scheduler**: ポーリング間隔、自動バックアップ周期、最大保持世代数。
* **broadcast**: 家庭内LANキャスト有効化フラグ、許可サブネット（CIDR）。
* **appearance**: 3言語対応の優先フォントファミリー定義。

## 2. 「Stash使わんし！」モード (物理フォルダ保存ポリシー)
`storage.stash_enabled` が `false` の場合、システムは Stashapp を起動せず、軽量な物理フォルダダイレクトサーブモードへ自律移行します。

* **物理マッピング**: ダウンロード完了ファイルを `{local_media_dir}/{platform}/{username}/{media_id}` にフラット保存。
* **相対URL動的解決**: タイムライン構築時、メディアURLは `/media-local/{platform}/{username}/{media_id}` へ自動置換され、軽量Goバイナリ単体で動態保存が完結します。

---

[[← 前の章: 第1編第4章：実装規約・制約原則|part1_04_implementation_principles]] | [[📚 目次 (Home)|Home]] | [[次の章: 第2編第2章：プラグインアーキテクチャとサイドカー →|part2_02_plugin_architecture]]
