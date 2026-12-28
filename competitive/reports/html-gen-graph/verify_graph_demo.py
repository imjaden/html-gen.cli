#!/usr/bin/env python3
"""验证 graph-demo.html（shortcut 外壳 + graph 模板拓扑）与 reports/shortcut/ 的一致性。

用法:
    python3 verify_graph_demo.py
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
ORIG = HERE.parent / 'shortcut'
DRIVER = Path.home() / '.cache/selenium/chromedriver/mac-arm64/159.0.8154.112/chromedriver'
P_NEW, P_ORIG = 8135, 8136


def serve(root, port):
    p = subprocess.Popen([sys.executable, '-m', 'http.server', str(port), '--bind', '127.0.0.1'],
                         cwd=str(root), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(0.8)
    return p


def driver(w=1440, h=900):
    o = webdriver.ChromeOptions()
    o.binary_location = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'
    o.add_argument('--headless=new')
    o.add_argument('--no-sandbox')
    o.add_argument('--disable-gpu')
    o.add_argument('--hide-scrollbars')
    o.add_argument(f'--window-size={w},{h}')
    o.set_capability('goog:loggingPrefs', {'browser': 'ALL'})
    return webdriver.Chrome(service=Service(str(DRIVER)), options=o)


def errors(d):
    return [e['message'] for e in d.get_log('browser')
            if e.get('level') == 'SEVERE' and 'favicon' not in e['message']]


def probe_new(d):
    d.get(f'http://127.0.0.1:{P_NEW}/graph-demo.html')
    WebDriverWait(d, 10).until(lambda x: len(x.find_elements(By.CSS_SELECTOR, '.g-node')) == 20)
    time.sleep(0.6)
    info = d.execute_script('''
      return {
        title: document.title, h1: document.querySelector('.hdr h1').textContent,
        ver: verTag.textContent,
        legend: [...document.querySelectorAll('.legend .lg')].map(x => x.textContent.trim()),
        nodes: document.querySelectorAll('.g-node').length,
        edges: document.querySelectorAll('.g-edge').length,
        colHeads: document.querySelectorAll('.col-head').length,
        edgeLabels: document.querySelectorAll('.g-edge-label').length,
        zoomLocked: btnZoomLock.getAttribute('aria-pressed'),
        zoomVal: zkVal.textContent,
        leftWidth: getComputedStyle(document.querySelector('.left')).width,
        emptyText: pvEmpty.querySelector('p').textContent.trim(),
        storageKey: null,
      };
    ''')
    d.find_element(By.CSS_SELECTOR, '.g-node[data-id="sc-daily-report"]').click()
    time.sleep(1.2)
    info['click_sc'] = d.execute_script('''
      return {chip: pvChip.textContent, chipCls: pvChip.className, title: pvTitle.textContent,
              path: pvPath.textContent, frame: stage.getAttribute('src'), ready: stage.classList.contains('ready'),
              sel: document.querySelectorAll('.g-node.sel').length,
              dim: document.querySelectorAll('.g-node.dim').length,
              hot: document.querySelectorAll('.g-edge.hot').length,
              storage: Object.keys(localStorage)};
    ''')
    d.find_element(By.CSS_SELECTOR, '.g-node[data-id="sc-body-record"]').click()
    time.sleep(0.5)
    info['click_body'] = d.execute_script('''
      return {chip: pvChip.textContent, title: pvTitle.textContent,
              empty: pvEmpty.style.display,
              emptyText: pvEmpty.querySelector('p').textContent.trim()};
    ''')
    d.find_element(By.CSS_SELECTOR, '.g-node[data-id="sc-body-record"]').click()
    time.sleep(0.4)
    info['deselect'] = d.execute_script('''
      return {sel: document.querySelectorAll('.g-node.sel').length,
              chip: pvChip.textContent, title: pvTitle.textContent,
              emptyText: pvEmpty.querySelector('p').textContent.trim()};
    ''')
    d.find_element(By.CSS_SELECTOR, '.g-node[data-id="tpl-multi"]').click()
    time.sleep(1.0)
    info['click_tpl'] = d.execute_script('''
      return {chip: pvChip.textContent, title: pvTitle.textContent,
              path: pvPath.textContent, frame: stage.getAttribute('src'),
              ready: stage.classList.contains('ready')};
    ''')
    info['errors'] = errors(d)
    return info


def probe_orig(d):
    d.get(f'http://127.0.0.1:{P_ORIG}/')
    WebDriverWait(d, 10).until(lambda x: len(x.find_elements(By.CSS_SELECTOR, '.node')) == 20)
    time.sleep(0.6)
    info = d.execute_script('''
      return {
        title: document.title, h1: document.querySelector('.hdr h1').textContent,
        ver: verTag.textContent,
        legend: [...document.querySelectorAll('.legend .lg')].map(x => x.textContent.trim()),
        nodes: document.querySelectorAll('.node').length,
        edges: document.querySelectorAll('.edge').length,
        colHeads: document.querySelectorAll('.col-head').length,
        zoomLocked: btnZoomLock.getAttribute('aria-pressed'),
        zoomVal: zkVal.textContent,
        leftWidth: getComputedStyle(document.querySelector('.left')).width,
        emptyText: pvEmpty.querySelector('p').textContent.trim(),
      };
    ''')
    d.find_element(By.CSS_SELECTOR, '.node[data-id="sc-daily-report"]').click()
    time.sleep(1.2)
    info['click_sc'] = d.execute_script('''
      return {on: document.querySelectorAll('.node.on').length,
              near: document.querySelectorAll('.node.near').length,
              off: document.querySelectorAll('.node.off').length,
              edgeOn: document.querySelectorAll('.edge.on').length,
              frame: stage.getAttribute('src'), ready: stage.classList.contains('ready'),
              chip: pvChip.textContent, title: pvTitle.textContent, path: pvPath.textContent};
    ''')
    info['errors'] = errors(d)
    return info


def main():
    s1, s2 = serve(HERE, P_NEW), serve(ORIG, P_ORIG)
    d = driver()
    try:
        new, orig = probe_new(d), probe_orig(d)
    finally:
        d.quit()
        s1.terminate()
        s2.terminate()

    checks = {
        '外壳：标题/页头一致': (new['title'], new['h1']) == (orig['title'], orig['h1']),
        '外壳：版本标签一致': new['ver'] == orig['ver'],
        '外壳：图例一致': new['legend'] == orig['legend'],
        '外壳：默认分栏/缩放/fit/缩放锁一致': (
            new['leftWidth'] == orig['leftWidth']
            and new['zoomVal'] == orig['zoomVal']
            and new['zoomLocked'] == orig['zoomLocked'] == 'true'),
        '外壳：空态文案一致': new['emptyText'] == orig['emptyText'],
        '拓扑：20 节点 / 16 连线': new['nodes'] == orig['nodes'] == 20 and new['edges'] == orig['edges'] == 16,
        '桥接：点击 shortcut 加载匹配产出（chip/title/path/iframe）': (
            new['click_sc']['chip'] == 'SC'
            and new['click_sc']['chipCls'] == 'chip c-shortcut'
            and new['click_sc']['title'] == 'Daily Report'
            and new['click_sc']['path'] == './render/daily-report.html'
            and new['click_sc']['ready']
            and new['click_sc']['frame'].startswith('./render/daily-report.html')),
        '桥接：无产出节点空态文案一致': (
            new['click_body']['empty'] == 'flex'
            and new['click_body']['emptyText'] == '该 Shortcut 实例暂无匹配的 HTML 产出。'),
        '桥接：再次点击取消选中并复位预览栏': (
            new['deselect']['sel'] == 0 and new['deselect']['chip'] == '—'
            and new['deselect']['title'] == '未选择预览对象'
            and new['deselect']['emptyText'].startswith('从左侧拓扑点击 Shortcut 实例')),
        '桥接：点击模板加载 templates/ 且 chip=TPL': (
            new['click_tpl']['chip'] == 'TPL'
            and new['click_tpl']['title'] == '多视图报告模板'
            and new['click_tpl']['path'].startswith('./templates/')
            and new['click_tpl']['ready']),
        '存储：沿用原页 localStorage 键': 'gather-view:v1.3' in new['click_sc']['storage'],
        '无控制台错误': not new['errors'] and not orig['errors'],
    }
    for k, v in checks.items():
        print(('PASS ' if v else 'FAIL ') + k)

    # 记录预期内的拓扑差异（模板行为，不作为失败）
    print('\n[拓扑差异记录]')
    print('列头: 新页 %d 个 / 原页 %d 个' % (new['colHeads'], orig['colHeads']))
    print('边标签: 新页 %d 个常显（模板渲染）' % new['edgeLabels'])
    print('高亮: 新页 sel=%d dim=%d hot=%d（整链） / 原页 on=%d near=%d off=%d edgeOn=%d（2 跳）' % (
        new['click_sc']['sel'], new['click_sc']['dim'], new['click_sc']['hot'],
        orig['click_sc']['on'], orig['click_sc']['near'], orig['click_sc']['off'], orig['click_sc']['edgeOn']))
    print(json.dumps({'new_frame': new['click_sc']['frame'], 'orig_frame': orig['click_sc']['frame']},
                     ensure_ascii=False))
    sys.exit(0 if all(checks.values()) else 1)


if __name__ == '__main__':
    main()
