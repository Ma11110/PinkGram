#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
pinkgram_rebrand.py -- Rebrand AyuGram Desktop into PinkGram (بينك جرام).

Tested against AyuGramDesktop 'dev' branch (2025-12).
Run it INSIDE a full clone of AyuGramDesktop (after `git clone --recursive`).

What it does:
  1. Text replacements in every text file of the repository:
       AyuGram -> PinkGram, ayugram -> pinkgram, AYUGRAM -> PINKGRAM, Ayugram -> Pinkgram
     (binary files, .git/, out/, Libraries/, cache_keys/ are skipped)
  2. GPL-3.0 compliance: lines that contain copyright notices, upstream author
     attribution, upstream GitHub links, "source code of AyuGram" headers or
     any *.ayugram.one URL are NOT modified (they stay pointing to upstream).
  3. Safety pre-replacements (before the blanket rename, so no real domain of
     a third party is ever produced):
       https://update.ayugram.one/  ->  https://update.pinkgram.invalid/
         (the updater feed: a non-routable placeholder you later point at
          YOUR OWN update server -- see docs/update_system_ar.md)
       one.ayugram. (macOS bundle id) -> app.pinkgram.
  4. Renames the XDG desktop files: com.ayugram.desktop.* -> com.pinkgram.desktop.*
  5. window/themes/window_themes_embedded.cpp:
       - PinkGram ships with a PINK / VIOLET accent color by default
         (fresh installs only; every user can change it in
          Settings -> Appearance -> Colors, all 8 original colors kept),
       - the pink/purple accents are moved to the front of the color lists.
  6. boxes/about_box.cpp:
       - removes the "@AyuGramReleases" channel button,
       - adds bilingual (Arabic + English) credits thanking the AyuGram team.
  7. config.h: commented guidance for TDESKTOP_API_ID / API_HASH.
  8. Telegram/build/pinkgram_api_keys.bat: helper that passes your own API
     keys to the build system.
  9. Writes docs (Arabic): docs/api_credentials.md, docs/update_system_ar.md,
     docs/github_publish_ar.md, fetch_missing_submodules.py, README.md,
     CREDITS.md.
 10. Verifies the result and prints a report.

Usage:
    python3 pinkgram_rebrand.py --src C:/path/to/AyuGramDesktop [--dry-run]

