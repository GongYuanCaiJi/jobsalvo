---
status: accepted
---

# agent 維持全開權限,隔離靠另一個 macOS 帳號

agent 會讀不受信任的職缺頁,而 `tools/agent_run.py` 讓三家 agent 都用全開權限跑。這裡記下能不能縮小、為什麼現在不縮(#763)。

## 決策

不縮小。要限制 agent 碰得到什麼,用 README「權限與風險」寫的另一個 macOS 使用者帳號。

## 依據

以下在 macOS 27、codex-cli 0.180.0、Claude Code 2.1.358、Command Code 1.100.1 查證。

- **Codex 的沙箱裡開不了 ego-browser。** 用 `codex sandbox` 直接跑 `ego-browser nodejs -e "console.log(1)"`:`:workspace` 回「Failed to start ego lite」。網路全開、本機 socket 全放行還是同一句,`--log-denials` 列出被擋的是 ego 找自己程式的那條 macOS 系統通道(`mach-lookup com.citrolabs.ego.lite.ego-browser`)。官方的權限設定只有檔案、網路、unix socket 三種,沒有這一種可以放行。ego 自己的錯誤訊息也寫要改用 Full Access。所以要操作瀏覽器的任務(填表、查應徵進度、同步平台履歷、找缺)用沙箱就跑不起來。
- **Claude Code 的 Bash 沙箱官方寫明不是安全邊界**([Sandboxing](https://code.claude.com/docs/en/sandboxing)):只管 shell 指令,不管它自己的 Read、Edit、Write;不詢問權限的模式下,agent 可以自己把指令拿到沙箱外重跑。`--allowedTools` 白名單也擋不住:這些任務都需要 Bash,放行 Bash 就等於放行 Bash 做得到的事。
- **Command Code 沒有沙箱選項**,只有問不問權限。
- **容器或虛擬機**裡沒有使用者登入過的瀏覽器,網頁任務一樣做不了。
- 最值錢的東西是瀏覽器裡的登入狀態,而網頁任務本來就要用它。縮小檔案權限不會讓這一項變安全。

## 考慮過、現在不做

不開瀏覽器的兩段(準備履歷、客製履歷)在 Codex 上可以改用 `workspace-write`、不給網路,那兩段的 shell 指令就寫不到別處也連不出去。沒做是因為只保護到一家 agent 的兩段,同一份職缺原文在別的任務照樣由全開的 agent 讀;agent 在那兩段用的回報工具要寫使用者資料夾,也得另開洞。

## 什麼時候重新決定

ego-browser 能在 Codex 的沙箱裡啟動,或 Codex 的權限設定能放行指定的 macOS 系統服務時。用上面第一條那個指令就能重測。
