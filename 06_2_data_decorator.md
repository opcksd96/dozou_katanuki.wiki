# 6.2 Data Decorator（プラグイン連携データ装飾インターフェース）
**プロジェクト名** : dozou_katanuki (Pluggable UI & Multi-Format Local Archival System "土蔵・型抜き")  
**ドキュメントID** : SPEC-MIDDLEWARE-001-2  
**バージョン** : 4.0.0  
**作成日** : 2026-08-18  
**ステータス** : 正式仕様（Wails v2 キメラアーキテクチャ・プラグインインターフェース純化・ミューテーション時事前装飾）  

**Navigation** : [← 前の節: 6.1 Middleware Core Components](06_1_middleware_core) | [📚 目次 (Home)](Home) | [次の節: 6.3 Plugin Orchestrator →](06_3_plugin_orchestrator)

---

## 1. 概要とプラグイン層インターフェース規約
Data Decorator は、プラグイン層（Python Scraper/Mutator および Go Renderer）が共通中間構造体JSON（Unified Normalized JSON）を生成・処理する際に適用される**「共通データ装飾インターフェース」**です[cite: 1, 5]。

描画時の動的パースによるレイテンシ遅延を完全に防ぐため、重たいテキスト装飾、短縮URL展開、多言語翻訳キャッシュの生成はすべて**「インポート／ミューテーション時（ドライバー層へのPOST時）」にディスパッチされて確定**します[cite: 1, 2]。フェッチ時のミドルウェアは、確定済みの構造体を `RenderTree` へと即座にバインドしてフロントエンドへ流すだけのゼロコスト処理を実現します[cite: 1, 3]。

```mermaid
flowchart TD
    classDef plugin fill:#e8f5e9,stroke:#4caf50,stroke-width:2px;
    classDef deco fill:#fff3e0,stroke:#ff9800,stroke-width:2px;
    classDef core fill:#fce4ec,stroke:#e91e63,stroke-width:2px;
    classDef mid fill:#e1f5fe,stroke:#03a9f4,stroke-width:2px;

    subgraph MutationPhase ["【書き込み時】インポート / ミューテーションパイプライン"]
        RawData["生パケット / WARC / HTML"]:::plugin
        
        subgraph DecoratorInterface ["Data Decorator インターフェース"]
            direction TB
            URLExpand["1. 短縮URL展開 ＆ サニタイズ"]
            HTMLLink["2. ハッシュタグ / メンション / 改行のHTML化"]
            Translate["3. 日・英・中 事前翻訳キャッシュ生成"]
        end
        
        Mutator["Mutator (プラグイン層)"]:::plugin
        CoreAPI["Core Backend API (:5176 / POST /api/articles)"]:::core
        DB[(SQLite3 archive.db)]:::core

        RawData --> Mutator
        Mutator --> DecoratorInterface
        DecoratorInterface -->|"完全装飾済み共通中間JSON"| CoreAPI
        CoreAPI --> DB
    end

    subgraph FetchPhase ["【読み出し時】ゼロレイテンシ供給"]
        Middleware["Middleware Core (:5175)"]:::mid
        RenderTree["RenderTree 配列 (即時バインド)"]:::mid
        Frontend["Frontend (Vue 3 Dumb UI)"]:::mid

        DB -->|"共通中間JSON"| Middleware
        Middleware -->|"ゼロパース / 0ms"| RenderTree
        RenderTree --> Frontend
    end
```

---

## 2. テキスト・短縮URL・HTMLリンク事前デコレーション
プラグイン層の Mutator は、共通中間構造体JSONを組み立てる段階で以下の装飾ルールを一括適用します[cite: 1, 5]。フロントエンドでの実行時正規表現パースは一切禁止されます[cite: 3]。

