"""Write documentation and a round-trippable master table for build 3354."""

import csv
import re
from collections import Counter
from pathlib import Path

from layout import MENU_CREDIT, MENU_PROJECT, button_set, choose, estimate
from source_rows import (
    clean,
    dic,
    flags,
    formats,
    kept,
    label,
    label_fields,
    marker,
    official_maps,
    original,
    patterns,
    title_en,
    values,
)

header = [
    "ID",
    "英文原文",
    "中文译文",
    "记录类型",
    "来源或关联 ID",
    "适用场景",
    "修改前",
    "修改后",
    "说明",
]
rows = []


def change(section, before, after, note, source):
    rows.append([f"M{len(rows) + 1:02}", "", "", "修改记录", source, section, before, after, note])


change(
    "快捷栏第 7 格",
    "1 2 3 4 5 6 〔空〕 8",
    "1 2 3 4 5 6 7 8",
    "补齐普通与高亮状态共用的数字标签，保留原有按键绑定。",
    "build.py",
)
change(
    "鼠标右键与结算",
    f"draw 曾显示为“{label(2389)}”",
    f"draw → {label(2689)}，Draw / DRAW → {label(2389)}",
    "按大小写区分拔枪动作和比赛结果。",
    "2689、2389",
)
change(
    "装扮菜单的 Draw 分类",
    label(2389),
    label(2689),
    "仅此处引用动作词条，其他结算界面仍沿用原译。",
    "2689、2389 · build.py",
)
change(
    "地雷与物品归属",
    "mine 与 Mine 容易混用",
    f"mine / MINE → {label(2690)}，Mine → {label(1516)}",
    "区分道具和归属。",
    "2690、1516",
)
change(
    "Tab 计分板的延迟列",
    "等宽字体缺少中文字形",
    f"host → {label(129)}，bot → {label(1013)}",
    "改用界面字体，保留延迟数字、短横线、颜色和右对齐。",
    "0129、1013、2393 · layout.py",
)
change(
    "对局网络状态",
    "等宽字体缺少中文字形",
    "使用支持中文的界面字体",
    "继续显示实时延迟、丢包和房主信息。",
    "2789、2791、2792 · layout.py",
)
change(
    "击倒回放",
    "回放标识与网络信息可能重叠",
    "回放时网络信息下移两个行高",
    "平时位置不变。",
    "layout.py",
)
sz, pad = choose()
widths, total = estimate(sz, pad, 6, button_set())
change(
    "大厅底部按钮",
    "字号 15，横向留白 22，间距 8",
    f"字号 {sz:g}，横向留白 {pad:g}，间距 6",
    f"高度仍为 34。按当前译文估算，最宽一组占 {total} / 436 逻辑像素。",
    "2714、1842、2571、2575、1421、1422、2730 · layout.py",
)
change(
    "界面字体",
    "Tahoma、Tahoma Bold、Consolas",
    "微软雅黑常规和粗体",
    "读取 Windows 系统的 msyh.ttc 与 msyhbd.ttc。",
    "build.py",
)
change(
    "密码提示", "原图标字体缺少锁形符号", "补齐 🔒 字形", "保留原有图标。", "1416 · lockglyph.py"
)
change(
    "文字显示",
    "英文界面文案",
    "按词条及模板替换显示文字",
    "分段保留原样式、首尾空白和未匹配的内容。跳过可编辑输入框。",
    "localize.c",
)
change(
    "动态文字",
    "带数字、按键或名字的英文提示",
    "按原顺序代入 {}",
    "仅指定字段继续匹配界面词条，保留一般玩家名，单独处理带编号的 Bot。",
    "source_rows.py、localize.c",
)
change(
    "地图和模式标题",
    "地图名、玩法和房间权限分段组合",
    "复用原表中的名称及标题模板",
    "预设地图采用对应译名，自定义地图名按原文传入。具体组合见 D 开头的记录。",
    "2412、0712–0714 · source_rows.py",
)
change(
    "单文件发布",
    "原版 1.015（3354）",
    "pigeon.exe",
    "词条与显示代码内置在 EXE 中。运行时无需读取译表，仍使用原游戏配套文件。",
    "build.py、link.ld",
)
change(
    "主页汉化声明",
    "左上角版本标签",
    MENU_CREDIT + " / " + MENU_PROJECT,
    "沿用版本标签的单行字号与底色。切换页面或打开选项、退出确认时隐藏。",
    "layout.py、build.py",
)
changes = len(rows)


def batch(k):
    if k <= 2322:
        return "初始汉化表"
    if k <= 2673:
        return "待补译 · 简体中文"
    if k <= 2828:
        return "对局补译汇总 · 简体中文"
    return "对局补译 · 聊天提示" if k == 2829 else "对局补译 · 击倒提示"


