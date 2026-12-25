import sys
import re
import json
from collections import defaultdict
import requests as rq
from urllib.parse import quote
sys.path.append('..')
try:
    from base.spider import Spider
except ImportError:

    class Spider:

        def fetch(self, url, headers=None, **kw):
            kw.pop('timeout', None)
            r = rq.get(url, headers=headers, timeout=15, **kw)
            r.encoding = 'utf-8'
            return r

def _(x):
    return x
HOST = 'https://top3.zgtv.online'
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
_PARSE_MAP = {'wsym3u8': 'https://wsyzy.vip/m3u8/?url=', 'bfzym3u8': 'https://free.maccms.xyz/?url=', '360zy': 'https://free.maccms.xyz/?url=', 'mtm3u8': 'https://free.maccms.xyz/?url=', 'qq': 'https://z01.zgtv.online/player/?url=', 'qiyi': 'https://z01.zgtv.online/player/?url=', 'youku': 'https://z01.zgtv.online/player/?url=', 'mgtv': 'https://z01.zgtv.online/player/?url=', 'bilibili': 'https://z01.zgtv.online/player/?url=', 'mjzy': 'https://svip.qlplayer.cyou/?url='}
_BACKUP_PARSERS = [('极速', 'https://jx.2s0.cn/player/?url='), ('super', 'https://super.playr.top/?url='), ('fongmi', 'https://json.fongmi.cc/web?url='), ('Jn1', 'https://yparse.jn1.cc/index.php?url='), ('PlayerJY', 'https://jx.playerjy.com/?url='), ('冰豆', 'https://bd.jx.cn/?url='), ('剖元', 'https://www.pouyun.com/?url='), ('七哥', 'https://jx.nnxv.cn/tv.php?url='), ('夜幕', 'https://www.yemu.xyz/?url='), ('Yparse', 'https://jx.yparse.com/index.php?url='), ('ik9', 'https://yparse.ik9.cc/index.php?url='), ('花旗', 'https://www.huaqi.live/?url='), ('网站z01', 'https://z01.zgtv.online/player/?url='), ('svip2', 'https://svip.qlplayer.cyou/?url='), ('maccms', 'https://free.maccms.xyz/?url='), ('wsyzy', 'https://wsyzy.vip/m3u8/?url=')]
FROM_NAMES = {'qq': '腾讯', 'qiyi': '奇艺', 'youku': '优酷', 'mgtv': '芒果', 'bilibili': 'B站', 'wsym3u8': '自营线路', 'bfzym3u8': '暴风资源', '360zy': '无广告', 'mtm3u8': '芒果资源', 'mjzy': '自营蓝光', 'dplayer': 'DPlayer', 'videojs': 'VideoJS'}
NEED_PARSE_FROM = {'qq', 'qiyi', 'youku', 'mgtv', 'bilibili'}
CLASS_MAP = {'20': '电影', '37': '连续剧', '43': '动漫', '45': '综艺'}

