import re
import sys
import urllib.parse
import requests
import urllib3
sys.path.append('..')
from base.spider import Spider
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
class Spider(Spider):
    host = 'https://www.dongman.la'
    classes = [
        {'type_id': 'manhua/serial', 'type_name': '最近更新'},
        {'type_id': 'manhua/japan', 'type_name': '日本'},
        {'type_id': 'manhua/hongkongtaiwan', 'type_name': '港台'},
        {'type_id': 'manhua/oumei', 'type_name': '欧美'},
        {'type_id': 'manhua/guochan', 'type_name': '国产'},
        {'type_id': 'manhua/hanguo', 'type_name': '韩漫'},
        {'type_id': 'manhua/finish', 'type_name': '已完结'},
    ]
    def getName(self):
        return '动漫啦'
    def init(self, extend=''):
        pass
    def isVideoFormat(self, url):
        return False
    def manualVideoCheck(self):
        return False
    def destroy(self):
        pass
    def getHeader(self):
        return {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Referer': 'https://www.dongman.la/',
            'Accept-Encoding': 'gzip, deflate',
            'Connection': 'keep-alive',
        }
    def _fetch(self, url):
        for _ in range(2):
            try:
                r = requests.get(url, headers=self.getHeader(), timeout=12, verify=False)
                if r.status_code == 200:
                    r.encoding = 'utf-8'
                    return r.text
            except Exception:
                pass
        return ''
    def _text(self, s):
        return re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', s or '')).strip()
    def _abs(self, u):
        if not u:
            return ''
        if u.startswith('//'):
            return 'https:' + u
        if u.startswith('/'):
            return self.host + u
        return u
    def _parse_list(self, html):
        items = []
        seen = {}
        for block in re.findall(r'<li[^>]*class="flex[^"]*"[^>]*>(.*?)</li>', html, re.S):
            m = re.search(r'href="(/manhua/detail/\d+/)"', block)
            if not m:
                continue
            href = m.group(1)
            if href in seen:
                continue
            title = ''
            tm = re.search(r'<h2[^>]*>.*?<a[^>]*>(.*?)</a>', block, re.S)
            if tm:
                title = self._text(tm.group(1))
            if not title:
                tm = re.search(r'title="([^"]+)"', block)
                title = tm.group(1).replace('漫画', '').strip() if tm else ''
            pic = ''
            im = re.search(r'<img[^>]+src="([^"]+)"', block)
            if im:
                pic = self._abs(im.group(1))
            remark = ''
            rm = re.search(r'最新：\s*<a[^>]*>(.*?)</a>', block, re.S)
            if rm:
                remark = self._text(rm.group(1))
            if title:
                item = {'vod_id': href, 'vod_name': title, 'vod_pic': pic, 'vod_remarks': remark}
                seen[href] = item
                items.append(item)
        for attrs, inner in re.findall(r'<a([^>]+href="/manhua/detail/\d+/"[^>]*)>(.*?)</a>', html, re.S):
            hm = re.search(r'href="(/manhua/detail/\d+/)"', attrs)
            if not hm:
                continue
            href = hm.group(1)
            title = ''
            tm = re.search(r'<h3[^>]*>(.*?)</h3>', inner, re.S)
            if tm:
                title = self._text(tm.group(1))
            if not title:
                tm = re.search(r'title="([^"]+)"', attrs)
                if tm:
                    title = tm.group(1).replace('漫画', '').strip()
            if not title:
                tm = re.search(r'alt="([^"]+)"', inner)
                if tm:
                    title = tm.group(1).replace('漫画封面', '').strip()
            pic = ''
            im = re.search(r'<img[^>]+src="([^"]+)"', inner)
            if im:
                pic = self._abs(im.group(1))
            remark = ''
            pm = re.search(r'<p[^>]*>(.*?)</p>', inner, re.S)
            if pm:
                remark = self._text(pm.group(1))
            if href in seen:
                if pic and not seen[href]['vod_pic']:
                    seen[href]['vod_pic'] = pic
                if remark and not seen[href]['vod_remarks']:
                    seen[href]['vod_remarks'] = remark
                continue
            if title:
                item = {'vod_id': href, 'vod_name': title, 'vod_pic': pic, 'vod_remarks': remark}
                seen[href] = item
                items.append(item)
        return items
    def homeContent(self, filter):
        html = self._fetch(self.host + '/')
        return {'class': self.classes, 'filters': {}, 'list': self._parse_list(html)[:30]}
    def homeVideoContent(self):
        return self.categoryContent('manhua/serial', '1', None, {})
    def categoryContent(self, tid, pg, filter, extend):
        pg = str(pg or '1')
        path = str(tid or 'manhua/serial').strip('/')
        if not path.startswith('manhua/'):
            path = 'manhua/' + path
        url = self.host + '/' + path + '/' if pg == '1' else self.host + '/' + path + '/' + pg + '.html'
        html = self._fetch(url)
        return {'list': self._parse_list(html), 'page': pg, 'pagecount': 999, 'limit': 30, 'total': 99999}
    def searchContent(self, key, quick, pg='1'):
        pg = str(pg or '1')
        url = self.host + '/manhua/so/' + urllib.parse.quote(str(key)) + '/' + pg + '.html'
        html = self._fetch(url)
        items = self._parse_list(html)
        hit = [x for x in items if str(key) in x['vod_name'] or x['vod_name'] in str(key)]
        return {'list': hit or items, 'page': pg, 'pagecount': 99, 'limit': 30, 'total': 9999}
    def _meta(self, html, prop):
        m = re.search(r'<meta[^>]+property="' + re.escape(prop) + r'"[^>]+content="([^"]*)"', html)
        if not m:
            m = re.search(r'<meta[^>]+content="([^"]*)"[^>]+property="' + re.escape(prop) + r'"', html)
        return m.group(1).strip() if m else ''
    def detailContent(self, ids):
        vid = str(ids[0]) if isinstance(ids, list) and ids else str(ids)
        url = vid if vid.startswith('http') else self.host + '/' + vid.lstrip('/')
        html = self._fetch(url)
        if not html:
            return {'list': []}
        name = self._meta(html, 'og:title').replace('漫画在线阅读', '').strip()
        if not name:
            m = re.search(r'<h1[^>]*>(.*?)</h1>', html, re.S)
            name = self._text(m.group(1)) if m else ''
        cover = self._abs(self._meta(html, 'og:image'))
        desc = self._meta(html, 'og:description')
        chapters = []
        seen = set()
        for href, text in re.findall(r'<a[^>]+href="(/manhua/chapter/\d+/\d+/)"[^>]*>(.*?)</a>', html, re.S):
            title = self._text(text)
            if not title or '开始阅读' in title or href in seen:
                continue
            seen.add(href)
            chapters.append(title + '$' + href)
        chapters.reverse()
        play_url = '#'.join(chapters)
        return {'list': [{
            'vod_id': vid,
            'vod_name': name,
            'vod_pic': cover,
            'type_name': '漫画',
            'vod_content': desc,
            'vod_play_from': '动漫啦$$$动漫啦(Pics)',
            'vod_play_url': play_url + '$$$' + play_url,
        }]}
    def playerContent(self, flag, id, vipFlags):
        url = str(id) if str(id).startswith('http') else self.host + '/' + str(id).lstrip('/')
        html = self._fetch(url)
        imgs = []
        for src in re.findall(r'<img[^>]+src="([^"]+\.(?:jpg|jpeg|png|webp)[^"]*)"', html, re.I):
            src = self._abs(src)
            if any(x in src for x in ['logo', 'cover', 'banner', 'icon']):
                continue
            if src not in imgs:
                imgs.append(src)
        if not imgs:
            return {'parse': 1, 'url': url, 'header': self.getHeader()}
        protocol = 'pics' if 'Pics' in str(flag) else 'mange'
        return {'parse': 0, 'playUrl': '', 'url': protocol + '://' + '&&'.join(imgs), 'header': ''}
    def localProxy(self, param):
        return []