*   **短縮URL展開**: `url_redirects` 等の逆引き解決に基づき、テキスト内の短縮URL（`t.co` 等）を展開後の完全なURL文字列へ置換[cite: 1, 2, 6]。
*   **ハッシュタグのリンク化**:
    `#(\w+)` ➔ `<a href="/:platform/search?q=$1" class="hashtag-link">#$1</a>`[cite: 1]
*   **メンションのリンク化**:
    `@([a-zA-Z0-9_]+)` ➔ `<a href="/:platform/$1" class="mention-link">@$1</a>`[cite: 1]
*   **改行コードのDOM展開**:
    `\n` ➔ `<br/>` への安全なHTML展開コード化[cite: 1]。

---

## 3. 多言語事前翻訳キャッシュの確定と永続化
インポート時、Mutator 内のデコレータモジュールが日・英・中の 3 大言語翻訳を実行し、共通中間構造体JSONの `full_text_ja`, `full_text_en`, `full_text_zh` カラムに確定データとしてバインドします[cite: 1, 2]。

```json
{
  "full_text": "Past log automatic archival test complete! #memory",
  "full_text_ja": "過去ログの自動アーカイブテスト完了！ <a href=\"/twitter/search?q=memory\" class=\"hashtag-link\">#memory</a>",
  "full_text_en": "Past log automatic archival test complete! <a href=\"/twitter/search?q=memory\" class=\"hashtag-link\">#memory</a>",
  "full_text_zh": "过去日志自动归档测试完成！ <a href=\"/twitter/search?q=memory\" class=\"hashtag-link\">#memory</a>"
}
```
[cite: 1, 2]

*   **データベースへの書き込み**: Core API（`POST /api/articles`）経由でこれらを不変キャッシュとして永続化[cite: 1, 2]。
*   **フロントエンドでのゼロレイテンシ切り替え**: フェッチ時に `RenderTree.content` ハッシュへそのままマップされるため、画面上での言語切り替えはネットワーク通信も再装飾も走らず、完全ローカルでミリ秒トグルされます[cite: 1, 3]。

---

## 4. 仮想アバター解決 ＆ 露出隠蔽インターフェース
アバター画像の外部依存を遮断し、完全ローカル保全と過去ログの時代背景を再現するため、以下の世代管理ルールをインターフェースとして規定します[cite: 1, 4]。

1.  **原本の保全（Mutator ➔ バックエンド）**:
    *   Pythonスクレイパーが実ファイルを `assets/` に保存し、生URL（`avatar_original_url`）と共にバックエンドへ送信[cite: 4]。
2.  **世代キーの自動採番（バックエンド GORM）**:
    *   URL変更を検知した場合のみ `avatar_seq` をカウントアップし、仮想アバターキー `{username}_avatar_{seq:03d}`（例: `msluo14_avatar_002`）を決定して保存[cite: 2, 4]。
3.  **RenderTree への露出隠蔽バインド（ミドルウェアフェッチ時）**:
    *   フロントエンドへ渡す `RenderTree.author.avatar_url` には、完全相対パス **/assets/{platform}/{username}_avatar_{seq:03d}.jpg** のみをセットし、生URLはフロントから完全に隠蔽[cite: 1, 4]。

---

## 5. メディア確保ライフサイクルとSVGフィラー指示の構造化
添付メディアの定常状態は Stash 登録済みの `COMPLETED` です[cite: 3, 5]。デコレータインターフェースは、メディアの確保状態（`download_status`）に応じて `RenderMedia` の構造をシンプルに確定させます[cite: 3]。

```mermaid
flowchart LR
    classDef ok fill:#e8f5e9,stroke:#4caf50,stroke-width:2px;
    classDef ng fill:#fff3e0,stroke:#ff9800,stroke-width:2px;

    Status{"download_status の評価"}
    
    Status -->|COMPLETED| Path["実体相対プロキシパス直結<br/>- urls.stream (/stash-proxy/scene/...)<br/>- urls.image (/stash-proxy/image/...)"]:::ok
    Status -->|未確保状態<br/>QUEUED / DEAD_404<br/>OUTSOURCED / RETAINED| Directive["SVGフィラー描画指示<br/>- type: image / video / gif<br/>- failed_reason<br/>- urls は空配列"]:::ng
```

