# vibe-video-framework

English · [中文说明](README.zh-CN.md)

An Agent Skill that lets an AI coding agent make a story short entirely from code. **One sentence is enough:** say "make a video about …" and it researches, writes, draws, scores and checks the film on its own until it is done. No video model and no stock footage: the pictures, people, hands, subtitles, music and sound effects are all computed in Python, frame by frame.

It installs into Claude Code, Codex, Gemini CLI, OpenCode, Cursor, Trae, CodeBuddy, Lingma, Qwen Code and Kimi Code with [one command](#install). The sample film was made with **Claude Opus 5.6**, so read [which model to use](#which-model-to-use) before you switch. The skill's own files are written in Chinese. Agents read them either way, so you can ask in English.

![Preview of the sample film](docs/preview.gif)

This is the bundled sample, *The Keyboard Nobody Chose*: 56 seconds on why the letters sit where they do. [Watch it with sound (720p)](docs/keyboard.mp4). All of its source is in [`examples/keyboard/`](skills/vibe-video-framework/examples/keyboard/): seventeen shots, twenty to thirty lines each.

![One frame for every line, and the cover](docs/shots.jpg)

## What is inside

| | |
|---|---|
| [`SKILL.md`](skills/vibe-video-framework/SKILL.md) | The steps from one sentence to a finished film, with the command to run and the page to read at each one, and the four things that are missing when a first try looks flat |
| [`references/`](skills/vibe-video-framework/references/) | Eight pages, read only when a step needs them: [story](skills/vibe-video-framework/references/story.md), [finding the picture](skills/vibe-video-framework/references/ideas.md), [timing](skills/vibe-video-framework/references/timing.md), [picture](skills/vibe-video-framework/references/picture.md), [people and hands](skills/vibe-video-framework/references/people-and-hands.md), [your own style](skills/vibe-video-framework/references/style.md), [sound](skills/vibe-video-framework/references/sound.md), [checking and cover](skills/vibe-video-framework/references/finish.md) |
| `kit/` | The toolbox, over 5,000 lines: set pieces for big scenes (streets, cities, crowds, audiences, paper flying everywhere), canvas and light, per-frame grading, solid people and hands, subtitles, the bar sheet, a composer and sound effects, and rendering. The overview names the weakest shots, and a final check looks for mistakes |
| `examples/` | `keyboard/` is the film above and shows how to build big scenes from set pieces. `two_noons/` is a second film, 48 seconds on the day the American railroads reset their clocks, and covers the fine work: hands, clocks, newsprint. [`night_dock.py`](skills/vibe-video-framework/examples/night_dock.py) is one complex scene. [`one_scene.py`](skills/vibe-video-framework/examples/one_scene.py) draws the same scene in five styles |
| `template/`, `scripts/` | An empty film to start from, and two small scripts: one checks your machine, one creates a new film |

## What one sentence gets you

We gave an agent that had never seen this project one sentence, "make a video about tulip mania", and did not help it. With 0.4.1 the result was flat: one object on a dark background, hardly moving. The cause was in the instructions. The examples were simple, so it copied simple pictures, and nothing told it which shots were not good enough. Version 0.5.0 changes that:

- **Think before drawing.** For every line it first writes down what to draw, why only this story could have that picture, and what moves. The [finding the picture](skills/vibe-video-framework/references/ideas.md) page lists twenty ways to turn a line into a picture.
- **Never start from a blank page.** Rooms and streets with depth, a city, a crowd, a field that reaches the horizon are ready-made set pieces. A few lines build the scene, and the agent draws only the thing this story is about.
- **Judge its own work.** `make.py sheet` measures how much each shot moves and how empty it is, names the weakest ones, and sends them back to be redrawn.

With the same sentence, the share of the picture in motion went from 2.5% to 8.7%, and the film from 15 shots to 20.

## Bring your own art style

You do not have to use our look. How a line is told, which picture goes with it, where the eye lands first, how things move and whose hand that is stay the same in any style. Only the outermost layer changes. Here is one line and one scene, blocked out in grey first, then drawn five ways:

![The same scene in five styles](skills/vibe-video-framework/examples/one_scene.jpg)

Say "I want it to look like cut paper" or "match the style of this picture". The agent fills in a style card and draws one sample first, then keeps to it. If you want to approve the sample, say so. Subtitle colours and the number of drawings per second follow the style. The steps are on the [your own style](skills/vibe-video-framework/references/style.md) page.

## How the people and hands hold up

Drawn directly, hands go wrong in familiar ways: palm and back swapped, thumb on the wrong side, a hand reaching in from the edge of the frame with nobody attached. So this kit **never draws a hand or a person directly**. It builds them as solid forms from a skeleton, poses them, and looks at them from the camera's angle. Which side faces us, what covers what and where the light falls are all computed, not remembered.

- A hand cannot be created without saying where its shoulder is. The arm is then connected for you.
- A wrist bent too far, an arm that cannot reach, or an elbow turned behind the back gives a warning that says which way to move it.
- A held object sits between the front half and the back half of the hand, so it looks gripped, not pasted on.

![Hands](skills/vibe-video-framework/references/images/hands.jpg)

![People](skills/vibe-video-framework/references/images/people.jpg)

The people are generic figures. Face shape, hair, clothes and hats are parameters. For your own lead character, follow the [people and hands](skills/vibe-video-framework/references/people-and-hands.md) page.

## You set the pace

There is no correct speed, so it is an option. In `film.py`, write `pace='fast'`, `'medium'` or `'slow'`, or give your own reading speed, and the kit measures every line against it. `make.py pace` lays the whole film out line by line and picks the three tightest and the three loosest:

```
  6 ~  4.0 秒 ██████████████░░░░░░  纽约正午，华盛顿才十一点四十八
  7 ~  3.0 秒 ████████████░░░  光是匹兹堡，就走着六种时间
  8    4.0 秒 ████████████░░░░░░░░  1883 年，铁路公司决定一起对表
```

█ is the time it takes to see the picture and read the line, ░ is what is left over, and `~` marks a picture with something else to look at. It suggests and never blocks. When a viewer says a film is too hard to follow, drags or feels rushed all the way through, the [timing](skills/vibe-video-framework/references/timing.md) page has a table of what that usually means and which lines to change first.

## Install

With [Node.js](https://nodejs.org), one command:

```bash
npx skills add XIANYU-HW/vibe-video-framework -g
```

It asks which tools to install for. Pick the ones you use. Then tell your agent "use vibe-video-framework and check my setup first", and it installs the Python packages it needs, ffmpeg included. To update later, run `npx skills update -g`.

| Tool | Installed to | Tested? |
|---|---|---|
| Claude Code | `~/.claude/skills/` | The sample film was made with it |
| Codex, Gemini CLI, OpenCode | `~/.agents/skills/` | Installed, and each one lists the skill |
| Kimi Code, Qwen Code | `~/.agents/skills/` | Their code reads this folder. Not checked signed in |
| Cursor, GitHub Copilot | `~/.agents/skills/` | Placed where their docs say. Not opened |
| Trae | `~/.trae/skills/`, or `~/.trae-cn/skills/` for the China edition | Placed where its docs say. Not opened |
| CodeBuddy | `~/.codebuddy/skills/` | Placed where its docs say. Not opened |
| Lingma | `~/.lingma/skills/` | Placed where its docs say. Not opened |

- **No Node.js:** download this repository and copy the whole `skills/vibe-video-framework` folder into the folder listed above. To use it in one project only, copy it into `.agents/skills/` in that project (`.claude/skills/` for Claude Code).
- **Gemini CLI** can also install it by itself: `gemini skills install https://github.com/XIANYU-HW/vibe-video-framework --path skills`
- **Claude Code** can also install it [as a plugin](#install-as-a-plugin).
- **Without installing:** download this repository, open the folder with your agent, and say what film you want. [`AGENTS.md`](AGENTS.md) tells it where to go.
- **If your Python refuses direct installs** (Homebrew on a Mac, recent Ubuntu), the setup script creates a separate environment named `film-env` in your home folder and installs there. Nothing else is touched. Delete the folder when you no longer need it.

It runs on Windows, macOS and Linux, and needs no GPU. You need Python 3.10 or later, and Chinese sans and serif fonts. The fonts that come with your system work, but if the film will earn money, install Source Han Sans and Source Han Serif instead: they are free for commercial use.

## Which model to use

- **It must run code and save files on your computer.** A chat-only web page will not do.
- **Set the reasoning effort high.** The sample used Claude Opus 5.6 at high effort.
- **A model that can see images is best.** One that cannot still works: the kit measures each picture and describes it in words and numbers, including what is too dark, what is covered, and whether we see the palm or the back of a hand. It cannot tell whether the picture looks good, so look at every few shots yourself.
- **How other models draw is still to be tested.** Installing into other tools, working without vision and commands that are cut off after a time limit are all taken care of. So far, only Claude has made a whole film with it.

A full render takes several minutes, and some tools stop a command after two. The agent then finishes it in several runs, so seeing the same command repeated is normal.

## Use

Once installed, just ask:

- "Make a one-minute short about why the keyboard is laid out the way it is."
- "Here is my script. Turn it into a short, and use this track."
- "Make the text-only draft first. I want to see the rhythm."
- "Match the style of this picture. Something like cut paper."
- "This feels rushed. Find which lines, and don't slow the whole film down."
- "Draw a person writing a letter at a desk, and get the hands right."
- "The hands in this film look off. Find out what is wrong."

If your agent does not think of the skill, name it: `/vibe-video-framework` in Claude Code, `$vibe-video-framework` in Codex, and "use the vibe-video-framework skill" anywhere else.

The agent works straight through to a finished film. If you would rather hear the story and see a draft and a few stills first, say "step by step, show me first". Changes at those points cost far less than changes to a finished film.

Each film folder carries its own instructions and the sample. To continue days later, or to switch to another agent halfway, open that folder and ask it to carry on: `make.py next` works out how far the film has come, and the decisions you made are kept in its `AGENTS.md`.

To see what it can do, ask your agent to render the sample that comes with vibe-video-framework, or run it yourself:

```bash
python3 path/to/vibe-video-framework/scripts/new_film.py trial --example      # on Windows, write py instead of python3
cd trial
python3 make.py all
```

On 4 cores with no GPU, the 56 seconds take about 7 minutes at full quality.

## Install as a plugin

In Claude Code this repository is also a plugin marketplace, so updating takes one command:

```
/plugin marketplace add XIANYU-HW/vibe-video-framework
/plugin install vibe-video-framework@vibe-video-framework
```

## Scope and limits

- The default look is cinematic illustration, not photorealism. For anything else, bring your own style. The five above ship as examples, and how other styles turn out is still to be tested.
- People can stand, sit, walk, reach, hold things and turn or lower their heads. They cannot yet run, jump, fight or wrestle over something. Faces are generic, and a likeness takes patient tuning against photographs.
- The default is landscape 1920×1080 at 30 fps. Portrait works too: create the film with `--portrait`.
- Subtitle timing is based on Chinese reading speed, and you choose how fast. Two English letters count as one character. For other languages, give your own characters per second.
- The built-in music is piano, strings and clock sounds. It carries a film but does not replace a good track. Before you use an existing track, make sure you have the rights.
- Most models cannot hear sound or see continuous motion. The tools measure what can be measured, and the final viewing is yours.
- The same sentence gives better or worse films with different models and different luck. Name the shot you do not like and only that shot is redrawn.

## Watchability

This skill covers how to make the film. Whether viewers can follow it, and whether it tires them, is covered by a separate set: [vibe-video-watchability](https://github.com/XIANYU-HW/vibe-video-watchability).

## About

By [废纸收藏家](https://github.com/XIANYU-HW). I make story shorts with AI, about one a day. This was taken out of that workflow and rewritten as a general version for other people to use. Changes are listed in the [changelog](CHANGELOG.md).

MIT licensed.
