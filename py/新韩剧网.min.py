import re
import sys
import requests
from urllib import parse
from pyquery import PyQuery
from Crypto.Cipher import AES
from Crypto.Util.Padding import unpad
import base64
sys.path.append('..')
from base.spider import Spider
class Spider(Spider):
    def __init__(self):
        super().__init__()
        self.name = '新韩剧网'
        self.error_play_url = 'https://kjjsaas-sh.oss-cn-shanghai.aliyuncs.com/u/3401405881/20240818-936952-fc31b16575e80a7562cdb1f81a39c6b0.mp4'
        self.home_url = 'https://www.9hanju.com'
        self.headers = {'User-Agent': 'Mozilla/5.0 (Linux; Android 10; K) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/135.0.0.0 Mobile Safari/537.36', 'Referer': 'https://www.9hanju.com/', 'Accept-Encoding': 'gzip, deflate', 'Accept-Language': 'zh-CN,zh;q=0.9'}
        self._home_list = []
    def getName(self):
        return self.name
    def isVideoFormat(self, url):
        return bool(url) and any(x in str(url).lower() for x in ('.m3u8', '.mp4', '.flv'))
    def manualVideoCheck(self):
        return False
    def destroy(self):
        pass
    def init(self, extend='{}'):
        self.extend = extend
    def _get(self, url):
        r = requests.get(url, headers=self.headers, timeout=10)
        r.encoding = 'utf-8'
        return PyQuery(r.text)
    def _pic(self, u):
        u = str(u or '')
        if not u:
            return ''
        if u.startswith('//'):
            return 'https:' + u
        return u if u.startswith('http') else 'https:' + u
    def _cards(self, doc):
        out = []
        for a in doc('div.list ul li').items():
            href = a('a').attr('href')
            if not href:
                continue
            out.append({'vod_id': str(href), 'vod_name': str(a('a').attr('title') or ''), 'vod_pic': self._pic(a('a').attr('data-original')), 'vod_remarks': str(a('span.tip').text() or '')})
        return out
    def homeContent(self, filter):
        result = {'class': [{'type_id': '1', 'type_name': '韩剧'}, {'type_id': '3', 'type_name': '韩国电影'}, {'type_id': '4', 'type_name': '韩国综艺'}, {'type_id': 'hot', 'type_name': '排行榜'}, {'type_id': 'new', 'type_name': '最新更新'}], 'filters': {}, 'list': [], 'parse': 0, 'jx': 0}
        try:
            result['list'] = self._cards(self._get(self.home_url))
        except Exception:
            pass
        self._home_list = result['list']
        return result
    def homeVideoContent(self):
        if self._home_list:
            return {'list': self._home_list}
        return {'list': self.homeContent(False).get('list', [])}
    def categoryContent(self, cid, page, filter, ext):
        try:
            page = max(int(page), 1)
        except Exception:
            page = 1
        result = {'list': [], 'parse': 0, 'jx': 0, 'page': page, 'pagecount': page, 'limit': 30, 'total': 0}
        url = self.home_url + ('/%s.html' % cid if str(cid) in ('hot', 'new') else '/list/%s---%d.html' % (cid, page - 1))
        try:
            doc = self._get(url)
            if str(cid) in ('hot', 'new'):
                for a in doc('div.txt ul li').items():
                    href = a('a').attr('href')
                    if not href:
                        continue
                    result['list'].append({'vod_id': str(href), 'vod_name': str(a('a').text() or ''), 'vod_pic': 'https://youke2.picui.cn/s1/2025/12/21/694796745c0c6.png', 'vod_remarks': str(a('#actor').text() or ''), 'style': {'type': 'list'}})
                result['pagecount'] = 1
            else:
                result['list'] = self._cards(doc)
                result['pagecount'] = page + 1 if result['list'] else page
            result['total'] = len(result['list'])
        except Exception:
            pass
        return result
    def detailContent(self, did):
        result = {'list': [], 'parse': 0, 'jx': 0}
        href = str(did[0] if isinstance(did, list) and did else did or '')
        try:
            doc = self._get(self.home_url + href)
            eps = []
            for a in doc('div.play ul li').items():
                m = re.search("'(.*?)'", a('a').attr('onclick') or '')
                if m:
                    eps.append('%s$%s' % (a('a').text() or '正片', m.group(1)))
            vod = {'type_name': doc('div.detail div.info dl:eq(2) dd').text(), 'vod_id': href, 'vod_name': doc('div.detail div.info dl:eq(0) dd').text(), 'vod_pic': '', 'vod_remarks': doc('div.detail div.info dl:eq(4) dd').text(), 'vod_year': doc('div.detail div.info dl:eq(5) dd').text(), 'vod_area': '', 'vod_actor': doc('div.detail div.info dl:eq(1) dd').text(), 'vod_director': '', 'vod_content': doc('div.juqing').text(), 'vod_play_from': doc('#playlist').text(), 'vod_play_url': '#'.join(eps)}
            img = doc('div.detail img').attr('data-original') or doc('div.detail img').attr('src')
            vod['vod_pic'] = self._pic(img) if img else ''
            result['list'].append(vod)
        except Exception:
            pass
        return result
    def searchContent(self, key, quick, page='1'):
        result = {'list': [], 'parse': 0, 'jx': 0, 'page': 1, 'pagecount': 1, 'limit': 30, 'total': 0}
        try:
            headers = dict(self.headers)
            headers['Content-type'] = 'application/x-www-form-urlencoded'
            r = requests.post(self.home_url + '/search/', headers=headers, data='show=searchkey&keyboard=' + parse.quote(str(key)), timeout=10)
            r.encoding = 'utf-8'
            doc = PyQuery(r.text)
            for a in doc('div.txt ul li').items():
                href = a('a').attr('href')
                if not href:
                    continue
                result['list'].append({'vod_id': str(href), 'vod_name': str(a('a').text() or ''), 'vod_pic': 'https://youke2.picui.cn/s1/2025/12/21/694796745c0c6.png', 'vod_remarks': str(a('#actor').text() or ''), 'style': {'type': 'list'}})
            result['total'] = len(result['list'])
        except Exception:
            pass
        return result
    def playerContent(self, flag, pid, vipFlags):
        result = {'url': self.error_play_url, 'parse': 0, 'jx': 0, 'header': {'User-Agent': self.headers['User-Agent'], 'Referer': self.home_url + '/', 'Accept-Encoding': 'gzip, deflate'}}
        try:
            r = requests.get(self.home_url + '/u/u1.php?ud=%s' % pid, headers=self.headers, timeout=10)
            if r.ok:
                key = b'my-to-newhan-2025' + bytes(15)
                raw = base64.b64decode(r.text)
                result['url'] = unpad(AES.new(key, AES.MODE_CBC, raw[:16]).decrypt(raw[16:]), AES.block_size).decode().strip()
        except Exception:
            pass
        return result
    def localProxy(self, param):
        return {'code': 404, 'content': b'', 'headers': {}}
