#!/usr/bin/env python3
"""Write tests/differential_tests.nv from `git check-ignore` on this machine.

Each case is a small working tree: one or more gitignore files, a
`.git/info/exclude`, and a set of files and directories.  The tree is
written into a fresh repository, every path in it is asked about with

    git check-ignore -v -n --no-index --stdin

and the answer git gives is recorded as a vector: whether the path is
ignored, re-included by a `!` rule, or matched by nothing, and which
file and line decided.  The Novo suite then asks gitignore-nv the same
questions of the same rules.

The first trees are the examples of gitignore(5).  The rest are drawn
from a seeded generator over a fixed vocabulary of names and rules, so
the output is the same on every run with the same git.

Run from anywhere:  python3 tools/check_ignore_vectors.py
"""
import os
import random
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
PKG = os.path.dirname(HERE)
OUT = os.path.join(PKG, 'tests', 'differential_tests.nv')

# Trees taken from gitignore(5): (name, {file: text}, exclude text, paths).
# A path ending in `/` is a directory.
MANUAL = [
    ('the hello example', {'.gitignore': 'hello.*\n'}, '',
     ['hello.txt', 'hello.c', 'sub/hello.txt', 'sub/', 'hello']),
    ('the doc/frotz examples', {'.gitignore': 'doc/frotz/\n'}, '',
     ['doc/', 'doc/frotz/', 'doc/frotz/x', 'a/', 'a/doc/', 'a/doc/frotz/']),
    ('the frotz example', {'.gitignore': 'frotz/\n'}, '',
     ['frotz/', 'a/', 'a/frotz/', 'frotz2']),
    ('the foo/* example', {'.gitignore': 'foo/*\n'}, '',
     ['foo/', 'foo/test.json', 'foo/bar/', 'foo/bar/hello.c']),
    ('the leading double star', {'.gitignore': '**/foo\n**/foo/bar\n'}, '',
     ['foo', 'a/foo', 'a/b/foo/', 'a/b/foo/bar', 'x/', 'x/bar']),
    ('the trailing double star', {'.gitignore': 'abc/**\n'}, '',
     ['abc/', 'abc/x', 'abc/d/', 'abc/d/y', 'x/', 'x/abc/', 'x/abc/z']),
    ('the middle double star', {'.gitignore': 'a/**/b\n'}, '',
     ['a/', 'a/b', 'a/x/', 'a/x/b', 'a/x/y/', 'a/x/y/b', 'c/', 'c/a/', 'c/a/b']),
    ('everything except foo/bar', {'.gitignore': '/*\n!/foo\n/foo/*\n!/foo/bar\n'}, '',
     ['a.txt', 'foo/', 'foo/x', 'foo/bar/', 'foo/bar/y', 'foo/baz/', 'foo/baz/z']),
    ('a re-inclusion under an excluded directory',
     {'.gitignore': 'build/\n!build/keep.txt\n*.log\n!important.log\n'}, '',
     ['build/', 'build/keep.txt', 'build/x.o', 'a.log', 'important.log', 'src/', 'src/important.log']),
    ('escapes and trailing spaces',
     {'.gitignore': '\\#hash\n\\!bang\ntrail\\ \nspaced   \n# comment\n\n'}, '',
     ['#hash', '!bang', 'trail ', 'spaced', 'comment']),
    ('nested files and precedence',
     {'.gitignore': '*.log\n/top.txt\n', 'sub/.gitignore': '!keep.log\ntop.txt\n',
      'sub/deep/.gitignore': '*.log\n'},
     'secret\n',
     ['a.log', 'top.txt', 'sub/', 'sub/keep.log', 'sub/x.log', 'sub/top.txt',
      'sub/deep/', 'sub/deep/keep.log', 'secret', 'sub/secret']),
]

NAMES = ['a', 'b', 'build', 'doc', 'src', 'lib', 'out', 'tmp', 'x.o', 'y.c',
         'keep.log', 'run.log', 'README.md', '.env', 'main.c', 'test.json', 'foo', 'bar']
RULES = ['*.log', '!keep.log', 'build/', '/build', 'doc/*', '**/tmp', 'a/**/b', 'foo/**',
         '*.[oa]', '?.c', '!*.md', '*', '!src/', 'lib/', '!lib/keep.log', '/out/*',
         'src/**/*.c', '[!a]*.json', '.env', 'b/', '!/foo', 'tmp/', '**/b/*.o']


def generated(seed):
    rng = random.Random(seed)
    files = {}
    files['.gitignore'] = ''.join(r + '\n' for r in rng.sample(RULES, rng.randint(2, 6)))
    for _ in range(rng.randint(0, 2)):
        d = rng.choice(['a', 'src', 'doc', 'a/b', 'lib'])
        files[d + '/.gitignore'] = ''.join(r + '\n' for r in rng.sample(RULES, rng.randint(1, 4)))
    exclude = ''.join(r + '\n' for r in rng.sample(RULES, rng.randint(0, 2)))
    paths = set()
    for _ in range(rng.randint(8, 16)):
        depth = rng.randint(1, 3)
        parts = [rng.choice(NAMES[:8]) for _ in range(depth - 1)] + [rng.choice(NAMES)]
        paths.add('/'.join(parts))
    return ('generated tree %d' % seed, files, exclude, sorted(paths))


def expand(paths):
    """Every path and every directory above it; directories end in `/`."""
    out, dirs = [], set()
    for p in paths:
        is_dir = p.endswith('/')
        parts = p.rstrip('/').split('/')
        for i in range(1, len(parts)):
            dirs.add('/'.join(parts[:i]))
        if is_dir:
            dirs.add('/'.join(parts))
        else:
            out.append('/'.join(parts))
    files = [p for p in out if p not in dirs]
    return sorted(files), sorted(dirs)


