import base64
import re
import sys
from urllib.parse import quote
import requests
import urllib3
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
sys.path.append('..')
from base.spider import Spider

class Spider(Spider):
    def init(self, extend=""):
        self.host = "https://www.8xx6.lol"
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8',
            'Accept-Encoding': 'gzip, deflate',
            'Referer': self.host + '/',
        }
        self.session = requests.Session()
        self.session.headers.update(self.headers)
        self.cates = [
            ('901179', '国产精品'),
            ('911179', '国产'),
            ('921179', '有码'),
            ('931179', '无码'),
            ('941179', '欧美'),
            ('951179', '传媒'),
            ('961179', '探花'),
            ('971179', '中文'),
        ]

    def getName(self):
        return "Px8x"

    def isVideoFormat(self, url=""):
        u = str(url or '').lower()
        return '.m3u8' in u or '.mp4' in u

    def manualVideoCheck(self):
        return False

    def destroy(self):
        pass

    def _get(self, path):
        url = path if str(path).startswith('http') else self.host + path
        for _ in range(2):
            try:
                r = self.session.get(url, verify=False, timeout=10)
                if r.status_code == 200:
                    r.encoding = 'utf-8'
                    return r.text
            except Exception:
                continue
        return ''

    def _title(self, raw):
        try:
            html = base64.b64decode(raw).decode('utf-8', errors='replace')
        except Exception:
            return ''
        html = re.sub(r'<span[^>]*display:\s*none[^>]*>.*?</span>', '', html, flags=re.S)
        return re.sub(r'<[^>]+>', '', html).strip()

    def _list(self, html):
        items = []
        seen = set()
        for block in re.findall(r'<div class="thumbnail group">(.*?)</div>\s*</div>', html, re.S):
            m = re.search(r'href="/video/(\d+)\.html"', block)
            if not m or m.group(1) in seen:
                continue
            im = re.search(r'<img[^>]+src="([^"]+)"', block)
            tm = re.search(r"document\.write\(d\('([^']+)'\)\)", block)
            title = self._title(tm.group(1)) if tm else ''
            if not title:
                continue
            seen.add(m.group(1))
            pic = im.group(1) if im else ''
            if pic.startswith('/'):
                pic = self.host + pic
            items.append({'vod_id': m.group(1), 'vod_name': title, 'vod_pic': pic, 'vod_remarks': '', 'style': {'ratio': 1.77, 'type': 'rect'}})
        if not items:
            for m in re.finditer(r'href="/video/(\d+)\.html"[^>]*>\s*<img[^>]+src="([^"]+)"', html):
                if m.group(1) in seen:
                    continue
                seen.add(m.group(1))
                items.append({'vod_id': m.group(1), 'vod_name': m.group(1), 'vod_pic': m.group(2), 'vod_remarks': '', 'style': {'ratio': 1.77, 'type': 'rect'}})
        return items

    def homeContent(self, filter=False):
        return {'class': [{'type_id': tid, 'type_name': name} for tid, name in self.cates], 'filters': {}, 'list': self._list(self._get('/'))[:24]}

    def homeVideoContent(self):
        return {'list': self._list(self._get('/'))[:24]}

    def categoryContent(self, tid='901179', pg=1, filter=False, extend=None):
        extend = extend or {}
        target = str(extend.get('sub_id') or tid or '901179')
        try:
            pn = max(int(pg), 1)
        except Exception:
            pn = 1
        items = self._list(self._get(f'/list/{target}-{pn}.html'))
        return {'list': items, 'page': pn, 'pagecount': pn + 1 if len(items) >= 20 else pn, 'limit': len(items), 'total': len(items)}

    def detailContent(self, ids=None):
        vid = str((ids or [''])[0])
        m = re.search(r'(\d+)', vid)
        if not m:
            return {'list': []}
        vid = m.group(1)
        html = self._get(f'/video/{vid}.html')
        if not html:
            return {'list': []}
        title = ''
        hm = re.search(r'<h1[^>]*>(.*?)</h1>', html, re.S)
        if hm:
            tm = re.search(r"d\('([^']+)'\)", hm.group(1))
            title = self._title(tm.group(1)) if tm else re.sub(r'<[^>]+>', '', hm.group(1)).strip()
        if not title:
            tm = re.search(r'<title>(.*?)</title>', html, re.S)
            title = re.sub(r'<[^>]+>', '', tm.group(1)).strip() if tm else vid
        pic = ''
        pm = re.search(r'<meta[^>]+property="og:image"[^>]+content="([^"]+)"', html)
        if pm:
            pic = pm.group(1)
        play = ''
        lm = re.search(r"loadSource\('([^']+)'\)", html)
        if lm:
            play = lm.group(1)
        if not play:
            um = re.search(r'"url"\s*:\s*"(http[^"]+)"', html)
            if um:
                play = um.group(1).replace('\\/', '/')
        vod = {'vod_id': vid, 'vod_name': title, 'vod_pic': pic, 'vod_type': '', 'vod_year': '', 'vod_area': '', 'vod_remarks': '', 'vod_actor': '', 'vod_director': '', 'vod_content': '', 'vod_play_from': 'Px8x' if play else '', 'vod_play_url': f'在线播放${play}' if play else ''}
        return {'list': [vod]}

    def searchContent(self, key="", quick=False, pg="1"):
        try:
            pn = max(int(pg), 1)
        except Exception:
            pn = 1
        html = self._get(f'/search.php?content={quote(str(key))}&page={pn}')
        return {'list': self._list(html), 'page': pn}

    def playerContent(self, flag="", id="", vipFlags=None):
        return {'parse': 0, 'url': id, 'playUrl': '', 'header': {'User-Agent': self.headers['User-Agent'], 'Accept-Encoding': 'gzip, deflate', 'Referer': self.host + '/'}}

    def localProxy(self, param=None):
        return None
