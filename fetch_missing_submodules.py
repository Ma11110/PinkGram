#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
fetch_missing_submodules.py -- clone the git submodules that are still empty
in this source tree (a distributed archive does not carry the .git metadata
of the submodules; empty directories mean the content was not shipped).

Usage (from the repository root):
    python3 fetch_missing_submodules.py [--force]

Reads .gitmodules and, for every submodule whose directory is missing or
empty, runs:  git clone --depth 1 <url> <path>   (or the configured branch).
The nested .git folder is then REMOVED, so the library becomes a plain
"vendored" source directory. This is important: if a nested .git stays,
GitHub Desktop / git would treat it as an embedded repository and silently
skip its contents when you commit and push.
--force re-clones even non-empty directories.
"""

import argparse
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--force', action='store_true')
    args = parser.parse_args()
    root = Path(__file__).resolve().parent
    modules = (root / '.gitmodules').read_text(encoding='utf-8')
    sections = re.split(r'\[submodule "', modules)[1:]
    todo, done = [], []
    for s in sections:
        name = s.split('"', 1)[0]
        path = re.search(r'path = (.+)', s).group(1).strip()
        url = re.search(r'url = (.+)', s).group(1).strip()
        branch_m = re.search(r'branch = (.+)', s)
        branch = branch_m.group(1).strip() if branch_m else None
        d = root / path
        if d.exists() and any(d.iterdir()) and not args.force:
            done.append(path)
            continue
        todo.append((path, url, branch))
    if not todo:
        print('[OK] all submodules are present, nothing to fetch.')
        return 0
    for path, url, branch in todo:
        print(f'[git] cloning {url} -> {path}')
        cmd = ['git', 'clone', '--depth', '1']
        if branch:
            cmd += ['--branch', branch]
        cmd += [url, path]
        r = subprocess.run(cmd, cwd=root)
        if r.returncode != 0:
            print(f'[ERROR] failed to clone {path}')
            return 1
        nested = root / path / '.git'
        if nested.exists():
            shutil.rmtree(nested, ignore_errors=True)
            print(f'[vendored] removed {path}/.git -> plain source dir (GitHub-safe)')
    print('[OK] done.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