Exit code 0 on success, 1 on any failed patch or verification.
"""

import argparse
import os
import re
import sys
from pathlib import Path

# --------------------------------------------------------------------------
# Brand constants
# --------------------------------------------------------------------------
BRAND_NAME = "PinkGram"
BRAND_NAME_AR = "بينك جرام"
BRAND_UPDATE_PREFIX = "https://update.pinkgram.invalid/"

REPLACEMENTS = [
    ("AyuGram", "PinkGram"),
    ("ayuGram", "pinkGram"),  # camelCase identifiers, e.g. ayuGramIcon
    ("ayugram", "pinkgram"),
    ("AYUGRAM", "PINKGRAM"),
    ("Ayugram", "Pinkgram"),
]

# Lines matching any of these patterns keep their original content
# (GPL-3.0: copyright notices and attribution must survive a fork).
# NOTE: "*.ayugram.one" URLs are attribution / upstream service endpoints,
# they are intentionally left untouched so that no request ever goes to a
# "pinkgram.one" domain that could belong to a third party.
PROTECTED_PATTERNS = [
    re.compile(r"copyright", re.IGNORECASE),
    re.compile(r"radolyn", re.IGNORECASE),
    re.compile(r"github\.com/AyuGram", re.IGNORECASE),
    re.compile(r"source code of AyuGram", re.IGNORECASE),
    re.compile(r"ayugram\.one", re.IGNORECASE),
]

# Targeted URL / identifier fixes applied BEFORE the brand replacements
# and BEFORE the protection check (these lines are code, not attribution).
PRE_REPLACEMENTS = [
    ("update.ayugram.one", "update.pinkgram.invalid"),
    ("one.ayugram.", "app.pinkgram."),
]

SKIP_DIRS = {
    ".git", "out", "Libraries", "cache_keys", "tdata", "node_modules",
    "__pycache__", "icu_source",
}

BINARY_EXTS = {
    ".png", ".jpg", ".jpeg", ".webp", ".gif", ".bmp", ".ico", ".icns", ".tgs",
    ".tgv", ".bin", ".obj", ".lib", ".exe", ".dll", ".pdb", ".dylib", ".so",
    ".a", ".o", ".mp3", ".wav", ".ogg", ".opus", ".flac", ".m4a", ".mp4",
    ".webm", ".mov", ".avi", ".zip", ".7z", ".gz", ".xz", ".tar", ".bz2",
    ".woff", ".woff2", ".ttf", ".otf", ".pdf", ".sqlite", ".db", ".eml",
    ".tiff", ".mng", ".xcf", ".psd", ".pri", ".qrc-cache", ".wasm", ".ipynb",
    ".lock", ".jar", ".class", ".dat",
}

stats = {
    "files_scanned": 0,
    "files_modified": 0,
    "lines_protected": 0,
    "replacements": {old: 0 for old, _ in REPLACEMENTS},
    "pre_replacements": {old: 0 for old, _ in PRE_REPLACEMENTS},
    "renamed": [],
    "patches": [],
    "remaining_ayugram_unprotected": [],
}


def is_text_file(path: Path) -> bool:
    """Decide whether a file can be safely edited as text."""
    if path.suffix.lower() in BINARY_EXTS:
        return False
    try:
        head = path.read_bytes()[:8192]
    except OSError:
        return False
    if b"\x00" in head:
        return False
    return True


def line_is_protected(line: str) -> bool:
    return any(p.search(line) for p in PROTECTED_PATTERNS)


def rebrand_line(line: str):
    """PRE_REPLACEMENTS -> protection check -> brand replacements."""
    for old, new in PRE_REPLACEMENTS:
        if old in line:
            stats["pre_replacements"][old] += line.count(old)
            line = line.replace(old, new)
    if line_is_protected(line):
        stats["lines_protected"] += 1
        return line, False
    changed = False
    for old, new in REPLACEMENTS:
        if old in line:
            stats["replacements"][old] += line.count(old)
            line = line.replace(old, new)
            changed = True
    return line, changed


def rebrand_text(text: str):
    out_lines = []
    any_changed = False
    for line in text.split("\n"):
        new_line, changed = rebrand_line(line)
        if changed:
            any_changed = True
        out_lines.append(new_line)
    return "\n".join(out_lines), any_changed


def walk_and_replace(root: Path, dry_run: bool):
    for dirpath, dirnames, filenames in os.walk(root):
        rel = Path(dirpath).relative_to(root)
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        for name in filenames:
            path = Path(dirpath) / name
            stats["files_scanned"] += 1
            if not is_text_file(path):
                continue
            try:
                data = path.read_bytes()
            except OSError:
                continue
            text = data.decode("utf-8", errors="surrogateescape")
            new_text, changed = rebrand_text(text)
            if changed:
                stats["files_modified"] += 1
                if not dry_run:
                    path.write_bytes(
                        new_text.encode("utf-8", errors="surrogateescape"))


# --------------------------------------------------------------------------
# XDG desktop file renames (Linux packaging metadata)
# --------------------------------------------------------------------------
def rename_xdg_files(root: Path, dry_run: bool):
    xdg = root / "lib" / "xdg"
    if not xdg.is_dir():
        return
    for f in xdg.glob("com.ayugram.desktop.*"):
        target = f.with_name(f.name.replace("ayugram", "pinkgram"))
        if target.exists():
            continue
        stats["renamed"].append(f"{f.name} -> {target.name}")
        if not dry_run:
            f.rename(target)


# --------------------------------------------------------------------------
# config.h: commented guidance for API credentials
# --------------------------------------------------------------------------
CONFIG_H_NOTE = (
    "// [PinkGram build note] Telegram API credentials:\n"
    "//   Get YOUR OWN api_id / api_hash from https://my.telegram.org\n"
    "//     (log in -> 'API development tools' -> create an application).\n"
    "//   Then do ONE of the following:\n"
    "//     a) edit Telegram/build/pinkgram_api_keys.bat and run it, or\n"
    "//     b) pass them straight to CMake when configuring:\n"
    "//          configure.bat x64 -D TDESKTOP_API_ID=<id> -D TDESKTOP_API_HASH=<hash>\n"
    "//   (بالعربية: احصل على المفاتيح من my.telegram.org ثم استخدم\n"
    "//    ملف Telegram\\build\\pinkgram_api_keys.bat أو املأ docs/api_credentials.md)\n"
    "//   Building without valid keys is rejected by the #error below.\n"
)


def patch_config_h(root: Path, dry_run: bool) -> bool:
    path = root / "Telegram" / "SourceFiles" / "config.h"
    if not path.is_file():
        print("[ERROR] config.h not found -- wrong --src path?")
        return False
    text = path.read_text(encoding="utf-8")
    if "[PinkGram build note]" in text:
        stats["patches"].append("config.h (already patched)")
        return True
    anchor = "#error You are required to provide API_ID and API_HASH."
    if anchor not in text:
        print("[WARN] config.h: #error anchor not found -- skipped")
        return False
    new_text = text.replace(anchor, CONFIG_H_NOTE + anchor, 1)
    stats["patches"].append("config.h: API_ID/API_HASH guidance comments")
    if not dry_run:
        path.write_text(new_text, encoding="utf-8")
    return True


# --------------------------------------------------------------------------
# about_box.cpp step 1: remove the @AyuGramReleases button (pre-walk)
# --------------------------------------------------------------------------
LEFT_BUTTON_BLOCK = re.compile(
    r"\n\tif \(controller\) \{\n"
    r"\t\tconst auto weak = base::make_weak\(controller\);\n"
    r"\t\tbox->addLeftButton\(rpl::single\(u\"@AyuGramReleases\"_q\), \[=\] \{[^\n]*\n"
    r"(?:\t+[^\n]*\n)*?"
    r"\t\t\}\);\n"
    r"\t\}\n"
)


def patch_about_box_remove_button(root: Path, dry_run: bool) -> bool:
    path = root / "Telegram" / "SourceFiles" / "boxes" / "about_box.cpp"
    if not path.is_file():
        print("[ERROR] about_box.cpp not found -- wrong --src path?")
        return False
    text = path.read_text(encoding="utf-8")
    if "CreditsTextArabic" in text:
        stats["patches"].append("about_box.cpp (already patched)")
        return True
    new_text, n = LEFT_BUTTON_BLOCK.subn("\n", text)
    if n == 0:
        print("[WARN] about_box.cpp: @AyuGramReleases block not found "
              "(upstream layout changed?) -- skipped")
        return False
    stats["patches"].append("about_box.cpp: removed @AyuGramReleases button")
    if not dry_run:
        path.write_text(new_text, encoding="utf-8")
    return True


# --------------------------------------------------------------------------
# about_box.cpp step 2: bilingual credits (POST-walk, text mentions AyuGram)
# --------------------------------------------------------------------------
ABOUT_CREDITS_FUNCS = (
    "\n"
    "// PinkGram credits: this project is a rebranded fork of AyuGram Desktop.\n"
    "rpl::producer<TextWithEntities> CreditsTextEnglish() {\n"
    "\treturn rpl::single(TextWithEntities{\n"
    "\t\tu\"PinkGram is an open-source project built on the wonderful AyuGram Desktop source code. Huge thanks to the AyuGram team!\"_q,\n"
    "\t});\n"
    "}\n"
    "\n"
    "// حقوق الفريق الأصلي وشكر لفريق أيروجرام — PinkGram credits (Arabic).\n"
    "rpl::producer<TextWithEntities> CreditsTextArabic() {\n"
    "\treturn rpl::single(TextWithEntities{\n"
    "\t\tu\"شكراً لفريق أيروجرام (AyuGram) على الكود المصدري الرائع، هذا المشروع مفتوح المصدر ومبني على جهودهم.\"_q,\n"
    "\t});\n"
    "}\n"
)

ABOUT_NAMESPACE_ANCHOR = "} // namespace\n\nvoid AboutBox("
ABOUT_ADDTEXT_ANCHOR = "\taddText(Text());\n"


def patch_about_box_credits(root: Path, dry_run: bool) -> bool:
    path = root / "Telegram" / "SourceFiles" / "boxes" / "about_box.cpp"
    text = path.read_text(encoding="utf-8")
    if "CreditsTextArabic" in text:
        stats["patches"].append("about_box.cpp credits (already present)")
        return True
    if ABOUT_NAMESPACE_ANCHOR not in text:
        print("[WARN] about_box.cpp: namespace anchor not found -- credits skipped")
        return False
    text = text.replace(
        ABOUT_NAMESPACE_ANCHOR,
        ABOUT_CREDITS_FUNCS + "\n" + ABOUT_NAMESPACE_ANCHOR, 1)
    if ABOUT_ADDTEXT_ANCHOR not in text:
        print("[WARN] about_box.cpp: addText anchor not found -- credits skipped")
        return False
    text = text.replace(
        ABOUT_ADDTEXT_ANCHOR,
        ABOUT_ADDTEXT_ANCHOR
        + "\n"
        + "\taddText(CreditsTextEnglish());\n"
        + "\taddText(CreditsTextArabic());\n",
        1)
    stats["patches"].append("about_box.cpp: bilingual AyuGram credits added (AR+EN)")
    if not dry_run:
        path.write_text(text, encoding="utf-8")
    return True


# --------------------------------------------------------------------------
# Pink theme: window_themes_embedded.cpp
# --------------------------------------------------------------------------
THEME_FALLBACK_OLD = (
    "\tif (accent) {\n"
    "\t\treturn ColorizerFrom(*i, *accent);\n"
    "\t}\n"
    "\treturn {};\n"
    "}"
)

THEME_FALLBACK_NEW = (
    "\tif (accent) {\n"
    "\t\treturn ColorizerFrom(*i, *accent);\n"
    "\t}\n"
    "\t// PinkGram: fresh installs get a pink / violet accent by default.\n"
    "\t// Users can change it at any time in Settings -> Appearance -> Colors\n"
    "\t// (all original colors, a custom color picker and the system accent\n"
    "\t// option remain available there).\n"
    "\tif (i->type == EmbeddedType::Night\n"
    "\t\t|| i->type == EmbeddedType::NightGreen) {\n"
    "\t\treturn ColorizerFrom(*i, QColor(0xaa, 0x60, 0x84)); // night pink\n"
    "\t}\n"
    "\treturn ColorizerFrom(*i, QColor(0xd4, 0x6c, 0x99)); // day pink\n"
    "}"
)

_DAY_LIST_OLD = (
    "\tcase EmbeddedType::DayBlue:\n"
    "\t\treturn {\n"
    "\t\t\tqColor(\"45bce7\"),\n"
    "\t\t\tqColor(\"52b440\"),\n"
    "\t\t\tqColor(\"d46c99\"),\n"
    "\t\t\tqColor(\"df8a49\"),\n"
    "\t\t\tqColor(\"9978c8\"),\n"
    "\t\t\tqColor(\"c55245\"),\n"
    "\t\t\tqColor(\"687b98\"),\n"
    "\t\t\tqColor(\"dea922\"),\n"
    "\t\t};"
)
_DAY_LIST_NEW = (
    "\tcase EmbeddedType::DayBlue:\n"
    "\t\treturn {\n"
    "\t\t\tqColor(\"d46c99\"), // PinkGram: pink first\n"
    "\t\t\tqColor(\"9978c8\"), // PinkGram: violet second\n"
    "\t\t\tqColor(\"45bce7\"),\n"
    "\t\t\tqColor(\"52b440\"),\n"
    "\t\t\tqColor(\"df8a49\"),\n"
    "\t\t\tqColor(\"c55245\"),\n"
    "\t\t\tqColor(\"687b98\"),\n"
    "\t\t\tqColor(\"dea922\"),\n"
    "\t\t};"
)

_DEFAULT_LIST_OLD = (
    "\tcase EmbeddedType::Default:\n"
    "\t\treturn {\n"
    "\t\t\tqColor(\"45bce7\"),\n"
    "\t\t\tqColor(\"52b440\"),\n"
    "\t\t\tqColor(\"d46c99\"),\n"
    "\t\t\tqColor(\"df8a49\"),\n"
    "\t\t\tqColor(\"9978c8\"),\n"
    "\t\t\tqColor(\"c55245\"),\n"
    "\t\t\tqColor(\"687b98\"),\n"
    "\t\t\tqColor(\"dea922\"),\n"
    "\t\t};"
)
_DEFAULT_LIST_NEW = (
    "\tcase EmbeddedType::Default:\n"
    "\t\treturn {\n"
    "\t\t\tqColor(\"d46c99\"), // PinkGram: pink first\n"
    "\t\t\tqColor(\"9978c8\"), // PinkGram: violet second\n"
    "\t\t\tqColor(\"45bce7\"),\n"
    "\t\t\tqColor(\"52b440\"),\n"
    "\t\t\tqColor(\"df8a49\"),\n"
    "\t\t\tqColor(\"c55245\"),\n"
    "\t\t\tqColor(\"687b98\"),\n"
    "\t\t\tqColor(\"dea922\"),\n"
    "\t\t};"
)

_NIGHT_LIST_OLD = (
    "\tcase EmbeddedType::Night:\n"
    "\t\treturn {\n"
    "\t\t\tqColor(\"58bfe8\"),\n"
    "\t\t\tqColor(\"466f42\"),\n"
    "\t\t\tqColor(\"aa6084\"),\n"
    "\t\t\tqColor(\"a46d3c\"),\n"
    "\t\t\tqColor(\"917bbd\"),\n"
    "\t\t\tqColor(\"ab5149\"),\n"
    "\t\t\tqColor(\"697b97\"),\n"
    "\t\t\tqColor(\"9b834b\"),\n"
    "\t\t};"
)
_NIGHT_LIST_NEW = (
    "\tcase EmbeddedType::Night:\n"
    "\t\treturn {\n"
    "\t\t\tqColor(\"aa6084\"), // PinkGram: pink first\n"
    "\t\t\tqColor(\"917bbd\"), // PinkGram: violet second\n"
    "\t\t\tqColor(\"58bfe8\"),\n"
    "\t\t\tqColor(\"466f42\"),\n"
    "\t\t\tqColor(\"a46d3c\"),\n"
    "\t\t\tqColor(\"ab5149\"),\n"
    "\t\t\tqColor(\"697b97\"),\n"
    "\t\t\tqColor(\"9b834b\"),\n"
    "\t\t};"
)

_NG_LIST_OLD = (
    "\tcase EmbeddedType::NightGreen:\n"
    "\t\treturn {\n"
    "\t\t\tqColor(\"60a8e7\"),\n"
    "\t\t\tqColor(\"4e9c57\"),\n"
    "\t\t\tqColor(\"ca7896\"),\n"
    "\t\t\tqColor(\"cc925c\"),\n"
    "\t\t\tqColor(\"a58ed2\"),\n"
    "\t\t\tqColor(\"d27570\"),\n"
    "\t\t\tqColor(\"7b8799\"),\n"
    "\t\t\tqColor(\"cbac67\"),\n"
    "\t\t};"
)
_NG_LIST_NEW = (
    "\tcase EmbeddedType::NightGreen:\n"
    "\t\treturn {\n"
    "\t\t\tqColor(\"ca7896\"), // PinkGram: pink first\n"
    "\t\t\tqColor(\"a58ed2\"), // PinkGram: violet second\n"
    "\t\t\tqColor(\"60a8e7\"),\n"
    "\t\t\tqColor(\"4e9c57\"),\n"
    "\t\t\tqColor(\"cc925c\"),\n"
    "\t\t\tqColor(\"d27570\"),\n"
    "\t\t\tqColor(\"7b8799\"),\n"
    "\t\t\tqColor(\"cbac67\"),\n"
    "\t\t};"
)


def patch_pink_theme(root: Path, dry_run: bool) -> bool:
    path = (root / "Telegram" / "SourceFiles" / "window" / "themes"
            / "window_themes_embedded.cpp")
    if not path.is_file():
        print("[ERROR] window_themes_embedded.cpp not found")
        return False
    text = path.read_text(encoding="utf-8")
    if "PinkGram: fresh installs" in text:
        stats["patches"].append("pink theme (already patched)")
        return True
    ok = True
    # 1) default accent fallback (exactly one occurrence)
    n = text.count(THEME_FALLBACK_OLD)
    if n != 1:
        print(f"[WARN] pink theme: fallback anchor count = {n} (expected 1)")
        ok = False
    else:
        text = text.replace(THEME_FALLBACK_OLD, THEME_FALLBACK_NEW, 1)
        stats["patches"].append("pink theme: default pink accent for fresh installs")
    # 2) accent lists (day-blue x1, default x1, night x1, night-green x1)
    for old, new, expected, label in [
        (_DAY_LIST_OLD, _DAY_LIST_NEW, 1, "DayBlue accent list"),
        (_DEFAULT_LIST_OLD, _DEFAULT_LIST_NEW, 1, "Default accent list"),
        (_NIGHT_LIST_OLD, _NIGHT_LIST_NEW, 1, "Night accent list"),
        (_NG_LIST_OLD, _NG_LIST_NEW, 1, "NightGreen accent list"),
    ]:
        n = text.count(old)
        if n != expected:
            print(f"[WARN] pink theme: {label} count = {n} (expected {expected})")
            ok = False
        else:
            text = text.replace(old, new, 1)
            stats["patches"].append(f"pink theme: {label} reordered (pink first)")
    if not dry_run:
        path.write_text(text, encoding="utf-8")
    return ok


# --------------------------------------------------------------------------
# localstorage.cpp: comment above the update feed prefix (pre-walk)
# --------------------------------------------------------------------------
UPDATE_PREFIX_ANCHOR = '\treturn AutoupdatePrefix("https://update.ayugram.one/");'
UPDATE_PREFIX_NEW = (
    "\t// PinkGram update feed: the upstream update server was replaced with\n"
    "\t// a non-routable placeholder domain. To distribute updates to YOUR\n"
    "\t// users, replace BOTH occurrences of this URL (here and inside\n"
    "\t// writeAutoupdatePrefix below) with your own update server, then\n"
    "\t// rebuild. Full Arabic guide: docs/update_system_ar.md\n"
    '\treturn AutoupdatePrefix("' + BRAND_UPDATE_PREFIX + '");'
)


def patch_update_prefix(root: Path, dry_run: bool) -> bool:
    path = root / "Telegram" / "SourceFiles" / "storage" / "localstorage.cpp"
    if not path.is_file():
        print("[ERROR] localstorage.cpp not found")
        return False
    text = path.read_text(encoding="utf-8")
    if "PinkGram update feed" in text:
        stats["patches"].append("update prefix comment (already present)")
        return True
    if UPDATE_PREFIX_ANCHOR not in text:
        print("[WARN] localstorage.cpp: update prefix anchor not found")
        return False
    text = text.replace(UPDATE_PREFIX_ANCHOR, UPDATE_PREFIX_NEW, 1)
    stats["patches"].append("update feed: placeholder domain + guidance comment")
    if not dry_run:
        path.write_text(text, encoding="utf-8")
    return True


# --------------------------------------------------------------------------
# pinkgram_api_keys.bat
# --------------------------------------------------------------------------
API_KEYS_BAT = """@echo OFF
REM ============================================================================
REM PinkGram - Telegram API keys configuration helper
REM ----------------------------------------------------------------------------
REM This file passes YOUR OWN Telegram API_ID / API_HASH to the build system.
REM
REM HOW TO GET YOUR KEYS:
REM   1. Open https://my.telegram.org and log in with your Telegram account.
REM   2. Open "API development tools".
REM   3. Create an application (any title, for example "PinkGram").
REM   4. Copy "App api_id" (a number) and "App api_hash" (a hex string).
REM
REM Replace the two placeholders below, then run this file from the
REM Telegram\\build folder. You may also pass the architecture as the first
REM argument (x64 by default):
REM     pinkgram_api_keys.bat            (x64)
REM     pinkgram_api_keys.bat arm        (ARM64)
REM ============================================================================

