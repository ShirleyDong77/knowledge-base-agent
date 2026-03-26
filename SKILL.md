# Knowledge Base Agent Skill

让任何 AI Agent 拥有长期记忆和领域知识理解能力。

## 核心能力

1. **知识图谱构建** — 从飞书文档中自动提取实体和关系，建立结构化知识网络
2. **向量语义搜索** — 本地向量模型，理解语义而非关键词匹配
3. **智能召回** — session 启动时自动检查更新，知识库始终保持最新

## 系统架构

```
用户问题
   ↓
向量搜索（理解语义）→ 知识图谱（结构化关系）→ 飞书文档（原始内容）
   ↓
综合回答
```

## 适用场景

- 需要 AI 掌握特定领域知识（如公司产品、运营流程）
- 希望 AI 回答基于自有文档而非通用知识
- 需要 AI 长期记忆重要上下文

## 安装后配置（必做）

### 第一步：安装依赖

```bash
cd ~/.openclaw/workspace/skills/knowledge-base-agent
bash scripts/install.sh
```

### 第二步：创建配置文件

复制配置文件模板并填写你的信息：

```bash
cp scripts/config.example.yaml scripts/config.yaml
```

编辑 `config.yaml`，填入以下信息：

```yaml
feishu:
  app_id: "cli_xxxxxxxxxxxxxx"      # 飞书应用 App ID
  app_secret: "xxxxxxxxxxxxxxxx"     # 飞书应用 App Secret

knowledge_base:
  # 文档来源（选择一种或多种）：
  # 方式1：云盘文件夹
  drive_folder_url: "https://your-org.feishu.cn/drive/folder/xxxxxx"
  
  # 方式2：知识库节点
  wiki_space_id: "xxxxxxxxxxxxxxxx"
  wiki_node_token: "TFFowvXgXi9I0xkiKbpc3DQ9nTh"
  
  # 方式3：指定文档列表
  doc_urls:
    - "https://your-org.feishu.cn/docx/xxxxxxxxxxxxxxxx"
    - "https://your-org.feishu.cn/docx/yyyyyyyyyyyyyyyy"

vector_model:
  # 中文模型（推荐）：语义理解效果优秀
  model_name: "BAAI/bge-large-zh-v1.5"  # 1024维，1.21GB
  # 或英文模型：
  # model_name: "sentence-transformers/all-MiniLM-L6-v2"  # 384维，86MB
```

### 第三步：验证安装

```bash
bash scripts/verify.sh
```

### 第四步：构建初始知识库

```bash
# 方式1：从配置文件指定的来源构建
python3 scripts/graph_builder.py --config scripts/config.yaml

# 方式2：从指定文档列表构建
python3 scripts/graph_builder.py --docs "文档链接1,文档链接2"

# 方式3：加载示例数据（测试用）
python3 scripts/graph_builder.py --sample
```

### 第五步：建立向量索引

```bash
python3 scripts/vector_indexer.py --rebuild
```

## 快速开始

### 语义搜索

```bash
python3 scripts/search.py --query "你的问题"
```

### 查看知识图谱

```bash
# 列出所有文档
python3 scripts/query_graph.py --list --type Document

# 搜索实体
python3 scripts/query_graph.py --search --query "关键词"

# 查看关联关系
python3 scripts/query_graph.py --related --id doc_xxxxx
```

### 自动更新

```bash
# 扫描新文档
python3 scripts/auto_updater.py --scan

# 健康度检查
python3 scripts/auto_updater.py --check
```

## 命令参考

| 命令 | 说明 |
|------|------|
| `search.py --query "问题"` | 语义搜索 |
| `graph_builder.py --docs "链接1,链接2"` | 从文档构建图谱 |
| `graph_builder.py --config config.yaml` | 从配置文件构建 |
| `graph_builder.py --sample` | 加载示例数据 |
| `vector_indexer.py --rebuild` | 重建向量索引 |
| `auto_updater.py --scan` | 扫描新文档 |
| `auto_updater.py --check` | 健康度检查 |
| `query_graph.py --list --type Document` | 列出文档 |
| `query_graph.py --related --id xxx` | 查看关联 |

## 目录结构

```
knowledge-base-agent/
├── SKILL.md                    # 本文件
├── README.md                   # 详细文档
├── scripts/
│   ├── config.example.yaml     # 配置文件模板
│   ├── install.sh              # 安装脚本
│   ├── verify.sh               # 验证脚本
│   ├── graph_builder.py         # 知识图谱构建
│   ├── vector_indexer.py       # 向量索引构建
│   ├── search.py               # 统一搜索入口
│   ├── query_graph.py          # 知识图谱查询
│   ├── auto_updater.py         # 自动更新
│   └── sample_knowledge.json   # 示例数据
```

## 依赖

- Python 3.11+
- Chroma（向量数据库）：`pip install chromadb`
- Sentence-Transformers（本地向量模型）：`pip install sentence-transformers`
- ModelScope（中文模型下载）：`pip install modelscope`
- openclaw-lark 插件（飞书连接，已配置好 OAuth）

## 模型说明

| 模型 | 维度 | 适用语言 | 下载方式 |
|------|------|---------|---------|
| `BAAI/bge-large-zh-v1.5` | 1024 | 中文 | ModelScope（国内可用） |
| `sentence-transformers/all-MiniLM-L6-v2` | 384 | 英文 | HuggingFace Mirror |

**推荐中文用户使用 `BAAI/bge-large-zh-v1.5`**，语义理解效果远优于英文模型。

## 实体类型

系统支持以下实体类型：

- `Person` — 人物
- `Company` — 公司/组织
- `Project` — 项目
- `Document` — 文档
- `Concept` — 概念
- `Topic` — 主题
- `Policy` — 政策/规则
- `Metric` — 指标
- `Tool` — 工具
- `Skill` — 技能
- `Goal` — 目标

---

*此 skill 让任何 AI Agent 快速拥有知识库能力，基于知识图谱 + 向量搜索的双层召回架构设计。*
