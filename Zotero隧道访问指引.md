# A 电脑操作指引（方案甲·已落地）— 本地 MCP 读 Zotero 库 + 反向隧道

> 架构（方案甲，无需 Zotero 桌面、无需云同步）：
> A 电脑：`zotero-mcp.exe serve`（直接读 `%ZOTERO_DATA_DIR%\zotero.sqlite`）
>   监听端口 **23001**
> A→B 反向隧道：`ssh -R 23000:127.0.0.1:23001 %B_SSH_TARGET%`（= <B_USER>@<B_HOST_IP>:22）
> B 电脑：Reasonix 的 MCP 配置 `http://localhost:23000/mcp` → 隧道 → A 的 zotero-mcp
> 已验证：从 B 经 23000 隧道能列出 40 个 zotero 工具 ✅

---

## ⚠️ 与旧版文档的两点差异（为什么这么改）

1. **A 的服务端口是 23001，不是 23000。**
   旧版写 `--port 23000`，但 A 机的 **23000 长期被 VS Code 占用**，导致旧方案实际上
   从没真正跑起来过。所以现在 zotero-mcp 起在 **23001**，隧道里把 B 的 23000 转发到 A 的 23001。
   （B 侧的 url 仍用 `localhost:23000`，端口无关。）
2. **隧道命令写法。** 旧版 `ssh -R 23000:localhost:23000`，A→B 隧道里若 B 侧转发目标写
   `localhost` 会解析成 B 自己，故必须写 `127.0.0.1` 且指向 A 的 **23001**。

---

## 一、A 电脑需要做的（一键双击，桌面已放好脚本）

不搞开机自启，需要时双击桌面脚本 **`启动-zotero全部.bat`**。它内部用 `start` 拉起 3 个**独立的 `.cmd` 子脚本**（各开一个小窗口）：
- **窗口① `_service.cmd`** — zotero-mcp 服务（`127.0.0.1:23001`），含 `set ZOTERO_LOCAL=true` 等，搜索 / 拿论文路径
- **窗口② `_files.cmd`** — PDF 文件服务（`127.0.0.1:28080`），B 拉全文用
- **窗口③ `_tunnel.cmd`** — 反向隧道（B:23000→23001、B:28080→28080，多行 `:loop`/`goto` 自动重连），给 B 访问用

三个 `.cmd` 与 bat 同在桌面。用独立 `.cmd` 是为了避免 `cmd /c "内联多命令"` 导致 `set`/`goto` 失效（见"九"）。

> 三个窗口都要保持开着；关掉哪个 = 对应服务停。若只想本机用，只需要窗口①②。

### 1. 启动 zotero-mcp 本地服务（读 %ZOTERO_DATA_DIR%）

由 **`启动-zotero全部.bat` 的窗口①** 负责。若想单独手动启动（等价命令，PowerShell）：

```powershell
$env:PYTHONIOENCODING='utf-8'
# 本地直读模式
$env:ZOTERO_LOCAL='true'
$env:ZOTERO_DB_PATH='%ZOTERO_DATA_DIR%\zotero.sqlite'
# 关键：必须设 sqlite backend，否则搜索走 Zotero Web API（本地大库会“搜很久/搜不到”）
$env:ZOTERO_SEARCH_BACKEND='sqlite'
& "$env:USERPROFILE\.local\bin\zotero-mcp.exe" serve --transport streamable-http --host 127.0.0.1 --port 23001
```

- 监听 `http://127.0.0.1:23001/mcp`，读取 `%ZOTERO_DATA_DIR%/zotero.sqlite`（配置在 `~/.config/zotero-mcp/config.json`）
- 保持该窗口常开 = 服务在运行；关闭窗口/重启电脑 = 服务停。

### 2. 建立反向隧道（A → B）

由 **`启动-zotero全部.bat` 的窗口③** 负责（自带断线自动重连，等价于，**两条映射**）：

```powershell
ssh -o ServerAliveInterval=30 -o ServerAliveCountMax=3 -N -R 23000:127.0.0.1:23001 -R 28080:127.0.0.1:28080 %B_SSH_TARGET%
```

- B 侧信息：ssh config 里的 `%B_SSH_TARGET%` = **<B_HOST_IP>**，用户 **<B_USER>**，端口 **22**
- 含义：
  - B 的 `localhost:23000` → A `localhost:23001`（zotero-mcp 搜索/拿路径）
  - B 的 `localhost:28080` → A `localhost:28080`（PDF 文件服务，读全文）