*   **定常状態（`COMPLETED`）**:
    *   Stash UUID に基づく完全相対パス（`/stash-proxy/...`）を `RenderMedia.urls` に直結[cite: 1, 3]。
*   **未確保状態（`QUEUED`, `DEAD_404`, `OUTSOURCED`, `RETAINED`）**:
    *   実体 URL を空にし、メディア種別（`type`）とエラー理由（`failed_reason`）を指示情報として格納[cite: 3]。フロントエンドはこれに基づき、カメラ・ビデオ・GIF を象った軽量 SVG プレースホルダーを宣言的に描画[cite: 3]。

---

## 6. 中間JSONから RenderTree への即時転送規約（Go Renderer）
フェッチ時、ミドルウェア（Go）は既に装飾済みの共通中間構造体JSONを受け取り、パース処理を挟むことなく O(1) で `RenderTree` に詰め替えて一方向（UDF）にストリームします[cite: 1, 3]。

```go
package renderer

import (
	"fmt"
	"dozou_katanuki/middleware/models"
)

// ToRenderTree は装飾済みの中間JSONを即座に RenderTree へマッピングします (ゼロパース)
func ToRenderTree(item models.UnifiedNormalizedJSON, platform string) models.RenderTree {
	return models.RenderTree{
		ID:             item.ID,
		ConversationID: item.ConversationID,
		CreatedAt:      item.CreatedAt.Format("2006-01-02T15:04:05Z07:00"),
		Content: models.RenderContent{
			Original: item.FullText,   // インポート時にリンク化・サニタイズ完了済み
			JA:       item.FullTextJA, // インポート時に翻訳・リンク化完了済み
			EN:       item.FullTextEN,
			ZH:       item.FullTextZH,
		},
		Author: models.RenderAuthor{
			NumericID:   item.Account.NumericID,
			Handle:      item.Account.Username,
			DisplayName: item.Account.DisplayName,
			AvatarURL:   fmt.Sprintf("/assets/%s/%s.jpg", platform, item.Account.AvatarURL),
			Bio:         item.Account.Bio,
		},
		Media:     mapMediaToRenderMedia(item.Media),
		IsLiked:   item.IsLiked,
		SourceURL: item.WaybackURL,
	}
}
```

---
**Navigation** : [← 前の節: 6.1 Middleware Core Components](06_1_middleware_core) | [📚 目次 (Home)](Home) | [次の節: 6.3 Plugin Orchestrator →](06_3_plugin_orchestrator)

# 6.2 Data & Skin Decorator（描画データ装飾とスキン配信）
**プロジェクト名** : dozou_katanuki (Pluggable UI & Multi-Format Local Archival System "土蔵・型抜き")  
**ドキュメントID** : SPEC-MIDDLEWARE-001-2  
**バージョン** : 4.0.0  
**作成日** : 2026-08-18  
**ステータス** : 正式仕様（Wails v2 キメラアーキテクチャ・プラグインインターフェース・Skin配信統合）  

**Navigation** : [← 前の節: 6.1 Middleware Core Components](06_1_middleware_core) | [📚 目次 (Home)](Home) | [次の節: 6.3 Job & Process Orchestrator →](06_3_plugin_orchestrator)

---

## 1. 概要とプレゼンテーションリソース供給の責務
Data & Skin Decorator は、フロントエンドの一般View（タイムライン画面）が描画を行うために必要な「装飾済みデータ（`RenderTree`）」および「表示定義スキン（Layout / CSS / JS）」を一元的に供給するゲートウェイです[cite: 1, 3, 5]。

描画時の動的パースによる遅延を物理的に根絶するため、重たいテキスト装飾や翻訳キャッシュ生成は「インポート（ミューテーション）時」に完了させておき、フェッチ時は $O(1)$ のゼロコストで `RenderTree` に詰め替えて配信します[cite: 1, 2, 3]。

