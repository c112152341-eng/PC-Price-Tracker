"""Build the Pages snapshot using public store listings, Python 3.10+."""
import json
import re
import subprocess
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parent
COOL = 'https://www.coolpc.com.tw/evaluate.php'
SINYA = 'https://gateway.sinya.com.tw/api/diy/search?keyword='

# Exact CoolPC option name, Sinya product ID and required name fragment.
catalog = [
    ('RTX 5070', 'RTX5070 12G VENTUS 2X OC', 209394),
    ('RTX 5070', 'RTX5070 12G VENTUS 3X OC', 209232),
    ('RTX 5070', 'RTX5070 12G SHADOW 2X OC', 209231),
    ('RTX 5070', 'RTX5070 12G GAMING TRIO OC', 209230),
    ('RTX5060', 'RTX5060 8G VENTUS 2X OC WHITE', 212628),
    ('RTX5060', 'RTX5060Ti 8G VENTUS 2X OC PLUS', 211377),
    ('RTX5060', 'RTX5060Ti 8G VENTUS 2X OC WHITE PLUS', 224833),
    ('7800X3D', 'AMD R7 7800X3D', 220977),
    ('14400F', 'Intel i5-14400F', 195159),
    ('990 PRO', '990 PRO 1TB', 219446),
    ('990 PRO', '990 PRO 2TB', 219447),
    ('990 PRO', '990 PRO 4TB', 220727),
]


def fetch(url):
    return subprocess.check_output([
        'curl', '-fsSL', '--max-time', '25', '--retry', '2', url
    ])


def cool_prices(page):
    prices = {}
    for line in re.findall(r'<option\b[^>]*>([^<]+)', page, re.I):
        match = re.match(r'(?:三星 Samsung)?｛([^｝]+)｝(.*?),\s*\$(\d+)(?:↘\$(\d+))?', line)
        if not match or re.search('限組裝|限搭|售完|缺貨|組裝價', line):
            continue
        name, detail, original, reduced = match.groups()
        if name.startswith('990 PRO') and '含散熱片' not in detail:
            continue
        if name.startswith('AMD') and '散裝' not in detail:
            continue
        if name.startswith('Intel') and '代理盒裝' not in detail:
            continue
        prices.setdefault(name, set()).add(int(reduced or original))
    return prices


def collect():
    prices = cool_prices(fetch(COOL).decode('cp950', errors='replace'))
    products = {}
    for keyword in dict.fromkeys(row[0] for row in catalog):
        time.sleep(1)
        result = json.loads(fetch(SINYA + quote(keyword)))
        if result['status'] != 'success' or not result['data']:
            raise ValueError(keyword)
        for item in result['data']:
            products[int(item['prod_id'])] = item
    data = {'/parts': []}
    for keyword, model, code in catalog:
        if model.startswith('RTX'):
            category, brand, key = '顯示卡', 'MSI', '微星 ' + model
            required = model
            label = model.replace('RTX', 'RTX ')
        elif model.startswith('990'):
            category, brand, key = '固態硬碟 SSD', 'Samsung', model
            required = model
            label = model + ' 含散熱片'
        else:
            category, brand, key = '處理器 CPU', model.split()[0], model
            required = keyword
            label = 'Ryzen 7 7800X3D 散裝' if brand == 'AMD' else 'Core i5-14400F 代理公司貨'
        item = products.get(code)
        values = prices.get(key, set())
        if not item or len(values) != 1:
            continue
        name = item['prod_name'].split('<')[0]
        if required.upper().replace(' ', '') not in name.upper().replace(' ', ''):
            continue
        if re.search(r'組裝價|專案|限搭|售完|缺貨|\+', name):
            continue
        if brand == 'Samsung' and '含散熱片' not in name:
            continue
        if brand == 'AMD' and 'Tray' not in name:
            continue
        if brand == 'Intel' and '代理公司貨' not in name:
            continue
        if brand == 'MSI' and name.split('(')[0].replace('白色','').replace(' ','').upper() != key.replace(' ','').upper():
            continue
        a, b = next(iter(values)), int(item['current_price'])
        if not (100 < min(a,b) <= max(a,b) < 500000):
            continue
        index = len(data['/parts'])
        data['/parts'].append([index, category, brand, label])
        data[f'/prices/{index}'] = sorted([['原價屋', a], ['欣亞', b]], key=lambda row: row[1])
        print(label, a, b)
    if len(data['/parts']) < 6:
        raise ValueError('Too few matches to replace the previous snapshot')
    return data


def publish(data):
    page = (ROOT / 'index.html').read_text(encoding='utf8')
    stamp = datetime.now(timezone(timedelta(hours=8))).strftime('%Y/%m/%d %H:%M')
    count = len(data['/parts'])
    page = page.replace('範例資料 · 12 款零件 ／ 3 家店', f'{count} 款零件 ／ 2 家店')
    page = page.replace('店家與價格均為模擬資料。', '僅列出兩店可配對的單品，實際售價與庫存以店家為準。')
    page = page.replace('<h1>電腦零件比價</h1>', f'''<h1>電腦零件比價</h1>
    <p>查價時間（台灣） {stamp}　·　每日排程 08:23、14:23、20:23</p>
    <p id="age"></p>''')
    page = page.replace('row.insertCell().textContent = shop', f"""
      const link = document.createElement('a')
      link.href = shop === '原價屋' ? '{COOL}' : 'https://www.sinya.com.tw/'
      link.textContent = shop + ' ↗'
      link.target = '_blank'
      link.rel = 'noopener'
      link.style.color = '#165d48'
      row.insertCell().append(link)""")
    page = page.replace('<script>', '''<script>
if (Date.now() - ''' + str(int(time.time()*1000)) + ''' > 86400000)
  document.querySelector('#age').textContent = '報價已超過一天，請至店家確認最新價格。'
window.sampleData = ''' + json.dumps(data, ensure_ascii=False) + ';\n', 1)
    if '模擬資料' in page or 'window.sampleData =' not in page:
        raise ValueError('Unexpected template')
    target = ROOT / 'docs/index.html'
    temp = target.with_suffix('.tmp')
    temp.write_text(page, encoding='utf8')
    temp.replace(target)


if __name__ == '__main__':
    publish(collect())
