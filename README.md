# Zotero MCP 远程文献访问工具箱

让 AI 助手（Reasonix / Cursor / Claude Code / Codex 等）通过 [MCP (Model Context Protocol)](https://modelcontextprotocol.io) 直接读取你本机 Zotero 文献库的**元数据与 PDF 全文**。

- ✅ 本机直连：MCP 服务直接读本地 `zotero.sqlite`，搜索毫秒级返回
- ✅ 跨机器访问：SSH 反向隧道，远端 AI 也能读本地文献库
- ✅ 远程AI无需 Zotero 桌面版、无需云同步、无需 API key

## 架构

```
A 电脑（持有 Zotero 文献库）
  ├─ zotero-mcp 服务    127.0.0.1:23001   （元数据搜索 / 附件路径）
  ├─ HTTP 文件服务      127.0.0.1:28080   （PDF 全文下载）
  └─ SSH 反向隧道       B:23000→A:23001、B:28080→A:28080（断线自动重连）

B 电脑（AI / 脚本所在）
  └─ MCP 客户端连 http://localhost:23000/mcp → 隧道 → A 的 zotero-mcp
```

## 目录结构

| 文件 | 说明 |
|---|---|
| `启动-zotero全部.bat` | 一键启动入口（拉起下面 3 个子脚本） |
| `_service.cmd` | 窗口① zotero-mcp 服务（`127.0.0.1:23001`，本地 sqlite 后端） |
| `_files.cmd` | 窗口② PDF 文件服务（`127.0.0.1:28080`，只读暴露 storage） |
| `_tunnel.cmd` | 窗口③ SSH 反向隧道（B:23000→23001、B:28080→28080，自动重连） |
| `read_zotero_paper.py` | 命令行工具：搜索 / 下载 PDF / 提取全文 |
| `read_zotero_paper_README.md` | 上述脚本的详细说明 |
| `Zotero隧道访问指引.md` | 完整部署、排障与实施记录 |
| `config.env.example` | 配置模板（复制为 `config.env` 并填写） |

## 快速开始

### 1. 配置

复制 `config.env.example` 为 `config.env`，填入你自己的值：

```bat
ZOTERO_DATA_DIR=D:\path\to\your\zotero-data   @REM Zotero 数据目录
ZOTERO_DB_PATH=D:\path\to\your\zotero-data\zotero.sqlite
B_SSH_TARGET=user@your-b-host                  @REM 远端 SSH 目标（别名或 用户@IP）
```

> `config.env` 已被 `.gitignore` 排除，不会提交到仓库。

### 2. 启动服务

双击 `启动-zotero全部.bat`，会弹出 3 个窗口（保持常开）：

| 窗口 | 服务 | 端口 |
|---|---|---|
| ① | zotero-mcp（元数据搜索 + 附件路径） | `127.0.0.1:23001` |
| ② | PDF 文件服务（下载全文） | `127.0.0.1:28080` |
| ③ | SSH 反向隧道（供 B 电脑访问） | B 侧 `23000` / `28080` |

### 3. 接入 AI 客户端

在 MCP 客户端配置一个 HTTP 类型的 server：

```json
{
  "mcpServers": {
    "zotero": {
      "type": "http",
      "url": "http://127.0.0.1:23001/mcp"
    }
  }
}
```

- 本机使用：`http://127.0.0.1:23001/mcp`
- 远端（B 电脑，经隧道）：`http://localhost:23000/mcp`

配置后 AI 即可调用 `zotero_search_items`、`zotero_get_attachment_path` 等 40 个工具读你的文献库。

## 配置项说明

| 变量 | 含义 | 示例 |
|---|---|---|
| `ZOTERO_DATA_DIR` | Zotero 数据目录（含 `zotero.sqlite` 与 `storage/`） | `D:\path\to\your\zotero-data` |
| `ZOTERO_DB_PATH` | `zotero.sqlite` 完整路径 | `D:\path\to\your\zotero-data\zotero.sqlite` |
| `B_SSH_TARGET` | 远端机器 SSH 目标（别名或 用户名@IP） | `user@your-b-host` |

## 命令行工具

`read_zotero_paper.py`（Python ≥ 3.9，依赖 `pymupdf`）：

```bash
# 搜索论文
python read_zotero_paper.py --query "rice mapping" --limit 20

# 按 item key 读论文全文（下载 PDF + 提取 txt）
python read_zotero_paper.py --key FYCN2QCM

# 只下载 PDF
python read_zotero_paper.py --key FYCN2QCM --pdf-only
```

输出默认在 `论文pdf/` 目录。详见 [read_zotero_paper_README.md](./read_zotero_paper_README.md)。

## 常见问题

| 现象 | 原因 | 解决 |
|---|---|---|
| `dial tcp ... refused` | 隧道断开 | A 机重开 `启动-zotero全部.bat`（窗口③） |
| `Missing required environment variables` | 服务未带本地模式 | 用 `启动-zotero全部.bat`（窗口①）重启 |
| 搜索慢 / 超时 | 未走 sqlite 后端 | 确保 `_service.cmd` 中 `ZOTERO_SEARCH_BACKEND=sqlite` |

更多排障见 [Zotero隧道访问指引.md](./Zotero隧道访问指引.md)。

## 许可证

[MIT](./LICENSE)
