#!/usr/bin/env python3
"""验证 shortcut.html（graph 模板产物）与 shortcut v1.4 手写原页的关键一致性。

用法:
    python3 verify_shortcut.py [原页目录，默认 ~/CodeSpace/www.jaden.tech/web/shortcut]
"""

import json
import subprocess
import sys
import time
from pathlib import Path

from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait

HERE = Path(__file__).parent
ORIG_DIR = Path(sys.argv[1]) if len(sys.argv) > 1 else Path.home() / 'CodeSpace/www.jaden.tech/web/shortcut'
DRIVER = Path.home() / '.cache/selenium/chromedriver/mac-arm64/159.0.8154.112/chromedriver'
NEW_PORT, ORIG_PORT = 8131, 8132


def serve(root, port):
    p = subprocess.Popen([sys.executable, '-m', 'http.server', str(port), '--bind', '127.0.0.1'],
                         cwd=str(root), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(0.8)
    return p


def driver():
    opts = webdriver.ChromeOptions()
    opts.binary_location = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'
    opts.add_argument('--headless=new')
    opts.add_argument('--no-sandbox')
    opts.add_argument('--disable-gpu')
    opts.add_argument('--hide-scrollbars')
    opts.add_argument('--window-size=1440,900')
    opts.set_capability('goog:loggingPrefs', {'browser': 'ALL'})
    return webdriver.Chrome(service=Service(str(DRIVER)), options=opts)


def errors(d):
    return [e['message'] for e in d.get_log('browser') if e.get('level') == 'SEVERE']


def probe_new(d):
    d.get(f'http://127.0.0.1:{NEW_PORT}/shortcut.html')
    WebDriverWait(d, 10).until(lambda x: len(x.find_elements(By.CSS_SELECTOR, '.g-node')) == 20)
    time.sleep(0.6)
    info = d.execute_script('''
      return {
        nodes: [...document.querySelectorAll('.g-node')].map(el => ({
          id: el.dataset.id, left: el.style.left, top: el.style.top,
          label: (el.querySelector('.g-node-label')||{}).textContent,
          sub: (el.querySelector('.g-node-sub')||{}).textContent,
        })),
        edges: document.querySelectorAll('.g-edge').length,
        legend: [...document.querySelectorAll('.g-chip')].map(x => x.textContent.trim()),
        zoomLocked: document.getElementById('gZoomLockBtn').getAttribute('aria-pressed'),
      };
    ''')
    d.find_element(By.CSS_SELECTOR, '.g-node[data-id="sc-daily-report"]').click()
    time.sleep(1.2)
    info['click_sc'] = d.execute_script('''
      return {frame: document.getElementById('gPvFrame').getAttribute('src'),
              ready: document.getElementById('gPvFrame').classList.contains('ready')};
    ''')
    d.find_element(By.CSS_SELECTOR, '.g-node[data-id="sc-body-record"]').click()
    time.sleep(0.6)
    info['click_body'] = d.execute_script('''
      return {empty: document.getElementById('gPvEmpty').classList.contains('on'),
              text: document.getElementById('gPvEmpty').textContent.trim()};
    ''')
    info['errors'] = errors(d)
    return info


def probe_orig(d):
    d.get(f'http://127.0.0.1:{ORIG_PORT}/index.html')
    WebDriverWait(d, 10).until(lambda x: len(x.find_elements(By.CSS_SELECTOR, '.node')) == 20)
    time.sleep(0.6)
    info = d.execute_script('''
      return {
        nodes: [...document.querySelectorAll('.node')].map(el => ({
          id: el.dataset.id, left: el.style.left, top: el.style.top,
          label: (el.querySelector('.node-name')||{}).textContent,
          sub: (el.querySelector('.node-sub')||{}).textContent,
        })),
        edges: document.querySelectorAll('.edge').length,
        legend: [...document.querySelectorAll('.legend .lg')].map(x => x.textContent.trim()),
        zoomLocked: document.getElementById('btnZoomLock').getAttribute('aria-pressed'),
      };
    ''')
    d.find_element(By.CSS_SELECTOR, '.node[data-id="sc-daily-report"]').click()
    time.sleep(1.2)
    info['click_sc'] = d.execute_script('''
      return {frame: document.getElementById('stage').getAttribute('src'),
              ready: document.getElementById('stage').classList.contains('ready')};
    ''')
    d.find_element(By.CSS_SELECTOR, '.node[data-id="sc-body-record"]').click()
    time.sleep(0.6)
    info['click_body'] = d.execute_script('''
      return {empty: getComputedStyle(document.getElementById('pvEmpty')).display !== 'none',
              text: document.getElementById('pvEmpty').textContent.replace(/\\s+/g,' ').trim()};
    ''')
    info['errors'] = errors(d)
    return info


def main():
    s1, s2 = serve(HERE, NEW_PORT), serve(ORIG_DIR, ORIG_PORT)
    d = driver()
    try:
        new, orig = probe_new(d), probe_orig(d)
    finally:
        d.quit()
        s1.terminate()
        s2.terminate()

    nm = {n['id']: n for n in new['nodes']}
    om = {n['id']: n for n in orig['nodes']}
    diffs = [(k, f, om[k].get(f), nm[k].get(f))
             for k in om for f in ('left', 'top', 'label', 'sub')
             if nm.get(k) is None or om[k].get(f) != nm[k].get(f)]

    checks = {
        '节点数 20': len(new['nodes']) == len(orig['nodes']) == 20,
        '连线数 16': new['edges'] == orig['edges'] == 16,
        '节点坐标/标题/副标题逐项一致': not diffs,
        '图例文案一致': new['legend'] == orig['legend'],
        '缩放锁默认开启一致': new['zoomLocked'] == orig['zoomLocked'] == 'true',
        '点击 shortcut 加载匹配产出': new['click_sc']['ready'] and new['click_sc']['frame'] == 'render/daily-report.html'
            and orig['click_sc']['ready'],
        '无产出节点空态触发': new['click_body']['empty'] and orig['click_body']['empty'],
        '无控制台错误': not new['errors'] and not orig['errors'],
    }
    for k, v in checks.items():
        print(('PASS ' if v else 'FAIL ') + k)
    if diffs:
        print('差异:', diffs[:10])
    print('新页空态文案:', new['click_body']['text'])
    print('原页空态文案:', orig['click_body']['text'])
    print(json.dumps({'new_frame': new['click_sc']['frame'], 'orig_frame': orig['click_sc']['frame']}, ensure_ascii=False))
    sys.exit(0 if all(checks.values()) else 1)


if __name__ == '__main__':
    main()
