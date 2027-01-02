# vibe-video-framework

[English](README.md) · 中文

一个 Agent Skill：让 AI 用代码从头画出一部讲故事的短片。**说一句“做个讲某某的视频”就行**，它自己查资料、写词、画画面、编曲、挑毛病，一口气做到成片。不用视频生成模型，也不用任何素材：画面、人、手、字幕、配乐、音效，全是 Python 一格一格算出来的。

Claude Code、Codex、Gemini CLI、OpenCode、Cursor、Trae、CodeBuddy、通义灵码、Qwen Code、Kimi Code 都能装，[一条命令](#安装)。样片是用 **Claude Opus 5.6** 做的，换别的模型之前先看[用哪个模型](#用哪个模型)。

![样片预览](docs/preview.gif)

上面是自带的样片《没人选过的键盘》，56 秒，讲键盘上的字母为什么是这么排的。[看整片（720p，有声音）](docs/keyboard.mp4)，源码全在 [`examples/keyboard/`](skills/vibe-video-framework/examples/keyboard/)：十七镜，一镜二三十行。

![每一句的画面和封面](docs/shots.jpg)

## 里面有什么

| | |
|---|---|
| [`SKILL.md`](skills/vibe-video-framework/SKILL.md) | 从一句话到交片一步一步怎么走，每一步用哪条命令、读哪一页；直出的片子为什么难看，是哪四样没做到 |
| [`references/`](skills/vibe-video-framework/references/) | 八页做法：[讲法](skills/vibe-video-framework/references/story.md)、[想画面](skills/vibe-video-framework/references/ideas.md)、[时间](skills/vibe-video-framework/references/timing.md)、[画面](skills/vibe-video-framework/references/picture.md)、[人和手](skills/vibe-video-framework/references/people-and-hands.md)、[换成你的画风](skills/vibe-video-framework/references/style.md)、[声音](skills/vibe-video-framework/references/sound.md)、[查片和封面](skills/vibe-video-framework/references/finish.md)。做到哪步读哪页 |
| `kit/` | 工具箱，五千多行：搭大场面的景件（街、城、人群、台下、满天飞的纸）、画布和光、逐格的后期、立体的人和手、字幕、小节表、自动编曲和音效、渲染；拼出总览会点名最弱的几镜，交片前再查一遍穿帮 |
| `examples/` | `keyboard/` 是上面那部片子，教怎么拿景件搭大场面；`two_noons/` 是另一部，48 秒，讲美国铁路统一对表，教细的：手、钟表、报纸；[`night_dock.py`](skills/vibe-video-framework/examples/night_dock.py) 是一个复杂的场面；[`one_scene.py`](skills/vibe-video-framework/examples/one_scene.py) 是同一个场面的五种画风 |
| `template/`、`scripts/` | 空片子的样子；查环境、建新片子的两个小脚本 |

## 一句话能做到什么样

我们找了一个没见过这套东西的 AI，只给它一句“做一个讲郁金香泡沫的视频”，中间什么都不管。0.4.1 的时候，它交出来的片子画面平，几乎不动，一样东西摆在黑底上。原因在说明里：例子简单，它就照着简单的做；也没有东西告诉它哪一镜不够好。0.5.0 改的就是这个：

- **先想再画。** 每一句先写清楚画什么、凭什么只有这个故事有、什么在动。[想画面](skills/vibe-video-framework/references/ideas.md)那一页列了二十种变法。
- **不从白纸画起。** 有纵深的屋子和街、一座城、一群人、排到天边的一大片，都有现成的景件，几行搭出来，它只画这个故事才有的那一样。
- **做完自己挑。** `make.py sheet` 一镜一镜量动了多少、空不空，点名最弱的几镜，没过关就先重画。

同一句话再跑一次，一镜里在动的画面从 2.5% 涨到 8.7%，镜头从 15 个变成 20 个。

## 换成你自己的画风

不用跟着我们的样子走。一句话怎么讲、配什么画面、眼睛先看哪、东西怎么动、手从哪来，换什么画风都一样；换掉的只是最外面那层。下面是同一句话、同一个场面，先用灰块摆好位置，再画成五种样子：

![同一个场面的五种画风](skills/vibe-video-framework/examples/one_scene.jpg)

对它说“我想要剪纸那种的”“照我这张图的画风来”就行。它会填一张画风卡，先画一张样张，再照着往下画；想先看样张再点头，跟它说一声。字幕的颜色、一秒换几张画，都跟着变。做法在[换成你的画风](skills/vibe-video-framework/references/style.md)那一页。

## 人和手是怎么画对的

模型直接画手，最容易错：手心手背反了、拇指长错边、手从画面边上凭空伸出来。这里换了个办法，**人和手都不直接画**。先用骨架和粗细捏成立体的，摆好姿势，再按镜头的角度去看。手心手背、谁挡住谁、哪边亮哪边暗，都是算出来的，不靠模型记住。

- 画一只手必须写明肩膀在哪，胳膊自己连过去，写不出来就画不了；
- 手腕折得太过、胳膊够不着、胳膊肘拐到背后，会当场提醒，并且告诉你该往哪边改；
- 手里的东西夹在手的前半和后半中间，看着是拿住了，不是贴上去的。

![手](skills/vibe-video-framework/references/images/hands.jpg)

![人](skills/vibe-video-framework/references/images/people.jpg)

人给的是一套通用的小人，换脸型、发型、衣服、帽子都是改参数。你自己片子里的主角，照 [人和手](skills/vibe-video-framework/references/people-and-hands.md) 那一页去捏。

## 节奏自己定

快慢没有标准答案，所以是一个选项。`film.py` 里写 `pace='快'`、`'适中'` 或者 `'慢'`，也可以自己填一秒读几个字，工具就照着量每一句够不够看。`make.py pace` 把整部片子一句一条排开，最紧的、最松的各挑三句：

```
  6 ~  4.0 秒 ██████████████░░░░░░  纽约正午，华盛顿才十一点四十八
  7 ~  3.0 秒 ████████████░░░  光是匹兹堡，就走着六种时间
  8    4.0 秒 ████████████░░░░░░░░  1883 年，铁路公司决定一起对表
```

█ 是看明白、读完要花的，░ 是余下的，`~` 是画面里另外还有东西要看。它只提醒，不拦着。看的人说“看不过来”“拖”“一路都在赶”，多半是哪里的事、先动哪几句，[时间](skills/vibe-video-framework/references/timing.md)那一页有一张表。

## 安装

电脑上有 [Node.js](https://nodejs.org) 的话，一条命令：

```bash
npx skills add XIANYU-HW/vibe-video-framework -g
```

它会问装给哪几个工具，选你在用的。装好以后对你的 AI 说一句“用 vibe-video-framework，先查一下环境”，要用的库和压片子的 ffmpeg 它会一起装上。以后更新跑 `npx skills update -g`。

| 工具 | 装到哪 | 试过没有 |
|---|---|---|
| Claude Code | `~/.claude/skills/` | 样片就是用它做的 |
| Codex、Gemini CLI、OpenCode | `~/.agents/skills/` | 装进去，它们认得出来 |
| Kimi Code、Qwen Code | `~/.agents/skills/` | 它们的代码里读的就是这个文件夹，没登录进去看过 |
| Cursor、GitHub Copilot | `~/.agents/skills/` | 照文档放的，没打开看过 |
| Trae | `~/.trae/skills/`，国内版 `~/.trae-cn/skills/` | 照文档放的，没打开看过 |
| CodeBuddy | `~/.codebuddy/skills/` | 照文档放的，没打开看过 |
| 通义灵码 | `~/.lingma/skills/` | 照文档放的，没打开看过 |

- **没有 Node.js**：把这个仓库下载下来，将里面的 `skills/vibe-video-framework` 整个文件夹拷进上面那一列。只想在一个项目里用，就拷进项目里的 `.agents/skills/`（Claude Code 是 `.claude/skills/`）。
- **Gemini CLI** 自己也能装：`gemini skills install https://github.com/XIANYU-HW/vibe-video-framework --path skills`
- **Claude Code** 还能当插件装，见[下面](#作为插件安装)。
- **不想装**：下载这个仓库，用你的 AI 打开这个文件夹，直接说要做什么片子。[`AGENTS.md`](AGENTS.md) 会告诉它怎么走。
- **有的电脑不让直接装库**（Mac 上 Homebrew 的 Python、新一点的 Ubuntu）：它会在你的用户文件夹里单独建一个 `film-env`，库都装在那里，不碰别的软件。不要了，删掉那个文件夹就行。

Windows、Mac、Linux 都能跑，不需要显卡。要有 Python 3.10 以上，和一套中文黑体、宋体。系统自带的字体也能用，片子要拿去赚钱的话，最好换成思源黑体、思源宋体，免费、能商用。

## 用哪个模型

- **要能在你电脑上跑代码、存文件。** 只能聊天的网页版用不了。
- **思考强度开高。** 样片用的是 Claude Opus 5.6，强度 high。
- **最好能看图。** 看不了图的模型也能做：工具箱会把画面量成字和数说给它听，哪里太暗、什么被挡住、看见的是手心还是手背，都说得出来。可是好不好看它不知道，每画几镜，你替它看一眼。
- **别的模型画成什么样，还要靠你试。** 装进各家工具、看不了图怎么办、命令跑久了被掐断怎么办，这些都备好了；从头到尾做过一部片子的，目前只有 Claude。

整部片子要渲好几分钟，有的工具一条命令跑两分钟就会掐断，它会分几次画完。看见它一遍遍跑同一条命令，是正常的。

## 怎么用

装好以后直接说：

- “做一条一分钟的短片，讲讲键盘为什么是这么排的”
- “这是我的文稿，做成短片，配乐用这首曲子”
- “先出一个故事小样，我看看节奏”
- “画风照我这张图来，剪纸那种的”
- “这条看着有点赶，帮我看看是哪几句，别整条都放慢”
- “画一个人坐在桌边写信，手要对”
- “这条片子里的手看着怪，帮我查查是哪里不对”

它没想到用这个技能的时候，就点名：Claude Code 里打 `/vibe-video-framework`，Codex 里打 `$vibe-video-framework`，别的说“用 vibe-video-framework 这个技能”。

它会一口气做到成片再给你看。想先听它讲一遍故事、看看小样和大图再画，就说“一步一步来，先给我看”，在那几步改，比画完了再改便宜得多。

片子文件夹自己带着说明和样片。隔了几天，或者中途想换一个 AI，让它打开那个文件夹接着做就行：`make.py next` 看得出做到哪了，你定过的事记在里面的 `AGENTS.md`。

想先看看它能做到什么样，对它说“把 vibe-video-framework 的样片渲一遍给我看”，或者自己跑：

```bash
python3 技能装到的地方/vibe-video-framework/scripts/new_film.py 试试 --example      # Windows 上 python3 写成 py
cd 试试
python3 make.py all
```

4 个核、没有显卡，56 秒的正式画质大约渲 7 分钟。

## 作为插件安装

在 Claude Code 里，这个仓库本身也是一个插件市场，更新只要一条命令：

```
/plugin marketplace add XIANYU-HW/vibe-video-framework
/plugin install vibe-video-framework@vibe-video-framework
```

## 适用范围和局限

- 默认出来的是有电影感的插画，不是写实照片。想要别的样子，换成你自己的画风；自带的例子是上面那五种，别的画风能画成什么样，还要靠你试。
- 人能站、坐、走、伸手、拿东西、低头转头。跑、跳、打架、两个人拉扯还不会。脸是通用的，要像某个真人，得对着照片一点点调。
- 默认横屏 1920×1080、30 帧；竖屏也能做，建片子的时候加 `--portrait`。
- 一句字幕停多久，按中文的阅读速度算，快慢可以选；英文按两个字母算一个字，别的语言自己填一秒读几个字。
- 自己合成的配乐是钢琴、弦乐和钟表声，垫得住，比不上一首好曲子。用现成的曲子，请先确认你有权用。
- AI 多半听不到声音，也看不到连续的运动。工具能量的都量了，最后还是要你自己从头看一遍。
- 同一句话，不同的模型、不同的运气，出来的会有好有坏。哪一镜不满意，直接说，它只重画那一镜。

## 观感

这一套管的是怎么做出来。做出来以后，观众跟不跟得上、看得累不累，用另一套：[vibe-video-watchability](https://github.com/XIANYU-HW/vibe-video-watchability)。

## 关于作者

作者：[废纸收藏家](https://github.com/XIANYU-HW)。我用 AI 做讲故事的短视频，差不多一天一条。这是从那套工作流里拆出来、重新写成通用的一份，给别人用。改了什么见[更新记录](CHANGELOG.md)。

采用 MIT 许可。
