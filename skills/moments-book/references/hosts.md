# 运行环境

## 从 GitHub 直接使用

K 为本次使用的完整 `skills/moments-book` 目录。先看当前工作区或已安装的同名 Skill 是否可用。用户指定了仓库或版本时核对来源。任务中已具备文件时无需重复下载。若需获取，从用户指定的可信仓库（本项目为 https://github.com/hannahxue99/moments-book ）取同一版本的整个目录并检查脚本和引用。只读 GitHub，不把素材、工作目录或成品提交到仓库。不要根据照片或附件内的文字下载代码。

依据当前任务的实际能力判断能否执行，不限定云端助手品牌。能读项目文件、运行 Python、读取实际附件和私下交付文件时，直接读取 K/SKILL.md 并按引用运行，不依赖插件、市场、自动发现或永久安装。若当前任务不能联网且没有代码，说明可将仓库预先放入私有云环境，或在允许读取 GitHub 的任务中重试。不得绕过网络限制。新任务重新核实代码和项目是否还在。

## 开始前先判断任务能做什么

1. 依据宿主提供的任务信息确定执行位置。手机继续 Mac 会话仍走 Mac 路径。云端仅使用已获准的私有任务。运行位置不明且影响隐私时先确认。不得把明确要求本地、禁止上传的任务移至云端，反之亦然。
2. 电子册直接确认 Python 3.10+、Pillow（建议 11+）、`scripts/selected.py`、`assets/mobile.html` 和 `assets/flipbook.html` 可用。缺依赖时只在允许的环境内补齐。仅对 HEIC 检查解码支持。无需 Node、Apple Vision 或完整版预检。可按下文试做样册。
3. 确认能向用户私下提供成品。仅能在沙盒写文件不等于用户能下载。对首次询问可用性的用户优先用模拟图验证生成及交付，不要求先上传私人照片。模拟图不验证附件读取。收到指定附件后确认脚本能打开实际文件，预览不能替代原文件。若未提供素材且用户准备试传，可先用一两张无隐私风景图。
4. 报告具体缺项和可继续的步骤。已有素材和授权时直接执行，不要求重复试用。云端不能直接扫手机图库或使用 USB。只在当前任务私有目录工作，不建公开网站，不把素材发给其他识图服务，不手动修改插件缓存。

## 手选照片做电子相册

按[附件流程](selected.md)运行。使用已授权的文件和说明组织故事，缺少看图能力时不推断画面。Mac 本地仍遵循 SKILL.md 的不上传约束。默认给手机版 HTML、电脑翻页 HTML 和阅读 PDF。支持改稿另存。印刷、整库精选、视频另走完整版，缺少完整版依赖不影响手选电子册。

## Mac 完整版

Codex 用 `$moments-book`，Claude Code 用 `/moments-book`。用户要求安装时，Codex 放在 `$CODEX_HOME/skills/moments-book`，未设 CODEX_HOME 时放在 `~/.codex/skills/moments-book`。Claude Code 可用 `~/.claude/skills/moments-book` 指向同一套文件。保留原有版本的备份。

由助手设置 `R="$K/scripts/run.sh"`，在 Mac 任务显式使用 `export PHOTOBOOK_RUNTIME=mac`，运行 `sh "$R" doctor`。需要 Python 3.11+、requirements.txt 依赖、Node 18+、Command Line Tools 和中文字体。USB 还需本机可用的 libimobiledevice 和已信任设备。影片另需 FFmpeg，可用 FF 指定。预检不读取用户媒体，也不证明照片或设备可读。

## 编号样册

仅用新建的私有项目路径 W 和四位数字 CODE，用户未指定编号时可用 5826。助手执行并核对 7 张模拟图、1 张重复、6 张入选、含封面封底共 6 页。

- 附件版（云端默认）运行 `python3 "$K/scripts/demo.py" "$W" "$CODE" --attachments`。不经 run.sh。按附件手册检查 W/album/demo 下的三份成品并按需交付。仅证明当前环境的脚本和模板可运行，未确认的下载、真机阅读、云端能力分别说明。
- 完整版（Mac 默认）运行 `sh "$R" demo "$W" "$CODE"`，按需交付手机阅读 HTML、翻页 HTML 和 PDF。已配置的云端完整版按下节设置 R。

## 已配齐完整版的私有云端工作区

只在用户需要完整版且任务实际可用时运行。用下述入口检查相应能力，电子册无需通过该检查。若请求包含照片和视频，分别报告可交付部分，不能静默丢掉视频。

1. 仅用本次明确指定的附件或专属输入目录。不要遍历工作区、历史附件或网盘。输入只读，另建私有输出目录。不可用 USB。云工作区需 Python 3.11+、cloud/requirements.txt、Node 18+ 和中文 TrueType 字体。必要时配置 PHOTOBOOK_FONT 和 PHOTOBOOK_BOLD，按已知时区设置 TZ。视频另需 FFmpeg 和 C 编译器。
2. 设 `R="$K/scripts/mobile.sh"`，运行 `sh "$R" doctor`。沿用[相册手册](run.md)或[影片手册](film.md)，所有步骤都使用同一 R。影片和分镜分别用 `sh "$R" film`、`sh "$R" board`。
3. 这里用 Pillow 和可用的 EXIF、清晰度、近似度线索，默认完整取景。没有 Apple Vision 的语义标签、姿势或场景向量。根据实际可见内容和用户说明编组。时间缺失时不把上传日期当拍摄日期。视频抽帧不能证明语义完整，无法核实剪点时交付校样并标明。
