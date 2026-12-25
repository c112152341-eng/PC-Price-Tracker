"""Refresh the public hardware catalogue. Python 3.10+, curl."""
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from html import unescape
from pathlib import Path
import json
import re
import subprocess
import time
import unicodedata

ROOT = Path(__file__).resolve().parent
COOL = 'https://www.coolpc.com.tw/evaluate.php'
SINYA = 'https://www.sinya.com.tw/diy/'
# CoolPC row number, Sinya catalogue IDs, shared display category
GROUPS = [
    (12,[5],'顯示卡'), (4,[1],'處理器 CPU'), (5,[2],'主機板'),
    (6,[3],'記憶體 RAM'), (7,[105],'固態硬碟 SSD'), (8,[4],'傳統硬碟 HDD'),
    (10,[11],'空冷與散熱配件'), (11,[150],'水冷'), (14,[8],'機殼'),
    (15,[9],'電源供應器與 UPS'), (16,[96],'風扇與機殼配件'), (23,[6],'光碟機'),
    (27,[],'擴充卡'), (13,[7],'螢幕與支架'), (9,[63],'外接儲存'),
    (17,[13,245],'鍵盤與控制器'), (18,[14],'滑鼠與數位板'),
    (19,[12,172],'網通設備'), (20,[],'NAS 與網路攝影機'),
    (21,[244],'影音與直播'), (22,[33,16],'喇叭與耳機'),
    (24,[35],'USB 周邊與外接盒'), (25,[60],'攝影機'), (26,[],'列印與 UPS'),
    (28,[],'線材與轉接器')
]
BRANDS = """微星 MSI,華碩 ASUS,技嘉 GIGABYTE,華擎 ASROCK,AMD,INTEL,三星 SAMSUNG,金士頓 KINGSTON,美光 CRUCIAL,威剛 ADATA,十銓 TEAMGROUP,芝奇 G.SKILL,海盜船 CORSAIR,希捷 SEAGATE,東芝 TOSHIBA,WD_BLACK WD,聯力 LIANLI,酷碼 COOLERMASTER,曜越 THERMALTAKE,安鈦克 ANTEC,振華 SUPERFLOWER,海韻 SEASONIC,全漢 FSP,喬思伯 JONSBO,貓頭鷹 NOCTUA,羅技 LOGITECH,雷蛇 RAZER,藍寶石 SAPPHIRE,撼訊 POWERCOLOR,索泰 ZOTAC,映眾 INNO3D,必恩威 PNY,鎧俠 KIOXIA,宏碁 ACER,戴爾 DELL,飛利浦 PHILIPS,明基 BENQ,銀欣 SILVERSTONE,酷凍 ARCTIC,利民 THERMALRIGHT,酷獸 KLEVV,LG,AOC,TP-LINK,D-LINK,ADATA,MONTECH,PHANTEKS,NZXT,LEXAR,HYTE,HYperX,HIKSEMI,ID-COOLING""".upper().split(',')
aliases = {word: group.split()[-1] for group in BRANDS for word in group.split()}
brand_pattern = re.compile('|'.join(re.escape(a) + (r'(?![A-Z])' if a.isascii() else '')
                                    for a in sorted(aliases, key=len, reverse=True)))


def fetch(url, form=None):
    args = ['curl','-fsSL','--max-time','25','--retry','2',url]
    if form is not None:
        args.extend(['-d',form])
    return subprocess.check_output(args)


def clean(text):
    return ' '.join(unescape(re.sub('<[^>]*>', ' ', text)).split())


def cool_items(page, number):
    section = page.split('共有商品')[number].split('</SELECT>',1)[0]
    for line in re.findall(r'<option\b[^>]*>([^<]*)', section, re.I):
        match = re.search(r'[,，]\s*\$(\d+)(?:↘\$(\d+))?', line)
        if match:
            yield clean(line[:match.start()]), int(match[2] or match[1]), COOL


def sinya_items(items):
    for item in items:
        price = str(item.get('price')).replace(',','')
        code = str(item.get('prod_id'))
        if price.isdigit() and code.isdigit() and item.get('prod_name'):
            yield clean(item['prod_name'].split('<')[0]), int(price), 'https://www.sinya.com.tw/prod/' + code


def norm(text):
    return unicodedata.normalize('NFKC',text).upper().strip()


