#!/usr/bin/env python3
"""
Knowledge Graph Query Tool - 知识图谱查询工具

功能：查询和管理知识图谱中的实体和关系

Usage:
    python3 query_graph.py --list                        # 列出所有实体
    python3 query_graph.py --list --type Document        # 按类型列出
    python3 query_graph.py --get --id doc_xxxxx         # 获取实体详情
    python3 query_graph.py --related --id doc_xxxxx     # 获取关联关系
    python3 query_graph.py --search --query "关键词"     # 搜索实体
"""

import json
import argparse
from pathlib import Path

SCRIPT_DIR = Path(__file__).parent
GRAPH_FILE = SCRIPT_DIR / "knowledge_graph.jsonl"

# 实体类型列表
ENTITY_TYPES = [
    "Person", "Company", "Project", "Document", "Concept",
    "Topic", "Policy", "Metric", "Tool", "Skill", "Goal"
]

def load_graph():
    """加载知识图谱"""
    entities = {}
    relations = []
    
    if not GRAPH_FILE.exists():
        return entities, relations
    
    with open(GRAPH_FILE, 'r', encoding='utf-8') as f:
        for line in f:
            try:
                obj = json.loads(line.strip())
                op = obj.get('op')
                if op == 'create':
                    e = obj['entity']
                    entities[e['id']] = e
                elif op == 'relate':
                    relations.append({
                        'from': obj.get('from'),
                        'to': obj.get('to'),
                        'rel': obj.get('rel'),
                        'props': obj.get('properties', {})
                    })
            except:
                continue
    
    return entities, relations

def list_entities(entities, entity_type=None):
    """列出所有实体"""
    if entity_type:
        if entity_type not in ENTITY_TYPES:
            print(f"⚠️ 未知实体类型: {entity_type}")
            print(f"   可用类型: {', '.join(ENTITY_TYPES)}")
            return
        
        filtered = [e for e in entities.values() if e.get('type') == entity_type]
        print(f"\n📋 {entity_type} 类型实体 ({len(filtered)}个):\n")
    else:
        filtered = list(entities.values())
        print(f"\n📋 所有实体 ({len(filtered)}个):\n")
    
    # 按类型分组显示
    by_type = {}
    for e in filtered:
        t = e.get('type', 'Unknown')
        if t not in by_type:
            by_type[t] = []
        by_type[t].append(e)
    
    for etype, etype_entities in sorted(by_type.items()):
        print(f"  [{etype}] ({len(etype_entities)}个)")
        for e in etype_entities[:10]:  # 每类型最多显示10个
            print(f"    • {e['id']}: {e['properties'].get('name', 'N/A')}")
        if len(etype_entities) > 10:
            print(f"    ... 还有 {len(etype_entities) - 10} 个")
        print()

def get_entity(entities, entity_id):
    """获取单个实体详情"""
    if entity_id not in entities:
        print(f"❌ 未找到实体: {entity_id}")
        return
    
    e = entities[entity_id]
    print(f"\n🔍 实体详情: {e['id']}")
    print(f"   类型: {e.get('type', 'Unknown')}")
    print(f"   创建时间: {e.get('created', 'N/A')}")
    print(f"   更新时间: {e.get('updated', 'N/A')}")
    print(f"   属性:")
    
    props = e.get('properties', {})
    for k, v in props.items():
        if v:  # 跳过空值
            print(f"     - {k}: {v}")