set "PINKGRAM_API_ID=PUT_YOUR_API_ID_HERE"
set "PINKGRAM_API_HASH=PUT_YOUR_API_HASH_HERE"

if "%PINKGRAM_API_ID%"=="PUT_YOUR_API_ID_HERE" goto nokeys
if "%PINKGRAM_API_HASH%"=="PUT_YOUR_API_HASH_HERE" goto nokeys

setlocal enabledelayedexpansion
set "FullScriptPath=%~dp0"

set "BUILD_ARCH=%1"
if "%BUILD_ARCH%"=="" set "BUILD_ARCH=x64"

echo [PinkGram] Configuring %BUILD_ARCH% with your own API keys...
python %FullScriptPath%configure.py %BUILD_ARCH% -D TDESKTOP_API_ID=%PINKGRAM_API_ID% -D TDESKTOP_API_HASH=%PINKGRAM_API_HASH%
if %errorlevel% neq 0 goto error

echo.
echo [PinkGram] Configuration finished.
echo [PinkGram] Now open out\\Telegram.slnx, select the Telegram project
echo [PinkGram] and build it in Release mode. PinkGram.exe will appear
echo [PinkGram] in the out\\Release folder.
echo [PinkGram] Alternative command line build (from the repo root):
echo [PinkGram]   cd out ^&^& cmake --build . --config Release --target Telegram
exit /b 0

