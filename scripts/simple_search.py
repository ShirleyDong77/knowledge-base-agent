#!/usr/bin/env python3
"""
Simple Keyword Search - 轻量级关键词搜索

功能：无需外部依赖的简单关键词搜索
使用场景：向量模型未安装时的备选搜索方式

Usage:
    python3 simple_search.py --query "关键词"
    python3 simple_search.py --query "关键词" --top 5
"""

import json
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).parent
GRAPH_FILE = SCRIPT_DIR / "knowledge_graph.jsonl"

def load_documents():
    """加载所有文档实体"""
    docs = []
    if not GRAPH_FILE.exists():
        return docs
    
    with open(GRAPH_FILE, 'r', encoding='utf-8') as f:
        for line in f:
            try:
                obj = json.loads(line.strip())
                if obj.get('op') == 'create' and obj['entity'].get('type') == 'Document':
                    docs.append(obj['entity'])
            except:
                continue
    return docs

def simple_search(query, top=5):
    """
    简单关键词搜索：
    1. 提取查询关键词
    2. 在文档名称、摘要、描述中匹配
    3. 计算相关性得分
    """
    query_words = set(query.lower().split())
    docs = load_documents()
    
    results = []
    for doc in docs:
        props = doc.get('properties', {})
        name = props.get('name', '').lower()
        summary = props.get('summary', '').lower()
        description = props.get('description', '').lower()
        
        # 计算匹配分数
        score = 0
        matched_in = []
        
        for word in query_words:
            if word in name:
                score += 10  # 名称匹配权重高
                matched_in.append('name')
            if word in summary:
                score += 5  # 摘要匹配权重中
                matched_in.append('summary')
            if word in description:
                score += 3  # 描述匹配权重低
                matched_in.append('description')
        
        if score > 0:
            results.append({
                'id': doc['id'],
                'name': props.get('name', 'Unknown'),
                'url': props.get('url', ''),
                'score': score,
                'matched_in': list(set(matched_in))
            })
    
    # 按分数排序
    results.sort(key=lambda x: x['score'], reverse=True)
    return results[:top]

def main():
    if len(sys.argv) < 3 or sys.argv[1] != '--query':
        print(__doc__)
        print("\n示例:")
        print("  python3 simple_search.py --query \"项目\"")
        print("  python3 simple_search.py --query \"项目\" --top 10")
        return
    
    query = sys.argv[2]
    top = 5
    if '--top' in sys.argv:
        idx = sys.argv.index('--top')
        top = int(sys.argv[idx + 1])
    
    print(f"\n🔍 关键词搜索: '{query}'\n")
    
    results = simple_search(query, top)
    
    if not results:
        print("没有找到相关文档")
        print("\n提示:")
        print("  • 运行 python3 scripts/graph_builder.py --sample 加载示例数据")
        return
    
    print(f"找到 {len(results)} 个相关文档:\n")
    
    for i, r in enumerate(results, 1):
        print(f"{i}. {r['name']}")
        print(f"   匹配位置: {', '.join(r['matched_in'])}")
        print(f"   相关度分数: {r['score']}")
        if r['url']:
            print(f"   链接: {r['url']}")
        print()

if __name__ == '__main__':
    main()
