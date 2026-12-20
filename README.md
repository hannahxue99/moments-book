# 时光成册 · Moments Book

把旅行、毕业典礼或一整年的照片，排成一本能从头翻到尾的书。哪张做封面、哪些照片放在同一页，随时可以用一句话改。还可以把照片和录像剪成一部纪念影片。

**同一个 Skill，两种用法。** 都从 GitHub 获取 [skills/moments-book](skills/moments-book)，无需安装插件。

| 想做什么 | 在哪里做 | 可以拿到什么 |
| --- | --- | --- |
| 整理电脑里的照片，或通过数据线读取 iPhone | Mac 上的 Codex 或 Claude Code | 选片和校样、离线翻页相册、通过印前检查的 PDF，或纪念影片 |
| 手选几张照片做电子册 | 能读取附件、运行 Python 并返回文件的云端 AI 助手（可试用） | 手机版 HTML、电脑翻页 HTML 和阅读 PDF |

**[从 GitHub 下载 ZIP](https://github.com/hannahxue99/moments-book/archive/refs/heads/main.zip)** · [一页介绍 PDF](docs/Moments-Book.pdf) · [更多用法](skills/moments-book/references/examples.md)

## 在 Mac 上开始

把下面这段话发给能联网并访问本机文件的 Codex 或 Claude Code。

> 请从 https://github.com/hannahxue99/moments-book 下载并检查 `skills/moments-book` 整个目录，安装为当前工具的用户级 Skill。已有版本先备份。检查依赖，用编号 5826 的模拟图做一本翻页相册和 PDF，先不读取我的图库。

也可以点上方下载链接或 **Code → Download ZIP**，在 Mac 上解压，用助手打开项目文件夹。需要安装的是 [skills/moments-book](skills/moments-book) 整个目录，保留其中的脚本、模板和参考资料。首次使用请检查[运行环境](skills/moments-book/references/hosts.md)。

安装后，给助手指定一个照片文件夹。使用 Codex 时可以说

> 用 $moments-book 把这个文件夹里的照片做成一本周末小册。先给我看分组，全家福做封面，原片不动。

在 Claude Code 中以 `/moments-book` 开头，后面接同样的要求。整理 iPhone 照片时，请用数据线连接 Mac，解锁并信任这台电脑。

## 在手机或电脑上试做云端相册

云端不限于某一家 AI 助手。选一个能读取项目文件和照片、运行 Python、提供成品下载的私有任务。先发这段话，**不用上传自己的照片**。

> 请从 https://github.com/hannahxue99/moments-book 获取完整的 skills/moments-book 目录，检查后按 SKILL.md 直接使用。用模拟图试做编号 5826 的附件版电子册，给我手机版和 PDF，不读取我的照片。

收到并打开样册后，在同一任务中手选照片，试试这样说。

> 只用我刚附上的照片，做一本《周末去看海》。第一张做封面，日落和合影放在一起。给我手机版和 PDF。

若助手无法打开 GitHub，可在支持的私有工作区预先放好完整的 `skills/moments-book` 目录。云端只能处理你指定的文件，不能直接扫描手机图库。想让照片留在本机，请选 Mac 本地制作。

**验证范围**　电子册脚本已在 Mac 独立运行。各云端平台从上传到下载的完整流程尚未实测。制作影片或印刷稿还需配齐完整版环境。

[云端使用指南](docs/mobile.md) · [支持与反馈](docs/support.md)

## 可以直接这样说

| 想做什么 | 试试这句话 |
| --- | --- |
| 生日相册 | 把刚上传的 12 张照片做成手机相册，吹蜡烛那张做封面。 |
| 周末旅行 | 从这两天的照片里挑 24 张，登顶和日落各占一页。 |
| 家庭年册 | 从已连接的 iPhone 里选出去年拍的照片，按故事做成年册。 |
| 毕业纪念 | 把彩排和正式演出排成左右对页，最后放全班合影。 |
| 摄影作品集 | 选 20 张街拍，按清晨到夜晚排，每页一张，保留原构图。 |
| 团队活动 | 从三个文件夹里选 30 张团建照片，每组都留一张合影。 |
| 婚礼相册 | 把交换戒指的连续动作拼成一页，下一页放双方父母的合影。 |
| 比赛短片 | 用照片和录像剪一部两分钟的短片，保留冲线时的欢呼。 |
| 按页改稿 | 把第 4 页的合影放大，其他选片不变，另存一版。 |
| 印前检查 | 这本相册哪些照片印出来会糊？按页码列出需要补高清图的位置。 |

<details>
<summary>安装与试用</summary>

让有本机文件权限的助手执行下面的请求。

> 把本仓库的 skills/moments-book 整个目录安装为用户级 Skill，备份已有版本。检查依赖，只用模拟图试做一本编号 5826 的样册。

[Mac 完整版](skills/moments-book/SKILL.md)默认安装在 `~/.codex/skills/moments-book`。Claude Code 可让 `~/.claude/skills/moments-book` 指向同一目录。云端任务可直接读取同一目录的 SKILL.md，无需永久安装。

原片只读，改稿另存。离线相册内嵌照片，影片可能包含原声，分享前请确认内容。选片索引含文件名和备选图，留在私有项目中。

[运行环境](skills/moments-book/references/hosts.md) · [选片与排版](skills/moments-book/references/editorial.md) · [影片手册](skills/moments-book/references/film.md) · [附件测试](tests/test_readers.py)

</details>
