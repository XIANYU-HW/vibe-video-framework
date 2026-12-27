# vibe-video-framework

English · [中文说明](README.zh-CN.md)

An Agent Skill that lets Claude make a story short entirely from code. No video model and no stock footage: the pictures, people, hands, subtitles, music and sound effects are all computed in Python, frame by frame.

Made for **Claude Opus 5.6** at high effort. The skill's own files are written in Chinese. Claude reads them either way, so you can ask in English.

![Preview of the sample film](docs/preview.gif)

This is the bundled sample, *The Day with Two Noons*: 48 seconds on 18 November 1883, when the American railroads reset their clocks together and New York heard noon struck twice. [Watch it with sound (720p)](docs/two_noons.mp4). All of its source is in [`examples/two_noons/`](skills/vibe-video-framework/examples/two_noons/).

![One frame for every line, and the cover](docs/shots.jpg)

## What is inside

| | |
|---|---|
| [`SKILL.md`](skills/vibe-video-framework/SKILL.md) | Nine steps from topic to delivery, with the command to run and the page to read at each one, plus the nine mistakes Opus 5.6 makes most often on this kind of film |
| [`references/`](skills/vibe-video-framework/references/) | Six pages, read only when a step needs them: [story](skills/vibe-video-framework/references/story.md), [timing](skills/vibe-video-framework/references/timing.md), [picture](skills/vibe-video-framework/references/picture.md), [people and hands](skills/vibe-video-framework/references/people-and-hands.md), [sound](skills/vibe-video-framework/references/sound.md), [checking and cover](skills/vibe-video-framework/references/finish.md) |
| `kit/` | The toolbox, just under 4,000 lines: canvas and light, layered shots, per-frame grading, solid people and hands, subtitles, the bar sheet, music and effects, rendering, and a check before delivery |
| `examples/two_noons/` | A finished film. Each shot demonstrates one thing |
| `template/`, `scripts/` | An empty film to start from, and two small scripts: one checks your machine, one creates a new film |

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

```bash
git clone https://github.com/XIANYU-HW/vibe-video-framework
mkdir -p ~/.claude/skills && cp -r vibe-video-framework/skills/* ~/.claude/skills/        # Claude Code, personal
# or copy into .claude/skills/ inside a project
python3 ~/.claude/skills/vibe-video-framework/scripts/doctor.py --install
```

It runs on Windows, macOS and Linux (on Windows, write `py` instead of `python3`), and needs no GPU. You need Python 3.10 or later, and Chinese sans and serif fonts. The last command reports what is missing and installs the packages, ffmpeg included. The fonts that come with your system work, but if the film will earn money, install Source Han Sans and Source Han Serif instead: they are free for commercial use.

Any other tool that supports Agent Skills and can run code works too: put the `skills/vibe-video-framework` folder in its skills directory.

## Use

Once installed, just ask:

- "Make a one-minute short about why the keyboard is laid out the way it is."
- "Here is my script. Turn it into a short, and use this track."
- "Make the text-only draft first. I want to see the rhythm."
- "This feels rushed. Find which lines, and don't slow the whole film down."
- "Draw a person writing a letter at a desk, and get the hands right."
- "The hands in this film look off. Find out what is wrong."

Claude tells you the story first, then shows a text-only draft and three full stills, and draws the rest after you approve. Changes at those points cost far less than changes to a finished film.

To see what it can do, render the sample:

```bash
python3 ~/.claude/skills/vibe-video-framework/scripts/new_film.py trial --example
cd trial && python3 make.py all
```

On 4 cores with no GPU, the 48 seconds take about 5 minutes at full quality.

## Install as a plugin

In Claude Code this repository is also a plugin marketplace, so updating takes one command:

```
/plugin marketplace add XIANYU-HW/vibe-video-framework
/plugin install vibe-video-framework@vibe-video-framework
```

## Scope and limits

- The look is cinematic illustration. It is not photorealistic, and it is not cartoon animation.
- People can stand, sit, walk, reach, hold things and turn or lower their heads. They cannot yet run, jump, fight or wrestle over something. Faces are generic, and a likeness takes patient tuning against photographs.
- The default is landscape 1920×1080 at 30 fps. Portrait works too: create the film with `--portrait`.
- Subtitle timing is based on Chinese reading speed, and you choose how fast. Two English letters count as one character. For other languages, give your own characters per second.
- The built-in music is piano, strings and clock sounds. It carries a film but does not replace a good track. Before you use an existing track, make sure you have the rights.
- Claude cannot hear sound or see continuous motion. The tools measure what can be measured, and the final viewing is yours.
- There is one sample film so far. How other subjects turn out is still to be tested.

## Watchability

This skill covers how to make the film. Whether viewers can follow it, and whether it tires them, is covered by a separate set: [vibe-video-watchability](https://github.com/XIANYU-HW/vibe-video-watchability).

## About

By [废纸收藏家](https://github.com/XIANYU-HW). I make story shorts with AI, about one a day. This was taken out of that workflow and rewritten as a general version for other people to use. Changes are listed in the [changelog](CHANGELOG.md).

MIT licensed.
