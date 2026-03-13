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
PLAYBACK_CONTROLS_TEMPLATE = "playback_controls.png"
VIDEO_PLAYING_TEMPLATE_DEFAULT = "video_playing_feature.png"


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

# 卡住检测 & 恢复相关配置
VIDEO_SAMPLE_REGION = tuple(cfg["video_sample_region"]) if cfg.get("video_sample_region") else None
VIDEO_CLICK_POINT = cfg.get("video_click_point")
BACK_ARROW_POINT = cfg.get("back_arrow_point")
CONFIRM_EXIT_POINT = cfg.get("confirm_exit_point")
COURSE_ENTRY_POINT = cfg.get("course_entry_point")
STALL_CHECK_INTERVAL = cfg.get("stall_check_interval", 20)
STALL_THRESHOLD = cfg.get("stall_threshold", 180)
REFRESH_INTERVAL = cfg.get("refresh_interval", 1800)

# 视频播放态模板检测（防止误入其他页面时继续误判）
VIDEO_PLAYING_TEMPLATE = cfg.get("video_playing_template", VIDEO_PLAYING_TEMPLATE_DEFAULT)
VIDEO_PLAYING_REGION = tuple(cfg["video_playing_region"]) if cfg.get("video_playing_region") else EMU_REGION
VIDEO_PLAYING_CONFIDENCE = cfg.get("video_playing_confidence", 0.75)
VIDEO_NOT_PLAYING_RETRY = cfg.get("video_not_playing_retry", 3)


def locate_center(img_name, confidence=CONFIDENCE, region=None):
    # 兼容误填文件名：如把 "foo.png" 写成 "foo.png.png"
    path_obj = TPL_DIR / img_name
    if not path_obj.exists() and not img_name.endswith(".png"):
        alt = TPL_DIR / f"{img_name}.png"
        if alt.exists():
            path_obj = alt
    elif not path_obj.exists() and img_name.endswith(".png"):
        alt = TPL_DIR / f"{img_name}.png"
        if alt.exists():
            path_obj = alt

    path = str(path_obj)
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
            log(f"尝试点选项 {k}: {p}")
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


# ---------- 卡住检测 & 恢复 ----------

def capture_sample():
    """截取视频采样区域的像素数据，用于比较是否有变化。"""
    if not VIDEO_SAMPLE_REGION:
        return None
    img = pyautogui.screenshot(region=VIDEO_SAMPLE_REGION)
    return img.tobytes()


def has_playback_controls():
    """检测播放控件（退出箭头+进度条）是否正在显示。"""
    p = locate_center(PLAYBACK_CONTROLS_TEMPLATE, confidence=0.70, region=EMU_REGION)
    if p:
        log("检测到播放控件已显示")
    else:
        log("播放控件未显示")
    return p


def is_video_playing_state():
    """检测是否处于视频播放页且能看到你定义的播放态特征图。"""
    p = locate_center(
        VIDEO_PLAYING_TEMPLATE,
        confidence=VIDEO_PLAYING_CONFIDENCE,
        region=VIDEO_PLAYING_REGION,
    )
    if p:
        log(f"检测到视频播放态特征: {p}")
        return True

    log("未检测到视频播放态特征，可能已离开视频播放页")
    return False


def ensure_controls_visible():
    """确保播放控件可见。如果不可见就点击视频区域唤出。"""
    if not VIDEO_CLICK_POINT:
        return False
    for attempt in range(3):
        if has_playback_controls():
            return True
        log(f"播放控件不可见，点击视频唤出（第 {attempt + 1} 次）")
        human_click(VIDEO_CLICK_POINT[0], VIDEO_CLICK_POINT[1])
        time.sleep(random.uniform(1.2, 1.8))
    return has_playback_controls()


def exit_to_menu():
    """从视频播放界面退出到主菜单。"""
    log("=== 开始退出到主菜单 ===")

    # 1. 确保播放控件可见
    if not ensure_controls_visible():
        log("无法唤出播放控件，尝试强制点击退出箭头")

    # 2. 点击退出箭头
    if BACK_ARROW_POINT:
        log("点击退出箭头")
        human_click(BACK_ARROW_POINT[0], BACK_ARROW_POINT[1])
    time.sleep(random.uniform(1.5, 2.5))

    # 3. 点击"确定退出"
    if CONFIRM_EXIT_POINT:
        log("点击确定退出")
        human_click(CONFIRM_EXIT_POINT[0], CONFIRM_EXIT_POINT[1])
    time.sleep(random.uniform(2.0, 3.0))

    log("=== 已退出到主菜单 ===")