def ask(files, exclude, paths):
    with tempfile.TemporaryDirectory() as root:
        subprocess.run(['git', 'init', '-q', root], check=True)
        regular, dirs = expand(paths)
        for d in dirs:
            os.makedirs(os.path.join(root, d), exist_ok=True)
        for f in regular:
            open(os.path.join(root, f), 'w').close()
        for name, text in files.items():
            full = os.path.join(root, name)
            os.makedirs(os.path.dirname(full), exist_ok=True)
            open(full, 'w').write(text)
        open(os.path.join(root, '.git', 'info', 'exclude'), 'w').write(exclude)
        queries = dirs + regular
        run = subprocess.run(['git', '-c', 'core.excludesFile=/dev/null', 'check-ignore',
                              '-v', '-n', '--no-index', '--stdin'],
                             cwd=root, input='\n'.join(queries) + '\n',
                             capture_output=True, text=True)
        answers = {}
        for line in run.stdout.splitlines():
            head, path = line.split('\t', 1)
            source, lineno, pattern = head.split(':', 2)
            if source == '':
                answers[path] = ('unmatched', '', 0)
            elif pattern.startswith('!'):
                answers[path] = ('included', source, int(lineno))
            else:
                answers[path] = ('ignored', source, int(lineno))
        return [(q, q in dirs, answers[q]) for q in queries]


def base_of(name):
    d = os.path.dirname(name)
    return d


def nv(s):
    return '"' + s.replace('\\', '\\\\').replace('"', '\\"').replace('\n', '\\n') + '"'


def main():
    cases = MANUAL + [generated(seed) for seed in range(1, 25)]
    out = []
    out.append('// tests/differential_tests.nv — the answers `git check-ignore` gave.')
    out.append('//')
    out.append('// Written by tools/check_ignore_vectors.py; do not edit by hand.  Each')
    out.append('// test is one working tree: its gitignore files, deepest first, then')
    out.append('// `.git/info/exclude`, and for every file and directory in it the')
    out.append('// decision git reported, with the source and line that made it.  The')
    out.append('// first trees are the examples of gitignore(5); the rest are drawn from')
    out.append('// a seeded generator.')
    out.append('//')
    out.append('// Generated with ' + subprocess.run(['git', '--version'], capture_output=True,
                                                    text=True).stdout.strip() + '.')
    out.append('')
    out.append('use std.test')
    out.append('use std.str')
    out.append('use gilist')
    out.append('use gimatcher')
    out.append('')
    out.append('// A source: the gitignore file\'s path, as git names it, and its text.')
    out.append('fn matcher_of(sources: [(Str, Str)]) -> gimatcher.GiMatcher')
    out.append('    var m = gimatcher.empty()')
    out.append('    for s in sources')
    out.append('        let (name, text) = s')
    out.append('        m = gimatcher.add(m, gilist.parse(base_of(name), text))')
    out.append('    m')
    out.append('')
    out.append('// The directory a gitignore file applies to, as its path names it.')
    out.append('fn base_of(name: Str) -> Str')
    out.append('    if name == ".git/info/exclude" or name == ".gitignore"')
    out.append('        return ""')
    out.append('    str.slice(name, 0, str.len(name) - str.len("/.gitignore"))')
    out.append('')
    out.append('// Each case: the path, whether it is a directory, git\'s decision, and')
    out.append('// the source and line git named ("" and 0 when nothing matched).')
    out.append('fn check(sources: [(Str, Str)], cases: [(Str, Bool, Str, Str, Int)])')
    out.append('    let m = matcher_of(sources)')
    out.append('    for c in cases')
    out.append('        let (path, is_dir, want, source, line) = c')
    out.append('        let d = gimatcher.decide(m, path, is_dir)')
    out.append('        test.assert_eq(gilist.decision_name(d), want)')
    out.append('        test.assert_eq(gilist.decision_line(d), line)')
    out.append('        let at = gimatcher.deciding_source(m, path, is_dir)')
    out.append('        if source == ""')
    out.append('            test.assert_eq(at, -1)')
    out.append('        else')
    out.append('            let (name, _) = sources[at]')
    out.append('            test.assert_eq(name, source)')
    out.append('')
    total = 0
    for name, files, exclude, paths in cases:
        answers = ask(files, exclude, paths)
        total += len(answers)
        order = sorted(files, key=lambda n: (-n.count('/'), n))
        srcs = [(n, files[n]) for n in order] + [('.git/info/exclude', exclude)]
        fn = 'test_' + ''.join(ch if ch.isalnum() else '_' for ch in name.lower())
        out.append('@test')
        out.append('fn %s() [io]' % fn)
        out.append('    // %s' % name)
        out.append('    let sources = [' + ',\n                   '.join(
            '(%s, %s)' % (nv(n), nv(t)) for n, t in srcs) + ']')
        rows = ['(%s, %s, %s, %s, %d)' % (nv(q), 'true' if d else 'false', nv(a[0]),
                                          nv(a[1]), a[2]) for q, d, a in answers]
        out.append('    check(sources, [' + ',\n                    '.join(rows) + '])')
        out.append('')
    open(OUT, 'w').write('\n'.join(out))
    # The suite is kept in the formatter's canonical layout, so a second
    # run over it changes nothing.
    subprocess.run([os.environ.get('NOVO', 'novo'), 'fmt', OUT], check=True,
                   capture_output=True)
    print('wrote %s: %d trees, %d paths' % (OUT, len(cases), total))


if __name__ == '__main__':
    main()
