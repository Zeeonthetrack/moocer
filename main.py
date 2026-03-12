import json
import os
import time
import random
from pathlib import Path

import pyautogui

pyautogui.FAILSAFE = True
pyautogui.PAUSE = 0.2

BASE_DIR = Path(__file__).parent
TPL_DIR = BASE_DIR / "templates"
CFG_PATH = BASE_DIR / "config.json"

QUESTION_TEMPLATE = "question_popup.png"
UNANSWERED_TEMPLATE = "unanswered_option.png"
CLOSE_TEMPLATE = "close_text.png"
CANNOT_CLOSE_TEMPLATE = "cannot_close_tip.png"


def log(msg: str):
    print(time.strftime("[%H:%M:%S]"), msg, flush=True)


def load_config():
    with open(CFG_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


cfg = load_config()
EMU_REGION = tuple(cfg["emu_region"]) if cfg.get("emu_region") else None
POPUP_REGION = tuple(cfg["popup_region"]) if cfg.get("popup_region") else EMU_REGION
TIP_REGION = tuple(cfg["tip_region"]) if cfg.get("tip_region") else EMU_REGION
OPTION_POINTS = cfg["option_points"]
CLOSE_POINT = cfg["close_point"]
CONFIDENCE = cfg.get("confidence", 0.82)
CHECK_INTERVAL = cfg.get("check_interval", 0.7)


def locate_center(img_name, confidence=CONFIDENCE, region=None):
    path = str(TPL_DIR / img_name)
    if not os.path.exists(path):
        log(f"模板不存在: {path}")
        return None
    try:
        return pyautogui.locateCenterOnScreen(path, confidence=confidence, region=region)
    except Exception as e:
        log(f"识图异常 {img_name}: {e}")
        return None


def human_click(x, y, jitter=4):
    tx = x + random.randint(-jitter, jitter)
    ty = y + random.randint(-jitter, jitter)
    log(f"点击坐标: ({tx}, {ty})")
    pyautogui.moveTo(tx, ty, duration=random.uniform(0.08, 0.18))
    pyautogui.click()


def has_question():
    p = locate_center(QUESTION_TEMPLATE, confidence=0.75, region=POPUP_REGION)
    if p:
        log(f"检测到题目弹窗: {p}")
    else:
        log("未检测到题目弹窗")
    return p


def has_unanswered():
    p = locate_center(UNANSWERED_TEMPLATE, confidence=0.75, region=POPUP_REGION)
    if p:
        log(f"检测到未作答特征: {p}")
    else:
        log("未检测到未作答特征")
    return p


def has_cannot_close():
    p = locate_center(CANNOT_CLOSE_TEMPLATE, confidence=0.70, region=TIP_REGION)
    if p:
        log(f"检测到不能关闭提示: {p}")
    else:
        log("未检测到不能关闭提示")
    return p


def click_random_option():
    keys = ["A", "B", "C", "D"]
    random.shuffle(keys)
    for k in keys:
        p = OPTION_POINTS.get(k)
        if p:
            log(f"尝试点��选项 {k}: {p}")
            human_click(p[0], p[1])
            time.sleep(random.uniform(0.8, 1.2))
            return True
    return False


def click_close():
    if CLOSE_POINT:
        log(f"尝试点击关闭: {CLOSE_POINT}")
        human_click(CLOSE_POINT[0], CLOSE_POINT[1])
        time.sleep(random.uniform(0.6, 1.0))
        return True
    return False


def main():
    log("5 秒后启动，请将 MuMu 窗口放好并保持不动。")
    time.sleep(5)

    while True:
        try:
            if not has_question():
                time.sleep(CHECK_INTERVAL)
                continue

            if has_unanswered():
                log("当前是未作答状态，先点选项")
                click_random_option()
                time.sleep(random.uniform(1.0, 1.5))

            log("再尝试点关闭")
            click_close()

            if has_cannot_close():
                log("刚刚关闭过早，重新点选项")
                time.sleep(0.8)
                click_random_option()
                time.sleep(random.uniform(1.0, 1.5))
                click_close()

            time.sleep(CHECK_INTERVAL)

        except KeyboardInterrupt:
            log("用户停止脚本")
            break
        except Exception as e:
            log(f"主循环异常: {e}")
            time.sleep(1)


if __name__ == "__main__":
    main()