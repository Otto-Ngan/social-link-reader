# social-link-reader

A read-only Codex skill for Instagram, Threads, YouTube and Shorts. It replies in Cantonese by default. Each system audio sample requires separate consent.

貼一條公開連結，讓 Codex 直接回答你對內容的問題。只貼連結時，它會用一兩句繁體廣東話概括重點。你可以追問某段對白、某張相或影片某一秒發生的事。

**v1.4.0** 支援 Instagram 貼文、輪播、Reels、Threads 貼文、YouTube 影片、Shorts、手機版連結及 `youtu.be` 短網址。

## 用法

在 Codex 輸入 `$social-link-reader`，再貼上連結。若環境已自動選用這個 Skill，可以只貼連結。

| 你可以這樣問 | 處理方式 |
| --- | --- |
| 「呢個 Reel 示範緊咩？」 | 核對原帖，按實際可見的步驟回答。 |
| 「呢條片 1:20 嗰陣發生咩事？」 | 優先查看指定時間附近的畫面。 |
| 「淨係聽原聲，講者想表達咩？」 | 只用聽到的內容回答。無法取得音訊時會說明限制。 |

## 安裝到 Codex

先檢查 [Skill 指引](skills/social-link-reader/SKILL.md)、[系統聲音流程](skills/social-link-reader/references/system-audio.md) 和 [預覽腳本](skills/social-link-reader/scripts/preview.py)。按你的環境選一種方式安裝，避免重複。

### 手動安裝

從 GitHub 下載原始碼並解壓，將整個 [`skills/social-link-reader`](skills/social-link-reader/) 資料夾複製到以下其中一個位置。保留所有子資料夾，確認 `SKILL.md` 在目標目錄的第一層。

| 使用範圍 | 目標目錄 |
| --- | --- |
| 目前專案 | `.agents/skills/social-link-reader/` |
| 目前使用者的所有專案 | `~/.agents/skills/social-link-reader/` |

已有同名 Skill 時，先比較兩份內容。安裝後可在 Codex 輸入 `$social-link-reader` 檢查能否選取。若未出現，請重新啟動 Codex。詳見 [OpenAI Skills 指南](https://learn.chatgpt.com/docs/build-skills)。

### GitHub CLI

若已安裝支援 [`gh skill install`](https://cli.github.com/manual/gh_skill_install) 的 GitHub CLI，且此儲存庫已發佈 `v1.4.0` 標籤，可用以下指令。把 `OWNER` 換成儲存庫擁有者的 GitHub 用戶名或組織名。

```sh
gh skill install OWNER/social-link-reader social-link-reader@v1.4.0 --agent codex --scope user
```

## 私隱及使用限制

- Skill 提供操作指引。讀取畫面和聽取原聲需要主機本身支援相關工具。安裝不會改動你的 ChatGPT 自訂指令、全域指引或系統權限。
- 預設不錄音。優先直接分析指定媒體。若需要擷取系統聲音，會先說明影片、片段、時長及暫存方式。**每次都要你明確批准，一次最多 15 秒。** 重試或換片段須重新批准。系統輸出可能混入其他程式的聲音，批准前請先暫停其他聲源。
- 不使用麥克風，不改音量，不輸出逐字稿或音檔。主機無法私下分析或安全清理暫存時，跳過系統擷取。這些規則由執行 Skill 的代理遵守，無法在作業系統層級隔離其他程式的聲音。
- 不操作社交帳戶或繞過登入限制。一般瀏覽可能留下觀看紀錄。若只能讀到標題、預覽或字幕，會指出實際可核實的部分。

## 開發與測試

可選的 Python 3.10+ 預覽腳本只使用標準庫。`--resolve` 只在本機整理連結。一般預覽模式會向相應平台讀取公開文字資料。YouTube 預覽只取官方 oEmbed 的標題及頻道。腳本不會播放影片或錄音。

在儲存庫根目錄執行以下命令，使用模擬資料測試網址、轉址、回應大小、錯誤處理及預覽限制。測試不需要登入、連網或錄音。

```sh
python -I -B tests/test_preview.py -v
```
