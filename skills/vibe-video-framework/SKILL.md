---
name: vibe-video-framework
description: 用代码从头画一部讲故事的短视频（几十秒到几分钟）：定题查证、讲法、按配乐小节排的小节表、故事小样、电影感画面（也能换成用户自己的画风：剪纸、扁平、线稿、像素）、立体算出来的人和手、字幕、自写配乐和音效、渲染、交片检查。不用视频生成模型，也不用素材。用户说“做个视频”“把这个故事/这篇稿子做成短片”“历史、人物、科普、商业故事短片”时用；只要其中一样也用：画人物、手画得不对、节奏太快太慢、字幕停多久、配乐卡点、配音效、查穿帮。Make a cinematic story short entirely from code (Python, Skia, ffmpeg), in our look or in your own art style, including people and hands that hold up. Use when the user asks for a short video, a story short or an explainer without a video model, or for help with hands, people, pacing, subtitles, music or sound effects in one.
license: MIT
compatibility: 能跑 Python 3.10 以上、能读写文件就行，Windows、Mac、Linux 都可以，不需要显卡。第一次装库要联网。看不了图的模型也能用。Needs Python 3.10+, file access, and the network once to install packages.
---

# 用代码画一部短片

你要交的是一部片子：字幕讲故事，画面像电影（用户有自己的画风，就照他的），配乐和动作对在拍子上。画面、曲子、音效都用代码做出来。

**先看样子，再动手。** 打开 `examples/two_noons/sheet.jpg`，那是样片每一镜的前、中、后。你画的每一镜都要能放进这张图里不掉队。`examples/two_noons/README.md` 写着哪一镜示范了什么：要画类似的东西，先去读那一个函数，再写你自己的；拿不准就把它整个拷过来改。

样片里的画面都不算复杂。一个复杂的场面能画到什么程度，看 `examples/night_dock.jpg`：雨夜码头，吊车把最后一只箱子吊上船。同一个场面换成五种画风各是什么样，看 `examples/one_scene.jpg`。

## 先弄清三件事

各家的工具不一样，动手之前先答一遍：

- **能不能打开图片？** 刚才那张 `sheet.jpg` 打不开、只看得到文件名，就换一条路：凡是要看图的地方，都用 `make.py look 镜头名 秒`，它用字和数说哪里亮、每样东西在哪、手和人在哪。做法在 [picture](references/picture.md) 最后一节，好画面的数长什么样在 `examples/two_noons/look.txt`。
- **一条命令能跑多久？** 渲一部片子要好几分钟。跑两三分钟就会被掐断的，渲染加上 `--for 90`：到 90 秒先停，画好的都留着，原样再跑一次就接着画。
- **用户说什么语言？** 就用什么语言回他、写字幕。

“发给用户看”，就是把文件附上；附不了，就把完整的路径给他，请他打开。

## 用谁的画风

用户没说，就用我们的，别停下来问。

| | 什么时候 | 怎么做 |
|---|---|---|
| 我们的：电影光 | 平常都用它 | 画风卡 `style.md` 已经填好，照着画 |
| 用户自己的 | 他想要别的样子：剪纸、水墨、漫画、像素、他自己的一套 | 讲法、配画面、节奏、手和人、声音照样用，只换那层皮：把 `style.md` 换成他的，先画一张样张，他点头再往下。做法在 [style](references/style.md) |

## 开工

```bash
python3 <这个技能的目录>/scripts/doctor.py              # 查环境。缺库就在后面加 --install，一次装齐
python3 <这个技能的目录>/scripts/new_film.py 我的片子     # 建片子文件夹。竖屏加 --portrait
cd 我的片子
python3 make.py                                        # 列出所有命令
```

这个技能的目录，就是你现在读的这个文件所在的文件夹。Windows 上没有 `python3` 这个命令，下面的都写成 `py`。

你要写的是四个文件：`facts.md` 出处、`film.py` 小节表、`shots.py` 镜头、`score.py` 声音。`style.md` 是画风卡，画每一镜都照它。`kit/` 是工具箱，拷给这部片子自己用的，不够用就直接改。里面有什么跑 `make.py kit`，一样东西怎么写跑 `make.py kit Hand`，别猜参数。

## 一步一步

隔了几天、换了一次对话，先跑 `make.py next`：它看文件夹里有什么，说做到哪了、下一步做什么。用户定下来的事，记进片子里的 `AGENTS.md`，下次不用重新问。

