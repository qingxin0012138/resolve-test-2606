#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
DaVinci Resolve Python 3 连接引导脚本
自动设置 PYTHONPATH 和 DLL 路径，确保能正确导入 DaVinciResolveScript
"""

import sys
import os
import platform

# 修复 Windows 控制台 UTF-8 输出
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

# ==========================================
# 1. 检查 Python 版本（Resolve 21 需要 3.10）
# ==========================================
REQUIRED_MAJOR = 3
REQUIRED_MINOR = 10

if sys.version_info[:2] != (REQUIRED_MAJOR, REQUIRED_MINOR):
    print("[错误] 当前 Python {}.{}".format(sys.version_info.major, sys.version_info.minor))
    print("       DaVinci Resolve 21 要求 Python {}.{}".format(REQUIRED_MAJOR, REQUIRED_MINOR))
    print("       请使用以下命令运行脚本：")
    print("          py -3.10 {}".format(os.path.basename(sys.argv[0])))
    print()
    # 不直接退出，继续尝试，但给用户明确提示

# ==========================================
# 2. 自动添加 Resolve API 模块路径
# ==========================================
RESOLVE_SCRIPT_API = r"C:\ProgramData\Blackmagic Design\DaVinci Resolve\Support\Developer\Scripting\Modules"
RESOLVE_DLL_DIR = r"C:\Program Files\Blackmagic Design\DaVinci Resolve"

if os.path.exists(RESOLVE_SCRIPT_API):
    if RESOLVE_SCRIPT_API not in sys.path:
        sys.path.insert(0, RESOLVE_SCRIPT_API)
        print("[OK] 已添加 API 路径: {}".format(RESOLVE_SCRIPT_API))
else:
    print("[错误] 未找到 Resolve API 路径: {}".format(RESOLVE_SCRIPT_API))
    print("       请确认 DaVinci Resolve Studio 21 已正确安装")

# ==========================================
# 3. 确保 DLL 目录可被加载（Windows）
# ==========================================
if platform.system() == "Windows":
    if os.path.exists(RESOLVE_DLL_DIR):
        # Python 3.8+ 需要用 os.add_dll_directory
        if hasattr(os, "add_dll_directory"):
            try:
                os.add_dll_directory(RESOLVE_DLL_DIR)
                print("[OK] 已添加 DLL 路径: {}".format(RESOLVE_DLL_DIR))
            except Exception as e:
                print("[警告] 添加 DLL 路径失败: {}".format(e))
        # 同时更新 PATH 环境变量
        current_path = os.environ.get("PATH", "")
        if RESOLVE_DLL_DIR not in current_path:
            os.environ["PATH"] = RESOLVE_DLL_DIR + os.pathsep + current_path
    else:
        print("[错误] 未找到 Resolve 安装目录: {}".format(RESOLVE_DLL_DIR))

# ==========================================
# 4. 尝试导入 DaVinciResolveScript
# ==========================================
print("\n正在连接 DaVinci Resolve Studio ...\n")

try:
    import DaVinciResolveScript as dvr
    print("[OK] 模块导入成功: DaVinciResolveScript")
except Exception as e:
    print("[错误] 导入失败: {}".format(e))
    print("\n排查建议：")
    print("  1. 确认 DaVinci Resolve Studio 21 已启动")
    print("  2. 确认在 首选项 -> 系统 -> 常规 -> 外部脚本访问 中选择了'本机 + 远程'")
    print("  3. 确认使用的是 Python 3.10（py -3.10）")
    sys.exit(1)

# ==========================================
# 5. 连接 Resolve 实例
# ==========================================
try:
    resolve = dvr.scriptapp("Resolve")
    if resolve is None:
        print("[错误] resolve 返回 None")
        print("       请确认 DaVinci Resolve Studio 正在运行且已激活 Studio 许可证")
        sys.exit(1)

    print("[OK] 成功连接到 DaVinci Resolve Studio!")
    print("     软件版本: {} {}".format(resolve.GetProductName(), resolve.GetVersionString()))

    project_manager = resolve.GetProjectManager()
    project = project_manager.GetCurrentProject()
    if project:
        print("     当前项目: {}".format(project.GetName()))
    else:
        print("     当前项目: 无（请先打开一个项目）")

    print("\n完成！Python 3 与 DaVinci Resolve Studio 21 连接成功！")
    print("你现在可以在其他脚本中 import resolve_helper，或直接复制本文件开头的设置代码。")

except Exception as e:
    print("[错误] 连接失败: {}".format(e))
    sys.exit(1)