class Spider(Spider):

    def init(self, extend=''):
        self._session = rq.Session()
        self._session.headers.update({'User-Agent': UA, 'Accept-Encoding': 'gzip, deflate', 'Referer': HOST + '/'})

    def getName(self):
        return 'zgtv'

    def isVideoFormat(self, url):
        return '.m3u8' in str(url or '') or '.mp4' in str(url or '')

    def manualVideoCheck(self):
        return False

    def homeContent(self, filter=False):
        classes = []
        for tid, name in CLASS_MAP.items():
            classes.append({'type_id': tid, 'type_name': name})
        try:
            items = self.homeVideoContent().get('list', [])[:30]
        except Exception:
            items = []
        return {'class': classes, 'list': items}

    def homeVideoContent(self):
        try:
            items = self._fetch_list(f'{HOST}/vodtype/20.html')
            return {'list': items}
        except:
            return {'list': []}

    def categoryContent(self, tid, pg=1, filter=False, extend=None):
        try:
            pn = max(int(str(pg)), 1)
            if pn > 1:
                return {'list': [], 'page': pn, 'pagecount': 1, 'limit': 24, 'total': 0}
            items = self._fetch_list(f'{HOST}/vodtype/{tid}.html')
            return {'list': items, 'page': pn, 'pagecount': 1, 'limit': len(items) or 24, 'total': len(items)}
        except:
            return {'list': [], 'page': pg, 'pagecount': 1, 'limit': 24, 'total': 0}

    def detailContent(self, ids):
        try:
            vid = str(ids[0]) if ids else ''
            if not vid:
                return {'list': []}
            url = f'{HOST}/voddetail/{vid}.html'
            r = self._get(url, timeout=10)
            html = r.text
            title = self._extract(html, '<h1[^>]*class="page-title"[^>]*>([^<]+)</h1>') or ''
            if not title:
                title = self._extract(html, '<h1[^>]*>([^<]+)</h1>') or ''
            cover = self._extract(html, 'data-original="([^"]+\\.(?:jpg|png|webp))"') or ''
            if not title:
                return {'list': []}
            all_links = re.findall('class="module-play-list-link"[^>]+href="(/vodplay/(\\d+)-(\\d+)-(\\d+)\\.html)"[^>]*>[\\s\\S]*?<span>([^<]+)</span>', html)
            if not all_links:
                all_links = re.findall('href="(/vodplay/(\\d+)-(\\d+)-(\\d+)\\.html)"[^>]*>[\\s\\S]*?<span>([^<]+)</span>', html)
            by_sid = defaultdict(list)
            for match in all_links:
                if len(match) == 5:
                    href, v, sid, nid, name = match
                    if v == vid:
                        by_sid[sid].append((int(nid), name.strip(), href))
            heading = re.search('id="y-playList"[^>]*>([\\s\\S]*?)</div>\\s*</div>\\s*</div>', html)
            source_names = []
            if heading:
                source_names = re.findall('data-dropdown-value="([^"]+)">\\s*<span>([^<]+)</span>', heading.group(1))
            pf_list = []
            pu_list = []
            src_idx = 0
            for sid in sorted(by_sid.keys()):
                eps = sorted(by_sid[sid])
                src_idx += 1
                if src_idx - 1 < len(source_names):
                    friendly_name = source_names[src_idx - 1][1]
                else:
                    friendly_name = f'线路{src_idx}'
                ep_list = []
                for nid, name, href in eps:
                    ep_list.append(f'{name}${href}')
                if ep_list:
                    pf_list.append(friendly_name)
                    pu_list.append('#'.join(ep_list))
            if not pf_list:
                return {'list': [{'vod_id': vid, 'vod_name': title, 'vod_pic': cover, 'vod_play_from': '', 'vod_play_url': ''}]}
            vod = {'vod_id': vid, 'vod_name': title, 'vod_pic': cover, 'vod_play_from': '$$$'.join(pf_list), 'vod_play_url': '$$$'.join(pu_list)}
            return {'list': [vod]}
        except:
            return {'list': []}

    def searchContent(self, key, quick=False, pg=1):
        try:
            pn = max(int(str(pg)), 1)
            url = f'{HOST}/vodsearch/{quote(str(key), safe='')}-------------.html'
            items = self._fetch_list(url)
            return {'list': items, 'page': pn, 'pagecount': pn + 1 if items else pn, 'limit': 24, 'total': len(items)}
        except:
            return {'list': [], 'page': 1}

    def playerContent(self, flag='', id='', vipFlags=None):
        url = str(id) if id else str(flag)
        if not url:
            return {'url': ''}
        if '$' in url:
            parts = url.split('$', 1)
            url = parts[1]
        if url.startswith('http') and ('.m3u8' in url or '.mp4' in url):
            return {'parse': 0, 'url': url, 'header': {'User-Agent': UA, 'Referer': HOST + '/'}}
        from_src = ''
        parts = url.split('|')
        if len(parts) == 2:
            url = parts[0]
            from_src = parts[1]
        if url.startswith('/vodplay/'):
            play_data = self._extract_player_data(url)
            if play_data:
                raw_url = play_data.get('url', '')
                if raw_url and ('.m3u8' in raw_url or '.mp4' in raw_url):
                    return {'parse': 0, 'url': raw_url, 'header': {'User-Agent': UA, 'Referer': HOST + '/'}}
                if raw_url and raw_url.startswith('http'):
                    return {'url': raw_url, 'parse': 1, 'header': {'User-Agent': UA}}
            return {'parse': 1, 'url': HOST + url, 'header': {'User-Agent': UA}}
        return {'parse': 1, 'url': url, 'header': {'User-Agent': UA}}

    def _get(self, url, timeout=10):
        r = self._session.get(url, timeout=timeout)
        if r.apparent_encoding:
            r.encoding = r.apparent_encoding
        return r

    def _extract(self, text, pattern):
        m = re.search(pattern, text)
        return m.group(1) if m else ''

    def _fetch_list(self, url):
        r = self._get(url, timeout=10)
        html = r.text if hasattr(r, 'text') else str(r)
        return self._parse_list(html)

    def _parse_list(self, html):
        items = []
        seen = set()
        pattern1 = re.compile('<a\\s+href="/voddetail/(\\d+)\\.html"[^>]+title="([^"]+)"[\\s\\S]*?<img[^>]+data-original="([^"]+\\.(?:jpg|png|webp))"')
        for vid, title, cover in pattern1.findall(html):
            if vid in seen:
                continue
            seen.add(vid)
            items.append({'vod_id': vid, 'vod_name': title.strip(), 'vod_pic': cover, 'vod_remarks': ''})
        if not items:
            pattern1b = re.compile('<a\\s+href="/voddetail/(\\d+)\\.html"[^>]*>[\\s\\S]*?<img[^>]+data-original="([^"]+\\.(?:jpg|png|webp))"[^>]+alt="([^"]+)"')
            for vid, cover, title in pattern1b.findall(html):
                if vid in seen:
                    continue
                seen.add(vid)
                items.append({'vod_id': vid, 'vod_name': title.strip(), 'vod_pic': cover, 'vod_remarks': ''})
        if not items:
            pattern1c = re.compile('<a\\s+href="/voddetail/(\\d+)\\.html"[^>]*>[\\s\\S]*?<img[^>]+alt="([^"]+)"[^>]+data-original="([^"]+\\.(?:jpg|png|webp))"')
            for vid, title, cover in pattern1c.findall(html):
                if vid in seen:
                    continue
                seen.add(vid)
                items.append({'vod_id': vid, 'vod_name': title.strip(), 'vod_pic': cover, 'vod_remarks': ''})
        if not items:
            pattern2 = re.compile('<a\\s+href="/vodplay/(\\d+)-\\d+-\\d+\\.html"[^>]+title="([^"]+)"[\\s\\S]*?<img[^>]+data-original="([^"]+\\.(?:jpg|png|webp))"')
            for vid, title, cover in pattern2.findall(html):
                if vid in seen:
                    continue
                seen.add(vid)
                items.append({'vod_id': vid, 'vod_name': title.strip(), 'vod_pic': cover, 'vod_remarks': ''})
        if not items:
            pattern3 = re.compile('<a[^>]+title="([^"]+)"[^>]*>[\\s\\S]*?<img[^>]+data-original="([^"]+\\.(?:jpg|png|webp))"')
            for title, cover in pattern3.findall(html):
                items.append({'vod_id': '', 'vod_name': title.strip(), 'vod_pic': cover, 'vod_remarks': ''})
        return items

    def _extract_player_url_from_path(self, path):
        try:
            url = f'{HOST}{path}'
            r = self._get(url, timeout=10)
            html = r.text
            m = re.search('player_aaaa\\s*=\\s*(\\{[^}]+\\})', html)
            if m:
                data = json.loads(m.group(1))
                return data.get('url', '')
        except:
            pass
        return ''

    def _extract_player_data(self, path):
        try:
            url = f'{HOST}{path}'
            r = self._get(url, timeout=10)
            html = r.text
            m = re.search('player_aaaa\\s*=\\s*(\\{[^}]+\\})', html)
            if m:
                data = json.loads(m.group(1))
                return data
        except:
            pass
        return None

    def _get_from_source(self, vid, sid):
        try:
            url = f'{HOST}/vodplay/{vid}-{sid}-1.html'
            r = self._get(url, timeout=8)
            html = r.text
            m = re.search('player_aaaa\\s*=\\s*(\\{[^}]+\\})', html)
            if m:
                data = json.loads(m.group(1))
                return data.get('from', '')
        except:
            pass
        return ''

    def _extract_player_url(self, vid, sid, nid):
        try:
            url = f'{HOST}/vodplay/{vid}-{sid}-{nid}.html'
            r = self._get(url, timeout=10)
            html = r.text
            m = re.search('player_aaaa\\s*=\\s*(\\{[^}]+\\})', html, re.DOTALL)
            if m:
                data = json.loads(m.group(1))
                play_url = data.get('url', '')
                return play_url
        except:
            pass
        return ''

    def localProxy(self, param=None):
        return [200, 'text/plain', {}, b'']
