#!/usr/bin/env python3
"""chapterNN.md を、記号のないプレーンテキスト site/chapterNN.txt に変換する。

使い方:
    python3 -I tools/md2txt.py 3        # chapter03.md -> site/chapter03.txt
    python3 -I tools/md2txt.py          # 全話

変換:
  # タイトル        -> 1行目(下に空行)
  ## 1 / ## 7(ムル) -> 場面転換 ＊(視点ラベルがあれば「ムル視点」を次の行に)
  --- と *…*        -> 記号を外す(話の終わりは「(第N話 了)」の1行)
  段落              -> 空行で区切る。段落の中は「。」ごとに改行する(「」の中は改行しない)
"""
import glob, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


OPEN = '「『(（'
CLOSE = '」』)）'


def break_sentences(text):
    """「」や()の外にある「。」の直後で改行する(段落の終わりは改行しない)。"""
    out, depth = [], 0
    for i, ch in enumerate(text):
        out.append(ch)
        if ch in OPEN:
            depth += 1
        elif ch in CLOSE:
            depth = max(0, depth - 1)
        elif ch == '。' and depth == 0 and i != len(text) - 1:
            out.append('\n')
    return ''.join(out)


def convert(md):
    out, para = [], []

    def flush():
        if para:
            out.append(break_sentences(''.join(para)))
            para.clear()

    for raw in md.split('\n'):
        line = raw.strip()
        if not line:
            flush()
        elif line.startswith('# '):
            flush(); out.append(line[2:].strip())
        elif line.startswith('## '):
            flush()
            head = line[3:].strip()
            m = re.fullmatch(r'\d+\s*[(（](.+)[)）]', head)
            if re.fullmatch(r'\d+', head):
                out.append('＊')
            elif m:
                out.append('＊\n' + m.group(1) + '視点')
            else:
                out.append(head)
        elif re.fullmatch(r'-{3,}', line):
            flush()
        elif line.startswith('*') and line.endswith('*') and len(line) > 2:
            flush(); out.append('(' + line.strip('*') + ')')
        else:
            para.append(line)
    flush()
    return '\n\n'.join(out) + '\n'


def main():
    nums = sys.argv[1:]
    files = sorted(glob.glob(os.path.join(ROOT, 'chapter*.md')))
    if nums:
        want = {f'chapter{int(n):02d}.md' for n in nums}
        files = [f for f in files if os.path.basename(f) in want]
    os.makedirs(os.path.join(ROOT, 'site'), exist_ok=True)
    for f in files:
        dst = os.path.join(ROOT, 'site', os.path.basename(f)[:-3] + '.txt')
        open(dst, 'w', encoding='utf-8').write(convert(open(f, encoding='utf-8').read()))
        print(dst)


if __name__ == '__main__':
    main()
