#!/usr/bin/env python3
"""Cross-platform chapter / style-kit initializer (Windows, macOS, Linux).

Equivalent to ./new-chapter.sh without requiring bash or /dev/tty.

Usage:
  python new-chapter.py 3 --style archival --pdf "C:\\path\\to\\genius-makers.pdf"
  python new-chapter.py prologue --style paper --pdf ~/Downloads/genius-makers.pdf
  python new-chapter.py style --style archival
  python new-chapter.py style --revision --style editorial
"""
import argparse
import datetime
import glob
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys

VALID_STYLES = ("archival", "paper", "editorial", "miniature")
STYLE_NAMES = {
    "archival": "档案纪实",
    "paper": "纸本世界",
    "editorial": "编辑插画",
    "miniature": "桌面微缩模型",
}


def sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def prompt_style(current: str) -> str:
    if not sys.stdin.isatty():
        sys.exit("请用 --style 指定风格：archival | paper | editorial | miniature")
    print("")
    if current:
        print(f"当前全书风格：{current}")
    else:
        print("全书风格还没选定。选定后全书只做这一种（规格见 book-style/STYLE_CONTROL.md）：")
    print("  1) archival   档案纪实：提炼自 Gemini 版第一章，锤纹钢柜、清漆木、黄铜、暖灯光池配冷窗光，轻微胶片感")
    print("  2) paper      纸本世界：立体书纸艺模型，纸偶人物，年代靠印刷工艺区分")
    print("  3) editorial  编辑插画：杂志插画立起来，有限色板、两段明暗、细描边、颗粒")
    print("  4) miniature  桌面微缩模型：上色模型、展柜灯、移轴景深")
    try:
        choice = input("请输入 1-4：").strip()
    except EOFError:
        sys.exit("无法交互输入。请改用：python new-chapter.py <章节或 style> --style archival|paper|editorial|miniature")
    mapping = {"1": "archival", "2": "paper", "3": "editorial", "4": "miniature"}
    if choice not in mapping:
        sys.exit("没有选择，已取消")
    return mapping[choice]


