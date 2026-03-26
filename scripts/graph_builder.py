#!/usr/bin/env python3
"""
Knowledge Graph Builder - 知识图谱构建脚本

功能：从飞书文档或配置文件构建知识图谱

Usage:
    python3 graph_builder.py --config config.yaml      # 从配置文件构建
    python3 graph_builder.py --docs "链接1,链接2"      # 从文档列表构建
    python3 graph_builder.py --sample                   # 加载示例数据
    python3 graph_builder.py --list                     # 列出已有文档
    python3 graph_builder.py --clear                    # 清空知识图谱
"""

import json
import sys
import os
import re
from pathlib import Path
from datetime import datetime

SCRIPT_DIR = Path(__file__).parent
GRAPH_FILE = SCRIPT_DIR / "knowledge_graph.jsonl"
CONFIG_FILE = SCRIPT_DIR / "config.yaml"
SAMPLE_FILE = SCRIPT_DIR / "sample_knowledge.json"

# 支持的实体类型
ENTITY_TYPES = [
    "Person", "Company", "Project", "Document", "Concept",
    "Topic", "Policy", "Metric", "Tool", "Skill", "Goal"
]

def load_config():
    """加载配置文件"""
    if not CONFIG_FILE.exists():
        return None
    try:
        import yaml
        with open(CONFIG_FILE, 'r', encoding='utf-8') as f:
            return yaml.safe_load(f)
    except ImportError:
        print("⚠️ pyyaml 未安装，无法读取配置文件")
        return None

def extract_doc_token(url):
    """从飞书文档 URL 提取文档 token"""
    patterns = [
        r'/docx/([a-zA-Z0-9]+)',
        r'/wiki/([a-zA-Z0-9]+)',
        r'/sheets/([a-zA-Z0-9]+)',
    ]
    for pattern in patterns:
        match = re.search(pattern, url)
        if match:
            return match.group(1), url.split('/docx/')[0] if 'docx' in url else 'wiki'
    return None, None

def create_entity(entity_id, entity_type, properties):
    """创建实体"""
    return {
        "op": "create",
        "entity": {
            "id": entity_id,
            "type": entity_type,
            "properties": properties,
            "created": datetime.now().isoformat(),
            "updated": datetime.now().isoformat()
        },
        "timestamp": datetime.now().isoformat()
    }

def create_relation(from_id, to_id, relation_type, properties=None):
    """创建关系"""
    return {
        "op": "relate",
        "from": from_id,
        "to": to_id,
        "rel": relation_type,
        "properties": properties or {},
        "timestamp": datetime.now().isoformat()
    }

def add_to_graph(operation):
    """追加操作到图谱文件"""
    with open(GRAPH_FILE, 'a', encoding='utf-8') as f:
        f.write(json.dumps(operation, ensure_ascii=False) + "\n")

def load_existing_entities():
    """加载已有实体 ID 列表"""
    entities = set()
    if GRAPH_FILE.exists():
        with open(GRAPH_FILE, 'r', encoding='utf-8') as f:
            for line in f:
                try:
                    obj = json.loads(line.strip())
                    if obj.get('op') == 'create':
                        entities.add(obj['entity']['id'])
                except:
                    continue
    return entities

def generate_id(prefix, name, existing_ids):
    """生成唯一实体 ID"""
    name_slug = re.sub(r'[^a-zA-Z0-9\u4e00-\u9fff]', '', name)
    name_id = name_slug[:8].lower()
    
    entity_id = f"{prefix}_{name_id}"
    counter = 1
    while entity_id in existing_ids:
        entity_id = f"{prefix}_{name_id}_{counter:03d}"
        counter += 1
    
    return entity_id

