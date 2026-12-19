# 时光成册 · Moments Book

把照片编成一本离线翻页相册，生成印刷稿，或配上录像剪成短片。

**[从 GitHub 下载 ZIP](https://github.com/hannahxue99/moments-book/archive/refs/heads/main.zip)** · [一页介绍 PDF](docs/Moments-Book.pdf) · [更多用法](skills/moments-book/references/examples.md)

## 在 Mac 上开始

把下面这段话发给能联网并访问本机文件的 Codex 或 Claude Code。

> 请从 https://github.com/hannahxue99/moments-book 下载并检查 `skills/moments-book` 整个目录，安装为当前工具的用户级 Skill。已有版本先备份。检查依赖，用编号 5826 的模拟图做一本翻页相册和 PDF，先不读取我的图库。

也可以点上方下载链接或 **Code → Download ZIP**，在 Mac 上解压，用助手打开项目文件夹。需要安装的是 [skills/moments-book](skills/moments-book) 整个目录，保留其中的脚本、模板和参考资料。首次使用请检查[运行环境](skills/moments-book/references/hosts.md)。

安装后，给助手指定一个照片文件夹。使用 Codex 时可以说

> 用 $moments-book 把这个文件夹里的照片做成一本周末小册。先给我看分组，全家福做封面，原片不动。

在 Claude Code 中以 `/moments-book` 开头，后面接同样的要求。整理 iPhone 照片时，请用数据线连接 Mac，解锁并信任这台电脑。

**手机端**另需有权使用相应的 Codex 插件及支持附件和代码执行的云端任务。仓库包含[手机插件源码](plugin/)，下载代码不会自动开通插件。手机端只处理主动上传的照片，不能直接扫描系统图库。

[手机使用指南](docs/mobile.md) · [支持与反馈](docs/support.md) · [手机插件隐私政策](docs/privacy.md) · [手机插件使用条款](docs/terms.md)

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

[Mac 完整版](skills/moments-book/SKILL.md)默认安装在 `~/.codex/skills/moments-book`。Claude Code 可让 `~/.claude/skills/moments-book` 指向同一目录。[手机插件](plugin/skills/mobile-photobook/SKILL.md)独立安装，无法直接扫描手机图库。

原片只读，改稿另存。离线相册内嵌照片，影片可能包含原声，分享前请确认内容。选片索引含文件名和备选图，留在私有项目中。

[运行环境](skills/moments-book/references/hosts.md) · [选片与排版](skills/moments-book/references/editorial.md) · [影片手册](skills/moments-book/references/film.md) · [附件测试](tests/test_readers.py)

</details>
