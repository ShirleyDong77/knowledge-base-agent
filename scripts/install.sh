#!/bin/bash
#
# Knowledge Base Agent - 依赖安装脚本
# Install dependencies for Knowledge Base Agent
#

set -e

echo "========================================"
echo "Knowledge Base Agent - 安装依赖"
echo "========================================"

# 检查 Python 版本
PYTHON_VERSION=$(python3 -c 'import sys; print(f"{sys.version_info.major}.{sys.version_info.minor}")')
REQUIRED_VERSION="3.11"

if [ "$(printf '%s\n' "$REQUIRED_VERSION" "$PYTHON_VERSION" | sort -V | head -n1)" != "$REQUIRED_VERSION" ]; then
    echo "❌ Python 3.11+  required, found $PYTHON_VERSION"
    exit 1
fi
echo "✅ Python $PYTHON_VERSION"

# 安装核心依赖
echo ""
echo "📦 安装核心依赖..."

pip3 install --quiet chromadb
echo "  ✅ chromadb (向量数据库)"

pip3 install --quiet sentence-transformers
echo "  ✅ sentence-transformers (向量模型)"

# 安装中文模型下载工具（国内可用）
pip3 install --quiet modelscope
echo "  ✅ modelscope (中文模型下载)"

pip3 install --quiet pyyaml
echo "  ✅ pyyaml (配置文件解析)"

# 下载向量模型
echo ""
echo "📥 下载向量模型（首次安装需要，等待时间较长）..."

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
MODELS_DIR="$SCRIPT_DIR/models"

# 中文模型
echo "   下载中文语义理解模型: BAAI/bge-large-zh-v1.5 (~1.2GB)"
python3 -c "
import sys
sys.path.insert(0, '/opt/homebrew/lib/python3.11/site-packages')
from modelscope import snapshot_download
snapshot_download('BAAI/bge-large-zh-v1.5', cache_dir='$MODELS_DIR')
print('   ✅ 中文模型下载完成')
" 2>/dev/null || echo "   ⚠️ 中文模型下载失败（可稍后重试或手动配置）"

echo ""
echo "========================================"
echo "✅ 安装完成！"
echo "========================================"
echo ""
echo "下一步："
echo "  1. 复制配置文件: cp scripts/config.example.yaml scripts/config.yaml"
echo "  2. 编辑 config.yaml 填入飞书凭证和知识库范围"
echo "  3. 运行验证: bash scripts/verify.sh"
echo ""
