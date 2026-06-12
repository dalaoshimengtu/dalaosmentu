"""
翻译模块
使用百度翻译 API 进行英译中（国内可用）
"""

import queue
import threading
import hashlib
import random
import requests
from config import TRANSLATE_CONFIG


# 百度翻译 API 配置
# 请前往 https://fanyi-api.baidu.com/ 免费注册获取 APP ID 和密钥
# 注册步骤:
# 1. 访问 https://fanyi-api.baidu.com/
# 2. 点击"注册"，使用手机号或邮箱注册
# 3. 登录后进入"管理控制台"
# 4. 开通"通用翻译API"（标准版免费，每月200万字符）
# 5. 在"开发者信息"中查看 APP ID 和密钥
BAIDU_FANYI_APPID = "20260611002630167"        # 填入你的 APP ID
BAIDU_FANYI_SECRET = "by4m7c6s9Yaz4E1YLlRB"       # 填入你的密钥
BAIDU_FANYI_URL = "https://fanyi-api.baidu.com/api/trans/vip/translate"


class Translator:
    """百度翻译器"""

    def __init__(self, result_queue: queue.Queue, subtitle_queue: queue.Queue):
        self.result_queue = result_queue
        self.subtitle_queue = subtitle_queue
        self.source_lang = TRANSLATE_CONFIG["source_lang"]
        self.target_lang = TRANSLATE_CONFIG["target_lang"]
        self.is_running = False
        self.thread = None
        # 翻译缓存，避免重复翻译
        self.cache = {}
        self.max_cache_size = 100

    def _init_api(self):
        """初始化百度翻译 API"""
        if not BAIDU_FANYI_APPID or not BAIDU_FANYI_SECRET:
            print(f"[翻译] 请先配置百度翻译 API")
            print(f"[翻译] 前往 https://fanyi-api.baidu.com/ 免费注册")
            print(f"[翻译] 获取 APP ID 和密钥后，填入本文件顶部的:")
            print(f"[翻译]   BAIDU_FANYI_APPID = '你的APP ID'")
            print(f"[翻译]   BAIDU_FANYI_SECRET = '你的密钥'")
            raise RuntimeError("百度翻译 API 未配置")

        print(f"[翻译] 百度翻译 API 初始化完成")

    def load_model(self):
        """加载翻译模型（阻塞式，此处为初始化API）"""
        self._init_api()

    def _translate(self, text: str) -> str:
        """翻译文本"""
        if not text or not text.strip():
            return ""

        # 检查缓存
        if text in self.cache:
            return self.cache[text]

        try:
            if not BAIDU_FANYI_APPID:
                self._init_api()

            # 生成签名
            salt = str(random.randint(32768, 65536))
            sign_str = BAIDU_FANYI_APPID + text + salt + BAIDU_FANYI_SECRET
            sign = hashlib.md5(sign_str.encode('utf-8')).hexdigest()

            # 请求翻译
            params = {
                'q': text,
                'from': self.source_lang,
                'to': self.target_lang,
                'appid': BAIDU_FANYI_APPID,
                'salt': salt,
                'sign': sign,
            }

            response = requests.get(BAIDU_FANYI_URL, params=params, timeout=10)
            result = response.json()

            if 'trans_result' in result:
                translated = result['trans_result'][0]['dst']
                # 更新缓存
                if len(self.cache) >= self.max_cache_size:
                    self.cache.clear()
                self.cache[text] = translated
                return translated
            else:
                error_msg = result.get('error_msg', '未知错误')
                print(f"[翻译] 翻译失败: {error_msg}，返回原文")
                return text  # 翻译失败时返回原文

        except Exception as e:
            print(f"[翻译] 翻译失败: {e}，返回原文")
            return text  # 异常时返回原文

    def _process_loop(self):
        """处理循环：从识别结果队列取数据，翻译后放入字幕队列"""
        print("[翻译] 处理线程已启动")
        while self.is_running:
            try:
                item = self.result_queue.get(timeout=1.0)
            except queue.Empty:
                continue

            if item.get("type") == "recognize":
                original_text = item.get("text", "")
                if original_text:
                    translated_text = self._translate(original_text)
                    self.subtitle_queue.put({
                        "original": original_text,
                        "translated": translated_text,
                        "type": "subtitle",
                    })

        print("[翻译] 处理线程已停止")

    def start(self):
        """启动翻译"""
        self.is_running = True
        self.thread = threading.Thread(target=self._process_loop, daemon=True)
        self.thread.start()

    def stop(self):
        """停止翻译"""
        self.is_running = False
        if self.thread:
            self.thread.join(timeout=5)
            self.thread = None
