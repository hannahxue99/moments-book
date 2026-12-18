# 时光成册 · Moments Book

把照片编成一本离线翻页相册，生成印刷稿，或配上录像剪成短片。

[一页介绍 PDF](docs/Moments-Book.pdf) · [更多用法](skills/moments-book/references/examples.md)

**手机**里打开 Codex，在支持附件和代码执行的私有云端任务中选用「时光成册」。只处理你主动上传的照片，可生成手机版、电脑翻页版和阅读版 PDF。

**Mac** 上用 Codex 的 `$moments-book` 或 Claude Code 的 `/moments-book`。指定文件夹或连接已解锁、受信任的 iPhone，在本机选片、排版、检查印刷清晰度或剪片。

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
