"""仓库自己的检查：技能的头、版本号、链接、代码语法。几秒钟，不用装任何库。

    python3 tests/check.py
"""
import ast
import json
import pathlib
import re
import sys
from urllib.parse import unquote

for out in (sys.stdout, sys.stderr):                                         # Windows 的窗口默认不是 UTF-8，中文会打不出来
    if hasattr(out, 'reconfigure'):
        out.reconfigure(encoding='utf-8', errors='replace')
ROOT = pathlib.Path(__file__).resolve().parents[1]
fail = []


def text(path):
    return (ROOT / path).read_text(encoding='utf-8')


skills = sorted(p for p in (ROOT / 'skills').iterdir() if p.is_dir())
for s in skills:
    head = re.match(r'---\nname: (.+)\ndescription: (.+)\n((?:[a-z-]+: .+\n)*)---\n', (s / 'SKILL.md').read_text(encoding='utf-8'))
    if not head:
        fail.append(f'{s.name}：SKILL.md 开头的 name、description 不对')
        continue
    for line in head[3].splitlines():                                       # 别的几样，照 agentskills.io 的规格
        key, said = line.split(': ', 1)
        if key not in ('license', 'compatibility', 'allowed-tools') or (key == 'compatibility' and len(said) > 500):
            fail.append(f'{s.name}：SKILL.md 开头的 {key} 不认识，或者太长')
    if head[1] != s.name:
        fail.append(f'{s.name}：name 写的是 {head[1]}，和文件夹名不一样')
    if not 30 <= len(head[2]) <= 1024:
        fail.append(f'{s.name}：description 有 {len(head[2])} 个字符')
    if ': ' in head[2] or ' #' in head[2]:                                  # 没加引号的 YAML 里，有的工具会在这里断开，整个技能就认不出来
        fail.append(f'{s.name}：description 里有冒号加空格，或者空格加井号')

plugin, market = json.loads(text('.claude-plugin/plugin.json')), json.loads(text('.claude-plugin/marketplace.json'))
if sorted(market['plugins'][0]['skills']) != [f'./skills/{s.name}' for s in skills]:
    fail.append('marketplace.json 里的技能和 skills/ 对不上')
if plugin['version'] != market['metadata']['version']:
    fail.append('plugin.json 和 marketplace.json 的版本号不一样')
if f'## {plugin["version"]} ' not in text('CHANGELOG.md'):
    fail.append(f'CHANGELOG.md 里没有 {plugin["version"]} 这一版')

for page in ROOT.rglob('*.md'):                                             # 指到仓库里面的链接和图，东西都要在
    for link in re.findall(r'\]\(([^)\s]+)\)', page.read_text(encoding='utf-8')):
        if not re.match(r'https?:|#|mailto:', link) and not (page.parent / unquote(link.split('#')[0])).exists():
            fail.append(f'{page.relative_to(ROOT)}：{link} 不存在')
for page in ROOT.rglob('SKILL.md'):                                         # 正文里用反引号提到的文件也要在
    for name in re.findall(r'`((?:kit|references|examples|scripts|template)/[\w./-]+)`', page.read_text(encoding='utf-8')):
        if not (page.parent / name).exists():
            fail.append(f'{page.relative_to(ROOT)}：提到的 {name} 不存在')

for py in ROOT.rglob('*.py'):
    try:
        ast.parse(py.read_text(encoding='utf-8'), str(py))
    except SyntaxError as e:
        fail.append(f'{py.relative_to(ROOT)}：第 {e.lineno} 行 {e.msg}')

print('\n'.join(fail) if fail else '都对。')
sys.exit(1 if fail else 0)
