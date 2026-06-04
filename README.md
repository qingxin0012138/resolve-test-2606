# Resolve Test 2606

DaVinci Resolve Studio 21 Python API 测试项目 —— 纪录片《枕边》自动化剪辑脚本

## 环境信息

- **软件**: DaVinci Resolve Studio 21.0 BUILD 47
- **系统**: Windows 11
- **Python**: 3.10.11
- **API 类型**: Workspace 脚本（Resolve 内置控制台 Py3）

## 文件说明

### 测试成功的脚本

| 文件 | 功能 | 运行环境 | 状态 |
|------|------|---------|------|
| `resolve_bootstrap.py` | 自动配置 PYTHONPATH 和 DLL 路径，测试 Resolve 连接 | Resolve 脚本控制台 | ✅ 成功 |
| `extract_pdf_segments.py` | 从 PDF 淡红色印记（Stamp）提取重点段落时间码，生成 JSON | PowerShell (py -3.10) | ✅ 成功 |
| `extract_c1164_segments.py` | 读取 JSON，将 C1164 视频的重点段落提取到时间线（含降级方案） | Resolve 脚本控制台 | ✅ 成功 |

### 测试失败的脚本（记录存档）

详见错误报告：`Resolve_21_Python_API_错误报告.docx`

主要问题：
- `AppendToTimeline` API 在 Resolve 21 脚本控制台中行为不稳定
- `CreateSubClip` 方法不存在（`TypeError: NoneType`）
- `fusionscript.dll` 在外部 Python 进程中初始化崩溃

## 使用流程

### 第一步：素材导入

运行素材导入脚本（在 Resolve 脚本控制台中），将 `F:\000-枕边BTS\《枕边》纪录片——聚焦Alina` 的所有媒体内容导入媒体池，并平移文件夹结构。

### 第二步：重点段落提取

1. **生成 JSON**：在 PowerShell 中运行 `extract_pdf_segments.py`
2. **提取到时间线**：在 Resolve 脚本控制台中运行 `extract_c1164_segments.py`
3. 脚本会自动创建 `00-timeline` 文件夹和时间线，将 9 个重点段落依次排列，每段之间留 10 帧空隙

## 项目结构

```
resolve-test-2606/
├── README.md
├── resolve_bootstrap.py          # 连接测试
├── extract_pdf_segments.py       # PDF 解析
└── extract_c1164_segments.py     # 时间线提取
```

## 后续计划

后续测试成功的 skill 将统一上传到此仓库的对应子文件夹中。
