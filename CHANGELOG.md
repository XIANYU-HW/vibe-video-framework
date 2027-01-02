# 更新记录 · Changelog

每一版记加了什么、改了什么、为什么。版本号按 [语义化版本](https://semver.org/lang/zh-CN/)：旧片子要改代码才能接着用的改动升第一位，加新本事升中间一位，修毛病和措辞升最后一位。做到一半的片子用的是自己文件夹里那份 `kit/`，这里更新不会影响它。

Each release records what changed and why. A film in progress uses the copy of `kit/` in its own folder, so updates here do not affect it.

## 0.5.0 · 2027-01-02

**说一句话，直接做到成片**

- 有人反映：装上以后什么都不交代，直接让 AI 做，出来的片子很平。照着试了一遍，是真的：一样东西摆在黑底上，几乎不动。例子太简单，它就照着简单的做；中间一步一步停下来等人点头，没人管的时候就草草收场；也没有东西告诉它哪一镜不够好。
- 现在一句话做到成片，中间不停。想一步一步看，跟它说一声。

**搭景件 `kit/scene.py`**

- 有纵深的街和屋子、一座城、一群人、台下的后脑勺、排到天边的一大片、满天飞的纸和雪、屏幕、灯牌、滚动的数、走势线。几行搭出一个大场面，镜头能往里走、往上升。群众能挑年代：一百年前、今天、十七世纪、乡下。
- 新的一页 `references/ideas.md`：二十种把一句话变成画面的办法。
- 新样片 `examples/keyboard/`：《没人选过的键盘》，56 秒，十七镜全是这么搭的。

**自己挑**

- `make.py sheet` 拼总览的时候，一镜一镜量动了多少、空不空、和别的像不像，点名最弱的几镜，没过关就先重画。单看结果跑 `make.py level`。
- 半尺寸的粗剪也能直接 `make.py check`。

**人**

- 头小了一圈，脖子、肩膀、手的比例照真人来，不再是大头小手；胳膊从胸口穿过去、够不着，会直接说是哪一镜。群众举手是张开的手，不再是一个小肉球。

**曲子**

- `kit/tune.py`：没有曲子的时候，照小节表给这部片子编一支，四种情绪，高潮对准最要紧的那一镜。

**修毛病**

- 颜色写成 `#rrggbbaa`，后两位的透明度以前会被悄悄丢掉，现在认了。

旧片子换上新的 `kit/`，里头的人会变样（头小了，手大了），别的不变。

*In English: one sentence now goes straight through to a finished film. New set pieces in `kit/scene.py` (rooms and streets with depth, cities, crowds in four periods, audiences, fields, flying paper, screens and signs) build a big scene in a few lines, a new page lists twenty ways to turn a line into a picture, and a new sample film shows them at work. `make.py sheet` now measures every shot and sends the weakest back to be redrawn. People have real proportions, raised hands are open hands, and `kit/tune.py` composes a track whose climax lands on the shot you choose. People in older films will look different if you swap in the new `kit/`.*

## 0.4.1 · 2026-12-29

- 在不是中文的 Windows 上，直接跑 `examples/` 里的例子，图画好了、印文件名的时候会停下报错。现在自己写的脚本只要用了 `kit`，印中文都不会停。

## 0.4.0 · 2026-12-29

**教怎么把一镜画复杂**

- 样片里的画面都不算复杂，照着学的模型，画出来就容易每一镜都是一个地方、一个人、一样东西。`references/picture.md` 加了“把一镜画复杂”：从一句话想到一个场面，一共九步，外加五个别的故事照样怎么拆。
- 新例子 `examples/night_dock.py`：雨夜码头，吊车把最后一只箱子吊上船，五个人各在各的位置，全场一盏灯。画出来的样子在 `night_dock.jpg`。
- `make.py next` 叫你先画的三镜，头一镜从“最难的”改成“最要紧的，画复杂一点”。

**换成你自己的画风，也照样能用**

- 讲法、配画面、节奏、手和人、声音这些做法，跟画风没关系。原来我们的画风写死在工具箱里，现在拆开了：`Film(…, skin=Skin(…))` 一处写好字的颜色、过不过后期、一秒换几张画，字幕、片名、金句、封面都跟着变。不写就和以前一样。
- 人和手能画成平涂、描线、剪影，还是立体算出来的，手心手背照样不会错。
- 新的一页 `references/style.md` 教怎么换，片子文件夹里多一张画风卡 `style.md`，先填卡、画一张样张，点头了再往下。
- 新例子 `examples/one_scene.py`：同一个场面，画成电影光、剪纸、扁平、线稿、像素。
- `make.py look`、`check` 认得出用的是自己的画风，不再拿我们的标准挑它，比如“底下死黑”“大块平色”。

做到一半的片子想用新的，把它文件夹里的 `kit/` 换成这一版的就行。画面不会变，但是会整部重渲一遍。

*In English: a new guide section and example show how to turn one line into a complex scene, and your own art style now works with everything else in the kit. `Skin(…)` sets the subtitle colours, grading and frame hold in one place, people and hands can be drawn flat, outlined or as silhouettes, and `examples/one_scene.py` draws the same scene in five styles. Without `skin=`, pictures are the same as before.*

## 0.3.1 · 2026-12-29

**修一个毛病：讲一个人的片子，做出来从头到尾都是他站着**

- 以前只在说明里写了一句“别全程贴着人”，工具从来不数，有的模型读过就忘。现在 `make.py time`、`sheet`、`check` 会数：多少句从“他”说起、多少个镜头画的是人、有没有连着四镜都是人，太多就提一句。只是提醒，不拦；就想一直拍人的，不用管。
- `references/story.md` 加了一张对照表“同一段话，两种配法”：六句话，照着句子画会成什么样，换成什么更好。

做到一半的片子想用新的，把它文件夹里的 `kit/` 换成这一版的就行，画好的不用重画。

*In English: `time`, `sheet` and `check` now point out a film that shows the same person standing in every shot, and the story guide shows six lines each staged two ways. It is a reminder, never a block.*

## 0.3.0 · 2026-12-27

**别家的 AI 也能用了**

- **一条命令装上**：`npx skills add XIANYU-HW/vibe-video-framework -g`。Codex、Gemini CLI、OpenCode、Kimi Code、Qwen Code、Cursor、Trae、CodeBuddy、通义灵码都能装，[装到哪、试过没有](README.zh-CN.md#安装)列了一张表。说明里原来只对 Claude 说的话，都改成了谁都能照着做。从头到尾做过一部片子的目前还只有 Claude，别的模型画成什么样，还要靠你试。
- **看不了图的模型，也能查自己画的。** `make.py look 镜头名 秒` 把一格画面说成字和数：哪里最亮，每样东西在哪、露出来几成，什么在动，看见的是手心还是手背，胳膊从哪边来。东西被挡住了、画到画面外面了、字压在亮处、大块平色，它直接说。手和人的两张对照图也用字写了一遍。
- **命令跑久了会被掐断的工具，也能把片子渲完。** `make.py all --for 90` 到 90 秒先停，原样再跑一次就接着画。`make.py sheet` 也能接着画，没改过的镜头不重画；`make.py check` 少花三分之一的时间，查出来的东西一样。
- **随时能问做到哪了。** `make.py next` 看文件夹里有什么，说下一步做什么、跑哪条命令、读哪一页。
- **片子文件夹自己带着说明和样片。** 里面有 `guide/` 和 `AGENTS.md`（Gemini CLI 只认 `GEMINI.md`，也放了，指到同一份），中途换一个 AI，打开这个文件夹就能接着做；用户定过的事记在里面，不用重新问。
- **工具箱不用从头读。** `make.py kit` 列出里面有什么，`make.py kit Hand` 说一样东西怎么写。参数写错了，报错只说是哪一行，后面跟着对的写法。

**别的**

- 系统不让直接装库的电脑（Mac 上 Homebrew 的 Python、新一点的 Ubuntu），`doctor.py --install` 会在用户文件夹里单独建一个 `film-env` 装进去，`make.py` 自己会去用它，不用另外敲命令。
- `make.py` 从哪个文件夹跑都行。
- `make.py all` 一开头就说大约要几分钟。

做到一半的片子想用新的，把它文件夹里的 `kit/` 和 `make.py` 换成这一版的就行。从 0.2.0 换过来，画好的不用重画。

*In English: installs into Codex, Gemini CLI, OpenCode, Kimi Code, Qwen Code, Cursor, Trae, CodeBuddy and Lingma with one command; `look` describes a frame in words and numbers for models that cannot see images; long renders can be done in several short runs; `next` says how far a film has come and what to do; every film folder carries its own guide, so another agent can take over; `kit` lists the toolbox, and a wrong argument now gets the right signature in the error.*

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