- 保持窗口常开；断线脚本会自动重连。

> 需要 TCP 端口连通时参考 `ssh -R 23000:127.0.0.1:23001 -R 28080:127.0.0.1:28080 %B_SSH_TARGET%`

---

## 二、B 电脑（Reasonix）— 已完成 ✅

`%USERPROFILE%\.mcp.json` 已写入（原配置备份为 `.mcp.json.bak`）：

```json
{
  "mcpServers": {
    "rogerthat": {
      "type": "http",
      "url": "http://127.0.0.1:7424/mcp"
    },
    "zotero": {
      "type": "http",
      "url": "http://localhost:23000/mcp"
    }
  }
}
```

> 新增 MCP 需要 **重启 B 的 Reasonix** 才会加载。

---

## 三、验证（已实测通过）

1. A：双击 `启动-zotero全部.bat`，窗口①/②无报错 + 窗口③显示连接并保持。
2. B：MCP 客户端加载 zotero，调用 `zotero_search_items` / `zotero_get_collections` 等。
3. 实测从 B 经 23000 隧道 MCP 握手返回 **Zotero 3.4.7**，`tools/list` 返回 40 个
   `zotero_*`/`search`/`fetch` 工具 = 打通 ✅
4. **搜索实测**：设 `ZOTERO_SEARCH_BACKEND=sqlite` 后，从 B 经隧道搜 "water" **0.7s 返回结果**。
   （修复前：默认 api 后端，本地大库搜索 30s+ 超时 / "No items found"。）

---

## 三·B、本机（A 电脑）也可直接用这套 zotero MCP（无需隧道）

"本机 MCP 也成功" = 在 **A 电脑自己的 Reasonix** 里也能调 zotero，不走隧道、不依赖 B。经验步骤：

1. **起服务**：双击 `启动-zotero全部.bat`（只需窗口①，若本机不用 B 可关掉窗口③），监听 `127.0.0.1:23001`。
2. **本机 Reasonix 已挂 zotero MCP**：
   - 工具已注册（`zotero_search_items` / `zotero_get_item_fulltext` / `zotero_semantic_search` 等 40 个），
     注册表在 `%LOCALAPPDATA%\Reasonix\mcp\zotero.json`。
   - 若本机 Reasonix 没加载 zotero：在 MCP 配置加 `http://127.0.0.1:23001/mcp`，重启 A 的 Reasonix。
3. **直接用**：在 A 的 Reasonix 里说"搜 Zotero 里 '遥感' 的论文"，即本地调 23001，0.2~0.7s 返回。
4. **本机无需**开隧道窗口/「窗口③」（隧道只给 B 用）。

验证（本机直连 23001，已实测）：`zotero_search_items(q='water'/'遥感'/'CNN'/'sediment')` 均 **0.2~0.7s** 返回标题+作者+摘要+标签。

> 本机与 B 可同时用同一服务：本机连 23001，B 经隧道 23000→23001，同一个 zotero-mcp，互不冲突。
> 锁库注意对两份一样：若 Zotero 桌面开着，先关掉再起服务。

---

## 四、故障排查

| 现象 | 原因 | 解决 |
|---|---|---|
| B 的 MCP 连不上 23000 | 隧道没建立 / A 服务没起 | A 确认两个 bat 窗口都开着 |
| 隧道连不上 B | B 的 IP/用户名/端口 | 确认 `%B_SSH_TARGET%` 指向 <B_HOST_IP>/<B_USER>；企业网络可能需 VPN |
| 隧道成功但 MCP 报错 | zotero-mcp 没起在 23001 | 用 `启动-zotero全部.bat` 起服务（窗口①），别手动改错端口 |
| B 侧工具没出现 | B 的 Reasonix 没重启 | 重启 B 的 Reasonix 加载新 MCP |

> 本方案完全读 **A 本地库**（%ZOTERO_DATA_DIR%，你的本地 PDF 库），不走云、不占同步空间、无需 Zotero 桌面。

---

## 五、本次实施记录（2026-08-24）

- 发现 A 的 **23000 端口被 VS Code 占用** → zotero-mcp 改用 **23001** 起服务。
- 反向隧道改为 **B:23000 → A:23001**，验证 B 侧 `127.0.0.1:23000` 可连 → `TUNNEL_OPEN`。
- B 侧通过 23000 隧道实测：MCP `initialize` → HTTP 200 + `Zotero 3.4.7`；
  `tools/list` → 40 个工具（`zotero_search_items`、`zotero_get_item_fulltext`、
  `zotero_semantic_search`、`search`、`fetch`、`zotero_read_pdf_pages` 等）。