:nokeys
echo FAILED: edit this file and put your own api_id / api_hash first.
echo         Get them at https://my.telegram.org - "API development tools".
exit /b 1

:error
echo FAILED: configure.py returned an error.
exit /b 1
"""


def write_api_keys_bat(root: Path, dry_run: bool):
    path = root / "Telegram" / "build" / "pinkgram_api_keys.bat"
    if path.parent.is_dir():
        stats["patches"].append("Telegram/build/pinkgram_api_keys.bat written")
        if not dry_run:
            path.write_text(API_KEYS_BAT, encoding="utf-8")


# --------------------------------------------------------------------------
# fetch_missing_submodules.py (for trees distributed without submodule .git)
# --------------------------------------------------------------------------
FETCH_SUBMODULES_PY = """#!/usr/bin/env python3
# -*- coding: utf-8 -*-
""" + '"""' + """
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
""" + '"""' + """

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
    sections = re.split(r'\\[submodule "', modules)[1:]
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
"""


def write_fetch_submodules(root: Path, dry_run: bool):
    path = root / "fetch_missing_submodules.py"
    stats["patches"].append("fetch_missing_submodules.py written")
    if not dry_run:
        path.write_text(FETCH_SUBMODULES_PY, encoding="utf-8")


# --------------------------------------------------------------------------
# docs/api_credentials.md
# --------------------------------------------------------------------------
API_CREDENTIALS_MD = """# PinkGram - Telegram API Credentials / مفاتيح API الخاصة بـ Telegram

> **Heads up / تنبيه:** AyuGram ships with the *official Telegram Desktop* keys.
> For your own branded build (`PinkGram`) you **must** register your own
> application and use your own keys.

## How to get your keys (English)

1. Open **https://my.telegram.org** and log in with your Telegram account.
2. Choose **API development tools**.
3. Fill in the form: *App title* = `PinkGram`, *Short name* = `PinkGram`,
   *Platform* = Other, *URL* can be empty.
4. You will see **App api_id** (a number) and **App api_hash** (a hex string).
5. Either edit `Telegram/build/pinkgram_api_keys.bat` and run it, or pass
   them straight to CMake:
   `configure.bat x64 -D TDESKTOP_API_ID=<id> -D TDESKTOP_API_HASH=<hash>`

## كيفية الحصول على المفاتيح (العربية)

1. افتح **https://my.telegram.org** وسجّل الدخول بحسابك في تيليجرام.
2. اختر **API development tools**.
3. املأ النموذج: *App title* = `PinkGram` و *Short name* = `PinkGram`،
   واختر *Platform* = Other، وحقل *URL* يمكن تركه فارغًا.
4. ستظهر لك قيمتان: **App api_id** (رقم) و **App api_hash** (نص رقمي سداسي عشري).
5. ضعهما في ملف `Telegram\\build\\pinkgram_api_keys.bat` ثم شغّله، أو مرّرهما
   مباشرة عند تهيئة البناء:
   `configure.bat x64 -D TDESKTOP_API_ID=<id> -D TDESKTOP_API_HASH=<hash>`

> لا يمكن بناء التطبيق بدون مفاتيح صحيحة (يوجد `#error` في config.h يوقف البناء).
"""


def write_api_credentials(root: Path, dry_run: bool):
    path = root / "docs" / "api_credentials.md"
    if path.parent.is_dir():
        stats["patches"].append("docs/api_credentials.md rewritten (bilingual)")
        if not dry_run:
            path.write_text(API_CREDENTIALS_MD, encoding="utf-8")


# --------------------------------------------------------------------------
# docs/update_system_ar.md
# --------------------------------------------------------------------------
UPDATE_SYSTEM_MD = """# نظام التحديثات في PinkGram — دليل النشر لصاحب التطبيق

هذا الدليل يشرح كيف تمنح نسختك قدرة **إرسال التحديثات للمستخدمين مستقبلًا**
عبر سيرفر تحديثات تملكه أنت (مثل GitHub Pages)، مع الحفاظ على التوقيع
الرقمي الذي يمنع أي طرف آخر من دفع تحديثات مزيفة.

## 1. كيف يعمل النظام (مختصر)

- التطبيق (إن لم يُبنَ بخيار تعطيل التحديث) يفحص دوريًا العنوان:
  `https://<سيرفرك>/v2/current`
- يستجيب الخادم بـ JSON مثل:

```json
{
  "win64": {
    "stable": {
      "released": 12000100,
      "link": "pinkgram-12000100-win64.tdup"
    }
  }
}
```

  المفتاح `win64` هو معرّف منصة ويندوز 64-بت (لمعرفة كل المعرّفات انظر
  `Core::Updates::TargetFromPlatformKey` في `Telegram/SourceFiles/core/update_verify.h`).
  `released` = رقم الإصدار الجديد، و`link` = مسار حزمة التحديث **نسبي إلى
  بادئة السيرفر**. إذا كان رقم الإصدار أكبر من إصدار المستخدم، يُنزّل الملف
  ويُتحقق منه ثم يُثبَّت عند إعادة التشغيل.

