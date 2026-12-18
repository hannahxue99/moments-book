# 影片执行手册

与[影片编辑和复核](film.md)配合使用。按[运行环境](hosts.md)确定 R。Mac 用 run.sh，已配齐完整版的私有云端用 mobile.sh。需要 FFmpeg 的 libx264 和 AAC，HDR 另需 zscale、tonemap。Mac 需宋体和 Baskerville。助手在与源库分开的私有目录设置 `umask 077`。PLAN 指向入选照片的 plan.json，GROUP_ID 为分镜中的实际组号。

## 视频盘点

只运行符合来源的一条 scan。日期为 YYYY-MM-DD。无视频时直接准备下文的空清单，跳过 scan 和 cards。

```sh
sh "$R" film scan videos.json --source "$VIDEO_DIR" --start "$FROM" --end "$TO"

# 或只在 Mac 直连时使用下一条
sh "$R" film scan videos.json --phone --start "$FROM" --end "$TO"
```

- scan 只盘点视频，首尾日均含。目录用容器日期转本地时区，失败用修改日期。手机走只读 USB DCIM，按文件修改日期初筛，可能包括实况配套短片，日期不等于实际拍摄时间。盘点时明确限制，边界疑点按授权另查。手机需 libimobiledevice。仅在已授权时读指定设备，不自动改用其他来源。
- cards 生成 review/cards.json，按相对日期、匿名编号、帧序、内容词、人数供会话分析。手机只取设备已有缩略图，目录视频尝试取 14%、51%、82% 位置。失败见 failed，零帧时检查权限并重试。不要直接打印 videos.json。需进一步分析手机候选时可用 sources.resolve 在私有临时目录逐项只读取得，另抽多帧，保留对应编号。导出依赖手机时等读取结束再提示拔线。

## 分镜、审核和输出

根据下方格式分步执行。cards 后建立故事方案，先检查再做分镜。按需制作样片，核对后再出全片。

```sh
sh "$R" film cards videos.json review
sh "$R" film audit videos.json "$PLAN" story.json
sh "$R" board videos.json "$PLAN" story.json board-01
sh "$R" board videos.json "$PLAN" story.json sample-01 --groups "$GROUP_ID" --images images.json
sh "$R" film make videos.json "$PLAN" story.json images.json version-01
```

- board.py 会先检查完整方案。省略 --groups 时创建本机故事大纲与分镜 HTML 和 board.json，含匿名编号。提供 --groups 后按完整方案中的顺序制作连续组的样片，组号可填多个，输出目录须为新目录。自定义配乐沿用所选时间区间的设置，重新生成的音乐不保证逐样本相同。检查脚本不会自动决定主题或判断同屏语义。
- images.json 为照片 ID 到已校正本机高清 JPG 绝对路径的对象。没有现成缓存时，参考 press.prepare 在本次私有项目中只导出入片照片。无照片时用空映射和 chosen 为空的方案。无视频时使用含 phone 为 false、assets 为空对象的清单。
- story.json 由会话根据本次素材编写。分组必须涵盖全部 chosen 和全部视频候选，每个编号恰好一组。why 写依据。整组不入片时加非空 skip 理由。标题接续相同的镜头合为一章。示意如下。

```json
{
  "continuity": true,
  "groups": [
    {"id":"a","photos":["p1"],"why":"出发前的合影"},
    {"id":"b","videos":["v00001"],"why":"只有视频记录了开场"},
    {"id":"c","photos":["p2"],"videos":["v00002"],"why":"同一场地和连续动作"}
  ],
  "shots": [
    {"group":"a","title":"出发","photos":["p1"],"duration":4,"kind":"opening","text":"出发","fade":0.6},
    {"group":"b","title":"开场","sideFallbackWhy":"保留完整舞台与报幕动作，已核对背景","clip":"v00001","at":1,"duration":5,"sound":0.85,"cutWhy":"从报幕开始到掌声结束，前后均为静场"},
    {"group":"c","title":"抵达","photos":["p2"],"clip":"v00002","duration":4,"whole":true,"pairWhy":"同一终点拱门，同一次冲线的两个视角"}
  ]
}
```

## 镜头参数

- 每镜至少 1 秒，时长落在 24 帧边界。新项目用 continuity 开启片段检查。
- 取原片全长时设 whole 为 true、at 为 0，duration 按原时长向上取整到 1/24 秒。节选时用 cutWhy 写明起止的内容依据。
- 同屏必须用 pairWhy 记同场景证据，程序只查字段，画面仍需核实。照片镜头 1 至 3 张，以高 1080 像素折算，宽不超过 800 的竖视频可配一至两张照片，单独竖片的 chapter 限宽 1000。sideFrames 要求宽小于 1080，两个取帧时刻相差至少 0.3 秒。横视频单独放。
- 每个原视频只归组一次。shots 可重复引用原视频 ID，各段分别填 at、duration 和 cutWhy，时间区间不能重叠。可在 story.json 顶层填 protected，例如 `"protected":{"v00001":[[2,6],[10,15]]}` 表示应完整保留或整体略过的两组语句、动作或问答区间，单位为原片秒数。audit 会拒绝落在区间内部的剪点。区间由本机分析和编辑判断提供，检查脚本本身无法理解对话。
- 全宽超出 16:9 的画幅先按比例加边。照片开场和结尾用 opening、closing，单张照片或单条竖视频用 chapter，底部短标题用 tag。检查文字与人物遮挡。
- sound 为 0 到 1，0 关闭原声，正值控制原声音量并完全让出额外配乐。配乐由 score.py 本机合成。可加 music 数组，每段为 [起秒,止秒,移调半音,风格编号]，风格 0 至 3，未覆盖段只保留现场声。
- make 在新目录输出 1920×1080、24 fps、H.264/AAC 的影片.mp4，并做全片解码。中间解码缓存可能较大，完成后仅清理本次创建的原始帧和 PCM。改稿用新版本目录。分组、选段和取舍由会话完成，audit 检查覆盖与归属，不负责自动判断两个事件是否相同。
