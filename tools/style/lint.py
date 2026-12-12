#!/usr/bin/env python3
"""章ファイルの文体チェック。基準を超えたら終了コード1。

使い方: python3 -I tools/style/lint.py chapter07.md [...]

基準(あなたが直した例=1.3個/100字 をもとにしている):
  1. 読点の密度     2.0個/100字 以下
  2. 読点3つ以上の文  0 か所
  3. 読点の自動整理で変わる文  3か所 以下(fix_commas.py --write をかければ0になる)
  4. 地の文の「〜た。」率  40% 以下
  5. 地の文の「〜た。」2連続 0 か所
  6. 地の文の短文(14字以下)の3連続 0 か所 / 短文率 45% 以下(「視線を空に逸らす。雲が流れている。」の連打を止める)
  7. 同じ言い回し(7字以上)が3回以上出ない(言い換えるか削る)
  8. 本文の分量 4500字以上(見出し・区切り線・「了」を除く全文字。chapterNN.md のみ。足りなければ場面を足す)
出力は絞り込まずに全部読むこと。
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fix_commas import QUOTE, fix_line, split_sentences  # noqa: E402

MAX_DENSITY = 2.0
MIN_BODY_CHARS = 4500  # chapterNN.md の本文字数の下限
MAX_FIXABLE = 3
MAX_TA_RATE = 0.40
SHORT_LEN = 14        # この字数以下の文を「短文」とする(句点を除く)
MAX_SHORT_RUN = 2     # 短文の連続はここまで
MAX_SHORT_RATE = 0.45
REP_N = 7             # 繰り返しを数える字数
REP_MAX = 2           # 同じ言い回しの上限


def body_lines(text):
    for n, line in enumerate(text.split('\n'), 1):
        s = line.strip()
        if not s or s[0] in '#*-(（' or s.startswith('---'):
            continue
        yield n, line


def lint(path):
    text = open(path, encoding='utf-8').read()
    fails, notes = [], []
    chars = commas = 0
    many, fixable = [], []
    ta_total = ta_hit = 0
    pairs = []
    short_total = short_hit = 0
    short_runs = []
    rep_count = {}
    for n, line in body_lines(text):
        chars += len(re.sub(r'\s', '', line))
        commas += line.count('、')
        fixed = fix_line(line)
        if fixed != line:
            fixable.append((n, line.strip()[:50]))
        outside = QUOTE.sub('', line)
        for q in QUOTE.findall(line):
            outside_parts = [q[1:-1]]
        for sent in split_sentences(line):
            if sent.count('、') >= 3:
                many.append((n, sent.strip()[:50]))
        run = 0
        srun = 0
        for sent in split_sentences(outside):
            if not sent.strip():
                continue
            blen = len(re.sub(r'[、。！？…\s　]', '', sent))
            short_total += 1
            if blen <= SHORT_LEN:
                short_hit += 1
                srun += 1
                if srun == MAX_SHORT_RUN + 1:
                    short_runs.append((n, sent.strip()[:40]))
            else:
                srun = 0
            flat = re.sub(r'[、。！？…\s　「」『』()（）]', '', sent)
            grams = {flat[i:i + REP_N] for i in range(len(flat) - REP_N + 1)}
            for g in grams:
                if '・' not in g:
                    rep_count[g] = rep_count.get(g, 0) + 1
            ta_total += 1
            if re.search(r'た。$', sent.strip()):
                ta_hit += 1
                run += 1
                if run == 2:
                    pairs.append((n, sent.strip()[:40]))
            else:
                run = 0
    density = commas * 100 / max(chars, 1)
    rate = ta_hit / max(ta_total, 1)
    print(f'== {path}: 読点 {commas}個 / {chars}字 = {density:.1f}個/100字 (基準 {MAX_DENSITY}以下)')
    if density > MAX_DENSITY:
        fails.append(f'読点が多すぎる({density:.1f}個/100字)')
    print(f'   読点3つ以上の文: {len(many)}か所')
    if many:
        fails.append(f'読点3つ以上の文が{len(many)}か所')
        for n, s in many[:8]:
            print(f'     L{n}: {s}')
    print(f'   読点の自動整理で変わる文: {len(fixable)}行 (基準 {MAX_FIXABLE}以下)')
    if len(fixable) > MAX_FIXABLE:
        fails.append(f'読点の整理漏れ{len(fixable)}行 -> python3 -I tools/style/fix_commas.py --write {path}')
        for n, s in fixable[:8]:
            print(f'     L{n}: {s}')
    print(f'   地の文の「〜た。」率: {rate:.0%} (基準 {MAX_TA_RATE:.0%}以下) / 2連続 {len(pairs)}か所')
    if rate > MAX_TA_RATE:
        fails.append(f'「〜た。」率が高い({rate:.0%})')
    if pairs:
        fails.append(f'「〜た。」2連続が{len(pairs)}か所')
        for n, s in pairs[:8]:
            print(f'     L{n}: {s}')
    srate = short_hit / max(short_total, 1)
    print(f'   地の文の短文({SHORT_LEN}字以下)率: {srate:.0%} (基準 {MAX_SHORT_RATE:.0%}以下) / {MAX_SHORT_RUN + 1}連続 {len(short_runs)}か所')
    if srate > MAX_SHORT_RATE:
        fails.append(f'短文が多い({srate:.0%})。つなげて長い文にする')
    if short_runs:
        fails.append(f'短文の{MAX_SHORT_RUN + 1}連続が{len(short_runs)}か所。間に長めの文を入れるか、つなげる')
        for n, s_ in short_runs[:8]:
            print(f'     L{n}: {s_}')
    reps = sorted([(g, c) for g, c in rep_count.items() if c > REP_MAX], key=lambda x: -x[1])
    shown = []
    for g, c in reps:
        if any(g in h or h in g for h, _ in shown):
            continue
        shown.append((g, c))
    print(f'   同じ言い回し({REP_N}字以上が{REP_MAX + 1}回以上): {len(shown)}か所')
    if shown:
        fails.append(f'同じ言い回しの繰り返し{len(shown)}か所。言い換えるか削る')
        for g, c in shown[:8]:
            print(f'     「{g}」 {c}回')
    if re.search(r'chapter\d\d\.md$', path):
        body = 0
        for line in text.split('\n'):
            t = line.strip()
            if not t or t[0] in '#*' or t.startswith('---'):
                continue
            body += len(re.sub(r'\s', '', line))
        print(f'   本文字数: {body}字 (下限 {MIN_BODY_CHARS}字)')
        if body < MIN_BODY_CHARS:
            fails.append(f'分量不足({body}字)。あと{MIN_BODY_CHARS - body}字以上、場面や会話を足す(水増しの繰り返しは不可)')
    if fails:
        print('   NG: ' + ' / '.join(fails))
    else:
        print('   OK')
    return not fails


if __name__ == '__main__':
    ok = all([lint(p) for p in sys.argv[1:]])
    sys.exit(0 if ok else 1)
