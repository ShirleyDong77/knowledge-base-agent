#!/usr/bin/env python3
"""
Auto Updater - 知识库自动更新脚本

功能：扫描飞书新文档，自动更新知识图谱和向量索引

Usage:
    python3 auto_updater.py --scan          # 扫描新文档
    python3 auto_updater.py --add DOC_ID    # 添加指定文档
    python3 auto_updater.py --check         # 健康度检查
    python3 auto_updater.py --vectorize     # 重建向量索引
"""

import json
import sys
import os
from pathlib import Path
from datetime import datetime

SCRIPT_DIR = Path(__file__).parent
GRAPH_FILE = SCRIPT_DIR / "knowledge_graph.jsonl"
KNOWN_DOCS_FILE = SCRIPT_DIR / "known_doc_ids.json"
VECTOR_DB_DIR = SCRIPT_DIR / "vector_db"
CONFIG_FILE = SCRIPT_DIR / "config.yaml"

def load_config():
    """加载配置文件"""
    if not CONFIG_FILE.exists():
        return None
    try:
        import yaml
        with open(CONFIG_FILE, 'r', encoding='utf-8') as f:
            return yaml.safe_load(f)
    except ImportError:
        return None

def get_model_path():
    """获取本地模型路径"""
    models_dir = SCRIPT_DIR / "models"
    if models_dir.exists() and any(models_dir.iterdir()):
        return str(models_dir)
    return None

