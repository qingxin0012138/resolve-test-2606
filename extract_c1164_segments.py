# -*- coding: utf-8 -*-
"""
Resolve 脚本控制台：从 C1164 提取重点段落到时间线
如果 AppendToTimeline API 失败，自动降级为输出操作清单
"""

import json

# ==========================================
# 配置
# ==========================================
JSON_PATH = r"C:\Users\qingxin\Desktop\pillowside-BTS_test\导演Alina_segments.json"
TARGET_CLIP_KEYWORD = "C1164"    # 只处理 C1164 这个视频
FPS = 24
GAP_FRAMES = 10


def find_clip_by_keyword(folder, keyword):
    """递归搜索，找名称包含关键词的 Clip"""
    clips = folder.GetClips()
    if clips:
        for cid, clip in clips.items():
            if keyword.lower() in clip.GetName().lower():
                return clip
    subfolders = folder.GetSubFolders()
    if subfolders:
        for fid, sf in subfolders.items():
            result = find_clip_by_keyword(sf, keyword)
            if result:
                return result
    return None


# ==========================================
# 主逻辑
# ==========================================
project_manager = resolve.GetProjectManager()
project = project_manager.GetCurrentProject()
media_pool = project.GetMediaPool()

with open(JSON_PATH, 'r', encoding='utf-8') as f:
    data = json.load(f)

timeline_name = data['timeline_name']
segments = data['segments']

print("=" * 60)
print("PDF: {}".format(data['pdf_name']))
print("时间线名称: {}".format(timeline_name))
print("重点段落数: {}".format(len(segments)))
print("=" * 60)

# 1. 查找 C1164
root_folder = media_pool.GetRootFolder()
source_clip = find_clip_by_keyword(root_folder, TARGET_CLIP_KEYWORD)

if not source_clip:
    print("错误：未找到包含 '{}' 的视频素材".format(TARGET_CLIP_KEYWORD))