- حزمة التحديث (امتداد `.tdup`، الترويسة `TDUP`) **موقّعة رقميًا** بمفاتيح
  **Ed25519** مضمّنة في البناء من الملفات الثلاثة في `Telegram/Resources/update/`:
  - `root-public.pem` — المفتاح العام الجذري المثبّت داخل التطبيق
  - `manifest.min.json` — قائمة مفاتيح التوقيع والقنوات
  - `manifest.sig` — توقيع الجذر على القائمة

## 2. توليد مفاتيحك الخاصة (مرة واحدة)

**تحذير:** مفاتيح AyuGram لا تملكها، لذا لن تستطيع توقيع تحديثات تمر عبر
نسختهم — يجب توليد مفاتيحك أنت قبل توزيع أي بناء:

```bash
# 1) المفتاح الجذري (احتفظ به سرًا ولوّعه نسخة احتياطية)
openssl genpkey -algorithm Ed25519 -out pinkgram-root-private.pem
openssl pkey -in pinkgram-root-private.pem -pubout -out root-public.pem

# 2) مفتاح توقيع حزم القناة المستقرة (stable)
openssl genpkey -algorithm Ed25519 -out pinkgram-rl-private.pem
openssl pkey -in pinkgram-rl-private.pem -pubout -out pinkgram-rl-public.pem

# 3) استخرج الإحداثي الخام x (base64 بدون padding) للمفتاح العام
#    (Ed25519: المفتاح العام = 32 بايت)
openssl pkey -in pinkgram-rl-public.pem -text -noout | head -2
```

أنشئ ملف `manifest.min.json` (بصيغة مثل الملف الموجود حاليًا، مع تغيير
المعرّفات والمفاتيح إلى مفاتيحك):

```json
{"format":1,"manifest_version":2,"issued":1796658730,"expires":2112016092,
 "keys":[{"id":"pink-rl-2026a","alg":"Ed25519","x":"<base64url(x لمفتاحك)>"}],
 "channels":{"stable":[["pink-rl-2026a"]],"beta":[["pink-rl-2026a"]]},
 "revoked":[]}
```

وقّع القائمة بمفتاحك الجذري (توقيع Ed25519 منفصل detached على بايتات
الملف كما هي تمامًا):

```bash
openssl pkeyutl -sign -rawin -inkey pinkgram-root-private.pem \
    -in manifest.min.json -out manifest.sig
```

ضع الملفات الثلاثة مكان القديمة في `Telegram/Resources/update/` ثم أعد
البناء. من هذه اللحظة لا يقبل تطبيقك سوى التحديثات الموقّعة بمفاتيحك.

## 3. توجيه التطبيق إلى سيرفرك

في `Telegram/SourceFiles/storage/localstorage.cpp` يوجد الموضعان
(ابحث عن `update.pinkgram.invalid`):

1. داخل `readAutoupdatePrefixRaw()` — البادئة الافتراضية.
2. داخل `writeAutoupdatePrefix()` — البادئة المثبّتة.

استبدل القيمة في الموضعين بسيرفرك، مثال مع GitHub Pages:

```
https://USERNAME.github.io/PinkGram-Updates/
```

ثم أعد البناء. (القيمة الافتراضية حاليًا نطاق `.invalid` غير قابل للتوجيه
عن قصد: لا يفحص التطبيق شيئًا حتى تضع سيرفرك — وهذا الأسلم أثناء التطوير).

## 4. تجهيز حزمة تحديث موقّعة

أدوات البناء في المستودع تحزم وتوقّع تلقائيًا. بعد بناء Release
(انظر README.md):

```bat
cd Telegram
call build\\build.bat ... -disable-autoupdating NO
```

الأمر المستخدم داخل `build.bat` لإنشاء الحزمة (عدّل الأسماء لنسختك):

```bat
Packer.exe -version <الإصدار> ^
  -path out\\Release\\PinkGram.exe -path out\\Release\\Updater.exe ^
  -path out\\Release\\modules\\x64\\TelegramWidgetHelper.exe ^
  -path out\\Release\\modules\\x64\\d3d\\d3dcompiler_47.dll ^
  -target win64 -channel stable ^
  -keys-loc "Resources\\update" ^
  -emit-signing-input signing-input.bin

python build\\sign_update.py --local-key pinkgram-rl-private.pem ^
  --key-id pink-rl-2026a ^
  signing-input.bin

Packer.exe -channel stable -keys-loc "Resources\\update" ^
  -unsigned update.tdup.unsigned ^
  -embed-signatures pink-rl-2026a:signature.bin ^
  -local-key pinkgram-rl-private.pem -local-key-id pink-rl-2026a
```

(مفاتيح Ed25519 تُوقّع داخل Packer عبر `-local-key` مباشرة؛ راجع التعليقات
في `Telegram/build/sign_update.py` و`Telegram/build/build.bat` للاستخدام الدقيق.)

## 5. الاستضافة على GitHub Pages (مجانًا)

1. أنشئ مستودعًا عامًا `PinkGram-Updates` وفعّل **GitHub Pages** على فرعه.
2. ارفع ملف الاستجابة على المسار `/v2/current` (ملف JSON كما في القسم 1 —
   يجب أن يكون الاسم `current` بلا امتداد، داخل مجلد `v2`).
3. ارفع ملفات الحزم (`.tdup`) بجانبه بأسماء مطابقة لما في `link`.
4. عند إصدار نسخة جديدة: كرّر الحزم والتوقيع وحدّث `current`.

## 6. ملخص الأمان

| العنصر | من يملكه | أثره |
|---|---|---|
| `root-public.pem` | أنت (عام، مضمّن في التطبيق) | يمنع قبول تحديثات موقّعة من غيرك |
| المفتاح الخاص الجذري | أنت (سرّي) | يوقّع قائمة المفاتيح |
| مفاتيح الحزم | أنت (سرّية) | توقيع كل حزمة `.tdup` |
| `tdata/prefix` | نادر الاستخدام | يمكن للمستخدم المتقدم توجيه عميله لسيرفر آخر |

> خسرت المفتاح الخاص؟ ولّد مفاتيح جديدة، حدّث الملفات الثلاثة، أعد البناء،
> وارفع الإصدار الجديد يدويًا مرة واحدة (العملاء سيتبعونك بعدها).
"""


def write_update_system_md(root: Path, dry_run: bool):
    path = root / "docs" / "update_system_ar.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    stats["patches"].append("docs/update_system_ar.md written (Arabic)")
    if not dry_run:
        path.write_text(UPDATE_SYSTEM_MD, encoding="utf-8")


# --------------------------------------------------------------------------
# docs/github_publish_ar.md
# --------------------------------------------------------------------------
GITHUB_MD = """# نشر PinkGram على GitHub — دليل خطوة بخطوة

الطريقتان أدناه تعطيان نفس النتيجة: مستودع PinkGram عام على GitHub.
**الطريقة (أ) موصى بها** لأنها تحفظ سجل Git الأصلي والأشجار الفرعية
(submodules) وتسهّل مزامنة تحديثات AyuGram مستقبلًا.

## الطريقة (أ): عبر Fork + سكربت إعادة التسمية (موصى بها)

1. من المتصفح: اعمل **Fork** لمستودع `AyuGram/AyuGramDesktop` إلى حسابك
   (زر Fork أعلى الصفحة) — يصبح عندك `USERNAME/AyuGramDesktop`.