contexts = {
    129: "Tab 计分板与房主标识",
    1013: "Tab 计分板与机器人标识",
    1416: "密码提示",
    1516: "物品归属",
    2389: "比赛结算",
    2393: "Tab 计分板",
    2401: "快捷栏设置",
    2412: "快速对局标题",
    2689: "鼠标右键与装扮动作",
    2690: "地雷道具",
    2696: "计分板提示",
    2697: "计分板提示",
    2730: "大厅房主操作",
    2829: "对局左下角聊天提示",
}
notes = {
    2389: "比赛结果使用 Draw / DRAW。装扮动作另见 2689。",
    2689: "右键动作使用小写 draw。装扮菜单的 Draw 也引用此行。",
    2690: "大写 MINE 也使用此行。首字母大写的 Mine 见 1516。",
    1516: "地雷道具见 2690。",
    2393: "房主与机器人分别使用 0129、1013。",
    2401: "快捷栏数字 7 的显示修复见 M01。",
    2829: "{} 取当前聊天键，默认是 Enter。",
    2412: "两个变量依次为地图、玩法。",
}
bands = [
    (2323, 2339, "主菜单与设置"),
    (2340, 2364, "操作与按键"),
    (2365, 2369, "声音设置"),
    (2370, 2371, "问题反馈"),
    (2372, 2375, "房间设置"),
    (2376, 2381, "地图名称"),
    (2382, 2386, "对局与地图"),
    (2387, 2388, "装扮"),
    (2392, 2396, "房间列表"),
    (2398, 2415, "界面与房间信息"),
    (2416, 2515, "设置与说明"),
    (2516, 2517, "连接提示"),
    (2518, 2520, "问题反馈"),
    (2521, 2526, "设置说明"),
    (2527, 2543, "操作与按键"),
    (2544, 2546, "玩法名称"),
    (2547, 2554, "地图名称"),
    (2555, 2558, "装扮与收藏"),
    (2559, 2566, "房间列表"),
    (2571, 2576, "地图编辑"),
    (2577, 2583, "大厅与对局"),
    (2584, 2586, "在线状态"),
    (2588, 2592, "好友与匹配"),
    (2597, 2597, "聊天提示"),
    (2600, 2601, "好友列表"),
    (2605, 2611, "对局信息与操作"),
    (2612, 2612, "房间权限"),
    (2613, 2618, "对局状态"),
    (2619, 2620, "自由视角操作"),
    (2625, 2641, "装备与物品"),
    (2642, 2649, "对局提示"),
    (2650, 2656, "地图统计"),
    (2657, 2673, "地图编辑"),
    (2674, 2687, "回合与结算"),
    (2688, 2699, "对局操作与提示"),
    (2700, 2707, "物品与制作"),
    (2708, 2714, "暂停菜单与大厅"),
    (2715, 2731, "房间与组队"),
    (2732, 2737, "对局规则"),
    (2738, 2766, "回放与场景事件"),
    (2767, 2773, "动作中断提示"),
    (2774, 2779, "片段录制"),
    (2780, 2782, "大厅聊天与建房"),
    (2783, 2785, "动作轮盘"),
    (2786, 2788, "物品与弹药"),
    (2789, 2795, "网络与房间状态"),
    (2796, 2796, "场景事件"),
    (2797, 2803, "暂停与回放"),
    (2804, 2808, "房间与联机"),
    (2809, 2810, "地雷状态"),
    (2811, 2814, "动作中断提示"),
    (2815, 2821, "组队与联机"),
    (2822, 2828, "装备与装扮"),
    (2830, 2836, "右侧击倒记录"),
]
for i in official_maps:
    contexts[i] = "地图名称"
for i in [712, 713, 714]:
    contexts[i] = "玩法名称"


def context(k):
    return contexts.get(k, next((s for a, b, s in bands if a <= k <= b), ""))


def fieldnote(types, mask):
    return (
        "变量依次为"
        + "、".join(
            "数字" if t == "#" else "界面词条或文本" if mask & (1 << i) else "文本"
            for i, t in enumerate(types)
        )
        + "。"
    )


static_keys = set()
pattern_keys = set()
for k, (a, b) in sorted(values.items()):
    note = notes.get(k, "")
    kind = "保留原文" if a == b else "译文"
    x = clean(a)
    if "{}" in x:
        types = formats.get(k, marker(x) * x.count("{}"))
        kind = "动态译文"
        pattern_keys.add(x.format(*types).encode().lower())
        if not note:
            note = fieldnote(types, label_fields.get(k, 0))
    else:
        static_keys.add(x.encode())
        if not note and len(kept[x.encode().lower()]) > 1:
            note = "区分大小写。"
    if "\\n" in a or "\\n" in b:
        note += "表中的 \\n 表示换行。"
    rows.append([f"{k:04}", a, b, kind, batch(k), context(k), "", "", note])
