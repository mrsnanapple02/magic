#!/usr/bin/env python3
"""読点(、)を減らす。ユーザーが手で直した例に合わせたルール。

使い方:
    python3 -I tools/style/fix_commas.py chapter07.md            # 差分だけ表示(書き換えない)
    python3 -I tools/style/fix_commas.py --write chapter07.md    # 書き換える

ルール(地の文・会話文どちらにも適用):
  残す読点: 「、と」「、なんて」(引用の入り口) / どもり(す、すみません) /
            会話文の頭の感動詞・呼びかけ(あの、ムルさん、) / 3つ以上の短い語の列挙 /
            長い文の「でも、…でも」のような並列
  外す読点: 文頭の短い語のあと(それなのに、しかも、ただ、その瞬間) /
            は・が・も・を・に・で・の・へ・と のあと / 25字以下の文の節の切れ目
  長い文(25字超)は、節の切れ目を1つだけ残す
"""
import re
import sys

INTERJ = {'あの', 'ええ', 'いや', 'ああ', 'はい', 'いいえ', 'うん', 'ねえ', 'ほら', 'まあ', 'おや',
          'おい', 'なあ', 'さあ', 'あれ', 'うわ', 'えっ', 'え', 'あ', 'ん', 'ふむ', 'へえ', 'おお',
          'ちょっと', '待って', 'だって', 'じゃあ', 'ねえねえ', 'あはは', 'ほほほ'}
VOC = re.compile(r'^.{1,10}(さん|様|くん|ちゃん|殿|先生|王子|団長|賢者)$')
PARTICLE = re.compile(r'(には|では|にも|とも|へと|から|まで|より|は|が|も|を|に|で|の|へ|と)$')
PARALLEL = ('でも', 'ても', 'たり', 'だり')
QUOTE_INTRO = ('と', 'なんて', 'って', 'という')
NAMES = {'カイン', 'ヒース', 'ヒースクリフ', 'ムル', 'シャイロック', 'ブラッドリー', 'ミスラ', 'オーエン', 'ファウスト', 'シノ',
         'ネロ', 'オズ', 'アーサー', 'クロエ', 'ラスティカ', 'スノウ', 'ホワイト', 'フィガロ', 'ルチル', 'レノックス',
         'ミチル', 'リケ', 'ナナコ', '賢者'}
TIME_NOUN = ('頃', 'ころ', 'とき', '時', 'あと', '後', '前', 'うち', '間', 'たび', '瞬間')
BODY = re.compile(r'[、。！？…\s　]')


def body_len(s):
    return len(BODY.sub('', s))


def fix_sentence(s, dialogue):
    """s は文の本文(末尾の。！？を含まない)。読点を整理して返す。"""
    segs = s.split('、')
    n = len(segs) - 1
    if n == 0:
        return s
    body = body_len(s)
    protect = [False] * n
    for i in range(n):
        left, right = segs[i], segs[i + 1]
        if right.startswith(QUOTE_INTRO):
            protect[i] = True
        elif len(left) == 1 and right.startswith(left):          # どもり
            protect[i] = True
        elif dialogue and i == 0 and (left in INTERJ or VOC.match(left)):
            protect[i] = True
        elif left.endswith(PARALLEL) and len(left) > 8 and len(right) > 4:
            protect[i] = True
        elif len(left) >= 6 and left.endswith(TIME_NOUN):                # 「〜していた頃、」など
            protect[i] = True
        elif dialogue and i == n - 1 and (right in NAMES or VOC.match(right)) and len(right) <= 8:
            protect[i] = True                                             # 文末の呼びかけ「気をつけろよ、ムル」
    if n >= 2 and all(len(x) <= 10 for x in segs) and not any(PARTICLE.search(x) for x in segs[:-1]):
        protect = [True] * n                                       # 短い語の列挙
    kind = []
    for i in range(n):
        if protect[i]:
            kind.append('keep')
        elif i == 0 and len(segs[0]) <= 8:
            kind.append('remove')                                  # 文頭の短い語
        elif PARTICLE.search(segs[i]) and len(segs[i]) <= 18:
            kind.append('remove')                                  # 助詞のあと
        else:
            kind.append('clause')
    clause = [i for i in range(n) if kind[i] == 'clause']
    if clause:
        if body <= 25:
            for i in clause:
                kind[i] = 'remove'
        else:
            kept_count = sum(1 for k in kind if k == 'keep')
            mid = len(s) / 2
            pos, acc = {}, 0
            for i in range(n):
                acc += len(segs[i]) + 1
                pos[i] = acc
            best = min(clause, key=lambda i: abs(pos[i] - mid))
            for i in clause:
                limit = 1 if body <= 30 else 2                          # 26〜30字は、すでに残す読点があれば足さない
                kind[i] = 'keep' if (i == best and kept_count < limit) else 'remove'
    out = segs[0]
    for i in range(n):
        out += ('、' if kind[i] == 'keep' else '') + segs[i + 1]
    return out


def split_sentences(text):
    return [x for x in re.split(r'(?<=[。！？])', text) if x != '']


def fix_text(text, dialogue):
    out = []
    for sent in split_sentences(text):
        m = re.match(r'^(.*?)([。！？]*)$', sent, re.S)
        core, end = m.group(1), m.group(2)
        out.append(fix_sentence(core, dialogue) + end)
    return ''.join(out)


QUOTE = re.compile(r'「[^」]*」|『[^』]*』')


def fix_line(line):
    s = line.strip()
    if not s or s[0] in '#*-(（' or s.startswith('---'):
        return line
    quotes = QUOTE.findall(line)
    masked = QUOTE.sub(lambda m: '%d' % quotes.index(m.group(0)) if False else '', line)
    # 同じ引用が複数あっても順番に戻せるよう、順番に差し替える
    it = iter(quotes)
    masked = QUOTE.sub(lambda m: '', line)
    fixed_narr = fix_text(masked, False)
    res, qi = [], 0
    for ch in fixed_narr:
        if ch == '':
            q = quotes[qi]; qi += 1
            inner = q[1:-1]
            res.append(q[0] + fix_text(inner, True) + q[-1])
        else:
            res.append(ch)
    return ''.join(res)


def main():
    write = '--write' in sys.argv
    files = [a for a in sys.argv[1:] if not a.startswith('--')]
    for p in files:
        old = open(p, encoding='utf-8').read().split('\n')
        new = [fix_line(l) for l in old]
        changed = [(i + 1, a, b) for i, (a, b) in enumerate(zip(old, new)) if a != b]
        print(f'{p}: 読点 {sum(l.count("、") for l in old)} -> {sum(l.count("、") for l in new)} / 変更 {len(changed)}行')
        if not write:
            for i, a, b in changed[:60]:
                print(f'  L{i}\n   - {a}\n   + {b}')
        else:
            open(p, 'w', encoding='utf-8').write('\n'.join(new))


if __name__ == '__main__':
    main()
