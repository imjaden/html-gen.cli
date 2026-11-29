"""pytest 全局测试基建（HTML-GEN-CL024：chromedriver 路径 env 化）。

为什么要有这个文件：驱动二进制路径原先硬编码在 31 个测试文件里（third-party 仓
`~/CodeSpace/script-miner/` 下的绝对路径）—— 换机器 / CI 必然全红，且把别仓目录结构渗进本仓。

约定：
- `CHROMEDRIVER` env 覆盖二进制路径；缺省值 = `~` 下 script-miner 仓的 cache（向后兼容，本机行为不变）。
  缺省值用 `os.path.expanduser('~')` 分段拼，**不写死用户名**（他人机器上是可跑的，不是 skip）。
- `CHROMEDRIVER_REQUIRED=1`（CI 用）：缺二进制 ⇒ `RuntimeError` 而不是 skip —— 门禁不许静默放水。
- `chromedriver_service()`：缺二进制时抛 `unittest.SkipTest`（带实际路径与 env 提示）。
"""
import os
import re
import time
import uuid
import shutil
import tempfile
import unittest
from pathlib import Path

from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By

# 缺省路径 = 用户 home 下的 script-miner cache（分段拼接：不留可复制的「硬编码绝对路径」范式）
DEFAULT_CHROMEDRIVER = os.path.join(
    os.path.expanduser('~'), 'CodeSpace', 'script-miner', 'cache', 'chromedriver', 'chromedriver')
CHROMEDRIVER = os.environ.get('CHROMEDRIVER') or DEFAULT_CHROMEDRIVER
REQUIRED = os.environ.get('CHROMEDRIVER_REQUIRED', '') not in ('', '0', 'false', 'False')


def chromedriver_path():
    return Path(CHROMEDRIVER)


def chromedriver_available():
    return chromedriver_path().is_file()


def chromedriver_service():
    """返回 Service；二进制不存在 ⇒ SkipTest（`CHROMEDRIVER_REQUIRED=1` 时改抛 RuntimeError）。"""
    if not chromedriver_available():
        msg = (f'chromedriver 不存在: {CHROMEDRIVER}（用 CHROMEDRIVER=<path> 覆盖；'
               f'缺省值 {DEFAULT_CHROMEDRIVER}）')
        if REQUIRED:
            raise RuntimeError(f'{msg} —— CHROMEDRIVER_REQUIRED=1 要求缺驱动即失败（CI 口径）')
        raise unittest.SkipTest(msg)
    return Service(CHROMEDRIVER)


# ── 浏览器 console 噪声过滤（CL047 附笔）────────────────────────────────────
# 为什么：产物带外链 favicon（默认 www.jaden.tech，落地页还有 github），断网或被墙时
# Chrome 会把「资源加载失败」记成 SEVERE，多个用例断言「console 无 SEVERE」就假红。
# 约定：只放行「**非本地** host 的 http(s) 资源 + net::ERR_*」——本地服务器（localhost /
# 127.0.0.1 / 0.0.0.0 / ::1 / *.local）与 file:// 的资源失败、JS 异常、HTTP 4xx/5xx 一律照旧报红，
# 否则本仓 404 也会被一起吞掉。
EXTERNAL_NET_RE = re.compile(r'^https?://([^\s/:]+)[^\s]* - Failed to load resource: net::ERR_')
LOCAL_HOSTS = frozenset({'localhost', '127.0.0.1', '0.0.0.0', '::1', '[::1]'})


def tmp_stamp():
    """并行用例的唯一文件名戳（pid + 微秒 + 随机串）。

    旧写法 `int(time.time() * 1000)` 只有毫秒精度，pytest -n 4 下同毫秒并发会撞名 →
    一个用例正在读的 JSON 被另一个用例重写 ⇒ `JSONDecodeError: Extra data` 偶发红。
    """
    return f'{os.getpid()}_{time.time_ns()}_{uuid.uuid4().hex[:6]}'


def data_tds(row):
    """行的数据单元格（跳过 CL049 默认序号列 .col-index-num）。

    序号列默认开启后 td 下标整体 +1；既有用例按「第 N 个数据列」取值，
    统一用本函数避免逐处改下标。需要断言序号本身的用例请直接用 find_elements。
    """
    tds = [td for td in row.find_elements(By.TAG_NAME, 'td')
           if 'col-index-num' not in (td.get_attribute('class') or '')]
    return tds


def is_external_net_failure(msg):
    """console 条目是否为「外链资源网络失败」（环境噪声，非页面缺陷）。"""
    m = EXTERNAL_NET_RE.match(msg or '')
    if not m:
        return False
    host = m.group(1).lower()
    return host not in LOCAL_HOSTS and not host.endswith('.local')


class TmpDirMixin:
    """每类独立临时目录（HTML-GEN-CL035）。

    为什么：夹具用固定名（系统临时目录下的 test-x.md 之类）时，并行 worker、同机其他会话或任何第三方进程
    写同一个名字就会把被测页顶掉 —— 单跑恒绿、全量偶发整片假红，且症状（断言对不上）
    离根因（文件被换）很远。约定：任何造文件的夹具都用 `mkdtemp`，固定名一律不许进夹具。
    类内引用 `self.tmpdir`；`tearDownClass` 负责清理。
    """

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.tmpdir = Path(tempfile.mkdtemp(prefix=f'hg-{cls.__name__.lower()}-'))
        # addClassCleanup 在 setUpClass 之后立刻注册 ⇒ 后续 setUpClass 中途抛错（如缺驱动）也会清理；
        # 用 tearDownClass 则那种情况根本不执行，临时目录直接泄漏。
        cls.addClassCleanup(shutil.rmtree, str(cls.tmpdir), ignore_errors=True)