assert len(static_keys) + len(pattern_keys) == len(values)
assert static_keys <= set(dic) and pattern_keys <= set(patterns)

# Collect only additional keys in the compiled lookup tables, using the original capitalization for display.
meta = {}


def ref(a, ids, scene, detail=""):
    meta[a.encode()] = ("、".join(f"{i:04}" for i in ids), scene, detail)


for name, i in [
    ("Pause", 1281),
    ("Exit", 2325),
    ("MINE", 2690),
    ("Ready", 1422),
    ("DRAW", 2389),
    ("BOT", 1013),
    ("Bot", 1013),
]:
    ref(
        name,
        [i],
        {
            1281: "暂停菜单",
            2325: "退出操作",
            2690: "地雷道具",
            1422: "准备状态",
            2389: "比赛结算",
            1013: "机器人标识",
        }[i],
        "从既有译文中提取。" if name == "Pause" else "复用对应词条。",
    )
for mode in (712, 713, 714):
    m = original(mode)
    for n in (1, 2, 3):
        ref("MAP" + " " * n + "·" + " " * n + m, [2249, mode], "地图与玩法")
    ref("Quick Match · " + m, [2411, mode], "快速对局与玩法")
    for i in official_maps:
        map_name = original(i)
        ref(title_en.format(map_name.upper(), m.upper()), [2412, i, mode], "快速对局标题")
        ref(map_name + " · " + m, [i, mode], "地图与玩法")
        for j in (1992, 2372, 2612, 1680):
            ref(" · ".join([original(j), map_name, m]), [j, i, mode], "房间权限、地图与玩法")
pmeta = {}


def pref(a, ids, scene):
    key = a.encode().lower()
    if key not in pattern_keys:
        pmeta[key] = (a, "、".join(f"{i:04}" for i in ids), scene)


pref("Bot #", [1013], "机器人编号")
pref("Agent #", [2606], "特工编号")
for i in (1420, 1419, 2392):
    for n in range(1, 4):
        pref(original(i) + " " * n + "# ms", [i], "房间延迟")
for n in (1, 2):
    pref("NEXT ROUND #" + " " * n + "·" + " " * n + "~", [2678], "回合提示的空格变体")
pref(original(2717)[:-2].replace("{}", "~"), [2717], "无尾缀的等待提示")
for mode in (712, 713, 714):
    pref(title_en.format("~", original(mode)), [2412, mode], "自定义地图的快速对局标题")
    for j in (1992, 2372, 2612, 1680):
        pref(original(j) + " · ~ · " + original(mode), [j, mode], "房间权限、自定义地图与玩法")
for i, (a, b) in values.items():
    if "{}" in a and "  " in a:
        fmt = original(i).format(*formats.get(i, marker(a) * a.count("{}")))
        pref(re.sub(" +", " ", fmt), [i], "空格变体")
assert set(meta) == set(dic) - static_keys
assert set(pmeta) == set(patterns) - pattern_keys
derived = 0
for key, (source, scene, note) in meta.items():
    derived += 1
    rows.append(
        [
            f"D{derived:03}",
            key.decode(),
            dic[key].decode(),
            "程序复用" if note else "程序组合",
            source,
            scene,
            "",
            "",
            note or "由关联词条拼接。",
        ]
    )
for key, (en, source, scene) in pmeta.items():
    derived += 1
    types = "".join(t for t in en if t in "#~")
    zh = patterns[key].decode()
    assert types == "".join(t for t in zh if t in "#~")
    rows.append(
        [
            f"D{derived:03}",
            re.sub("[#~]", "{}", en),
            re.sub("[#~]", "{}", zh),
            "程序模板",
            source,
            scene,
            "",
            "",
            fieldnote(types, flags.get(key, 0)),
        ]
    )
assert len({r[0] for r in rows}) == len(rows) == len(dic) + len(patterns) + changes
assert all(len(r) == len(header) and r[1].count("{}") == r[2].count("{}") for r in rows)
with Path("summary.tsv").open("w", encoding="utf-8-sig", newline="") as f:
    w = csv.writer(f, delimiter="\t", lineterminator="\r\n")
    w.writerow(header)
    w.writerows(rows)
with Path("summary.tsv").open("r", encoding="utf-8-sig", newline="") as f:
    assert list(csv.reader(f, delimiter="\t")) == [header] + rows
print("Records:", dict(Counter(r[3] for r in rows)))