2. استنسخ نسختك مع كل الأشجار الفرعية:

   ```bash
   git clone --recursive https://github.com/USERNAME/AyuGramDesktop.git PinkGram
   cd PinkGram
   ```

3. انسخ ملف `pinkgram_rebrand.py` (المرفق) إلى جذر المستودع ثم شغّله:

   ```bash
   python3 pinkgram_rebrand.py --src .
   ```

   راجع المُلخّص الذي يطبعه (عدد الملفات المعدّلة والأسطر المحمية).
4. اجعل الإعدادات باسمك واحفظ التغييرات:

   ```bash
   git checkout -b pinkgram
   git add -A
   git commit -m "PinkGram: rebrand AyuGram into PinkGram (GPL-3.0 preserved)"
   ```

5. أنشئ مستودعًا **جديدًا وفارغًا** باسم `PinkGram` على GitHub (بدون README)،
   ثم ارفع:

   ```bash
   git remote set-url origin https://github.com/USERNAME/PinkGram.git
   # أو أضف remote جديد إن أردت إبقاء الأصل:
   git remote add pinkgram https://github.com/USERNAME/PinkGram.git
   git push -u origin pinkgram        # أو: git push -u pinkgram pinkgram
   ```

6. من صفحة المستودع: *Settings* → غيّر الوصف إلى وصف PinkGram، وأضف
   Topics مثل `telegram`, `pinkgram`, `gpl-3.0`. لا تنسَ إضافة رابط
   المصدر الأصلي (موجود تلقائيًا في README.md وCREDITS.md).

## الطريقة (ب): نشر شجرة المصدر المرفقة مباشرة

1. فك ضغط `PinkGram_Release/Source_Code` — الشجرة المرفقة **مكتملة**
   وتتضمن كل المكتبات الفرعية الـ 38 جاهزة (vendored) فلا تحتاج أي خطوة
   إضافية. (سكربت `fetch_missing_submodules.py` يبقى للطوارئ فقط: يعيد جلب
   أي مكتبة إن حذفتها بالخطأ، ويتخطى الموجود تلقائيًا.)

2. ثم:

   ```bash
   git init -b main
   git add -A
   git commit -m "PinkGram: initial import (rebranded AyuGram, GPL-3.0)"
   git remote add origin https://github.com/USERNAME/PinkGram.git
   git push -u origin main
   ```

> ملاحظة: في هذه الطريقة تُرفع محتويات الأشجار الفرعية كملفات عادية
> (vendored) بدلًا من gitlinks — البناء يعمل بشكل مطابق، لكن مزامنة
> تحديثات مكتبات Upstream تصبح يدوية.
>
> نصيحة للرفع: استخدم GitHub Desktop (Add existing repository ← Publish)
> — المجلدات لا تُرفع من صفحة الويب إلا مجلدًا واحدًا في كل مرة وحد 100
> ملف للسحب، بينما GitHub Desktop يرفع كل شيء دفعة واحدة.

## إتاحة المصدر (التزام GPL-3.0)

- عند توزيع ملف `PinkGram.exe` مجمّعًا، يجب إتاحة الشيفرة المصدرية
  للمستلمين. أسهل التزام: أبقِ مستودع GitHub عامًا بنفس الإصدار الذي
  توزّعه، وأشِر إليه في صفحة التنزيل.
- أبقِ ملف `LICENSE` و`LEGAL` وكل ترويسات حقوق النشر (السكربت يفعل ذلك
  تلقائيًا) وتأكد أن README يذكر AyuGram وTelegram Desktop كمصدر أصلي.

## إصدارات GitHub Releases + التحديث التلقائي

يمكنك استخدام GitHub Releases لتوزيع الملفات، وسيرفر التحديثات (GitHub
Pages) لدفعها تلقائيًا للعملاء — الخطوات في `docs/update_system_ar.md`.
"""


def write_github_md(root: Path, dry_run: bool):
    path = root / "docs" / "github_publish_ar.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    stats["patches"].append("docs/github_publish_ar.md written (Arabic)")
    if not dry_run:
        path.write_text(GITHUB_MD, encoding="utf-8")


# --------------------------------------------------------------------------
# CREDITS.md
# --------------------------------------------------------------------------
CREDITS_MD = """# Credits — الحقوق والشكر

<div dir="rtl">

## شكر وتقدير

> **شكراً لفريق أيروجرام (AyuGram) على الكود المصدري الرائع، هذا المشروع
> مفتوح المصدر ومبني على جهودهم.**

بينك جرام (PinkGram) مبني بالكامل على الكود المصدري المفتوح لمشروع
**AyuGram Desktop** الذي طوره فريق Radolyn Labs، والذي يعتمد بدوره على
**Telegram Desktop** الرسمي. هذا النص يظهر أيضاً داخل التطبيق في صفحة
"حول" (About) التزاماً بالأمانة والرخصة. صورة الشخصية الأنمي اللطيفة
(التميمة الرسمية) هي عمل فريق AyuGram وقد أُبقيت كما هي احتراماً لهم.

</div>

## English

> **Thank you to the AyuGram team for the wonderful source code. This
> project is open source and built on their efforts.**

