#!/usr/bin/env python3
"""Claude Code のフック。標準入力のJSONを読み、文体チェックに通らなければ終了コード2で止める。

  PostToolUse (Write|Edit): chapterNN.md を書いた直後にチェックし、失敗なら理由を Claude に返す。
  PreToolUse  (SendUserFile): 送る site/chapterNN.txt の元の chapterNN.md がチェックに通らなければブロックする。
                              txt が md から作り直されていない(古い)場合もブロックする。
                              章ファイルに display を指定した場合、.html 以外で送る場合もブロックする。
終了コード2のとき、標準エラー出力が Claude に渡される。
"""
import io
import json
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
CHAPTER = re.compile(r'(?:^|/)chapter(\d\d)\.(md|txt|html)$')


def lint(md_path):
    r = subprocess.run([sys.executable, '-I', os.path.join(ROOT, 'tools', 'style', 'lint.py'), md_path],
                       capture_output=True, text=True)
    return r.returncode == 0, r.stdout + r.stderr


def main():
    try:
        data = json.load(sys.stdin)
    except Exception:
        return 0
    tool = data.get('tool_name', '')
    inp = data.get('tool_input', {}) or {}
    event = data.get('hook_event_name', '')
    msgs = []

    if tool in ('Write', 'Edit') and event != 'PreToolUse':
        m = CHAPTER.search(inp.get('file_path', ''))
        if m and m.group(2) == 'md':
            md = os.path.join(ROOT, f'chapter{m.group(1)}.md')
            if os.path.exists(md):
                ok, out = lint(md)
                if not ok:
                    msgs.append(out + '\n文体チェックに通っていません。読点が多い場合は次を実行して、差分を読んで手直ししてください。\n'
                                f'  python3 -I tools/style/fix_commas.py --write {md}\n'
                                'そのあと、もう一度 python3 -I tools/style/lint.py で確認してください。出力は絞り込まずに読むこと。')

    if tool == 'SendUserFile':
        files = inp.get('files', []) or []
        if any(CHAPTER.search(f) for f in files):
            if inp.get('display'):
                msgs.append('章ファイルを送るときは display を指定しないでください(指定するとユーザーの画面でダウンロードになります)。'
                            'display を外して、もう一度送ってください。')
            if any(CHAPTER.search(f) and not f.endswith('.html') for f in files):
                msgs.append('章は site/chapterNN.html(タグなしのプレーンテキスト)で送ってください。'
                            'python3 -I tools/md2txt.py N のあと cp site/chapterNN.txt site/chapterNN.html で作れます。')
        for f in files:
            m = CHAPTER.search(f)
            if not m:
                continue
            md = os.path.join(ROOT, f'chapter{m.group(1)}.md')
            if not os.path.exists(md):
                continue
            ok, out = lint(md)
            if not ok:
                msgs.append(f'{f} の元の chapter{m.group(1)}.md が文体チェックに通っていません。送信を止めました。\n{out}')
                continue
            if m.group(2) == 'txt':
                import md2txt
                want = md2txt.convert(io.open(md, encoding='utf-8').read())
                have = io.open(os.path.join(ROOT, 'site', f'chapter{m.group(1)}.txt'), encoding='utf-8').read() \
                    if os.path.exists(os.path.join(ROOT, 'site', f'chapter{m.group(1)}.txt')) else ''
                if want != have:
                    msgs.append(f'site/chapter{m.group(1)}.txt が chapter{m.group(1)}.md と一致しません。'
                                f'python3 -I tools/md2txt.py {int(m.group(1))} で作り直してから送ってください。')

    if msgs:
        sys.stderr.write('\n'.join(msgs) + '\n')
        return 2
    return 0


if __name__ == '__main__':
    sys.exit(main())
