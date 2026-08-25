# Zotero 论文读取工具（read_zotero_paper.py）

> 从 **A 电脑的本地 Zotero 库**读取论文：搜索 → 下载 PDF → 提取全文。
> 无需 Zotero 桌面、无需云同步、无需 API key。
> 适用：任何跑在 B 电脑（本机）的 AI/脚本，经隧道读 A 的 Zotero 文献库。

---

## 一、架构（为什么能读到 A 的论文）

```
A 电脑（Zotero 库 %ZOTERO_DATA_DIR%，你的本地文献库）
  ├─ zotero-mcp.exe serve（本地 sqlite 后端）  监听 127.0.0.1:23001
  ├─ python http.server（storage 文件服务）    监听 127.0.0.1:28080
  └─ 反向 SSH 隧道（B:23000→A:23001, B:28080→A:28080，断线自动重连）
B 电脑（本机，脚本运行处）
  └─ read_zotero_paper.py 连 localhost:23000 / localhost:28080
```

- **23000** = zotero-mcp（元数据搜索 / 附件路径）
- **28080** = 文件服务（PDF 下载，storage 根 = HTTP `/`）
- 隧道由 A 侧 `启动-zotero全部.bat` 一键拉起三个服务

## 二、依赖（B 电脑）

```bash
pip install pymupdf        # PDF 全文提取（本项目 torch 环境已装）
```

Python ≥ 3.9（urllib 标准库，无其他依赖）。

## 三、用法

```bash
# 1) 搜索论文（返回标题/作者/摘要/Item Key）
python read_zotero_paper.py --query "paddy rice" --limit 20

# 2) 结构化搜索（字段过滤，title contains / date / tag 等）
python read_zotero_paper.py --adv '{"conditions":[{"field":"title","operation":"contains","value":"rice"}],"limit":50}'

# 3) 读论文全文（下载 PDF + 提取 txt）
python read_zotero_paper.py --key FYCN2QCM

# 4) 只下载 PDF
python read_zotero_paper.py --key FYCN2QCM --pdf-only

# 5) 自定义输出目录
python read_zotero_paper.py --key FYCN2QCM --out "D:/papers"
```

输出：默认 `论文pdf/`（PDF 原名 + 同名 .txt 全文）。

## 四、先决条件（A 电脑三窗口常开）

| 窗口 | 作用 | 端口 |
|---|---|---|
| `启动-zotero全部.bat` 窗口① | zotero-mcp（带 `ZOTERO_LOCAL=true` + `ZOTERO_SEARCH_BACKEND=sqlite`） | 23001 |
| `启动-zotero全部.bat` 窗口② | `python -m http.server 28080 --directory %ZOTERO_DATA_DIR%\storage` | 28080 |
| `启动-zotero全部.bat` 窗口③ | `ssh -R 23000:127.0.0.1:23001 -R 28080:127.0.0.1:28080 %B_SSH_TARGET%` | B:23000/28080 |

## 五、常见问题

| 现象 | 原因 | 解决 |
|---|---|---|
| `dial tcp ... refused` | 隧道断了 | A 重开 `启动-zotero全部.bat`（窗口③） |
| `Missing required environment variables` | 服务没带本地模式 | A 用 `启动-zotero全部.bat`（窗口①，含 3 个 ZOTERO_* 环境变量）重启 |
| `Session not found`（reasonix 内调用） | MCP 会话失效 | 脚本自身每次新建会话，不受影响；reasonix 内需重启 |
| 下载 404 / 非 PDF | 路径含反引号/反斜杠 | 脚本已自动处理（去反引号、`\`→`/`、URL 编码） |

## 六、配套

- 下载的 PDF/txt：`论文pdf/`
- 论文技术总结（方法拆解/可借鉴点）：`知识沉淀/论文借鉴/`（编号 001, 003, 005...）
- 完整排障文档：`./Zotero隧道访问指引.md`