- B 侧 `.mcp.json` 写入 zotero 配置（原文件备份 `.mcp.json.bak`）。
- 桌面启动脚本整合为 **`启动-zotero全部.bat`**（双击开 3 子窗口：zotero-mcp / PDF 文件服务 / 隧道；无自启动）。
- **搜索修复**：默认 api 后端卡死 → 改设 `ZOTERO_SEARCH_BACKEND=sqlite`，本地大库搜索 0.2~0.7s 返回。
- **双端验证**：本机 A 直连 23001 搜索成功；B 经隧道 23000 搜索 "water" 0.7s 返回（详见"三·B"）。
- **读全文卡点定位**：`zotero_get_item_fulltext` / `read_pdf_pages` 走 pyzotero 连 23119，
  而 23119 被 VS Code 占 → 超时。**改用文件层直读**：`zotero_get_attachment_path` 秒回拿到路径，
  A 起 HTTP 文件服务(28080) 暴露 storage，B 经隧道拉 PDF → **实测 0.7s 拿到全文**（详见"七"）。
- 给 zotero-mcp 的 uv 隔离环境补装 `pymupdf`（清华源，未污染全局/conda），供本地 PDF 解析用。
- **bat 内联失效修复**：早期 `start "名" cmd /c "& set ... & goto loop"` 内联写法导致
  `set ZOTERO_LOCAL=true` 不生效（搜索报 Missing）、隧道 `goto loop` 秒退。拆成独立
  `_service.cmd / _files.cmd / _tunnel.cmd` 多行脚本，`启动-zotero全部.bat` 用 `start ""` 调用，
  `set`/`goto` 均生效（详见"九"）。
- **坏实例占端口排障**：23001 曾被缺 local 的旧 zotero-mcp 占用且杀不掉，顶掉新服务 → 搜索挂；
  用 wmic 强制终止后，以带 `ZOTERO_LOCAL=true` 的服务重启恢复。

## 六、关键坑位：搜索 backend（务必保持）

症状：**通道通了，但 B 侧搜论文"搜很久搜不到"**。

原因：zotero-mcp 的元数据搜索默认走 **Zotero Web API**（`ZOTERO_SEARCH_BACKEND` 未设为 sqlite 时），
本地直读 大量条目的大库没有 API key，搜索就会卡 30s+ 超时返回空 / "No items found"。

修复：启动时必须带 `set ZOTERO_SEARCH_BACKEND=sqlite`（已在 `启动-zotero全部.bat` 的窗口①里写好），
让它走本地 SQLite 直读（`immutable=1`），实测搜索 **0.2~0.7s 返回完整结果**。

> 另外：直读 sqlite 时若 **Zotero 桌面版正在运行**会锁库，也建议先关闭 Zotero 桌面再起服务。

---

## 七、读论文全文：文件层直读方案（推荐，已打通 ✅）

**背景**：`ZOTERO_SEARCH_BACKEND=sqlite` 只让**搜索**走本地 sqlite；但
`zotero_get_item_metadata` / `zotero_get_item_fulltext` / `zotero_read_pdf_pages` 三个按 key
工具内部会先调 pyzotero → 连 **Zotero 本地点服务 `127.0.0.1:23119`**，而 **23119 被 VS Code
(Code.exe) 占用**且 Zotero 桌面未开 → 全部 **32s 超时**（这是 zotero-mcp 的设计缺陷，绕不开）。

**但**：`zotero_get_attachment_path` **不**调用 pyzotero，纯 sqlite 直读 → **秒回**拿到本地 PDF 路径。
用这个路径 + A 侧的 HTTP 文件服务，B 就能直接拉 PDF 全文。步骤：

### 1. A 侧：起文件服务（读 storage）
由 **`启动-zotero全部.bat` 的窗口②** 负责。等价命令：
```powershell
cd %ZOTERO_DATA_DIR%
python -m http.server 28080 --bind 127.0.0.1 --directory %ZOTERO_DATA_DIR%\storage
```
- 只读暴露所有 PDF，监听 `127.0.0.1:28080`。

### 2. A 侧：隧道映射 28080
**`启动-zotero全部.bat` 的窗口③** 已带第二条映射 `-R 28080:127.0.0.1:28080`（B:28080→A:28080）。