def reenter_course():
    """从主菜单重新进入课程。"""
    log("=== 开始重新进入课程 ===")

    # 1. 等待主页加载
    wait = random.uniform(3.0, 5.0)
    log(f"等待主页加载 {wait:.1f} 秒")
    time.sleep(wait)

    # 2. 点击课程入口
    if COURSE_ENTRY_POINT:
        log("点击课程入口")
        human_click(COURSE_ENTRY_POINT[0], COURSE_ENTRY_POINT[1])

    # 3. 等待视频加载
    wait = random.uniform(5.0, 8.0)
    log(f"等待视频加载 {wait:.1f} 秒")
    time.sleep(wait)

    # 4. 如果控件还显示着，点一下隐藏
    if has_playback_controls() and VIDEO_CLICK_POINT:
        log("控件仍在显示，点击隐藏")
        human_click(VIDEO_CLICK_POINT[0], VIDEO_CLICK_POINT[1])
        time.sleep(1.0)

    log("=== 已重新进入课程 ===")


def refresh_course():
    """退出并重新进入课程。"""
    exit_to_menu()
    reenter_course()


def handle_question():
    """处理题目弹窗，返回 True 表示处理了弹窗。"""
    if not has_question():
        return False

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

    return True


def stall_detection_enabled():
    """检查卡住检测所需配置是否齐全。"""
    return all([
        VIDEO_SAMPLE_REGION,
        VIDEO_CLICK_POINT,
        BACK_ARROW_POINT,
        CONFIRM_EXIT_POINT,
        COURSE_ENTRY_POINT,
    ])


def main():
    log("5 秒后启动，请将 MuMu 窗口放好并保持不动。")
    time.sleep(5)

    if stall_detection_enabled():
        log(f"卡住检测已启用：采样间隔 {STALL_CHECK_INTERVAL}s，"
            f"卡住阈值 {STALL_THRESHOLD}s，定时刷新 {REFRESH_INTERVAL}s")
    else:
        log("卡住检测未启用（缺少配置），仅运行题目检测模式")

    last_sample = None
    last_change_time = time.time()
    last_refresh_time = time.time()
    not_playing_count = 0

    while True:
        try:
            # 0. 视频播放态门禁：不在播放页时，后续检测都没有意义
            if not is_video_playing_state():
                not_playing_count += 1
                if stall_detection_enabled() and not_playing_count >= VIDEO_NOT_PLAYING_RETRY:
                    log(f"连续 {not_playing_count} 次不在播放页，执行退出重进")
                    refresh_course()
                    last_sample = None
                    last_change_time = time.time()
                    last_refresh_time = time.time()
                    not_playing_count = 0
                    continue

                time.sleep(CHECK_INTERVAL)
                continue

            not_playing_count = 0

            # 1. 题目弹窗检测
            if handle_question():
                last_change_time = time.time()
                time.sleep(CHECK_INTERVAL)
                continue

            # 如果卡住检测未启用，走原来的简单模式
            if not stall_detection_enabled():
                time.sleep(CHECK_INTERVAL)
                continue

            # 2. 定时刷新（每 30 分钟）
            now = time.time()
            if now - last_refresh_time >= REFRESH_INTERVAL:
                log(f"定时刷新：已播放 {REFRESH_INTERVAL // 60} 分钟，执行退出重进")
                refresh_course()
                last_sample = None
                last_change_time = time.time()
                last_refresh_time = time.time()
                continue

            # 3. 像素采样 —— 卡住检测
            current_sample = capture_sample()
            if current_sample is not None:
                if last_sample is not None and current_sample == last_sample:
                    elapsed = now - last_change_time
                    log(f"像素无变化，已持续 {elapsed:.0f}s / {STALL_THRESHOLD}s")
                    if elapsed >= STALL_THRESHOLD:
                        log("检测到视频卡住（像素持续无变化），执行退出重进")
                        refresh_course()
                        last_sample = None
                        last_change_time = time.time()
                        last_refresh_time = time.time()
                        continue
                else:
                    last_change_time = now
                last_sample = current_sample

            time.sleep(STALL_CHECK_INTERVAL)

        except KeyboardInterrupt:
            log("用户停止脚本")
            break
        except Exception as e:
            log(f"主循环异常: {e}")
            time.sleep(1)


if __name__ == "__main__":
    main()
