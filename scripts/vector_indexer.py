#!/usr/bin/env python3
"""
Vector Indexer - 向量索引构建脚本

功能：将知识图谱中的文档内容编码后存入 Chroma 向量数据库

Usage:
    python3 vector_indexer.py --rebuild     # 重建索引
    python3 vector_indexer.py --add "文档ID" # 添加单个文档
    python3 vector_indexer.py --stats       # 查看索引统计
"""

import json
import sys
import os
from pathlib import Path

SCRIPT_DIR = Path(__file__).parent
MODELS_DIR = SCRIPT_DIR / "models"
VECTOR_DB_DIR = SCRIPT_DIR / "vector_db"
GRAPH_FILE = SCRIPT_DIR / "knowledge_graph.jsonl"

def get_model_path():
    """获取本地模型路径"""
    if MODELS_DIR.exists() and any(MODELS_DIR.iterdir()):
        return str(MODELS_DIR)
    
    # 尝试系统路径
    system_path = "/opt/homebrew/lib/python3.11/site-packages"
    if os.path.exists(system_path):
        return system_path
    
    return None

def load_model():
    """加载本地向量模型"""
    sys.path.insert(0, '/opt/homebrew/lib/python3.11/site-packages')
    from sentence_transformers import SentenceTransformer
    
    model_path = get_model_path()
    if model_path:
        try:
            model = SentenceTransformer(model_path)
            print(f"✅ 加载本地模型: {model_path}")
            return model
        except Exception as e:
            print(f"⚠️ 本地模型加载失败: {e}")
    
    # 回退到在线下载
    print("📥 下载向量模型（首次需要网络连接）...")
    model = SentenceTransformer('paraphrase-multilingual-MiniLM-L12-v2')
    return model

def load_knowledge_graph():
    """加载知识图谱中的文档信息"""
    docs = {}
    if not GRAPH_FILE.exists():
        return docs
    
    with open(GRAPH_FILE, 'r', encoding='utf-8') as f:
        for line in f:
            try:
                obj = json.loads(line.strip())
                if obj.get('op') == 'create' and obj['entity'].get('type') == 'Document':
                    entity = obj['entity']
                    props = entity.get('properties', {})
                    docs[entity['id']] = {
                        'name': props.get('name', 'Unknown'),
                        'url': props.get('url', ''),
                        'summary': props.get('summary', ''),
                        'description': props.get('description', ''),
                        'doc_type': props.get('doc_type', '')
                    }
            except:
                continue
    return docs

def get_or_create_collection(client):
    """获取或创建 Chroma collection"""
    try:
        collection = client.get_collection('knowledge')
        client.delete_collection('knowledge')
    except:
        pass
    
    return client.create_collection(
        'knowledge',
        metadata={'hnsw:space': 'cosine'}
    )

def index_documents(rebuild=False):
    """构建文档向量索引"""
    try:
        import chromadb
    except ImportError:
        print("❌ chromadb 未安装")
        print("   运行: pip install chromadb")
        return None
    
    print("🔢 加载向量模型...")
    model = load_model()
    
    print("🔗 连接向量数据库...")
    VECTOR_DB_DIR.mkdir(exist_ok=True)
    client = chromadb.PersistentClient(path=str(VECTOR_DB_DIR))
    
    if rebuild:
        print("🗑️  删除旧索引...")
        try:
            client.delete_collection('knowledge')
        except:
            pass
    
    collection = get_or_create_collection(client)
    print(f"📊 Collection: {collection.name}")
    
    docs = load_knowledge_graph()
    print(f"\n📚 知识图谱共 {len(docs)} 个文档")
    
    if not docs:
        print("⚠️ 没有文档可索引，请先运行 graph_builder.py 构建知识图谱")
        return collection
    
    # 构建索引
    ids = []
    texts = []
    metadatas = []
    
    for doc_id, doc_info in docs.items():
        # 组合文本内容
        text_parts = [
            doc_info.get('name', ''),
            doc_info.get('summary', ''),
            doc_info.get('description', '')
        ]
        text = ' '.join(p for p in text_parts if p)
        
        if text.strip():
            ids.append(doc_id)
            texts.append(text)
            metadatas.append({
                'name': doc_info.get('name', ''),
                'url': doc_info.get('url', '')
            })
    
    if ids:
        print(f"📝 索引 {len(ids)} 个文档...")
        
        # 批量编码
        embeddings = model.encode(texts).tolist()
        
        collection.add(
            ids=ids,
            embeddings=embeddings,
            documents=texts,
            metadatas=metadatas
        )
        print(f"✅ 索引完成: {len(ids)} 个文档")
    else:
        print("⚠️ 没有可索引的文本内容")
    
    return collection

def add_single_document(doc_id):
    """添加单个文档到索引"""
    try:
        import chromadb
    except ImportError:
        print("❌ chromadb 未安装")
        return
    
    docs = load_knowledge_graph()
    
    if doc_id not in docs:
        print(f"❌ 文档不存在: {doc_id}")
        return
    
    model = load_model()
    
    VECTOR_DB_DIR.mkdir(exist_ok=True)
    client = chromadb.PersistentClient(path=str(VECTOR_DB_DIR))
    
    try:
        collection = client.get_collection('knowledge')
    except:
        collection = get_or_create_collection(client)
    
    doc_info = docs[doc_id]
    text_parts = [
        doc_info.get('name', ''),
        doc_info.get('summary', ''),
        doc_info.get('description', '')
    ]
    text = ' '.join(p for p in text_parts if p)
    
    if text.strip():
        embedding = model.encode([text])[0].tolist()
        collection.add(
            ids=[doc_id],
            embeddings=[embedding],
            documents=[text],
            metadatas=[{
                'name': doc_info.get('name', ''),
                'url': doc_info.get('url', '')
            }]
        )
        print(f"✅ 已添加: {doc_info.get('name')}")
    else:
        print(f"⚠️ 文档无内容: {doc_id}")

def show_stats():
    """显示索引统计"""
    try:
        import chromadb
    except ImportError:
        print("❌ chromadb 未安装")
        return
    
    VECTOR_DB_DIR.mkdir(exist_ok=True)
    client = chromadb.PersistentClient(path=str(VECTOR_DB_DIR))
    
    try:
        collection = client.get_collection('knowledge')
    except:
        print("📭 向量索引为空")
        return
    
    print(f"\n📊 向量索引统计:")
    print(f"   文档数量: {collection.count()}")
    
    docs = load_knowledge_graph()
    print(f"   知识图谱文档: {len(docs)}")

def main():
    rebuild = '--rebuild' in sys.argv
    add_id = None
    stats = '--stats' in sys.argv
    
    for i, arg in enumerate(sys.argv):
        if arg == '--add' and i + 1 < len(sys.argv):
            add_id = sys.argv[i + 1]
    
    if stats:
        show_stats()
        return
    
    if add_id:
        add_single_document(add_id)
        return
    
    if rebuild:
        print("🗑️  重建向量索引...\n")
    
    collection = index_documents(rebuild)
    
    if collection:
        print(f"\n✅ 当前索引条数: {collection.count()}")
        print(f"\n📝 接下来可以运行：")
        print(f"   python3 scripts/search.py --query \"关键词\"")

if __name__ == '__main__':
    main()
