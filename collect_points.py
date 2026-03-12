import json
import time
from pathlib import Path

import pyautogui

OUT = Path("config.json")

def countdown(sec=3, msg="请切到目标窗口"):
    print(msg)
    for i in range(sec, 0, -1):
        print(f"{i}...")
        time.sleep(1)

def wait_point(name, tip):
    input(f"\n[{name}] {tip}\n准备好后按 Enter 开始倒计时...")
    countdown(3, f"[{name}] 倒计时结束时读取鼠标位置，请把鼠标停在目标点上")
    x, y = pyautogui.position()
    print(f"[{name}] 已记录: ({x}, {y})")
    return [x, y]

def wait_region(name, tip):
    print(f"\n[{name}] {tip}")
    print("先记录左上角，再记录右下角。")

    input("把鼠标移到 左上角 后按 Enter...")
    countdown(3, "读取左上角坐标")
    x1, y1 = pyautogui.position()
    print(f"左上角: ({x1}, {y1})")

    input("把鼠标移到 右下角 后按 Enter...")
    countdown(3, "读取右下角坐标")
    x2, y2 = pyautogui.position()
    print(f"右下角: ({x2}, {y2})")

    left = min(x1, x2)
    top = min(y1, y2)
    width = abs(x2 - x1)
    height = abs(y2 - y1)
    region = [left, top, width, height]
    print(f"[{name}] 已记录 region: {region}")
    return region

def main():
    print("=== MuMu MOOC 坐标采集工具 ===")
    print("说明：每一步会倒计时 3 秒，倒计时结束时自动读取当前鼠标位置。")
    print("请先打开 MuMu，并把窗口固定好，不要再移动。")

    config = {
        "confidence": 0.82,
        "check_interval": 0.7,
    }

    # 1) 安卓画面区域 / 模拟器有效区域
    config["emu_region"] = wait_region(
        "emu_region",
        "请框出 MuMu 中安卓画面的有效区域（不是整个桌面，也尽量不是模拟器外壳）。"
    )

    # 2) 题目弹窗区域（建议在弹题出现时采）
    config["popup_region"] = wait_region(
        "popup_region",
        "请框出题目白色弹窗的大致区域。"
    )

    # 3) 提示浮层区域（可选，但建议采）
    print("\n如果你现在能让“未作答的弹题不能关闭”那个灰色提示出现，就继续采 tip_region。")
    choose = input("是否采集 tip_region？(y/n): ").strip().lower()
    if choose == "y":
        config["tip_region"] = wait_region(
            "tip_region",
            "请框出灰色提示浮层的大致区域。"
        )
    else:
        config["tip_region"] = None

    # 4) 选项点击点
    print("\n接下来记录选项点击点。建议把鼠标停在每一行选项的“中左部”，不要点最边缘。")
    option_points = {}
    option_points["A"] = wait_point("A", "请把鼠标移到 A 选项可点击区域上")
    option_points["B"] = wait_point("B", "请把鼠标移到 B 选项可点击区域上")
    option_points["C"] = wait_point("C", "请把鼠标移到 C 选项可点击区域上")

    has_d = input("\n当前页面有没有 D 选项需要采集？(y/n): ").strip().lower()
    if has_d == "y":
        option_points["D"] = wait_point("D", "请把鼠标移到 D 选项可点击区域上")
    else:
        option_points["D"] = None

    config["option_points"] = option_points

    # 5) 关闭按钮
    config["close_point"] = wait_point(
        "close_point",
        "请把鼠标移到右上角“关闭”按钮上"
    )

    # 输出
    OUT.write_text(json.dumps(config, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\n已保存到: {OUT.resolve()}")
    print("内容如下：")
    print(json.dumps(config, ensure_ascii=False, indent=2))

if __name__ == "__main__":
    main()