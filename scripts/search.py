#!/usr/bin/env python3
"""
Universal Search - 统一搜索入口

功能：同时使用向量搜索和关键词搜索，返回综合结果

Usage:
    python3 search.py --query "问题"
    python3 search.py --query "问题" --top 5
    python3 search.py --query "问题" --simple    # 仅关键词搜索
    python3 search.py --query "问题" --vector   # 仅向量搜索
"""

import json
import sys
import os
from pathlib import Path

SCRIPT_DIR = Path(__file__).parent

def get_model_path():
    """获取本地模型路径"""
    models_dir = SCRIPT_DIR / "models"
    if models_dir.exists() and any(models_dir.iterdir()):
        return str(models_dir)
    return None

def vector_search(query, top=5):
    """向量语义搜索"""
    try:
        import chromadb
    except ImportError:
        return []
    
    sys.path.insert(0, '/opt/homebrew/lib/python3.11/site-packages')
    from sentence_transformers import SentenceTransformer
    
    vector_db_dir = SCRIPT_DIR / "vector_db"
    if not vector_db_dir.exists():
        return []
    
    try:
        client = chromadb.PersistentClient(path=str(vector_db_dir))
        collection = client.get_collection("knowledge")
    except:
        return []
    
    # 加载模型
    model_path = get_model_path()
    if model_path:
        try:
            model = SentenceTransformer(model_path)
        except:
            return []
    else:
        return []
    
    # 编码查询
    try:
        query_vec = model.encode([query])[0].tolist()
    except:
        return []
    
    # 搜索
    try:
        results = collection.query(
            query_embeddings=[query_vec],
            n_results=top
        )
    except:
        return []
    
    output = []
    if results['ids'] and results['ids'][0]:
        for i, doc_id in enumerate(results['ids'][0]):
            distance = results['distances'][0][i] if results['distances'] else 0
            similarity = 1 - distance
            
            metadata = results['metadatas'][0][i] if results['metadatas'] and results['metadatas'][0] else {}
            
            output.append({
                'id': doc_id,
                'name': metadata.get('name', 'Unknown'),
                'url': metadata.get('url', ''),
                'similarity': similarity,
                'method': 'vector'
            })
    
    return output

def keyword_search(query, top=5):
    """关键词搜索"""
    graph_file = SCRIPT_DIR / "knowledge_graph.jsonl"
    if not graph_file.exists():
        return []
    
    query_words = set(query.lower().split())
    results = []
    
    with open(graph_file, 'r', encoding='utf-8') as f:
        for line in f:
            try:
                obj = json.loads(line.strip())
                if obj.get('op') == 'create' and obj['entity'].get('type') == 'Document':
                    entity = obj['entity']
                    props = entity.get('properties', {})
                    
                    name = props.get('name', '').lower()
                    summary = props.get('summary', '').lower()
                    desc = props.get('description', '').lower()
                    
                    score = 0
                    for word in query_words:
                        if word in name:
                            score += 10
                        if word in summary:
                            score += 5
                        if word in desc:
                            score += 3
                    
                    if score > 0:
                        results.append({
                            'id': entity['id'],
                            'name': props.get('name', 'Unknown'),
                            'url': props.get('url', ''),
                            'score': score,
                            'method': 'keyword'
                        })
            except:
                continue
    
    results.sort(key=lambda x: x['score'], reverse=True)
    return results[:top]

def combined_search(query, top=5):
    """综合搜索：合并向量和关键词结果"""
    vector_results = vector_search(query, top * 2)
    keyword_results = keyword_search(query, top * 2)
    
    # 归一化分数
    if vector_results:
        max_sim = max(r['similarity'] for r in vector_results)
        for r in vector_results:
            r['normalized_score'] = r['similarity'] / max_sim * 100 if max_sim > 0 else 0
    
    if keyword_results:
        max_score = max(r['score'] for r in keyword_results)
        for r in keyword_results:
            r['normalized_score'] = r['score'] / max_score * 100 if max_score > 0 else 0
    
    # 合并去重
    seen = {}
    for r in vector_results + keyword_results:
        if r['id'] not in seen:
            seen[r['id']] = r
        else:
            # 取较高分数
            if r.get('normalized_score', 0) > seen[r['id']].get('normalized_score', 0):
                seen[r['id']] = r
    
    # 按分数排序
    sorted_results = sorted(seen.values(), key=lambda x: x.get('normalized_score', 0), reverse=True)
    return sorted_results[:top]

def main():
    if len(sys.argv) < 3 or sys.argv[1] != '--query':
        print(__doc__)
        print("\n示例:")
        print("  python3 search.py --query \"项目\"")
        print("  python3 search.py --query \"项目\" --top 10")
        print("  python3 search.py --query \"项目\" --simple")
        return
    
    query = sys.argv[2]
    top = 5
    use_vector = '--vector' in sys.argv
    use_simple = '--simple' in sys.argv
    
    for i, arg in enumerate(sys.argv):
        if arg == '--top' and i + 1 < len(sys.argv):
            top = int(sys.argv[i + 1])
    
    print(f"\n🔍 搜索: '{query}'\n")
    
    if use_simple:
        results = keyword_search(query, top)
        if results:
            print(f"📄 关键词匹配结果 ({len(results)}个):\n")
            for i, r in enumerate(results, 1):
                print(f"{i}. {r['name']}")
                print(f"   匹配分数: {r['score']}")
                print(f"   链接: {r['url']}")
                print()
        else:
            print("没有找到匹配的文档")
    elif use_vector:
        results = vector_search(query, top)
        if results:
            print(f"🧠 向量语义搜索结果 ({len(results)}个):\n")
            for i, r in enumerate(results, 1):
                print(f"{i}. {r['name']}")
                print(f"   相似度: {r['similarity']*100:.1f}%")
                print(f"   链接: {r['url']}")
                print()
        else:
            print("没有找到匹配的文档（可能未建立向量索引）")
            print("   运行: python3 scripts/vector_indexer.py --rebuild")
    else:
        results = combined_search(query, top)
        if results:
            print(f"🔗 综合搜索结果 ({len(results)}个):\n")
            for i, r in enumerate(results, 1):
                method_icon = "🧠" if r['method'] == 'vector' else "📄"
                method_name = "语义" if r['method'] == 'vector' else "关键词"
                print(f"{i}. {r['name']} {method_icon}")
                print(f"   相关度: {r.get('normalized_score', 0):.1f}% ({method_name})")
                print(f"   链接: {r['url']}")
                print()
        else:
            print("没有找到匹配的文档")
            print("\n提示:")
            print("  • 运行 python3 scripts/graph_builder.py --sample 加载示例数据")
            print("  • 运行 python3 scripts/vector_indexer.py --rebuild 建立向量索引")

if __name__ == '__main__':
    main()