def create_project(ws: str, target: str, rev: bool = False, style: str = "", pdf_arg: str = "") -> str:
    ws = os.path.abspath(ws)
    arg = target.strip().lower()
    book = os.path.join(ws, "book")
    sel_path = os.path.join(ws, "book-style", "SELECTION.json")
    lock_path = os.path.join(ws, "book-style", "LOCK.json")

    current = ""
    if os.path.exists(sel_path):
        with open(sel_path, encoding="utf-8") as f:
            current = json.load(f).get("style", "")

    need_choice = (not current) or (arg == "style" and rev)
    if need_choice and not style:
        style = prompt_style(current)

    if style:
        if style not in VALID_STYLES:
            sys.exit("风格只能是 archival | paper | editorial | miniature")
        if current and style != current and not (arg == "style" and rev):
            sys.exit(f"全书已经选定 {current}。要更换风格，请用：python new-chapter.py style --revision")
    else:
        style = current

    # Locate PDF: --pdf > book/LOCAL_BOOK.json > book/source/*.pdf
    local_book = os.path.join(book, "LOCAL_BOOK.json")
    pdf = None
    if pdf_arg:
        pdf = os.path.abspath(os.path.expanduser(pdf_arg))
        if not os.path.exists(pdf):
            sys.exit(f"找不到 PDF：{pdf}")
    elif os.path.exists(local_book):
        with open(local_book, encoding="utf-8") as f:
            cand = json.load(f).get("pdf_path")
        if cand and os.path.exists(cand):
            pdf = cand
    if pdf is None:
        found_pdfs = sorted(glob.glob(os.path.join(book, "source", "*.pdf")))
        if found_pdfs:
            pdf = found_pdfs[0]
    if pdf is None and arg != "style":
        sys.exit("还不知道书的 PDF 在哪里。请加 --pdf <路径>（之后会记住），或把 PDF 放进 book/source/。")

    cmap_path = os.path.join(book, "chapter-map.json")
    today = datetime.date.today().isoformat()
    if pdf:
        fp = sha256_file(pdf)
        local_map = os.path.join(book, "chapter-map.local.json")

        def local_ok() -> bool:
            if not os.path.exists(local_map):
                return False
            with open(local_map, encoding="utf-8") as f:
                return json.load(f).get("local_edition", {}).get("sha256") == fp

        if not local_ok():
            print("正在核对这份 PDF 的章节页码……")
            env = {**os.environ, "PYTHONUTF8": "1"}
            r = subprocess.run(
                [sys.executable, os.path.join(book, "verify_book.py"), pdf],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                env=env,
            )
            out = (r.stdout or "").strip()
            print(out.splitlines()[0] if out else (r.stderr or "").strip())
            if r.returncode == 2:
                print("（无法自动核对，先用参考页码；章节开工时 P0 会再核对。）")
            elif r.returncode == 1 and "问题：" in out:
                print("问题：" + out.split("问题：", 1)[-1])
        if local_ok():
            cmap_path = local_map
        with open(local_book, "w", encoding="utf-8") as f:
            json.dump(
                {"pdf_path": pdf, "sha256": fp, "map": os.path.basename(cmap_path), "date": today},
                f,
                ensure_ascii=False,
                indent=2,
            )

    with open(cmap_path, encoding="utf-8") as f:
        cmap = json.load(f)

    if arg == "style":
        if os.path.exists(lock_path) and not rev:
            sys.exit("风格工具包已经锁定（book-style/LOCK.json 存在）。要换风格或按新规格重建，请用：python new-chapter.py style --revision")
        dirname = "style-revision" if rev else "style"
        n = 1
        while os.path.exists(os.path.join(ws, "chapters", dirname if n == 1 else f"{dirname}-{n}")):
            n += 1
        if n > 1:
            dirname = f"{dirname}-{n}"
        label = "风格工具包" + ("改版" if rev else "")
        info = {
            "mode": "style",
            "style_revision": rev,
            "chapter_id": None,
            "app_port": 4391 if rev else 4390,
            "play_port": 4491 if rev else 4490,
            "title": label,
        }
    else:
        cid = "prologue" if arg in ("0", "00", "prologue") else (arg.lstrip("0") or "0")
        matches = [c for c in cmap["chapters"] if c["id"] == cid]
        if not matches:
            sys.exit("找不到这一章。可用：prologue（或0）、1–21、style")
        c = matches[0]
        slug = re.sub(r"[^a-z0-9]+", "-", c["title"].lower()).strip("-")
        dirname = f"ch{c['number']:02d}-{slug}"
        label = "序章" if c["id"] == "prologue" else f"第 {c['number']} 章 {c['title']}"
        info = {
            "mode": "chapter",
            "style_revision": False,
            "chapter_id": c["id"],
            "chapter_number": c["number"],
            "title": c["title"],
            "subtitle": c.get("subtitle"),
            "epigraph": c.get("epigraph") or c.get("date_line"),
            "part": c.get("part"),
            "body_pages": c["body_pages"],
            "notes_pages": c["notes_pages"],
            "next_chapter_first_page": c.get("next_chapter_first_page"),
            "app_port": 4300 + c["number"],
            "play_port": 4400 + c["number"],
        }

    dest = os.path.join(ws, "chapters", dirname)
    if os.path.exists(dest):
        sys.exit(f"{dest} 已存在。要重做，请先把旧文件夹改名或移走。")

    old_sel = None
    if os.path.exists(sel_path):
        with open(sel_path, encoding="utf-8") as f:
            old_sel = json.load(f)
    if old_sel is None or (arg == "style" and rev and old_sel.get("style") != style):
        with open(os.path.join(ws, "book-style", "style.tokens.json"), encoding="utf-8") as f:
            sv = json.load(f).get("version")
        with open(sel_path, "w", encoding="utf-8") as f:
            json.dump(
                {"style": style, "chosen_by": "user", "date": today, "style_control_version": sv, "previous": old_sel},
                f,
                ensure_ascii=False,
                indent=2,
            )
        print(f"已记录全书风格：{style}（{STYLE_NAMES[style]}）→ book-style/SELECTION.json")

    shutil.copytree(os.path.join(ws, "template"), dest)
    info.update(
        {
            "selected_style": style,
            "workspace": ws,
            "pdf_path": pdf,
            "page_map": os.path.relpath(cmap_path, ws).replace("\\", "/"),
            "project_dir": dest,
            "read_playbook": True,
            "created": today,
        }
    )

    with open(os.path.join(dest, "INPUT.md"), "w", encoding="utf-8") as f:
        f.write(f"# 本次输入：{label}\n\n由 `new-chapter.py` 于 {today} 生成。编排者以下面的 JSON 为准。\n\n```json\n")
        f.write(json.dumps(info, ensure_ascii=False, indent=2))
        f.write(
            "\n```\n\n- 页码是这份 PDF 的物理页码，来自 `" + info["page_map"] + "`；P0 会再核对一次章节边界。\n"
            f"- 全书风格：`{style}`（{STYLE_NAMES[style]}），以 `book-style/SELECTION.json` 为准，循环不能更改。\n"
            "- `read_playbook`：是否读取工作区 `playbook/` 中其他项目留下的流程经验（只含流程，不含章节内容）。想让本章完全独立，就改成 `false`。\n"
            f"- 体验服务：http://127.0.0.1:{info['app_port']} ；试玩服务端口 {info['play_port']}。\n"
        )

    stylenote = f"全书风格已选定为 {style}（{STYLE_NAMES[style]}），见 book-style/SELECTION.json；规格在 book-style/STYLE_CONTROL.md。不要选择或更换风格。"
    if info["mode"] == "chapter":
        task = f"本次要做的是《Genius Makers》{label}"
        flow = (
            "然后从 loop/LOOP.md 附录A开始执行：先完成 P0（能力自检——包括判定生图路线 image_first 或 spec_only——、安装依赖、按 INPUT.md 中的 pdf_path 与 page_map 抽取并核对本章正文与注释、搭好 tools/ 工具链，把实测可用的命令写进 state/capabilities.json；P0 需要联网，请在这个会话里完成）；"
            "再进入 P1 章节规划——按 loop/PLANNING.md 把这一章读透，做出规划、派生宪法、学习目标与机制测试计划；"
            "之后按 LOOP.md 第6节逐轮推进 P2 及以后各阶段。" + stylenote + "风格工具包还没锁定时，按 LOOP.md 5.K 处理；有生图能力时按 5.R 先图后模。"
        )
    else:
        task = "本次只做风格工具包" + ("（改版）" if rev else "") + "（mode=style）"
        flow = (
            "然后从 loop/LOOP.md 附录A开始执行：先完成 P0（能力自检——包括判定生图路线 image_first 或 spec_only——、安装依赖、搭好 tools/ 工具链；P0 需要联网，请在这个会话里完成），"
            "再执行 LOOP.md 5.K 的 PK 阶段：只实现选定的这一种风格。有生图能力时按 5.R 先为 SETTINGS_ATLAS.md 的 T1–T8 生成并审过参考图、再按图建模；没有就直接按文字规格建模。测试场景经独立评审后锁定。"
            + stylenote
            + "规格有缺口就按风格控制第10节处理并写进 OPEN_QUESTIONS.md。"
        )

    prompt = f"""你是这个项目的编排者。请先读本目录的 INPUT.md（{task}），再读 AGENTS.md，并按其中的顺序读 loop/ 下的规范和工作区 book/、book-style/ 下的全书文件。

{flow}

不要停下来问我。整个过程全自动、预算无上限；唯一的停止规则是 LOOP.md 第7节：连续多轮无进展就结束当前阶段、进入下一阶段，打磨阶段停滞后进入终审交付。每轮开始先按 LOOP.md R0 取得轮次锁。

边界：不要读取工作区 chapters/ 下其他项目的任何文件；不要修改 book-style/ 下的风格控制、风格选择与已锁定的工具包；不要修改工作区以外的任何文件，包括原书 PDF。每轮结束都把状态写回 state/、HANDOFF.md、LOG.md、progress.html。

如果你判断 P0 之后改用无人值守长跑更稳（每轮一个新会话），先按实测修好 tools/drive.sh 里的命令，在 HANDOFF.md 写明，然后用一句话告诉我怎么运行它。"""

    with open(os.path.join(dest, "START.md"), "w", encoding="utf-8") as f:
        f.write(
            f"# 启动说明 · {label}（风格：{STYLE_NAMES[style]}）\n\n"
            "把下面这段 prompt 整段粘贴给 Codex（终端里运行 `codex`，或在 Codex 桌面版里把本文件夹添加为项目、以本地方式新建线程）：\n\n"
            "```\n" + prompt + "\n```\n\n"
            f"看进度：`HANDOFF.md`、`progress.html`；体验当前最好的版本：在本文件夹运行 `npm start`，打开 http://127.0.0.1:{info['app_port']} ；想插话：写一个 `.md` 放进 `feedback/`。\n"
        )

    print(f"已创建：{dest}")
    print("下一步：把这个文件夹交给 Codex，粘贴 START.md 里的启动 prompt。")
    return dest


def main(argv=None):
    parser = argparse.ArgumentParser(description="Create a chapter or style-kit project (cross-platform).")
    parser.add_argument("target", help="prologue (or 0), 1-21, or style")
    parser.add_argument("--revision", action="store_true", help="Rebuild style kit with a new style or spec")
    parser.add_argument("--style", "--skin", dest="style", default="", help="archival | paper | editorial | miniature")
    parser.add_argument("--pdf", default="", help="Path to your local copy of Genius Makers PDF")
    args = parser.parse_args(argv)
    ws = os.path.dirname(os.path.abspath(__file__))
    create_project(ws, args.target, rev=args.revision, style=args.style, pdf_arg=args.pdf)


if __name__ == "__main__":
    main()
