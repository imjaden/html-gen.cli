#!/usr/bin/env python3
"""把 shortcut v1.4 手写页数据转换为 html-gen graph 模板 IR（E 型拓扑图）。

输入: shortcut.source.json（从 www.jaden.tech/web/shortcut/index.html 抽取的 CFG/NODES/EDGES）
输出: shortcut.json（graph IR），可再交给 `html-gen graph -d shortcut.json -o shortcut.html`

用法:
    python3 build_shortcut.py [--boundaries]
"""

import argparse
import json
from pathlib import Path

HERE = Path(__file__).parent

# shortcut 手写页 CFG.LAYOUT 的同款几何参数（保持节点坐标逐像素一致）
PAD = 22
HEAD_H = 34
NODE_W = 176
NODE_H = 56
GAP_Y = 27
COL_GAP = 74

# shortcut 三色 → graph 模板内建类型色板里最接近的枚举值
#   shortcut #fb923c = messagebus #fb923c（完全一致）
#   output   #34d399 = backend    #34d399（完全一致）
#   template #93c5fd ≈ frontend   #60a5fa（最接近，模板无 #93c5fd）
TYPE_MAP = {
    'shortcut': 'messagebus',
    'template': 'frontend',
    'output': 'backend',
}
LEGEND = [
    {'type': 'messagebus', 'label': 'Shortcut'},
    {'type': 'frontend', 'label': '模板'},
    {'type': 'backend', 'label': '产出'},
]


def compute_positions(nodes, layout):
    """复刻 shortcut 手写页几何：三列固定，列内垂直居中。"""
    pitch = layout['NODE_H'] + layout['GAP_Y']
    cols = [[], [], []]
    for n in nodes:
        cols[n['col']].append(n)
    col_h = [len(c) * pitch - layout['GAP_Y'] for c in cols]
    max_h = max(col_h)
    pos = {}
    for ci, col in enumerate(cols):
        start_y = layout['HEAD_H'] + (max_h - col_h[ci]) / 2
        for i, n in enumerate(col):
            pos[n['id']] = [
                layout['PAD'] + ci * (layout['NODE_W'] + layout['COL_GAP']),
                start_y + i * pitch,
            ]
    return pos, [len(c) for c in cols]


def resolve_file(node, node_map):
    """shortcut: outs 匹配第 1 个可预览产出；template/output: 自身 file。"""
    if node['type'] == 'shortcut':
        for oid in node.get('outs') or []:
            out = node_map.get(oid)
            if out and out.get('file'):
                return out['file']
        return None
    return node.get('file')


def build(source, with_boundaries=False):
    cfg = source['CFG']
    layout = {
        'PAD': PAD,
        'HEAD_H': HEAD_H,
        'NODE_W': NODE_W,
        'NODE_H': NODE_H,
        'GAP_Y': GAP_Y,
        'COL_GAP': COL_GAP,
    }
    nodes = source['NODES']
    node_map = {n['id']: n for n in nodes}
    pos, col_counts = compute_positions(nodes, layout)

    components = []
    for n in nodes:
        file_path = resolve_file(n, node_map)
        comp = {
            'id': n['id'],
            'type': TYPE_MAP[n['type']],
            'label': n['name'],
            # 原页节点副标题 = n.file || n.sub（shortcut 节点无 file → 显示 sub；模板/产出显示 file 路径）
            'sublabel': n.get('sub') or n.get('file') or '',
            'col': n['col'],
            'pos': pos[n['id']],
        }
        if file_path:
            comp['file'] = file_path
        components.append(comp)

    connections = []
    for e in source['EDGES']:
        is_gen = e['kind'] == 'gen'
        connections.append({
            'from': e['from'],
            'to': e['to'],
            'label': '生成' if is_gen else '加载',
            'variant': 'dashed' if is_gen else 'default',
        })

    ir = {
        'schema_version': '1',
        'diagram_type': 'architecture',
        'meta': {
            'title': 'Shortcut 视图导航',
            'legend': LEGEND,
        },
        'layout': {
            'mode': 'auto',
            'gapX': COL_GAP,
            'gapY': GAP_Y,
            'nodeW': NODE_W,
            'nodeH': NODE_H,
            'split': True,
            'detail': False,
            'zoomLock': True,
        },
        'components': components,
        'connections': connections,
    }

    if with_boundaries:
        # 近似列头：用 boundaries 给每列加标签 + 计数（原页是无框等宽小字列头）
        col_ids = [[], [], []]
        for n in nodes:
            col_ids[n['col']].append(n['id'])
        labels = ['SHORTCUT 实例', 'HTML 模板', 'HTML 产出']
        ir['boundaries'] = [
            {'label': f'{labels[i]} {col_counts[i]}', 'wraps': col_ids[i]}
            for i in range(3)
        ]

    return ir


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--boundaries', action='store_true', help='用 boundaries 近似列头（实验变体）')
    parser.add_argument('--source', default=str(HERE / 'shortcut.source.json'))
    parser.add_argument('--out', default=str(HERE / 'shortcut.json'))
    args = parser.parse_args()

    source = json.loads(Path(args.source).read_text(encoding='utf-8'))
    ir = build(source, with_boundaries=args.boundaries)
    Path(args.out).write_text(json.dumps(ir, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(f'已生成 {args.out}: {len(ir["components"])} 节点 / {len(ir["connections"])} 连线'
          + (f' / {len(ir["boundaries"])} 分组' if ir.get('boundaries') else ''))


if __name__ == '__main__':
    main()
