# Knowledge Base Agent

让任何 AI Agent 拥有真正的记忆和领域知识。

不是 RAG，不是向量数据库，是一套完整的记忆系统——
让 AI 理解你的业务，读懂你的文档，知道你说的每一件事。

## What Problem Does It Solve?

- AI 每次会话都是白板，不记得上次聊了什么
- AI 回答总是泛泛而谈，不懂你的具体业务
- 团队共享知识散落在各种文档里，AI 找不到

## Core Capabilities | 核心能力

1. **Knowledge Graph | 知识图谱** — 将文档内容结构化为实体关系网络
2. **Vector Semantic Search | 向量语义搜索** — 理解语义，不只是关键词匹配
3. **Smart Recall | 智能召回** — 需要时自动找到最相关的内容

## Quick Start | 快速体验

Install and query immediately. After setup, ask any question and AI will answer based on your document library.

安装后，立即拥有中文语义搜索能力。问任何问题，AI 都能基于你的文档库作答。

---

## Table of Contents | 目录

- [Installation | 安装](#installation--安装)
- [Configuration | 配置](#configuration--配置)
- [Usage | 使用](#usage--使用)
- [Architecture | 架构](#architecture--架构)
- [Troubleshooting | 故障排查](#troubleshooting--故障排查)
- [FAQ | 常见问题](#faq--常见问题)

---

## Installation | 安装

### Prerequisites | 前置要求

- Python 3.11+
- [OpenClaw](https://github.com/openclaw/openclaw) 已安装
- openclaw-lark 插件已安装并授权
- 飞书企业账号（需要开放平台应用）

### Step 1: Clone / Install | 克隆/安装

```bash
# 如果使用 ClawHub
clawhub install knowledge-base-agent

# 或手动安装
git clone <repo> ~/.openclaw/workspace/skills/knowledge-base-agent
```

### Step 2: Install Dependencies | 安装依赖

```bash
cd ~/.openclaw/workspace/skills/knowledge-base-agent
bash scripts/install.sh
```

这将安装：
- `chromadb` — 向量数据库
- `sentence-transformers` — 向量模型
- `modelscope` — 中文模型下载（国内可用）

### Step 3: Configure | 配置

```bash
# 复制配置模板
cp scripts/config.example.yaml scripts/config.yaml

# 编辑配置文件（见下一节）
nano scripts/config.yaml
```

---

## Configuration | 配置

编辑 `scripts/config.yaml`：

```yaml
# ============================================
# 飞书连接配置（必填）
# ============================================
feishu:
  app_id: "cli_xxxxxxxxxxxxxx"      # 飞书应用 App ID
  app_secret: "xxxxxxxxxxxxxxxx"     # 飞书应用 App Secret

# ============================================
# 知识库来源配置（至少选一种）
# ============================================
knowledge_base:
  # 方式1：飞书云盘文件夹
  # 复制文件夹链接，脚本自动提取 folder_token
  drive_folder_url: "https://your-org.feishu.cn/drive/folder/xxxxxx"
  
  # 方式2：飞书知识库节点
  # 从知识库 URL 中提取 space_id 和节点 token
  wiki_space_id: "xxxxxxxxxxxxxxxx"
  wiki_node_token: "TFFowvXgXi9I0xkiKbpc3DQ9nTh"
  
  # 方式3：直接指定文档列表
  doc_urls:
    - "https://your-org.feishu.cn/docx/xxxxxxxxxxxxxxxx"
    - "https://your-org.feishu.cn/docx/yyyyyyyyyyyyyyyy"

# ============================================
# 向量模型配置
# ============================================
vector_model:
  # 中文推荐模型（1024维，语义理解优秀）
  model_name: "BAAI/bge-large-zh-v1.5"
  # 英文模型（384维）
  # model_name: "sentence-transformers/all-MiniLM-L6-v2"

# ============================================
# 可选：扫描范围
# ============================================
scan:
  # 扫描最近多少天的文档（默认7天）
  days: 7
  # 是否递归扫描子文件夹（默认true）
  recursive: true
```

### How to Get Feishu App Credentials | 如何获取飞书凭证

1. 访问 [飞书开放平台](https://open.feishu.cn/app)
2. 创建企业自建应用
3. 获取 `App ID` 和 `App Secret`
4. 在应用配置中添加权限：
   - `docx:document:readonly` — 读取文档
   - `drive:drive:readonly` — 读取云盘
   - `wiki:wiki:readonly` — 读取知识库

---

## Usage | 使用

### Build Knowledge Base | 构建知识库

```bash
# 从配置文件指定的来源构建
python3 scripts/graph_builder.py --config scripts/config.yaml

# 从指定文档列表构建
python3 scripts/graph_builder.py --docs "链接1,链接2"

# 加载示例数据（用于测试）
python3 scripts/graph_builder.py --sample
```

### Build Vector Index | 建立向量索引

```bash
# 重建索引（首次或数据更新后）
python3 scripts/vector_indexer.py --rebuild

# 增量添加新文档
python3 scripts/vector_indexer.py --add "文档链接"
```

### Search | 搜索

```bash
# 语义搜索（推荐）
python3 scripts/search.py --query "你的问题"

# 关键词搜索（无需模型，轻量级）
python3 scripts/search.py --query "关键词" --simple

# 限定返回数量
python3 scripts/search.py --query "问题" --top 10
```

### Query Knowledge Graph | 查询知识图谱

```bash
# 列出所有文档
python3 scripts/query_graph.py --list --type Document

# 按类型列出
python3 scripts/query_graph.py --list --type Project

# 搜索实体
python3 scripts/query_graph.py --search --query "关键词"

# 查看实体详情
python3 scripts/query_graph.py --get --id doc_xxxxx

# 查看关联关系
python3 scripts/query_graph.py --related --id doc_xxxxx
```

### Auto Update | 自动更新

```bash
# 扫描新文档
python3 scripts/auto_updater.py --scan

# 添加单个文档
python3 scripts/auto_updater.py --add "文档链接"

# 健康度检查
python3 scripts/auto_updater.py --check

# 重建向量索引
python3 scripts/auto_updater.py --vectorize
```

---

## Architecture | 架构

```
┌─────────────────────────────────────────────────────┐
│                    User Query                        │
│                 "XX项目怎么做？"                       │
└──────────────────────┬──────────────────────────────┘
                       │
        ┌──────────────┴──────────────┐
        ▼                              ▼
┌───────────────────┐      ┌───────────────────┐
│  Vector Search    │      │  Knowledge Graph  │
│  (Chroma + BGE)   │      │  (graph.jsonl)   │
│                   │      │                   │
│ 语义相似度匹配     │      │ 实体关系网络       │
│  Top-K 候选       │      │ 关联实体          │
└─────────┬─────────┘      └─────────┬─────────┘
          │                            │
          └──────────┬─────────────────┘
                     ▼
          ┌───────────────────┐
          │  Answer Synthesis │
          │  (LLM Context)    │
          └───────────────────┘
```

### Data Flow | 数据流

1. **Document Ingestion | 文档摄入**
   - 从飞书读取文档内容
   - LLM 提取实体和关系
   - 存入 `knowledge_graph.jsonl`

2. **Vector Indexing | 向量索引**
   - 文档内容分块
   - BGE 模型编码
   - 存入 Chroma

3. **Query | 查询**
   - 用户问题向量化
   - Chroma 语义搜索
   - 图谱关系扩展
   - 上下文组装

4. **Update | 更新**
   - 增量扫描新文档
   - 自动更新索引
   - 健康度监控

### File Structure | 文件结构

```
scripts/
├── config.example.yaml     # 配置模板
├── install.sh              # 依赖安装
├── verify.sh               # 验证脚本
├── graph_builder.py         # 知识图谱构建
│                            # 输入：飞书文档 / 配置文件
│                            # 输出：knowledge_graph.jsonl
├── vector_indexer.py       # 向量索引构建
│                            # 输入：graph.jsonl
│                            # 输出：vector_db/
├── search.py               # 统一搜索入口
│                            # 输入：用户查询
│                            # 输出：相关文档列表
├── query_graph.py           # 图谱查询工具
├── auto_updater.py         # 自动更新脚本
└── sample_knowledge.json   # 示例数据
```

---

## Troubleshooting | 故障排查

### Vector model download fails | 向量模型下载失败

**问题**：模型下载超时（国内网络）

**解决方案**：
```bash
# 中文模型使用 ModelScope
pip3 install modelscope
python3 -c "from modelscope import snapshot_download; snapshot_download('BAAI/bge-large-zh-v1.5', cache_dir='./models')"

# 英文模型使用镜像
pip3 install -U sentence-transformers
```

### Chroma import error | Chroma 导入错误

**问题**：`ModuleNotFoundError: No module named 'chromadb'`

**解决方案**：
```bash
pip3 install chromadb
```

### Feishu API permission denied | 飞书 API 权限拒绝

**问题**：返回 403 权限错误

**解决方案**：
1. 确认已在飞书开放平台添加以下权限：
   - `docx:document:readonly`
   - `drive:drive:readonly`
   - `wiki:wiki:readonly`
2. 如是企业自建应用，确认已发布版本
3. 重新授权：`openclaw feishu reauth`

### Vector search returns empty | 向量搜索无结果

**问题**：搜索返回空

**解决方案**：
1. 检查是否已构建索引：`python3 scripts/vector_indexer.py --rebuild`
2. 检查图谱是否有文档：`python3 scripts/query_graph.py --list --type Document`
3. 确认向量模型已下载到正确目录

### Config file not found | 配置文件未找到

**问题**：`config.yaml` 不存在

**解决方案**：
```bash
cp scripts/config.example.yaml scripts/config.yaml
# 然后编辑 config.yaml 填入你的配置
```

---

## FAQ | 常见问题

### Q: 需要多少文档才能开始？

A: 至少 1 个文档即可开始。建议从 5-10 个核心文档起步。

### Q: 支持哪些类型的文档？

A: 目前支持飞书云文档（docx）和知识库文档。支持 txt、markdown 格式的纯文本内容。

### Q: 知识库最大能容纳多少文档？

A: 理论无上限。Chroma 向量数据库支持数十万条记录，实际取决于磁盘空间。

### Q: 每次查询都搜索全部文档吗？

A: 是的。向量搜索会匹配所有已索引的文档chunk。如需限定范围，可在配置中设置过滤器。

### Q: 如何删除已索引的文档？

A: 从 `knowledge_graph.jsonl` 中删除对应实体的 create 行，然后重建向量索引。

### Q: 可以多人共用同一个知识库吗？

A: 可以。将 `scripts/config.yaml` 和 `scripts/knowledge_graph.jsonl` 放在共享位置即可。

### Q: 如何切换中英文向量模型？

A: 修改 `config.yaml` 中的 `vector_model.model_name`，然后重建索引：

```yaml
# 中文
vector_model:
  model_name: "BAAI/bge-large-zh-v1.5"

# 英文
vector_model:
  model_name: "sentence-transformers/all-MiniLM-L6-v2"
```

---

## License | 许可证

MIT License — 可自由使用、修改、分发。

---

*Built with ❤️ for AI Agents everywhere*
