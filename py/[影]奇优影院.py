import sys
sys.path.append('..')
from base.spider import Spider
import re
import requests
from lxml import etree
from urllib.parse import urljoin

HOST = 'http://www.qujou.goe888.com'
MIP = HOST + '/mip'
SEARCH_HOST = 'http://qiyoudy5.com'
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'

class Spider(Spider):
    def getName(self):
        return '奇优影院'

    def init(self, extend=''):
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': UA,
            'Accept-Encoding': 'gzip, deflate',
            'Accept-Language': 'zh-CN,zh;q=0.9',
            'Referer': MIP + '/index.html',
        })
        self._home_cache = None

    def _get(self, url, timeout=15):
        try:
            r = self.session.get(url, timeout=timeout)
            r.encoding = 'utf-8'
            return r.text
        except Exception:
            return ''

    def _root(self, html):
        if not html:
            return None
        html = re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]', '', html)
        try:
            return etree.HTML(html)
        except Exception:
            return None

    def _first(self, arr, default=''):
        return arr[0].strip() if arr and isinstance(arr[0], str) else (arr[0] if arr else default)

    def _parse_list(self, root):
        videos = []
        if root is None:
            return videos
        for a in root.xpath("//a[contains(@class,'stui-vodlist__thumb')]"):
            href = a.get('href') or ''
            name = (a.get('title') or '').strip()
            if not href or not name or '/view/' not in href:
                continue
            pic = a.get('data-original') or ''
            if not pic:
                pic = self._first(a.xpath('.//mip-img/@src') or a.xpath('.//img/@data-original') or a.xpath('.//img/@src'))
            remark = self._first(a.xpath(".//span[contains(@class,'pic-text')]/text()"))
            videos.append({'vod_id': href, 'vod_name': name, 'vod_pic': pic, 'vod_remarks': remark})
        seen = set()
        out = []
        for v in videos:
            if v['vod_id'] in seen:
                continue
            seen.add(v['vod_id'])
            out.append(v)
        return out

    def homeContent(self, filter=False):
        cate = {'电影': '1', '电视剧': '2', '动漫': '3', '综艺': '4', '伦理': '6'}
        classes = [{'type_name': k, 'type_id': v} for k, v in cate.items()]
        filters = {}
        for tid in cate.values():
            filters[tid] = [{'key': 'by', 'name': '排序', 'value': [{'n': '按时间', 'v': 'time'}, {'n': '按人气', 'v': 'hit'}]}]
        result = {'class': classes, 'filters': filters}
        try:
            result['list'] = self.homeVideoContent().get('list', [])
        except Exception:
            result['list'] = []
        return result

    def homeVideoContent(self):
        if self._home_cache is not None:
            return {'list': self._home_cache}
        root = self._root(self._get(MIP + '/index.html', timeout=8))
        items = self._parse_list(root)
        self._home_cache = items
        return {'list': items}

    def categoryContent(self, tid, pg='1', filter=False, extend=None):
        pg = int(pg) if str(pg).isdigit() else 1
        order = (extend or {}).get('by', 'time') if isinstance(extend, dict) else 'time'
        url = '%s/list/%s_%d.html?order=%s' % (MIP, tid, pg, order)
        root = self._root(self._get(url))
        videos = self._parse_list(root)
        pagecount = pg + 1 if videos else pg
        if root is not None:
            nums = []
            for link in root.xpath("//ul[contains(@class,'stui-page')]//a/@href"):
                m = re.search(r'list/\d+_(\d+)\.html', link or '')
                if m:
                    nums.append(int(m.group(1)))
            if nums:
                pagecount = max(nums)
        return {'list': videos, 'page': pg, 'pagecount': pagecount, 'limit': 90, 'total': pagecount * 90}

    def detailContent(self, ids):
        if not ids:
            return {'list': []}
        tid = str(ids[0])
        path = tid if tid.startswith('/') else '/' + tid
        html = self._get(MIP + path)
        root = self._root(html)
        if root is None:
            return {'list': []}
        title = self._first(root.xpath('//h1//text()'))
        if not title:
            page_title = self._first(root.xpath('//title/text()'))
            m = re.search(r'《(.*?)》', page_title or '')
            title = m.group(1) if m else ''
        pic = self._first(root.xpath("//div[contains(@class,'stui-content__thumb')]//mip-img/@src")
                          or root.xpath("//div[contains(@class,'stui-content__thumb')]//img/@data-original")
                          or root.xpath("//meta[@property='og:image']/@content"))
        desc = self._first(root.xpath("//meta[@name='description']/@content"))
        play_links = []
        for a in root.xpath("//a[contains(@href,'/play/')]"):
            href = a.get('href') or ''
            if href and href not in play_links:
                play_links.append(href)
        vod = {'vod_id': tid, 'vod_name': title, 'vod_pic': pic, 'vod_content': desc}
        if play_links:
            vod['vod_play_from'] = '奇优影院'
            vod['vod_play_url'] = '#'.join('播放%d$%s' % (i + 1, u) if len(play_links) > 1 else '播放$%s' % u for i, u in enumerate(play_links))
        return {'list': [vod]}

    def searchContent(self, key, quick=False, pg='1'):
        videos = []
        for base in (SEARCH_HOST, HOST):
            try:
                r = self.session.post(base + '/search.php', data={'searchword': key}, timeout=15,
                                      headers={'Referer': base + '/', 'Origin': base})
                r.encoding = 'utf-8'
                videos = self._parse_list(self._root(r.text))
            except Exception:
                videos = []
            if videos:
                break
        return {'list': videos, 'page': 1, 'pagecount': 1, 'limit': 90, 'total': len(videos)}

    def playerContent(self, flag, id, vipFlags=None):
        path = str(id or '')
        if '$' in path:
            path = path.split('$')[-1]
        url = path if path.startswith('http') else MIP + (path if path.startswith('/') else '/' + path)
        headers = {'User-Agent': UA, 'Referer': url, 'Accept-Encoding': 'gzip, deflate'}
        html = self._get(url)
        if html:
            m = re.search(r'https?://[^\s"\']+\.m3u8[^\s"\']*', html)
            if m:
                return {'parse': 0, 'playUrl': '', 'url': m.group(0), 'header': headers}
            for src in re.findall(r'<iframe[^>]*src=[\'"]([^\'"]+)', html):
                sub = self._get(urljoin(url, src))
                m = re.search(r'https?://[^\s"\']+\.m3u8[^\s"\']*', sub or '')
                if m:
                    return {'parse': 0, 'playUrl': '', 'url': m.group(0), 'header': headers}
        return {'parse': 1, 'playUrl': '', 'url': url, 'header': headers}

    def isVideoFormat(self, url):
        return any(fmt in str(url) for fmt in ['.m3u8', '.mp4', '.avi', '.mkv', '.flv', '.webm'])

    def manualVideoCheck(self):
        return True

    def localProxy(self, param):
        return {}
