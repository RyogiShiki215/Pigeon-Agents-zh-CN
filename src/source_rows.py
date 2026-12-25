"""Load numbered translation rows and derive the additional display strings."""

import collections
import csv
import re
from pathlib import Path


# The first three columns are authoritative. M / D records are generated documentation.
def pairs():
    result = {}
    with Path("master.tsv").open("r", encoding="utf-8-sig", newline="") as f:
        rows = csv.reader(f, delimiter="\t")
        if next(rows)[:3] != ["ID", "英文原文", "中文译文"]:
            raise ValueError("总表的前三列必须为 ID、英文原文、中文译文")
        for row in rows:
            if not row or not any(row):
                continue
            sid = row[0].strip()
            if re.fullmatch(r"[MD][0-9]+", sid):
                continue
            if len(row) < 3 or not sid.isdecimal():
                raise ValueError(f"无法识别第 {rows.line_num} 行")
            k = int(sid)
            if k in result or not row[1].strip() or not row[2].strip():
                raise ValueError(f"编号 {k} 重复或缺少原文、译文")
            if any(c in row[1] + row[2] for c in "\t\r\n"):
                raise ValueError(f"编号 {k} 含实际换行或制表符，请使用转义字符")
            result[k] = row[1], row[2]
    if set(result) != set(range(1, 2837)):
        raise ValueError("本版需要 0001 至 2836 的全部词条")
    # Keep the native lookup order of the published 3354 build even after sorting the TSV.
    return {k: result[k] for k in sorted(result, key=lambda x: (x == 2829, x))}


def clean(s):
    return s.replace("\\n", "\n").strip()


values = pairs()
dic = {}
patterns = {}
kept = collections.defaultdict(set)
flags = {}


def static(a, b):
    x, y = a.encode(), b.encode()
    assert x not in dic or dic[x] == y, (a, b)
    dic[x] = y
    kept[x.lower()].add(y)


def pattern(en, zh, types, labels=0):
    assert en.count("{}") == zh.count("{}") == len(types) and 1 <= len(types) <= 5, (en, zh, types)
    assert not any(c in en + zh for c in "\x01\x02")
    fmt = en.format(*types).encode().lower()
    out = zh.format(*types).encode()
    assert fmt not in patterns or out == patterns[fmt], (en, zh)
    patterns[fmt] = out
    flags[fmt] = labels


def label(i):
    return clean(values[i][1])


def original(i):
    return clean(values[i][0])


# '#' matches a numeric field. '~' matches a text field. A mask permits
# known UI labels inside selected fields, never general player names.
formats = {
    2674: "#",
    2675: "##",
    2676: "##",
    2677: "#",
    2678: "#~",
    2679: "#",
    2680: "#~",
    2682: "~",
    2683: "~",
    2684: "~",
    2691: "~",
    2692: "#",
    2693: "~#",
    2694: "~#",
    2695: "#",
    2696: "~",
    2697: "~",
    2701: "~",
    2716: "#",
    2717: "~~",
    2718: "~",
    2721: "#~",
    2722: "#",
    2730: "#",
    2732: "#",
    2733: "#",
    2742: "#",
    2743: "~",
    2744: "~",
    2745: "~",
    2747: "#",
    2749: "~",
    2751: "#",
    2753: "~",
    2754: "~~",
    2755: "~",
    2757: "~",
    2774: "#",
    2775: "~",
    2776: "~",
    2777: "~",
    2778: "#",
    2782: "#",
    2787: "##",
    2788: "~~",
    2789: "#~",
    2791: "#",
    2792: "##",
    2796: "~~",
    2807: "~",
    2808: "~",
    2821: "~",
    2829: "~",
    2831: "#",
    2833: "#",
    2835: "#",
}
label_fields = {
    2678: 2,
    2682: 1,
    2691: 1,
    2696: 1,
    2697: 1,
    2701: 1,
    2717: 1,
    2749: 1,
    2754: 1,
    2788: 3,
}


