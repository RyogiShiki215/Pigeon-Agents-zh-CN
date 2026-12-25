"""Build and verify the Simplified Chinese patch for Pigeon Agents 1.015 (3354)."""

import argparse
import hashlib
import os
import shutil
import subprocess
import sys
import tempfile
from importlib.util import find_spec
from pathlib import Path

ROOT = Path(__file__).resolve().parent
TABLE = "Pigeon_Agents_汉化与修改汇总.tsv"
ORIGINAL = "C293D679C2AE4837D6844EC6C281EBE44D9F2ED8CC65E2C57A0810E1DF426895"
STAGES = ("summary.py", "build.py", "validate.py", "font_check.py")
SOURCES = STAGES + (
    "base.py",
    "layout.py",
    "source_rows.py",
    "lockglyph.py",
    "localize.c",
    "mock.c",
    "link.ld",
)


def sha256(file):
    with file.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest().upper()


def check_environment():
    if sys.platform != "win32" or sys.maxsize < 2**32:
        raise SystemExit("请使用 Windows 64 位版 Python 3.11。")
    packages = {"pefile": "pefile", "PIL": "Pillow", "fontTools": "fonttools", "unicorn": "unicorn"}
    missing = [name for module, name in packages.items() if find_spec(module) is None]
    if missing:
        raise SystemExit("请按 README 安装依赖。当前缺少 " + "、".join(missing))
    fonts = Path(os.environ["SystemRoot"]) / "Fonts"
    if not all((fonts / name).is_file() for name in ("msyh.ttc", "msyhbd.ttc")):
        raise SystemExit("缺少微软雅黑常规或粗体，请先安装 Windows 简体中文字体。")
    if not all(shutil.which(name) for name in ("gcc", "ld")):
        raise SystemExit("请将 MinGW-w64 的 gcc 和 ld 加入 PATH。")
    target = subprocess.check_output(["gcc", "-dumpmachine"], text=True).strip()
    if target != "x86_64-w64-mingw32":
        raise SystemExit("请使用目标为 x86_64-w64-mingw32 的 MinGW-w64。")
    for file in [ROOT / TABLE, *(ROOT / "src" / name for name in SOURCES)]:
        if not file.is_file():
            raise SystemExit("缺少项目文件 " + file.name)


def choose_path(*, output=False):
    try:
        from tkinter import Tk, filedialog
    except ImportError:
        raise SystemExit(
            "请安装 Python 的 Tcl/Tk 组件，或使用 --game 和 --out 指定文件及输出目录。"
        )
    root = Tk()
    root.withdraw()
    try:
        if output:
            path = filedialog.askdirectory(
                parent=root, title="选择空文件夹保存汉化版，请勿选择游戏目录"
            )
        else:
            path = filedialog.askopenfilename(
                parent=root,
                title="选择原版 Pigeon Agents 1.015（3354）",
                filetypes=[("Pigeon Agents", "pigeon.exe"), ("EXE", "*.exe")],
            )
    finally:
        root.destroy()
    if not path:
        raise SystemExit("操作已取消。")
    return Path(path)


def export(source, destination):
    # Exclusive creation also protects the original if the selected folder changed.
    with source.open("rb") as src, destination.open("xb") as dst:
        shutil.copyfileobj(src, dst)
    if sha256(source) != sha256(destination):
        raise SystemExit("文件写入校验失败，请勿使用生成的文件。")


def build(game, output, tmp):
    for name in SOURCES:
        shutil.copyfile(ROOT / "src" / name, tmp / name)
    (tmp / "game").mkdir()
    shutil.copyfile(game, tmp / "game" / "pigeon.exe")
    shutil.copyfile(ROOT / TABLE, tmp / "master.tsv")
    env = os.environ.copy()
    env.pop("PYTHONOPTIMIZE", None)  # The validation scripts require assertions.
    for script in STAGES:
        print("运行", script, flush=True)
        subprocess.run([sys.executable, "-B", "-X", "utf8", script], cwd=tmp, env=env, check=True)

    candidate = tmp / "candidate" / "pigeon.exe"
    print("汉化版 SHA-256", sha256(candidate))
    refreshed = tmp / "summary.tsv"
    changed = refreshed.read_text("utf-8-sig") != (tmp / "master.tsv").read_text("utf-8-sig")
    if output is None:
        print("离线检查通过，未导出文件。")
        if changed:
            print("译表的说明或派生记录有更新，正常构建时会另存新表。")
        return
    output.mkdir(parents=True, exist_ok=True)
    if changed:
        export(refreshed, output / TABLE)
        print("已另存更新后的汇总表。")
    export(candidate, output / "pigeon.exe")
    print("构建完成，请在所选文件夹中查看 pigeon.exe。")


def main():
    parser = argparse.ArgumentParser(
        description="离线构建 Pigeon Agents 1.015（3354）简体中文汉化。"
    )
    parser.add_argument("--game", type=Path, help="原版 pigeon.exe，省略时弹窗选择")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--out", type=Path, help="保存汉化版的文件夹，省略时弹窗选择")
    mode.add_argument("--check", action="store_true", help="只构建并验证，不导出文件")
    args = parser.parse_args()
    if sys.version_info[:2] != (3, 11):
        parser.error("请使用 Python 3.11。")
    game = args.game or choose_path()
    if not game.is_file():
        parser.error("找不到原版 pigeon.exe。")
    if sha256(game) != ORIGINAL:
        parser.error("文件校验不符，请选择未经修改的 Windows 64 位原版 1.015（3354）。")
    output = None if args.check else args.out or choose_path(output=True)
    if output is not None:
        if output.exists() and not output.is_dir():
            parser.error("请指定输出文件夹。")
        if (output / "pigeon.exe").exists() or (output / TABLE).exists():
            parser.error("该目录已有同名文件，请另选空文件夹。")
    check_environment()
    with tempfile.TemporaryDirectory(prefix="pigeon-3354-") as folder:
        build(game, output, Path(folder))


if __name__ == "__main__":
    try:
        main()
    except subprocess.CalledProcessError as error:
        raise SystemExit(f"构建已停止，返回码 {error.returncode}。请查看上方错误提示。")
    except OSError as error:
        raise SystemExit(f"文件操作失败（{error.errno}），请检查文件权限和磁盘空间。")