PinkGram is a rebranded fork of
[AyuGram Desktop](https://github.com/AyuGram/AyuGramDesktop) by Radolyn Labs,
which is itself a fork of
[Telegram Desktop](https://github.com/telegramdesktop/tdesktop).
The cute anime mascot artwork is kept unchanged, courtesy of the AyuGram team.

## License

- This project is licensed under the **GNU General Public License v3.0** —
  the full text is preserved in [`LICENSE`](LICENSE).
- The original copyright notice from Telegram Desktop is preserved in
  [`LEGAL`](LEGAL).
- Per GPL-3.0: redistributions must keep the license, make the source
  available, and retain the original authors' copyright notices
  (Telegram Desktop Authors, Radolyn Labs / AyuGram).

## Projects we depend on

- [Telegram Desktop](https://github.com/telegramdesktop/tdesktop) — the base client
- [AyuGram Desktop](https://github.com/AyuGram/AyuGramDesktop) — the upstream fork this project is based on
- [desktop-app libraries](https://github.com/desktop-app) — lib_ui, lib_base and friends
- All bundled third-party libraries listed in `Telegram/ThirdParty/`
"""


def write_credits(root: Path, dry_run: bool):
    path = root / "CREDITS.md"
    stats["patches"].append("CREDITS.md written (bilingual)")
    if not dry_run:
        path.write_text(CREDITS_MD, encoding="utf-8")


# --------------------------------------------------------------------------
# README.md (Arabic)
# --------------------------------------------------------------------------
README_MD = r"""# PinkGram (بينك جرام)

نسخة مخصّصة من AyuGram Desktop مع هوية وردية/بنفسجية، مبنية على مشروعه
مفتوح المصدر، مع الحفاظ الكامل على رخصة GPL-3.0 وحقوق النشر الأصلية
وجميع مميزات AyuGram.

> **شكر وتقدير:** هذا المشروع قائم بالكامل على جهود فريق AyuGram
> (Radolyn Labs) وفريق Telegram Desktop الأصلي. شكرًا جزيلًا لهم على
> المصدر البرمجي الممتاز المُتاح برخصة GPL-3.0. صورة الأنمي اللطيفة
> (تميمة التطبيق) أُبقيت كما هي من عملهم.
>
> Upstream: <https://github.com/AyuGram/AyuGramDesktop> — License: GPL-3.0
> (ملف `LICENSE` الأصلي محفوظ في جذر المستودع دون أي تعديل).

---

## المميزات

جميع مميزات AyuGram محفوظة كما هي (وضع التخفي، سجل تعديل الرسائل،
حفظ الرسائل المحذوفة، التخصيصات الإضافية... إلخ)، بالإضافة إلى:

- **هوية وردية:** يبدأ التطبيق عند أول تشغيل بلون **وردي/بنفسجي**.
- **تغيير الألوان حسب رغبتك:** الإعدادات ← المظهر ← الألوان:
  8 ألوان جاهزة (الوردي والبنفسجي في المقدمة) + لون مخصص بالنتقاء الحر
  + خيار متابعة لون النظام + محرر ثيمات كامل + دعم الثيمات السحابية.
- **نظام تحديثات تحت سيطرتك:** يُبنى المحدّث مفعّلًا لكنه لا يفحص أي سيرفر
  حتى تضع سيرفر **أنت** تملكه (دليل كامل: `docs/update_system_ar.md`).

## ما الذي عُدِّل مقارنةً بـ AyuGram؟

| # | التعديل | الملفات المتأثرة |
|---|---------|------------------|
| 1 | إعادة تسمية العلامة: `AyuGram` إلى `PinkGram` (و`ayugram` إلى `pinkgram`) في الواجهة، ملفات البناء، الموارد، مسارات التثبيت وسلاسل اللغة | ~120 ملفًا نصيًا (`Telegram/CMakeLists.txt`، `Telegram/Resources/langs/lang.strings`، `Telegram/Resources/winrc/Telegram.rc`...) |
| 2 | اسم الملف التنفيذي أصبح `PinkGram.exe` | `Telegram/CMakeLists.txt` (`set(output_name ...)`) |
| 3 | لون وردي/بنفسجي افتراضي لأول تشغيل + ترتيب قوائم الألوان | `Telegram/SourceFiles/window/themes/window_themes_embedded.cpp` |
| 4 | سيرفر التحديثات أصبح نطاقًا وهميًا آمنًا `.invalid` مع تعليقات إرشادية | `Telegram/SourceFiles/storage/localstorage.cpp` |
| 5 | فقرة شكر ثنائية اللغة (عربي/إنجليزي) لفريق AyuGram في نافذة "حول التطبيق" | `Telegram/SourceFiles/boxes/about_box.cpp` |
| 6 | حذف زر قناة `@AyuGramReleases` من نافذة "حول التطبيق" | نفس الملف أعلاه |
| 7 | تعليقات إرشادية لملء `API_ID`/`API_HASH` + ملف مساعد | `Telegram/SourceFiles/config.h`، `Telegram/build/pinkgram_api_keys.bat`، `docs/api_credentials.md` |
| 8 | ملفات سطح المكتب لينكس: `com.ayugram.desktop.*` إلى `com.pinkgram.desktop.*` | `lib/xdg/` |
| 9 | توثيق عربي: التحديثات، النشر على GitHub، الحقوق | `docs/`، `README.md`، `CREDITS.md` |

**ما لم يُعدَّل عمدًا (لأسباب قانونية وتقنية):**

- ملف `LICENSE` (GPL-3.0) وملف `LEGAL` — محفوظان كما هما.
- كل ترويسات حقوق النشر مثل `Copyright @Radolyn`.
- روابط GitHub الرسمية لمشروع AyuGram (تظهر في نافذة "حول" كجزء من نسب العمل).
- كل عناوين `*.ayugram.one` (مثل خدمة الترجمة `translate.ayugram.one`)
  بقيت كما هي: خدمات المراجع تظل تشير للسيرفرات الأصلية ولا يُرسل أي طلب
  لنطاق `pinkgram.one` قد يملكه طرف آخر.
- صورة الأنمي (التميمة) وكل أيقونات التطبيق — كما هي من عمل AyuGram.
- مجلد الشيفرة الداخلي `Telegram/SourceFiles/ayu/` — اسم داخلي غير مرئي
  للمستخدم، وتغييره يقتضي تعديل مسارات `#include` في عشرات الملفات دون فائدة.

## مفاتيح API (إلزامية)

انظر `docs/api_credentials.md` ثم ضع مفاتيحك في
`Telegram/build/pinkgram_api_keys.bat` وشغّله. لا يمكن البناء بدونهما.

## بناء نسخة Windows (Release)

> **هذه الشجرة (Source_Code) جاهزة أصلًا**: كل المكتبات الفرعية الـ 38
> مضمّنة داخلها — لا تحتاج `git submodule` ولا `fetch_missing_submodules.py`
> إطلاقًا. الخطوات التالية مخصصة لمن يريد البدء من استنساخ AyuGram خام.

**المتطلبات:** ويندوز + Visual Studio 2026 (أحمال عمل C++ مع
MSVC v143 v14.44-17.14 + C++ MFC v14.44 + C++ ATL v14.44 +
Windows 11 SDK 10.0.26100.0) + Python 3.10+ + Git. المساحة المطلوبة
للتهيئة الأولى ~60GB والوقت 2-5 ساعات (مرة واحدة).

```bat
git clone --recursive https://github.com/AyuGram/AyuGramDesktop.git PinkGram
cd PinkGram
python pinkgram_rebrand.py --src .          :: أو استخدم هذه الشجرة الجاهزة
python fetch_missing_submodules.py           :: إن كانت الشجرة ناقصة
:: افتح "x64 Native Tools Command Prompt" ثم:
vcvars64.bat -vcvars_ver=14.44
cd Telegram\build\prepare
win.bat                                      :: تهيئة المكتبات (مرة واحدة)
cd ..\..
Telegram\build\pinkgram_api_keys.bat         :: بعد وضع مفاتيح API الخاصة بك
cd out
cmake --build . --config Release --target Telegram
:: الناتج: out\Release\PinkGram.exe
```

> ملاحظة: لا تمرّر خيار `DESKTOP_APP_DISABLE_AUTOUPDATE` — التحديث التلقائي
> **مفعّل** في PinkGram بنيةً حتى تستطيع دفع تحديثات لمستخدميك لاحقًا عبر
> سيرفرك (انظر `docs/update_system_ar.md`). وقبل إعداد سيرفرك، لا يفحص
> التطبيق شيئًا (النطاق الافتراضي `.invalid` آمن تمامًا).

## إرسال تحديثات للمستخدمين مستقبلًا

ملخص التشغيل (الشرح الكامل خطوة بخطوة في `docs/update_system_ar.md`):

1. ولّد مفاتيح Ed25519 الخاصة بك واستبدل ملفات `Telegram/Resources/update/`.
2. ضع عنوان سيرفرك مكان `https://update.pinkgram.invalid/`
   (موضعان في `localstorage.cpp`) وأعد البناء.
3. استضف ملف الاستجابة `/v2/current` وحزم `.tdup` الموقّعة على GitHub Pages.
4. عند كل إصدار: احزم، وقّع بمفاتيحك، وحدّث `current` — سيصل التحديث
   تلقائيًا لجميع المستخدمين بعد التحقق من التوقيع.

## النشر على GitHub

دليل كامل بالعربية: `docs/github_publish_ar.md`
(طريقة Fork + السكربت، أو نشر هذه الشجرة مباشرة).

## استكشاف الأخطاء

- **فشل prepare/win.bat:** تأكد من إصدار MSVC بالضبط (v14.44) وأن
  `vcvars64.bat -vcvars_ver=14.44` نجح قبل التشغيل.
- **المضاد للفيروسات يحذف الملف:** أضف مجلد `out` للاستثناءات.
- **مساحة/زمن:** التهيئة الأولى تنزّل Qt وتبنيه — مرة واحدة فقط.
"""

README_MD_EN_TAIL = """

## English summary

PinkGram is a GPL-3.0 fork of AyuGram Desktop (itself a Telegram Desktop
fork) with: full rebranding, the original cute anime mascot kept unchanged,
a default pink/violet accent on first launch (fully user-changeable in
Settings -> Appearance -> Colors), an enabled but safely-neutralized updater
(point it at your own server, see `docs/update_system_ar.md`), Arabic docs
for GitHub publishing, and all AyuGram features preserved.
"""


def write_readme(root: Path, dry_run: bool):
    path = root / "README.md"
    stats["patches"].append("README.md rewritten (PinkGram, Arabic)")
    if not dry_run:
        path.write_text(README_MD + README_MD_EN_TAIL, encoding="utf-8")


# --------------------------------------------------------------------------
# Verification pass
# --------------------------------------------------------------------------
def verify(root: Path, dry_run: bool) -> bool:
    ok = True

    def check(cond, msg):
        nonlocal ok
        print(("  [PASS] " if cond else "  [FAIL] ") + msg)
        if not cond:
            ok = False

    if dry_run:
        print("Verification skipped in dry-run mode.")
        return True

    print("Verification:")
    cmake = (root / "Telegram" / "CMakeLists.txt").read_text(encoding="utf-8")
    check('set(output_name "PinkGram")' in cmake,
          'Telegram/CMakeLists.txt: output_name == "PinkGram" (PinkGram.exe)')

    ls = (root / "Telegram" / "SourceFiles" / "storage"
          / "localstorage.cpp").read_text(encoding="utf-8")
    check(BRAND_UPDATE_PREFIX in ls,
          "localstorage.cpp: update feed -> " + BRAND_UPDATE_PREFIX)
    check("update.ayugram.one" not in ls,
          "localstorage.cpp: no upstream update URL left")

    about = (root / "Telegram" / "SourceFiles" / "boxes"
             / "about_box.cpp").read_text(encoding="utf-8")
    check("@AyuGramReleases" not in about,
          "about_box.cpp: @AyuGramReleases button removed")
    check("CreditsTextArabic" in about and "CreditsTextEnglish" in about,
          "about_box.cpp: bilingual credits present")
    check("github.com/AyuGram/AyuGramDesktop" in about,
          "about_box.cpp: upstream GPL/attribution links kept")

    theme = (root / "Telegram" / "SourceFiles" / "window" / "themes"
             / "window_themes_embedded.cpp").read_text(encoding="utf-8")
    check("PinkGram: fresh installs" in theme,
          "window_themes_embedded.cpp: default pink accent patch present")
    check(theme.count("PinkGram: pink first") == 4,
          "window_themes_embedded.cpp: 4 accent lists reordered")

    bat = root / "Telegram" / "build" / "pinkgram_api_keys.bat"
    check(bat.is_file(), "Telegram/build/pinkgram_api_keys.bat exists")

    # files that intentionally credit AyuGram (written after the walk)
    attribution_files = {
        "README.md", "CREDITS.md",
        "docs/api_credentials.md", "docs/update_system_ar.md",
        "docs/github_publish_ar.md",
        "Telegram/SourceFiles/boxes/about_box.cpp",
    }
    # safety: no request may ever go to a real "pinkgram.one" domain
    dangerous_re = re.compile(
        r"(?:https?://|//)[A-Za-z0-9._-]*pinkgram\.one", re.IGNORECASE)
    dangerous = []
    remaining_unprotected = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        for name in filenames:
            p = Path(dirpath) / name
            if not is_text_file(p):
                continue
            try:
                text = p.read_text(encoding="utf-8", errors="ignore")
            except OSError:
                continue
            rel = str(p.relative_to(root)).replace("\\", "/")
            if dangerous_re.search(text):
                dangerous.append(rel)
            if rel in attribution_files:
                continue
            for line in text.split("\n"):
                if re.search(r"ayugram", line, re.IGNORECASE) \
                        and not line_is_protected(line):
                    remaining_unprotected.append(
                        f"{rel}: {line.strip()[:90]}")
    check(not dangerous, "no 'pinkgram.one' real-domain URLs anywhere "
          + (str(dangerous[:5]) if dangerous else ""))
    if remaining_unprotected:
        print(f"  [WARN] {len(remaining_unprotected)} unprotected lines still "
              "mention ayugram (review them):")
        for s in remaining_unprotected[:15]:
            print("    " + s)
        stats["remaining_ayugram_unprotected"] = remaining_unprotected
    else:
        print("  [PASS] no unprotected 'ayugram' mentions remain")
    return ok


# --------------------------------------------------------------------------
# main
# --------------------------------------------------------------------------
def main() -> int:
    parser = argparse.ArgumentParser(
        description="Rebrand AyuGram Desktop into PinkGram.")
    parser.add_argument("--src", required=True,
                        help="Path to the AyuGramDesktop clone root")
    parser.add_argument("--dry-run", action="store_true",
                        help="Report what would change without writing files")
    args = parser.parse_args()

    root = Path(args.src).resolve()
    if not (root / "Telegram" / "CMakeLists.txt").is_file():
        print(f"[ERROR] {root} does not look like an AyuGramDesktop clone "
              "(Telegram/CMakeLists.txt is missing).")
        return 1
    if not (root / "Telegram" / "SourceFiles" / "ayu").is_dir():
        print(f"[WARN] {root}/Telegram/SourceFiles/ayu not found - "
              "is this really AyuGram and not plain tdesktop?")

    dry = args.dry_run
    print(f"[PinkGram] Rebranding {root}  (dry-run: {dry})")

    # 1) file renames + targeted code patches (anchors are pre-rename)
    rename_xdg_files(root, dry)
    ok_config = patch_config_h(root, dry)
    ok_button = patch_about_box_remove_button(root, dry)
    ok_theme = patch_pink_theme(root, dry)
    ok_update = patch_update_prefix(root, dry)

    # 2) blanket text walk (P0 URL safety + protections + brand rename)
    walk_and_replace(root, dry)

    # 3) post-walk patches (inserted text mentions AyuGram intentionally)
    ok_credits = patch_about_box_credits(root, dry)

    # 4) new files + docs
    write_api_keys_bat(root, dry)
    write_fetch_submodules(root, dry)
    write_api_credentials(root, dry)
    write_update_system_md(root, dry)
    write_github_md(root, dry)
    write_credits(root, dry)
    write_readme(root, dry)

    total_repl = sum(stats["replacements"].values())
    total_pre = sum(stats["pre_replacements"].values())
    print()
    print("=" * 64)
    print("  PinkGram rebranding summary / ملخص إعادة التسمية")
    print("=" * 64)
    print(f"  Files scanned          : {stats['files_scanned']}")
    print(f"  Files modified         : {stats['files_modified']}")
    for old, n in stats["replacements"].items():
        print(f"    {old:10s} -> PinkGram-style : {n}")
    print(f"  Brand replacements     : {total_repl}")
    print(f"  URL safety fixes       : {total_pre} "
          "(update.ayugram.one -> .invalid, one.ayugram -> app.pinkgram)")
    print(f"  Protected lines (GPL)  : {stats['lines_protected']}")
    for r in stats["renamed"]:
        print(f"  Renamed: {r}")
    for p in stats["patches"]:
        print(f"  Patch : {p}")
    print("=" * 64)

    failed = [n for n, ok in [
        ("config.h", ok_config),
        ("about_box button", ok_button),
        ("pink theme", ok_theme),
        ("update prefix", ok_update),
        ("about credits", ok_credits),
    ] if not ok]
    if failed:
        print(f"[WARN] Some patches did not apply: {failed}")
        return 1
    if not verify(root, dry):
        print("[ERROR] Verification failed.")
        return 1
    print("[OK] PinkGram rebranding complete: build with the steps in README.md")
    return 0


if __name__ == "__main__":
    sys.exit(main())
