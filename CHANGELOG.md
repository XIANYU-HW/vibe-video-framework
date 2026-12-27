# 更新记录 · Changelog

每一版记加了什么、改了什么、为什么。版本号按 [语义化版本](https://semver.org/lang/zh-CN/)：旧片子要改代码才能接着用的改动升第一位，加新本事升中间一位，修毛病和措辞升最后一位。做到一半的片子用的是自己文件夹里那份 `kit/`，这里更新不会影响它。

Each release records what changed and why. A film in progress uses the copy of `kit/` in its own folder, so updates here do not affect it.

## 0.2.0 · 2026-12-27

**新的**

- **节奏可以选。** `film.py` 里写 `pace='快'`、`'适中'`、`'慢'`，或者自己填一秒读几个字；不写就是适中，和上一版一样。`make.py pace` 把整部片子一句一条排开，挑出最紧和最松的几句。来不及读的，从“不通过”改成了提醒。[时间](skills/vibe-video-framework/references/timing.md)那一页多了一张表：看的人说“看不过来”“拖”“一路都在赶”，多半是哪里的事、先动哪几句。
- Windows、Mac 上也能跑了，三种系统每次更新都由 GitHub 自动走一遍。`doctor.py --install` 把压片子的 ffmpeg 一起装好，不用另外去找。
- `make.py cover` 出封面，顺带一张手机上那么小的；`make.py strip 31.4` 把连着的 24 格拼成一张，找突然多了少了的东西。
- `make.py check` 多查两样：字幕里的数字在不在 `facts.md` 里，有没有只坏一格、一闪而过的地方。

**快了**

- 样片正式渲一遍，从 7 分钟降到 5 分钟，画面一样。
- 改一个道具，只重画用到它的镜头；只加注释，什么都不重画；渲到一半停了，再跑就接着画；内存不够的时候少开几个，不会整个停掉。

**修了**

- 人坐下、走起来，腿从大衣和长裙里戳出来；马甲的肩头鼓一块；胖的人肩膀比脖子根还高，手陷进衣服里。
- 大图缩小了贴上去有锯齿；镜头慢慢推的时候，细线一阵清楚一阵糊。
- 名字写错、字幕太长、少装了库，现在说一句哪里不对就停，不再甩一屏英文报错。

做到一半的片子想用新的，把它文件夹里的 `kit/` 和 `make.py` 换成这一版的就行，自己写的四个文件不用动。换了以后整片会重画一次。

*In English: pacing is now an option (fast, medium, slow, or your own numbers) with a line-by-line view; it runs on Windows and macOS as well, and installs its own ffmpeg; the sample film renders in 5 minutes instead of 7, and only the shots you touched are redrawn; legs no longer poke through coats and skirts.*

## 0.1.0 · 2026-12-26

第一版。从一套每天在用的短片工作流里拆出来，重新写成通用的。

- 九步流程和六页做法：讲法、时间、画面、人和手、声音、查片和封面。
- 工具箱 `kit/`：画布和光、分层镜头、逐格后期、字幕、小节表、渲染、自查。
- 人和手：先捏成立体的再画。七种手势加上按东西的样子算出来的握法，胳膊必须接着肩膀；人有大衣、短外套、马甲、长裙四种衣服，能站、坐、走、伸手、拿东西。
- 声音：钢琴、弦乐、钟表声和常用的音效，自动定响度；也能量一首现成曲子的拍子，按小节剪它。
- 样片《有两个中午的一天》，48 秒。