def identify(number, name, store):
    full = norm(name)
    match = re.search(r'\{([^{}]+)\}',full)
    model = match[1] if match and not store else re.split(r'[(【/]',full)[0]
    brand_match = brand_pattern.search(full[:36])
    brand = aliases[brand_match[0]] if brand_match else '其他'
    token = re.sub(r'\s+', '',model)
    for alias, owner in aliases.items():
        if owner == brand:
            token = token.removeprefix(alias)
    token = re.sub(r'WHITE白色$', 'WHITE', token)
    if number == 4:
        token = token.replace('RYZEN','R').replace('COREI','I')
        token = token.removesuffix('TRAY').removesuffix('MPK')
        package = '散裝' if re.search('TRAY|散裝|無外盒',full) else 'MPK' if 'MPK' in full else '盒裝'
        token += package
    if number == 7:
        token = re.sub(r'(\d+[GT])B$',r'\1',token)
        if '含散熱片' in full or '附散熱片' in full:
            token += '含散熱片'
    if number == 8:
        sku = re.search(r'(?<![A-Z0-9])(?:ST|WD|HD|MG|MQ|DT)[A-Z0-9-]{6,}(?![A-Z0-9])',full)
        if sku:
            token = sku[0]
    if number in (10,11,13,14,15,16,17,18,19,22,23,24,25,27):
        title = re.sub(r'^(?:【[^】]+】)+','',full)
        title = re.split(r'[(【/]',title)[0] if store else model
        token = re.sub(r'\s+','',title)
        for alias, owner in aliases.items():
            if owner == brand:
                token = token.removeprefix(alias)
        token = re.sub(r'(電競螢幕|液晶螢幕|電源供應器|水冷散熱器|空冷散熱器|玻璃透側機殼|電腦機殼|電競滑鼠|電競鍵盤)$','',token)
        if len(token)<5 or token.isdigit():
            return brand,None
        variants = re.findall(r'黑色?|白色?|銀色?|粉紅|單顆|三入|雙入|\d+入裝',full.split('/')[0])
        token += ''.join(variants).replace('色','')
    elif number not in (4,5,7,8,12):
        # Other categories often encode color, kit size and switches outside the model.
        token = re.sub(r'[\s{}]', '',full)
    if brand == '其他' or len(token)<4 or not re.search(r'\d',token):
        return brand, None
    return brand, token


def build(page, sources):
    rows = []
    for number, ids, category in GROUPS:
        groups = defaultdict(lambda: [{},{}])
        other = (item for i in ids for item in sinya_items(sources[i]))
        for shop, items in enumerate((cool_items(page,number),other)):
            for name, price, url in items:
                if not price or not name or re.search('組裝價|搭購價|限搭|限組|搭機價|專案價|套裝價|已售完|已售罄|缺貨中',name):
                    continue
                brand, token = identify(number,name,shop)
                if re.search(r'搭購|任搭價|組合價|買.*送|專案|[+＋]\s*(?:[A-Za-z]{3,}|華碩|微星|技嘉|華擎)',name):
                    token = None
                key = token or (shop,name)
                groups[brand,key][shop][name,price] = [name,price,url]
        for (brand,key), pair in groups.items():
            a,b = [list(items.values()) for items in pair]
            if len(a)==len(b)==1:
                rows.append([category,brand,a[0],b[0]])
            else:
                rows.extend([category,brand,x,None] for x in a)
                rows.extend([category,brand,None,x] for x in b)
    rows.sort(key=lambda r: not (r[2] and r[3]))
    return rows


def publish(rows):
    matches = sum(bool(a and b) for _,_,a,b in rows)
    print(len(rows),'rows,',matches,'pairs')
    if len(rows)<2000 or matches<40:
        raise ValueError('Catalogue unexpectedly small')
    stamp = datetime.now(timezone(timedelta(hours=8))).strftime('%Y/%m/%d %H:%M')
    template = (ROOT/'catalog.html').read_text(encoding='utf8')
    payload = json.dumps(rows,ensure_ascii=False,separators=(',',':')).replace('<',r'\u003c')
    html = template.replace('@TIME@',stamp).replace('@EPOCH@',str(int(time.time()))).replace('@DATA@',payload)
    target = ROOT/'docs/index.html'
    temp = target.with_suffix('.tmp')
    temp.write_text(html,encoding='utf8')
    temp.replace(target)


if __name__ == '__main__':
    page = fetch(COOL).decode('cp950',errors='replace')
    if page.count('共有商品') != 30 or '處理器 CPU' not in clean(page.split('共有商品')[3]):
        raise ValueError('Check CoolPC category order')
    sources = {}
    for _,ids,_ in GROUPS:
        for i in ids:
            time.sleep(1)
            sources[i] = json.loads(fetch(SINYA+'show_search',f'id={i}'))['searchProds']
            if not sources[i]:
                raise ValueError(f'Empty Sinya category {i}')
    publish(build(page,sources))