def marker(a):
    names = (
        "connected to steam",
        "player-hosted",
        "clip recorder",
        "quick match",
        "looking for a match",
        "joining",
        "opening a match",
        "search stopped",
        "spotted by",
        "thrown off the edge",
        "you spotted",
        "you threw",
        "host:",
        "next round in",
    )
    return "~" if a.lower().startswith(names) or a.lower() == "{}'s lobby" else "#"


for i, (a, b) in values.items():
    a, b = clean(a), clean(b)
    if not a or not b:
        continue
    assert a.count("{}") == b.count("{}") and "\x00" not in a + b, (i, a, b)
    if "{}" in a:
        kind = formats.get(i, marker(a) * a.count("{}"))
        assert "#" not in a + b and "~" not in a + b and a.count("{}") <= 5
        pattern(a, b, kind, label_fields.get(i, 0))
    else:
        static(a, b)
static("Pause", label(1281).removesuffix("浏览器"))
static("Exit", label(2325))
static("MINE", dic[b"mine"].decode())
static("Ready", label(1422))
# Keep the HUD's lower-case verb and the title-case result separate.
static("DRAW", label(2389))
static("BOT", label(1013))
static("Bot", label(1013))
pattern("Bot {}", label(1013) + " {}", "#")
pattern("Agent {}", label(2606) + " {}", "#")
for role in (1420, 1419, 2392):
    pattern(original(role) + " {} ms", label(role) + " {} ms", "#")
for s in (" · ", "  ·  ", "   ·   "):
    pattern("Next round {}" + s + "{}", label(2678), "#~", 2)
pattern(original(2717)[:-2], label(2717).rsplit("{}", 1)[0].rstrip(), "~", 1)
# Build titles from supplied map and mode labels. Other variable fields (e.g. names) stay literal.
title_en, title_zh = values[2412]
official_maps = (
    732,
    2376,
    2377,
    2378,
    2379,
    2380,
    2381,
    2410,
    2547,
    2548,
    2549,
    2550,
    2551,
    2552,
    2553,
)
for mode_id in (712, 713, 714):
    mode_en, mode_zh = values[mode_id]
    patterns[title_en.format("~", mode_en).encode().lower()] = title_zh.format(
        "~", mode_zh
    ).encode()
    static("MAP · " + mode_en, label(2249) + " · " + mode_zh)
    static("Quick Match · " + mode_en, label(2411) + " · " + mode_zh)
    for map_id in official_maps:
        map_en, map_zh = values[map_id]
        x = title_en.format(map_en.upper(), mode_en.upper()).encode()
        y = title_zh.format(map_zh, mode_zh).encode()
        assert x not in dic
        dic[x] = y
        kept[x.lower()].add(y)
        static(map_en + " · " + mode_en, map_zh + " · " + mode_zh)
        for priv in (1992, 2372, 2612, 1680):
            static(
                " · ".join([original(priv), map_en, mode_en]),
                " · ".join([label(priv), map_zh, mode_zh]),
            )
for i in (1992, 2372, 2612, 1680):
    for mode in (712, 713, 714):
        pattern(original(i) + " · {} · " + original(mode), label(i) + " · {} · " + label(mode), "~")
for a, b in list(patterns.items()):
    if b"  " in a:
        k = re.sub(b" +", b" ", a)
        if k not in patterns:
            patterns[k] = b
            flags[k] = flags.get(a, 0)
for lang in (1, 2, 3):
    sep = " " * lang + "·" + " " * lang
    for mode in (712, 713, 714):
        static("MAP" + sep + original(mode), label(2249) + " · " + label(mode))
    for role in (1420, 1419, 2392):
        pattern(original(role) + " " * lang + "{} ms", label(role) + " {} ms", "#")


def fnv(s):
    h = 2166136261
    for b in s.lower():
        h = ((h ^ b) * 16777619) & 0xFFFFFFFF
    return h
