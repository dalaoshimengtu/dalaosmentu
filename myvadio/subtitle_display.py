"""
字幕显示模块
使用 tkinter 创建半透明悬浮字幕窗口，实时显示双语字幕
"""

import queue
import tkinter as tk
from config import SUBTITLE_CONFIG


class SubtitleWindow:
    """悬浮字幕窗口"""

    def __init__(self, subtitle_queue: queue.Queue):
        self.subtitle_queue = subtitle_queue
        self.config = SUBTITLE_CONFIG
        self.root = None
        self.text_frame = None
        self.labels = []  # 字幕标签列表
        self.history = []  # 字幕历史记录
        self.is_running = False

    def _create_window(self):
        """创建字幕窗口"""
        self.root = tk.Tk()
        self.root.title("AI同声传译助手")
        self.root.geometry(f"{self.config['width']}x{self.config['height']}+100+100")

        # 设置窗口半透明
        self.root.attributes("-alpha", self.config["opacity"])
        # 窗口置顶
        self.root.attributes("-topmost", True)
        # 去掉窗口边框
        self.root.overrideredirect(True)

        # 设置背景色
        self.root.configure(bg=self.config["bg_color"])

        # 创建文本显示区域
        self.text_frame = tk.Frame(self.root, bg=self.config["bg_color"])
        self.text_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        # 绑定鼠标事件，实现拖动
        self._bind_drag()

        # 绑定右键菜单
        self._bind_context_menu()

        print("[字幕] 窗口已创建")

    def _bind_drag(self):
        """绑定鼠标拖动事件"""
        self.root.bind("<Button-1>", self._start_drag)
        self.root.bind("<B1-Motion>", self._on_drag)

        self._drag_data = {"x": 0, "y": 0}

    def _start_drag(self, event):
        self._drag_data["x"] = event.x
        self._drag_data["y"] = event.y

    def _on_drag(self, event):
        x = self.root.winfo_x() + event.x - self._drag_data["x"]
        y = self.root.winfo_y() + event.y - self._drag_data["y"]
        self.root.geometry(f"+{x}+{y}")

    def _bind_context_menu(self):
        """绑定右键菜单"""
        self.root.bind("<Button-3>", self._show_context_menu)

    def _show_context_menu(self, event):
        """显示右键菜单"""
        menu = tk.Menu(self.root, tearoff=0)
        menu.add_command(label="清空字幕", command=self._clear_subtitles)
        menu.add_command(label="退出", command=self._exit_app)
        menu.post(event.x_root, event.y_root)

    def _clear_subtitles(self):
        """清空字幕"""
        self.history.clear()
        self._update_display()

    def _exit_app(self):
        """退出应用"""
        self.is_running = False
        self.root.quit()

    def _update_display(self):
        """更新字幕显示"""
        # 清除旧标签
        for label in self.labels:
            label.destroy()
        self.labels.clear()

        # 只显示最近 2 条字幕，自动清除更早的
        max_visible = 2
        display_items = self.history[-max_visible:]

        for item in display_items:
            # 中文翻译
            zh_label = tk.Label(
                self.text_frame,
                text=item["translated"],
                fg=self.config["text_color"],
                bg=self.config["bg_color"],
                font=("Microsoft YaHei", self.config["font_size"], "bold"),
                wraplength=self.config["width"] - 20,
                anchor="w",
                justify="left",
            )
            zh_label.pack(fill=tk.X, pady=(2, 0))
            self.labels.append(zh_label)

            # 英文原文
            en_label = tk.Label(
                self.text_frame,
                text=item["original"],
                fg=self.config["text_color_en"],
                bg=self.config["bg_color"],
                font=("Consolas", self.config["font_size_en"]),
                wraplength=self.config["width"] - 20,
                anchor="w",
                justify="left",
            )
            en_label.pack(fill=tk.X, pady=(0, 5))
            self.labels.append(en_label)

        # 滚动到底部
        self.text_frame.update_idletasks()

    def _check_queue(self):
        """定时检查队列并更新字幕"""
        if not self.is_running:
            return

        try:
            while True:
                item = self.subtitle_queue.get_nowait()
                if item.get("type") == "subtitle":
                    self.history.append({
                        "original": item["original"],
                        "translated": item["translated"],
                    })
                    # 限制历史记录长度
                    max_len = self.config["max_history"] * 2
                    if len(self.history) > max_len:
                        self.history = self.history[-max_len:]
                    self._update_display()
        except queue.Empty:
            pass

        # 每200ms检查一次
        self.root.after(200, self._check_queue)

    def run(self):
        """运行字幕窗口"""
        self.is_running = True
        self._create_window()
        self._check_queue()
        self.root.mainloop()

    def stop(self):
        """停止字幕窗口"""
        self.is_running = False
        if self.root:
            self.root.quit()