### 3. B 侧 AI 的操作流程（实测 0.7s 拉全文）
1. `zotero_search_items {query}` → 拿到论文列表 + **item key**（如 `IHUAWJA7`，0.2~0.7s）
2. `zotero_get_attachment_path {item_key}` → 秒回拿到本地路径，形如
   `%ZOTERO_DATA_DIR%\storage\EHP973F6\作者 等 - 2025 - xxx.pdf`
3. 把本地路径转 HTTP：去掉 `%ZOTERO_DATA_DIR%\storage\` 前缀，其余路径 URL 编码，
   拼接成 `http://localhost:28080/EHP973F6/xxx.pdf` → B 直接 GET 即可读 PDF。

**实测**：B 经 28080 隧道拉 `EHP973F6/水稻生产遥感监测...pdf` → HTTP 200、1.4MB、`%PDF` 头、0.7s。

> 映射规则：`storage` 根 = HTTP `/`；本地路径 `%ZOTERO_DATA_DIR%\storage\<itemkey>\<file>.pdf`
> ↔ `http://localhost:28080/<itemkey>/<file>.pdf`。
> 文件名为中文/空格，URL 需 percent-encode（Python `urllib.parse.quote`）。

---

## 八、常见坑位补充（合并自"指引1"经验）

1. **MCP 会话是串行的**：一个慢/超时操作会占锁，后续调用报
   `Another Zotero API operation is still in progress... 45s`。解决：等锁释放（约 50s）或重启服务。
2. **`Session not found` / SSE EOF**：MCP 进程重启后 reasonix 当前会话的 HTTP session 失效。
   用 `reasonix mcp disable/enable` 只改 CLI 层，**必须重启 reasonix 进程**（退出再启动）。
3. **B 侧 MCP 没加载**：重启 B 的 Reasonix；若还不出现，确认 `.mcp.json`（或 `reasonix mcp list`）
   里 zotero 指向 `http://localhost:23000/mcp` 且已 enable。
4. **语义搜索**（`zotero_semantic_search`）需装 `zotero-mcp-server[semantic]` 依赖，未配置；keyword 搜索已够用。
5. **本地 sqlite 下写操作受限**：tagging / 修改等写类工具部分受限（只读为主）。读+搜索不受限。
6. **VS Code 占端口段**：A 的 23000、23119 都被 Code.exe 占用，zotero 服务用 23001、文件服务用 28080（避开）。

---

## 九、最坑：`start "title" cmd /c "多命令"` 里 `set` 和 `goto` 会失效（务必用独立 .cmd）

**症状**：双击 `启动-zotero全部.bat` 后，窗口①(服务)里的 `set ZOTERO_LOCAL=true` **没生效** →
搜索报 `Missing ZOTERO_LOCAL`；窗口③(隧道)的 `goto loop` 让窗口**秒退** → B 侧连不上。

**根因**：`start "窗口名" cmd /c "@echo off & set A=1 & ... & goto loop"` 这种**内联 `&` 串**里：
- `set` 设置的环境变量**只在同一 cmd 进程内、且 cmd 可能因 `%VAR%` 提前展开而失效**；
- `goto :label` 需要 `label` 是**独立的一行标签**，内联到 `&` 串里会直接退出 cmd，窗口秒退。

**解法（已落地）**：把每个服务写成**独立的、多行的 `.cmd` 文件**，再让 bat 用 `start "" 绝对路径.cmd` 调用。
桌面现架构：
```
启动-zotero全部.bat  (唯一的双击入口)
 ├─ start "" _service.cmd   窗口①  zotero-mcp 23001（含 set ZOTERO_LOCAL=true / ZOTERO_DB_PATH / ZOTERO_SEARCH_BACKEND）
 ├─ start "" _files.cmd     窗口②  PDF 文件服务 28080
 └─ start "" _tunnel.cmd    窗口③  隧道（含多行 :loop / goto loop，自动重连）
```
独立 `.cmd` 里 `set` 和 `goto` 都是多行原生语义，**必然生效**。

**排障口诀**：双击后若搜索报 "Missing ZOTERO_LOCAL"，说明 23001 被一个**缺 local 配置的旧实例**占着
（可能是旧内联 bat 起的、甚至杀不掉）。处理：
1. 先看 23001 是哪个进程在听（`netstat -ano | findstr 23001`）；
2. 杀不掉就重启用修复后的 `启动-zotero全部.bat` 重新拉起窗口①；
3. 若端口仍被占用，用新端口(如 23002)起服务并同步改隧道 `-R` 与 B 侧 url。
