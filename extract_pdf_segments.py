#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
第一步：从PDF提取淡红色印记（Stamp注释）对应的重点段落时间码
运行方式：py -3.10 extract_pdf_segments.py
"""

import fitz
import re
import json
import os


def time_to_seconds(tc_str):
    """将 MM:SS 转换为秒数"""
    parts = tc_str.strip().split(':')
    if len(parts) == 2:
        m, s = map(int, parts)
        return m * 60 + s
    elif len(parts) == 3:
        h, m, s = map(int, parts)
        return h * 3600 + m * 60 + s
    return 0


def extract_segments(pdf_path):
    """读取PDF，提取Stamp注释和对应时间码，生成段落列表"""
    doc = fitz.open(pdf_path)
    
    # 收集所有 Stamp 注释（即淡红色印记）
    stamps = []
    for page_num in range(len(doc)):
        page = doc[page_num]
        for annot in page.annots():
            # annot.type 返回 (类型号, '类型名')
            if annot.type[1] == 'Stamp':
                rect = annot.rect
                text = page.get_textbox(rect)
                # 提取文本中所有 MM:SS 格式的时间戳
                times = re.findall(r'\b\d{1,2}:\d{2}\b', text)
                seconds_list = sorted([time_to_seconds(t) for t in times])
                stamps.append({
                    'page': page_num + 1,
                    'times': seconds_list,
                })
    
    doc.close()
    
    if not stamps:
        print("未找到任何 Stamp（淡红色印记）注释，请确认PDF中有高亮标记")
        return []
    
    # 按页码和时间排序
    stamps.sort(key=lambda x: (x['page'], x['times'][0] if x['times'] else 0))
    
    # 计算每个段落的时间范围
    segments = []
    for i, stamp in enumerate(stamps):
        if not stamp['times']:
            continue
        
        start_sec = stamp['times'][0]
        
        # 结束时间：取下一段落的第一个时间戳；最后一段则延长30秒
        if i + 1 < len(stamps):
            end_sec = stamps[i + 1]['times'][0]
        else:
            end_sec = stamp['times'][-1] + 30
        
        # 确保结束大于开始
        if end_sec <= start_sec:
            end_sec = start_sec + 15
        
        segments.append({
            'index': i + 1,
            'start_seconds': start_sec,
            'end_seconds': end_sec,
            'duration_seconds': end_sec - start_sec,
            'start_tc': f"{start_sec // 60:02d}:{start_sec % 60:02d}",
            'end_tc': f"{end_sec // 60:02d}:{end_sec % 60:02d}",
            'page': stamp['page'],
        })
    
    return segments


def main():
    # 默认PDF路径（可修改）
    pdf_path = r"C:\Users\qingxin\Desktop\pillowside-BTS_test\导演Alina.pdf"
    
    if not os.path.exists(pdf_path):
        pdf_path = input("请输入PDF文件完整路径: ").strip().strip('"')
    
    pdf_name = os.path.splitext(os.path.basename(pdf_path))[0]
    
    # 询问录制日期
    recording_date = input("请输入视频录制日期（如 4.24）: ").strip()
    if not recording_date:
        recording_date = "4.24"
    
    print(f"\n正在读取: {pdf_name}.pdf ...")
    segments = extract_segments(pdf_path)
    
    if not segments:
        return
    
    # 生成JSON
    output = {
        'pdf_name': pdf_name,
        'recording_date': recording_date,
        'timeline_name': f"{recording_date}{pdf_name}",
        'total_segments': len(segments),
        'segments': segments,
    }
    
    output_path = os.path.join(os.path.dirname(pdf_path), f"{pdf_name}_segments.json")
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(output, f, ensure_ascii=False, indent=2)
    
    print(f"\n共提取 {len(segments)} 个重点段落:")
    print("-" * 50)
    for seg in segments:
        print(f"  [{seg['index']:2d}] {seg['start_tc']} ~ {seg['end_tc']} "
              f"(时长 {seg['duration_seconds']}秒, 第{seg['page']}页)")
    print("-" * 50)
    print(f"\nJSON已保存: {output_path}")
    print("下一步：在 Resolve 脚本控制台中运行 create_timeline_from_json.py")


if __name__ == '__main__':
    main()