def load_known_docs():
    """加载已知文档ID列表"""
    if KNOWN_DOCS_FILE.exists():
        with open(KNOWN_DOCS_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    return {"doc_ids": [], "last_scan": None}

def save_known_docs(data):
    """保存已知文档ID列表"""
    with open(KNOWN_DOCS_FILE, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

def get_model_path():
    """获取本地模型路径"""
    models_dir = SCRIPT_DIR / "models"
    if models_dir.exists() and any(models_dir.iterdir()):
        return str(models_dir)
    return None

def scan_new_docs():
    """扫描飞书云盘新文档"""
    print("\n🔍 扫描飞书云盘新文档...")
    
    config = load_config()
    known = load_known_docs()
    print(f"   已知文档数: {len(known['doc_ids'])}")
    
    # 从配置中获取文档列表
    if config:
        kb = config.get('knowledge_base', {})
        doc_urls = kb.get('doc_urls', [])
        
        if doc_urls:
            new_count = 0
            for url in doc_urls:
                # 从 URL 提取 token 作为 ID
                token = url.split('/')[-1]
                if token not in known['doc_ids']:
                    known['doc_ids'].append(token)
                    new_count += 1
            
            if new_count > 0:
                known['last_scan'] = datetime.now().isoformat()
                save_known_docs(known)
                print(f"   ✅ 发现 {new_count} 个新文档（已加入监控）")
            else:
                print("   ✅ 没有发现新文档")
            return
    
    # TODO: 实际实现需要调用飞书 API
    # from feishu import drive
    # recent = drive.get_recent_files(days=1)
    # new_docs = [d for d in recent if d.id not in known['doc_ids']]
    
    print("   ⚠️ 请在 config.yaml 中配置 knowledge_base.doc_urls")
    return []

def add_document_to_graph(doc_info):
    """将文档添加到知识图谱"""
    print(f"\n📝 添加文档到知识图谱: {doc_info.get('name', 'Unknown')}")
    
    # 生成实体ID
    doc_id = doc_info.get('id', f"doc_{len(load_known_docs()['doc_ids']) + 1:03d}")
    
    # 创建实体
    entity = {
        "op": "create",
        "entity": {
            "id": doc_id,
            "type": "Document",
            "properties": {
                "name": doc_info.get('name', 'Unknown'),
                "doc_id": doc_info.get('doc_id', ''),
                "url": doc_info.get('url', ''),
                "summary": doc_info.get('summary', ''),
                "description": doc_info.get('description', ''),
                "added": datetime.now().isoformat(),
                "source": "auto_update"
            },
            "created": datetime.now().isoformat(),
            "updated": datetime.now().isoformat()
        },
        "timestamp": datetime.now().isoformat()
    }
    
    # 写入图谱
    with open(GRAPH_FILE, 'a', encoding='utf-8') as f:
        f.write(json.dumps(entity, ensure_ascii=False) + "\n")
    
    # 更新已知文档列表
    known = load_known_docs()
    if doc_id not in known['doc_ids']:
        known['doc_ids'].append(doc_id)
    known['last_scan'] = datetime.now().isoformat()
    save_known_docs(known)
    
    print(f"   ✅ 已添加: {doc_id}")
    return doc_id

def vectorize_documents():
    """将文档向量化存入Chroma"""
    try:
        import chromadb
    except ImportError:
        print("\n❌ chromadb 未安装")
        print("   运行: pip install chromadb")
        return
    
    sys.path.insert(0, '/opt/homebrew/lib/python3.11/site-packages')
    try:
        from sentence_transformers import SentenceTransformer
    except ImportError:
        print("\n❌ sentence-transformers 未安装")
        print("   运行: pip install sentence-transformers")
        return
    
    print("\n🔢 向量化文档...")
    
    # 读取图谱中的文档实体
    documents = []
    if GRAPH_FILE.exists():
        with open(GRAPH_FILE, 'r', encoding='utf-8') as f:
            for line in f:
                try:
                    obj = json.loads(line.strip())
                    if obj.get('op') == 'create' and obj['entity'].get('type') == 'Document':
                        documents.append(obj['entity'])
                except:
                    continue
    
    if not documents:
        print("   没有文档需要向量化")
        return
    
    # 初始化Chroma
    VECTOR_DB_DIR.mkdir(exist_ok=True)
    client = chromadb.PersistentClient(path=str(VECTOR_DB_DIR))
    
    try:
        collection = client.get_collection("knowledge")
        client.delete_collection("knowledge")
    except:
        pass
    
    collection = client.create_collection('knowledge', metadata={'hnsw:space': 'cosine'})
    
    # 初始化embedding模型
    model_path = get_model_path()
    if model_path:
        try:
            model = SentenceTransformer(model_path)
        except:
            print("   ⚠️ 本地模型加载失败，使用在线模型")
            model = SentenceTransformer('paraphrase-multilingual-MiniLM-L12-v2')
    else:
        model = SentenceTransformer('paraphrase-multilingual-MiniLM-L12-v2')
    
    # 向量化每个文档
    ids = []
    texts = []
    metadatas = []
    
    for doc in documents:
        text_parts = [
            doc['properties'].get('name', ''),
            doc['properties'].get('summary', ''),
            doc['properties'].get('description', '')
        ]
        text = ' '.join(p for p in text_parts if p)
        
        if text.strip():
            ids.append(doc['id'])
            texts.append(text)
            metadatas.append({
                "name": doc['properties'].get('name', ''),
                "url": doc['properties'].get('url', '')
            })
    
    if ids:
        embeddings = model.encode(texts).tolist()
        collection.add(
            ids=ids,
            embeddings=embeddings,
            documents=texts,
            metadatas=metadatas
        )
        print(f"   ✅ 已向量化 {len(ids)} 个文档")

def health_check():
    """知识库健康度检查"""
    print("\n🏥 知识库健康度检查...\n")
    
    known = load_known_docs()
    
    # 检查各项指标
    checks = [
        ("知识图谱文件", GRAPH_FILE.exists()),
        ("已知文档列表", KNOWN_DOCS_FILE.exists()),
        ("向量数据库目录", VECTOR_DB_DIR.exists()),
        ("配置文件", CONFIG_FILE.exists()),
    ]
    
    all_ok = True
    for name, status in checks:
        if status == True:
            print(f"   ✅ {name}")
        elif status == False:
            print(f"   ❌ {name}")
            all_ok = False
        else:
            print(f"   ⚠️ {name}: {status}")
            all_ok = False
    
    # 统计信息
    print(f"\n📊 统计:")
    print(f"   已知文档: {len(known['doc_ids'])} 个")
    print(f"   最后扫描: {known.get('last_scan', '从未扫描')}")
    
    # 统计图谱实体数
    entity_count = 0
    relation_count = 0
    if GRAPH_FILE.exists():
        with open(GRAPH_FILE, 'r', encoding='utf-8') as f:
            for line in f:
                try:
                    obj = json.loads(line.strip())
                    if obj.get('op') == 'create':
                        entity_count += 1
                    elif obj.get('op') == 'relate':
                        relation_count += 1
                except:
                    continue
    
    print(f"   图谱实体: {entity_count} 个")
    print(f"   图谱关系: {relation_count} 个")
    
    # 向量索引统计
    try:
        import chromadb
        client = chromadb.PersistentClient(path=str(VECTOR_DB_DIR))
        collection = client.get_collection("knowledge")
        print(f"   向量索引: {collection.count()} 条")
    except:
        print(f"   向量索引: 未初始化")
    
    if all_ok:
        print(f"\n✅ 系统健康状态正常")

def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return
    
    command = sys.argv[1]
    
    if command == '--scan':
        new_docs = scan_new_docs()
        if new_docs:
            print(f"\n发现 {len(new_docs)} 个新文档:")
            for doc in new_docs:
                print(f"  - {doc.get('name', 'Unknown')}")
                add_document_to_graph(doc)
            vectorize_documents()
        else:
            print("\n没有发现新文档")
    
    elif command == '--add' and len(sys.argv) >= 3:
        doc_id = sys.argv[2]
        print(f"添加文档: {doc_id}")
        # 从飞书获取文档信息
        # doc_info = feishu.get_doc(doc_id)
        # add_document_to_graph(doc_info)
        print("   ⚠️ 需要配置飞书 API 才能自动获取文档信息")
    
    elif command == '--check':
        health_check()
    
    elif command == '--vectorize':
        vectorize_documents()
    
    else:
        print(f"未知命令: {command}")
        print(__doc__)

if __name__ == '__main__':
    main()
