#!/bin/bash
#
# Knowledge Base Agent - 验证脚本
# 验证整个系统是否正常工作
#

# Don't use set -e as it interferes with arithmetic expressions

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
SKILL_DIR="$(dirname "$SCRIPT_DIR")"

echo "========================================"
echo "Knowledge Base Agent - 系统验证"
echo "========================================"

PASS=0
FAIL=0

check() {
    local name="$1"
    local cmd="$2"
    echo -n "  [$name] ... "
    if eval "$cmd" > /dev/null 2>&1; then
        echo "✅"
        PASS=$((PASS + 1))
    else
        echo "❌"
        FAIL=$((FAIL + 1))
    fi
}

# 1. Python 版本检查
echo ""
echo "📋 Python 环境检查"
python3 -c 'import sys; sys.exit(0 if sys.version_info >= (3, 11) else 1)' 2>/dev/null
check "Python 3.11+" "[ $? -eq 0 ]"

# 2. 依赖包检查
echo ""
echo "📦 依赖包检查"
check "chromadb" "python3 -c 'import chromadb'"
check "sentence_transformers" "python3 -c 'import sentence_transformers'"
check "yaml" "python3 -c 'import yaml'"

# 3. 向量模型检查
echo ""
echo "📥 向量模型检查"
if [ -d "$SCRIPT_DIR/models" ] && [ "$(ls -A "$SCRIPT_DIR/models" 2>/dev/null)" ]; then
    check "模型目录存在" "test -d $SCRIPT_DIR/models"
else
    echo "  [向量模型] ... ⚠️ 未下载（可运行 install.sh 或稍后自动下载）"
fi

# 4. 配置文件检查
echo ""
echo "⚙️  配置文件检查"
if [ -f "$SCRIPT_DIR/config.yaml" ]; then
    check "config.yaml 存在" "test -f $SCRIPT_DIR/config.yaml"
    
    # 验证配置文件格式
    python3 -c "
import yaml, sys
try:
    with open('$SCRIPT_DIR/config.yaml') as f:
        cfg = yaml.safe_load(f)
    if cfg.get('feishu', {}).get('app_id') and cfg['feishu']['app_id'] != 'cli_xxxxxxxxxxxxxx':
        sys.exit(0)
    else:
        sys.exit(1)
except:
    sys.exit(1)
" 2>/dev/null
    check "config.yaml 已配置" "[ $? -eq 0 ]"
else
    echo "  [config.yaml] ... ⚠️ 未创建（复制 config.example.yaml）"
fi

# 5. 知识图谱文件检查
echo ""
echo "🗂️  数据文件检查"
check "knowledge_graph.jsonl" "test -f $SCRIPT_DIR/knowledge_graph.jsonl || echo '（首次使用会自动创建）'"
check "known_doc_ids.json" "test -f $SCRIPT_DIR/known_doc_ids.json || echo '(首次使用会自动创建)'"
check "vector_db 目录" "test -d $SCRIPT_DIR/vector_db || echo '(首次使用会自动创建)'"

# 6. 示例数据测试
echo ""
echo "🧪 功能测试"

# 测试简单搜索（关键词模式，无需模型）
if [ -f "$SCRIPT_DIR/knowledge_graph.jsonl" ]; then
    python3 "$SCRIPT_DIR/simple_search.py" --query "测试" > /dev/null 2>&1
    check "simple_search.py 可运行" "[ $? -eq 0 ]"
fi

# 测试图谱查询
if [ -f "$SCRIPT_DIR/knowledge_graph.jsonl" ]; then
    python3 "$SCRIPT_DIR/query_graph.py" --list --type Document > /dev/null 2>&1
    check "query_graph.py 可运行" "[ $? -eq 0 ]"
fi

# 7. 向量搜索测试（需要模型）
echo ""
echo "🔢 向量搜索测试"
if [ -d "$SCRIPT_DIR/models" ] && [ "$(ls -A "$SCRIPT_DIR/models" 2>/dev/null)" ]; then
    # 测试模型加载
    python3 -c "
import sys, os
sys.path.insert(0, '/opt/homebrew/lib/python3.11/site-packages')
from sentence_transformers import SentenceTransformer
model = SentenceTransformer('$SCRIPT_DIR/models')
print('Model loaded successfully')
" > /dev/null 2>&1
    check "向量模型可加载" "[ $? -eq 0 ]"
    
    # 测试向量搜索（如果有数据）
    if [ -f "$SCRIPT_DIR/knowledge_graph.jsonl" ]; then
        python3 "$SCRIPT_DIR/vector_search.py" --query "测试" > /dev/null 2>&1
        check "vector_search.py 可运行" "[ $? -eq 0 ]"
    fi
else
    echo "  [向量模型] ... ⚠️ 未下载，跳过向量搜索测试"
fi

# 8. 加载示例数据测试
echo ""
echo "📚 示例数据检查"
if [ -f "$SCRIPT_DIR/sample_knowledge.json" ]; then
    python3 "$SCRIPT_DIR/graph_builder.py" --sample > /dev/null 2>&1
    check "sample 数据加载" "[ $? -eq 0 ]"
else
    echo "  [sample_knowledge.json] ... ⚠️ 未找到"
fi

# 结果汇总
echo ""
echo "========================================"
echo "验证结果: ✅ $PASS 项通过 | ❌ $FAIL 项失败"
echo "========================================"

if [ $FAIL -eq 0 ]; then
    echo ""
    echo "🎉 系统验证通过！"
    echo ""
    echo "快速开始："
    echo "  1. 加载示例数据: python3 scripts/graph_builder.py --sample"
    echo "  2. 搜索测试: python3 scripts/search.py --query \"项目\""
    echo "  3. 配置飞书: 编辑 scripts/config.yaml"
    echo ""
    exit 0
else
    echo ""
    echo "⚠️  部分检查未通过，请查看上述失败项"
    echo ""
    echo "常见问题解决："
    echo "  • 配置文件: cp scripts/config.example.yaml scripts/config.yaml"
    echo "  • 安装依赖: bash scripts/install.sh"
    echo "  • 查看详细错误: 手动运行相应命令"
    echo ""
    exit 1
fi