def load_sample_data():
    """加载示例知识数据"""
    if not SAMPLE_FILE.exists():
        print(f"❌ 示例文件不存在: {SAMPLE_FILE}")
        return 0
    
    with open(SAMPLE_FILE, 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    existing_ids = load_existing_entities()
    count = 0
    
    print(f"\n📚 加载示例数据...")
    
    # 创建实体
    entity_map = {}
    for entity_data in data.get('entities', []):
        entity_id = generate_id(
            entity_data['type'].lower()[:4],
            entity_data['properties'].get('name', 'unknown'),
            existing_ids
        )
        entity_map[entity_data['properties']['name']] = entity_id
        existing_ids.add(entity_id)
        
        entity = create_entity(
            entity_id,
            entity_data['type'],
            entity_data['properties']
        )
        add_to_graph(entity)
        count += 1
        print(f"   ✅ 添加实体: {entity_data['properties'].get('name')} ({entity_data['type']})")
    
    # 创建关系
    for rel in data.get('relations', []):
        from_id = entity_map.get(rel['from'])
        to_id = entity_map.get(rel['to'])
        if from_id and to_id:
            relation = create_relation(from_id, to_id, rel['type'])
            add_to_graph(relation)
            count += 1
    
    return count

def build_from_docs(doc_urls):
    """从文档列表构建知识图谱"""
    if not doc_urls:
        print("❌ 未提供文档链接")
        return 0
    
    urls = [u.strip() for u in doc_urls.split(',') if u.strip()]
    if not urls:
        print("❌ 文档链接列表为空")
        return 0
    
    existing_ids = load_existing_entities()
    count = 0
    
    print(f"\n📄 处理 {len(urls)} 个文档...")
    
    for url in urls:
        token, doc_type = extract_doc_token(url)
        if not token:
            print(f"   ⚠️ 无法解析链接: {url}")
            continue
        
        doc_id = generate_id('doc', token, existing_ids)
        existing_ids.add(doc_id)
        
        entity = create_entity(
            doc_id,
            'Document',
            {
                'name': f'文档_{token[:8]}',
                'url': url,
                'doc_type': doc_type,
                'source': 'manual'
            }
        )
        add_to_graph(entity)
        count += 1
        print(f"   ✅ 添加文档: {doc_id}")
    
    return count

def build_from_config():
    """从配置文件构建"""
    config = load_config()
    if not config:
        print("❌ 配置文件不存在或无效")
        print(f"   请创建: {CONFIG_FILE}")
        return 0
    
    count = 0
    kb = config.get('knowledge_base', {})
    
    # 方式1：云盘文件夹
    folder_url = kb.get('drive_folder_url', '')
    if folder_url:
        print(f"\n📁 从云盘文件夹构建: {folder_url}")
        print("   ⚠️ 云盘文件夹扫描功能待实现，请使用 doc_urls 方式")
    
    # 方式2：知识库
    wiki_space = kb.get('wiki_space_id', '')
    if wiki_space:
        print(f"\n📚 从知识库构建: space_id={wiki_space}")
        print("   ⚠️ 知识库扫描功能待实现，请使用 doc_urls 方式")
    
    # 方式3：文档列表
    doc_urls = kb.get('doc_urls', [])
    if doc_urls:
        count = build_from_docs(','.join(doc_urls))
    
    if count == 0:
        print("❌ 配置中没有找到文档来源")
        print("   请在 config.yaml 中配置 doc_urls")
    
    return count

def list_documents():
    """列出已有文档"""
    if not GRAPH_FILE.exists():
        print("📭 知识图谱为空")
        return
    
    docs = []
    with open(GRAPH_FILE, 'r', encoding='utf-8') as f:
        for line in f:
            try:
                obj = json.loads(line.strip())
                if obj.get('op') == 'create' and obj['entity'].get('type') == 'Document':
                    docs.append(obj['entity'])
            except:
                continue
    
    if not docs:
        print("📭 没有文档实体")
        return
    
    print(f"\n📚 知识图谱中的文档 ({len(docs)}个):\n")
    for doc in docs:
        props = doc.get('properties', {})
        print(f"  • {doc['id']}")
        print(f"    名称: {props.get('name', 'N/A')}")
        print(f"    链接: {props.get('url', 'N/A')}")
        print()

def clear_graph():
    """清空知识图谱（谨慎使用）"""
    if GRAPH_FILE.exists():
        backup = GRAPH_FILE.with_suffix('.jsonl.bak')
        GRAPH_FILE.rename(backup)
        print(f"✅ 已备份原文件到: {backup}")
    
    known_file = SCRIPT_DIR / "known_doc_ids.json"
    if known_file.exists():
        backup = known_file.with_suffix('.json.bak')
        known_file.rename(backup)
        print(f"✅ 已备份已知文档到: {backup}")
    
    print("✅ 知识图谱已清空")

def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return
    
    command = sys.argv[1]
    
    if command == '--config':
        count = build_from_config()
        print(f"\n✅ 完成，共添加 {count} 个实体/关系")
    
    elif command == '--docs' and len(sys.argv) >= 3:
        doc_urls = sys.argv[2]
        count = build_from_docs(doc_urls)
        print(f"\n✅ 完成，共添加 {count} 个文档实体")
    
    elif command == '--sample':
        count = load_sample_data()
        print(f"\n✅ 完成，共添加 {count} 个实体/关系")
        print(f"\n📝 接下来可以运行：")
        print(f"   python3 scripts/search.py --query \"项目\"")
        print(f"   python3 scripts/query_graph.py --list --type Document")
    
    elif command == '--list':
        list_documents()
    
    elif command == '--clear':
        confirm = input("⚠️ 确定要清空知识图谱吗？(yes/no): ")
        if confirm.lower() == 'yes':
            clear_graph()
        else:
            print("已取消")
    
    else:
        print(f"❌ 未知命令: {command}")
        print(__doc__)

if __name__ == '__main__':
    main()