```mermaid
flowchart TD
    classDef plugin fill:#e8f5e9,stroke:#4caf50,stroke-width:2px;
    classDef deco fill:#fff3e0,stroke:#ff9800,stroke-width:2px;
    classDef front fill:#e1f5fe,stroke:#03a9f4,stroke-width:2px;

    subgraph PresentationResources ["第6.2節: プレゼンテーションリソース供給"]
        direction TB
        RenderTreeGen["RenderTree 生成パイプライン<br/>- 多言語事前バインド<br/>- アバター世代パス解決<br/>- SVGプレースホルダー指示"]:::deco
        SkinGateway["Skin 配信ゲートウェイ<br/>- layout.yaml (コンポーネント構造)<br/>- design.css (装飾スタイル)<br/>- controller.js (インタラクション)"]:::deco
    end

    FrontendView["Frontend Pure View (/:platform)<br/>- Dumb UI Frame<br/>- ゼロレイテンシ描画"]:::front

    RenderTreeGen -->|"RenderTree 配列"| FrontendView
    SkinGateway -->|"Skin アセット"| FrontendView
```

---

## 2. テキスト装飾と多言語事前翻訳キャッシュの確定
プラグイン層の Mutator が共通中間構造体JSONを生成する段階で、以下の装飾と翻訳を一括適用してデータベースに永続化します[cite: 1, 2, 5]。

*   **短縮URL展開**: `url_redirects` 等から解決された正規URLへテキスト内の短縮URLを置換[cite: 1, 2, 6]。
*   **ハッシュタグ・メンションリンク化**: `#tag` ➔ `<a href="/:platform/search?q=tag">#tag</a>`、`@user` ➔ `<a href="/:platform/user">@user</a>`[cite: 1]
*   **多言語キャッシュの一括バインド**: インポート時に生成された `full_text_ja`, `full_text_en`, `full_text_zh` を `RenderTree.content` ハッシュへ格納し、画面側でのミリ秒言語切り替えを実現[cite: 1, 2, 3]。

---

## 3. アバター解決とメディア確保ライフサイクル指示
*   **アバター露出隠蔽（Cloaking）**: 生の外部URLはフロントからパージし、完全相対パス `/assets/{platform}/{username}_avatar_{seq:03d}.jpg` のみを `RenderTree.author.avatar_url` にセット[cite: 1, 2, 4]。
*   **メディア2択高速解決**: Stash ID が存在する定常状態（`COMPLETED`）は実体プロキシパス（`/stash-proxy/...`）をセットし、未確保状態（`QUEUED`, `DEAD_404`, `OUTSOURCED`, `RETAINED`）は種別に応じた軽量SVGフィラー描画指示を注入[cite: 1, 3, 5]。

---

## 4. スキンアセット（Skin Delivery）配信ゲートウェイ
フロントシェルからの動的なスキン要求を受け、ミドルウェアは `plugins/{platform}/skin/` 直下のアセットを透過的にサーブします[cite: 1, 5]。

*   **`GET /api/plugins/{platform}/skin/layout`**: `layout.yaml` を配信（コンポーネントの配置構成定義）[cite: 1, 3, 5]。
*   **`GET /api/plugins/{platform}/skin/design`**: `design.css` (MIME: `text/css`) を配信（プラットフォーム固有デザイン）[cite: 1, 5]。
*   **`GET /api/plugins/{platform}/skin/controller`**: `skin/controller.js` (MIME: `application/javascript`) を配信（スレッド探索やカルーセル操作）[cite: 1, 3, 5]。

---
**Navigation** : [← 前の節: 6.1 Middleware Core Components](06_1_middleware_core) | [📚 目次 (Home)](Home) | [次の節: 6.3 Job & Process Orchestrator →](06_3_plugin_orchestrator)