else:
    print("[源视频] {}".format(source_clip.GetName()))
    
    # 读取属性
    props = source_clip.GetClipProperty()
    frames_str = props.get('Frames', '')
    total_frames = 0
    if frames_str and str(frames_str).strip() not in ('', '0'):
        total_frames = int(frames_str)
    
    if total_frames <= 0:
        dur_str = props.get('Duration', '')
        if dur_str and dur_str != '时间线':
            parts = dur_str.strip().replace(';', ':').split(':')
            try:
                if len(parts) == 3:
                    h, m, s = map(int, parts)
                    total_frames = int((h * 3600 + m * 60 + s) * FPS)
                elif len(parts) == 2:
                    m, s = map(int, parts)
                    total_frames = int((m * 60 + s) * FPS)
            except:
                pass
    
    print("  总帧数: {} (约 {:.1f}秒)".format(total_frames, total_frames / FPS))
    
    if total_frames <= 0:
        print("错误：无法读取视频时长")
    else:
        # 2. 创建 00-timeline 文件夹和时间线
        timeline_folder = None
        subs = root_folder.GetSubFolders()
        if subs:
            for fid, sf in subs.items():
                if sf.GetName() == "00-timeline":
                    timeline_folder = sf
                    break
        if not timeline_folder:
            timeline_folder = media_pool.AddSubFolder(root_folder, "00-timeline")
            print("[创建文件夹] 00-timeline")
        else:
            print("[使用现有文件夹] 00-timeline")
        
        media_pool.SetCurrentFolder(timeline_folder)
        
        timeline = media_pool.CreateEmptyTimeline(timeline_name)
        if not timeline:
            for i in range(1, project.GetTimelineCount() + 1):
                t = project.GetTimelineByIndex(i)
                if t.GetName() == timeline_name:
                    timeline = t
                    print("[复用时间线] {}".format(timeline_name))
                    break
        else:
            print("[创建时间线] {}".format(timeline_name))
        
        if not timeline:
            print("错误：无法创建或找到时间线")
        else:
            resolve.OpenPage("edit")
            project.SetCurrentTimeline(timeline)
            
            # 清空时间线
            for track_type in ["video", "audio"]:
                for tidx in range(1, timeline.GetTrackCount(track_type) + 1):
                    items = timeline.GetItemsInTrack(track_type, tidx)
                    if items:
                        for iid in list(items.keys()):
                            items[iid].Delete()
            
            # ===== 尝试自动排列 =====
            print("\n[尝试自动排列到时间线]...")
            current_pos = 0
            placed = 0
            api_failed = False
            
            for seg in segments:
                idx = seg['index']
                start_sec = seg['start_seconds']
                end_sec = seg['end_seconds']
                
                start_frame = int(start_sec * FPS)
                end_frame = int(end_sec * FPS)
                
                if start_frame >= total_frames:
                    print("  [跳过 {}] 开始帧 {} 超出范围".format(idx, start_frame))
                    continue
                
                end_frame = min(end_frame, total_frames)
                duration = end_frame - start_frame
                if duration <= 0:
                    continue
                
                # 尝试 AppendToTimeline
                result = media_pool.AppendToTimeline([source_clip])
                
                # 检查返回值
                v_item = None
                if result and len(result) > 0 and result[0] is not None:
                    v_item = result[0]
                    print("  [OK {}] Append 返回值有效".format(idx))
                else:
                    # fallback：扫描 track
                    v_items = timeline.GetItemsInTrack("video", 1)
                    if v_items:
                        latest_start = -1
                        for vid, it in v_items.items():
                            if it.GetStart() > latest_start:
                                latest_start = it.GetStart()
                                v_item = it
                    if v_item:
                        print("  [OK {}] 通过 track 扫描定位".format(idx))
                    else:
                        print("  [失败 {}] Append 后 track 为空，API 不可用".format(idx))
                        api_failed = True
                        break
                
                # 移动并裁剪
                v_item.SetStart(current_pos)
                v_item.SetLeftOffset(start_frame)
                v_item.SetRightOffset(total_frames - end_frame)
                
                # 同步 audio
                a_track_count = timeline.GetTrackCount("audio")
                for a_track in range(1, a_track_count + 1):
                    a_items = timeline.GetItemsInTrack("audio", a_track)
                    if a_items:
                        for a_id, a_item in a_items.items():
                            if abs(a_item.GetStart() - v_item.GetStart()) <= 1:
                                a_item.SetStart(current_pos)
                                a_item.SetLeftOffset(start_frame)
                                a_item.SetRightOffset(total_frames - end_frame)
                
                current_pos += duration + GAP_FRAMES
                placed += 1
                print("  [{:2d}] {} ~ {}  ({}帧)".format(
                    idx, seg['start_tc'], seg['end_tc'], duration))
            
            if api_failed:
                print("\n" + "!" * 60)
                print("自动排列失败（Resolve API 不稳定）")
                print("!" * 60)
                print("\n【降级方案：操作清单】")
                print("请按以下清单在 Resolve 中手动操作：\n")
                print("操作说明：")
                print("  1. 在媒体池中找到 {}，双击打开".format(source_clip.GetName()))
                print("  2. 按 'I' 标记入点，'O' 标记出点")
                print("  3. 拖到时间线 {} 上".format(timeline_name))
                print("  4. 每段之间手动留 {} 帧空隙".format(GAP_FRAMES))
                print("=" * 60)
                
                for seg in segments:
                    idx = seg['index']
                    start_sec = seg['start_seconds']
                    end_sec = seg['end_seconds']
                    
                    start_frame = int(start_sec * FPS)
                    end_frame = int(end_sec * FPS)
                    end_frame = min(end_frame, total_frames)
                    duration = end_frame - start_frame
                    
                    tc_in = "{:02d}:{:02d}:{:02d}:{:02d}".format(
                        start_frame // (3600*FPS),
                        (start_frame % (3600*FPS)) // (60*FPS),
                        (start_frame % (60*FPS)) // FPS,
                        start_frame % FPS)
                    tc_out = "{:02d}:{:02d}:{:02d}:{:02d}".format(
                        end_frame // (3600*FPS),
                        (end_frame % (3600*FPS)) // (60*FPS),
                        (end_frame % (60*FPS)) // FPS,
                        end_frame % FPS)
                    
                    print("  段落 {:2d}: {} ~ {}".format(idx, seg['start_tc'], seg['end_tc']))
                    print("           帧数: {} -> {} ({}帧)".format(start_frame, end_frame, duration))
                    print("           时间码: {} -> {}".format(tc_in, tc_out))
                    print()
            else:
                print("\n" + "=" * 60)
                print("完成！共放置 {} 个片段，时间线总长约 {} 帧".format(placed, current_pos))
                print("=" * 60)