| | 做什么 | 命令 | 读哪页 |
|---|---|---|---|
| 1 | 定题、查证。每个数字、年份、原话都找到出处，记进 `facts.md` | | [story](references/story.md) |
| 2 | 讲法：用五六句话把故事讲给用户听。**用户点头再往下** | | [story](references/story.md) |
| 3 | 定曲子的速度，挑一档快慢（`pace`：快、适中、慢，或者自己填数），一句一行排进 `film.py`，改到每一句都来得及读。用户给了曲子，先量它的拍子 | `make.py song 曲子.mp3`、`make.py time` | [timing](references/timing.md) |
| 4 | 故事小样：还没有画面，先看话和节奏。**发给用户看，问一句快慢合不合适**，这一步改最便宜 | `make.py board`、`make.py pace` | [timing](references/timing.md) |
| 5 | 定样子：先画三镜，最要紧的一镜（只有这个故事里才有的那一刻，画复杂一点）、有人有手的一镜、最安静的一镜。**发三张大图**。是用户自己的画风，就先只画最要紧的那一张，他点头再画别的 | `make.py still 名字 秒`，看不了图加跑 `make.py look 名字 秒` | [picture](references/picture.md)、[people-and-hands](references/people-and-hands.md)、[style](references/style.md) |
| 6 | 一镜一镜画完。每画完三四镜就拼起来看，再看动的 | `make.py sheet`、`make.py clip 名字` | 同上 |
| 7 | 曲子和音效 | `make.py sound` | [sound](references/sound.md) |
| 8 | 粗剪，半尺寸，快。**发给用户看** | `make.py all --half` | |
| 9 | 精剪、查穿帮、封面、交片 | `make.py all`、`make.py check`、`make.py strip 秒`、`make.py cover` | [finish](references/finish.md) |

用户说“直接做完”，就不用停下来等，但第 4、5 步自己照样要看。每页只在做到那一步的时候读。

## 画面的底子

- 一幅画只讲一件正在发生的事，第一眼只落在一样东西上。我们的画风靠灯做到：只有一盏，照不到的地方黑下去。
- 最要紧的两三镜画复杂一点。复杂不是东西多，是画面里每一样都跟那件事有关，见 [picture](references/picture.md) 的“把一镜画复杂”。
- 人和手不要直接画。用 `Person` 和 `Hand`，它们先捏成立体的，再按镜头的角度画，手心手背、谁挡住谁都是算出来的。
- 纵深靠层：远的虚、淡、走得慢，近的虚、黑、走得快，中间那层最清楚。
- 镜头一直在很慢地推，一秒百分之一左右。大的推拉一部片子两三次就够。
- 字幕在底下，眼睛在字和画面之间来回跑会累，所以画面的重点放在中间、中下。
- 一处动作，一处声音，都落在拍子上。

## 你容易犯的

这些是拿 Claude 做片子的时候一条条攒下来的。换了别的模型，毛病可能不全一样，画完一镜照样对着看一遍。第 5、8、9 条说的是我们的画风，用户有自己的，就照他的卡查有没有画跑：

1. **从头到尾贴着人。** 讲一个人，也要有他的地方、他做的东西、当时发生的事。三镜里最多一镜是人的近景；他每次出来都在做一件事，不是光站着。`make.py time` 会数，怎么换见 `references/story.md` 的“同一段话，两种配法”。用户就想一直看人，照他的。
2. **每一镜都很简单。** 一个地方、一个人、一样东西，放在谁的故事里都行。最要紧的那两三镜，要画出事情正在发生，谁都跟它有关。
3. **手从画面边上凭空伸出来。** 先答清楚是谁的手、肩膀在哪。答不上来，这一镜就别画手。
4. **东西凭空出现或消失。** 每样会动的东西都要有来路和去处。
5. **退回卡通、海报。** 粗描边、大色块、几何拼出来的人和楼都不要。面是干净的渐变，形状靠光分出来。
6. **每个人一张脸、一个表情。** 一人一副 `head` 参数；旁人只留剪影，不画五官。
7. **同一样东西铺满画面。** 一百扇窗、一地石头，要让一处清楚、别处虚掉暗掉。
8. **死黑、宝蓝、发紫。** 底边要看得见一点东西；大片的蓝往青灰里收；暗部用暖的深棕或石板蓝。
9. **亮边太多太细。** 一样东西只在迎光那边有一道，太密就像塑料。
10. **越改越乱。** 画面不对的时候，先回样片里找一镜类似的，看它怎么画。别往自己身上一条条加规矩，规矩越多画得越差。

## 只要其中一样

| 要什么 | 去哪 |
|---|---|
| 人、手 | [people-and-hands](references/people-and-hands.md)，工具是 `kit/figure.py`、`kit/hand.py` |
| 节奏、字幕 | [timing](references/timing.md)，`make.py pace`，`kit/film.py`、`kit/text.py` |
| 配乐、音效 | [sound](references/sound.md)，`kit/sound.py` |
| 光和后期 | [picture](references/picture.md)，`kit/light.py`、`kit/post.py` |
| 换成自己的画风 | [style](references/style.md)，`kit/skin.py`，例子是 `examples/one_scene.py` |
| 查片 | [finish](references/finish.md)，`kit/check.py` |

## 守住的

- 查不到出处的事不写进片子；是示意的地方，在 `facts.md` 里写明是示意。
- 不画真人的照片级肖像，不学真人的声音，不用没有授权的曲子、图片和片段。要画真实人物，先征得用户同意，画成插画，并且对得上史料。
- 你多半听不见声音，也看不见连续的运动。声音靠量，运动靠一格一格看，最后都要请用户从头看一遍。
