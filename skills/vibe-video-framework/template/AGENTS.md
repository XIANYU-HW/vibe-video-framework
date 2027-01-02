# 这个文件夹是一部用代码画的短片

接着做之前，先跑这一句。它看得出做到哪了，会说下一步做什么、跑哪条命令、读哪一页：

    python3 make.py next

Windows 上 `python3` 写成 `py`。

- 完整的做法在 `guide/SKILL.md`，先读它。里头“开工”那一段不用管，片子已经建好了。
- 画每一镜都照画风卡 `style.md`。现在填的是我们的；用户有自己的画风，就换成他的，做法在 `guide/references/style.md`。
- 一路做到成片，中间不用停下来等用户点头；他没说的都用默认。
- 每句字幕先想一个只属于这个故事的画面，做法在 `guide/references/ideas.md`。画一镜之前，先在 `guide/examples/keyboard/README.md` 里找一镜最像的，读它的函数，再写自己的。
- 地方、人群、天、满天飞的，用搭景件拼：`make.py kit scene`。
- 交片之前 `make.py sheet` 要说“够看”。没说，就照它点名的几镜重画。
- 要写的是四个文件：`facts.md` 出处、`film.py` 小节表、`shots.py` 镜头、`score.py` 声音。`kit/` 是工具箱，不够用可以改；里面有什么跑 `make.py kit`，一样东西怎么写跑 `make.py kit Hand`，别猜参数。`guide/` 只读。`out/` 里的都能重新做出来。
- 说少装了库，跑 `python3 guide/scripts/doctor.py --install`。
- 一条命令跑几分钟就会被掐断的话，渲染加上 `--for 90`：到点先停，原样再跑一次就接着画。
- 打不开图片的话，用 `python3 make.py look 镜头名` 看画面，它用字和数说哪里亮、每样东西在哪、手和人在哪。

## 定过的事

用户定下来一件，就在这里记一行：哪天、定了什么。换一次对话、换一个 AI，都接着它来，别重新问。

- （还没有）