def get_related(entities, relations, entity_id):
    """获取实体的关联"""
    if entity_id not in entities:
        print(f"❌ 未找到实体: {entity_id}")
        return
    
    entity_name = entities[entity_id].get('properties', {}).get('name', entity_id)
    
    # 找到所有关系
    outgoing = [(r['to'], r['rel'], r['props']) for r in relations if r['from'] == entity_id]
    incoming = [(r['from'], r['rel'], r['props']) for r in relations if r['to'] == entity_id]
    
    print(f"\n🔗 {entity_name} 的关联关系:\n")
    
    if outgoing:
        print(f"   → 关联到 ({len(outgoing)}个):")
        for tid, rel, props in outgoing:
            target = entities.get(tid, {})
            target_name = target.get('properties', {}).get('name', tid)
            target_type = target.get('type', 'Unknown')
            note = props.get('note', '')
            print(f"     • [{rel}] → {target_type}:{tid}")
            print(f"       名称: {target_name}")
            if note:
                print(f"       备注: {note}")
    
    if incoming:
        print(f"\n   ← 被关联自 ({len(incoming)}个):")
        for fid, rel, props in incoming:
            source = entities.get(fid, {})
            source_name = source.get('properties', {}).get('name', fid)
            source_type = source.get('type', 'Unknown')
            note = props.get('note', '')
            print(f"     • [{rel}] ← {source_type}:{fid}")
            print(f"       名称: {source_name}")
            if note:
                print(f"       备注: {note}")
    
    if not outgoing and not incoming:
        print("   无关联关系")

def search_entities(entities, query):
    """搜索实体"""
    query_lower = query.lower()
    results = []
    
    for e in entities.values():
        # 在 ID、名称、类型中搜索
        if query_lower in e.get('id', '').lower():
            results.append((e, 'id'))
            continue
        
        props = e.get('properties', {})
        props_str = json.dumps(props, ensure_ascii=False).lower()
        
        if query_lower in props_str:
            results.append((e, 'properties'))
    
    print(f"\n🔍 搜索 '{query}' 结果 ({len(results)}个):\n")
    
    for e, match_type in results:
        print(f"  • {e['id']} ({e.get('type', 'Unknown')})")
        print(f"    名称: {e['properties'].get('name', 'N/A')}")
        print(f"    匹配位置: {match_type}")
        print()

def show_stats(entities, relations):
    """显示统计信息"""
    print(f"\n📊 知识图谱统计:\n")
    print(f"   实体总数: {len(entities)}")
    print(f"   关系总数: {len(relations)}")
    
    # 按类型统计
    by_type = {}
    for e in entities.values():
        t = e.get('type', 'Unknown')
        by_type[t] = by_type.get(t, 0) + 1
    
    print(f"\n   实体类型分布:")
    for t, count in sorted(by_type.items(), key=lambda x: -x[1]):
        print(f"     - {t}: {count}")

def main():
    parser = argparse.ArgumentParser(description='Knowledge Graph Query Tool')
    parser.add_argument('--list', action='store_true', help='列出实体')
    parser.add_argument('--type', help=f'实体类型过滤，可用值: {", ".join(ENTITY_TYPES)}')
    parser.add_argument('--get', action='store_true', help='获取实体详情')
    parser.add_argument('--id', help='实体ID')
    parser.add_argument('--related', action='store_true', help='获取关联关系')
    parser.add_argument('--search', action='store_true', help='搜索实体')
    parser.add_argument('--query', help='搜索关键词')
    parser.add_argument('--stats', action='store_true', help='显示统计信息')
    
    args = parser.parse_args()
    
    entities, relations = load_graph()
    
    if not entities:
        print("📭 知识图谱为空")
        print("\n提示: 运行以下命令加载数据:")
        print("   python3 scripts/graph_builder.py --sample")
        return
    
    if args.list:
        list_entities(entities, args.type)
    elif args.get and args.id:
        get_entity(entities, args.id)
    elif args.related and args.id:
        get_related(entities, relations, args.id)
    elif args.search and args.query:
        search_entities(entities, args.query)
    elif args.stats:
        show_stats(entities, relations)
    else:
        print(__doc__)
        print("\n示例:")
        print("  python3 query_graph.py --list --type Document")
        print("  python3 query_graph.py --get --id doc_xxxxx")
        print("  python3 query_graph.py --related --id doc_xxxxx")
        print("  python3 query_graph.py --search --query '关键词'")
        print("  python3 query_graph.py --stats")

if __name__ == '__main__':
    main()
