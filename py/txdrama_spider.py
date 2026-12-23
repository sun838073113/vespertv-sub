# -*- coding: utf-8 -*-
# 糖心短剧 txdrama.com PY 源 (FongMi/Pyramid, 零依赖标准库)
# 站点结构核查: 2026-12-22 实测
#   列表: /discover?page=N (48条/页), 题材 /discover?genre=都市 等, AI短剧 /discover?kind=AI短剧
#         糖心18+ /tangxin, 黄果18+ /huangguo (同样支持 ?page=N)
#   搜索: /discover?q=关键词
#   详情: /works/work-<hex>, 集数链接 /watch/work-<hex>/<集号>
#   播放: /watch/... 页内 <video data-media="/source-media/.../index.m3u8" data-locked="0">
#         m3u8 为 AES-128 加密 HLS, KEY 与分片均为相对地址, 播放器自行解析; 需带 Referer/UA
#   data-locked=1 表示该集会员锁定, 本源不绕过, 详情里标注
try:
    from base.spider import Spider as _Base
except Exception:
    class _Base(object):
        pass

import re
import html as _html
import urllib.request
import urllib.parse
import http.cookiejar

HOST = 'https://txdrama.com'
UA = ('Mozilla/5.0 (Linux; Android 13) AppleWebKit/537.36 '
      '(KHTML, like Gecko) Chrome/120.0.0.0 Mobile Safari/537.36')

CATEGORIES = [
    ('discover', '全部短剧'),
    ('genre:故事短剧', '故事短剧'),
    ('genre:都市', '都市'),
    ('genre:都市脑洞', '都市脑洞'),
    ('genre:古装', '古装'),
    ('genre:古装仙侠', '古装仙侠'),
    ('genre:末世', '末世'),
    ('kind:AI短剧', 'AI短剧'),
    ('tangxin', '糖心短剧18+'),
    ('huangguo', '黄果短剧18+'),
]


def _safe_int(v, default=1):
    try:
        return int(v)
    except Exception:
        return default


class Spider(_Base):
    def __init__(self):
        try:
            super().__init__()
        except Exception:
            pass
        self._jar = http.cookiejar.CookieJar()
        self._opener = urllib.request.build_opener(
            urllib.request.HTTPCookieProcessor(self._jar))

    # ---- 基础 ----
    def getName(self):
        return '糖心短剧'

    def init(self, extend=''):
        pass

    def isVideoFormat(self, url):
        return '.m3u8' in (url or '')

    def manualVideoCheck(self):
        return False

    def destroy(self):
        pass

    def getDependence(self):
        return []

    def getProxyUrl(self):
        return ''

    def localProxy(self, param):
        return None

    def _get(self, url):
        req = urllib.request.Request(url, headers={
            'User-Agent': UA,
            'Referer': HOST + '/',
            'Accept-Language': 'zh-CN,zh;q=0.9',
        })
        with self._opener.open(req, timeout=20) as resp:
            return resp.read().decode('utf-8', 'ignore')

    # ---- 解析 ----
    def _parse_cards(self, page_html):
        items, seen = [], set()
        for card in re.findall(r'<article class="work-card".*?</article>',
                               page_html, re.S):
            m = re.search(r'href="/works/(work-[0-9a-f]+)"', card)
            if not m:
                continue
            wid = m.group(1)
            if wid in seen:
                continue
            seen.add(wid)
            t = re.search(r'class="card-title"[^>]*title="([^"]*)"', card)
            if not t:
                t = re.search(r'aria-label="查看([^"]*)"', card)
            name = _html.unescape(t.group(1)).strip() if t else wid
            img = re.search(r'<img[^>]+src="([^"]+)"', card)
            pic = _html.unescape(img.group(1)) if img else ''
            if pic.startswith('//'):
                pic = 'https:' + pic
            elif pic.startswith('/'):
                pic = HOST + pic
            p = re.search(r'<p>(.*?)</p>', card, re.S)
            remarks = ''
            if p:
                remarks = re.sub(r'<[^>]+>', '', p.group(1))
                remarks = ' '.join(_html.unescape(remarks).split())
            items.append({
                'vod_id': wid,
                'vod_name': name,
                'vod_pic': pic,
                'vod_remarks': remarks,
            })
        return items

    def _list_url(self, tid, pg):
        if tid in ('tangxin', 'huangguo'):
            base = HOST + '/' + tid
            return base if pg <= 1 else '%s?page=%d' % (base, pg)
        params = {}
        if tid.startswith('genre:'):
            params['genre'] = tid[6:]
        elif tid.startswith('kind:'):
            params['kind'] = tid[5:]
        if pg > 1:
            params['page'] = str(pg)
        url = HOST + '/discover'
        if params:
            url += '?' + urllib.parse.urlencode(params)
        return url

    # ---- 接口 ----
    def homeContent(self, filter=False):
        result = {
            'class': [{'type_id': tid, 'type_name': name}
                      for tid, name in CATEGORIES],
            'list': [],
            'filters': {},
        }
        try:
            result['list'] = self._parse_cards(self._get(HOST + '/discover'))
        except Exception:
            pass
        return result

    def homeVideoContent(self):
        try:
            return {'list': self._parse_cards(self._get(HOST + '/discover'))}
        except Exception:
            return {'list': []}

    def categoryContent(self, tid, pg, filter=False, extend=None):
        pg = max(1, _safe_int(pg, 1))
        try:
            items = self._parse_cards(self._get(self._list_url(tid, pg)))
        except Exception:
            items = []
        return {
            'page': pg,
            'pagecount': pg + 1 if items else pg,
            'limit': len(items),
            'total': len(items),
            'list': items,
        }

    def searchContent(self, key, quick=False, pg='1'):
        pg = max(1, _safe_int(pg, 1))
        params = {'q': key or ''}
        if pg > 1:
            params['page'] = str(pg)
        try:
            items = self._parse_cards(
                self._get(HOST + '/discover?' + urllib.parse.urlencode(params)))
        except Exception:
            items = []
        return {'list': items, 'page': pg}

    def detailContent(self, ids):
        wid = ids[0] if isinstance(ids, (list, tuple)) and ids else str(ids)
        wid = wid.strip().strip('/')
        if '/' in wid:
            wid = wid.rsplit('/', 1)[-1]
        url = HOST + '/works/' + wid
        page = self._get(url)

        title_m = re.search(r'<title>([^｜<]+)', page)
        name = _html.unescape(title_m.group(1)).strip() if title_m else wid
        desc_m = re.search(r'<meta name="description" content="([^"]*)"', page)
        desc = _html.unescape(desc_m.group(1)).strip() if desc_m else ''
        pic_m = re.search(r'<meta property="og:image" content="([^"]*)"', page)
        pic = _html.unescape(pic_m.group(1)) if pic_m else ''
        if pic.startswith('/'):
            pic = HOST + pic

        eps = sorted(set(int(x) for x in re.findall(
            r'/watch/' + re.escape(wid) + r'/(\d+)', page)))
        play_url = '#'.join(
            '第%d集$%s/watch/%s/%d' % (n, HOST, wid, n) for n in eps)

        vod = {
            'vod_id': wid,
            'vod_name': name,
            'vod_pic': pic,
            'vod_year': '',
            'vod_area': '',
            'vod_director': '',
            'vod_actor': '',
            'vod_content': desc,
            'vod_remarks': '共%d集' % len(eps) if eps else '',
            'type_name': '短剧',
            'vod_play_from': '糖心短剧',
            'vod_play_url': play_url,
        }
        return {'list': [vod]}

    def playerContent(self, flag, id, vipFlags=None):
        url = id or ''
        if url.startswith('/'):
            url = HOST + url
        header = {'Referer': HOST + '/', 'User-Agent': UA}
        if '.m3u8' in url:
            return {'parse': 0, 'playUrl': '', 'url': url, 'header': header}
        try:
            page = self._get(url)
        except Exception:
            return {'parse': 1, 'playUrl': '', 'url': url, 'header': header}
        m = re.search(r'data-media="([^"]+)"', page)
        locked = re.search(r'data-locked="(\d)"', page)
        if m and not (locked and locked.group(1) == '1'):
            media = _html.unescape(m.group(1))
            if media.startswith('/'):
                media = HOST + media
            header['Referer'] = url
            return {'parse': 0, 'playUrl': '', 'url': media, 'header': header}
        # 会员锁定或未取到直链: 交回播放页让宿主解析, 不绕过锁定
        return {'parse': 1, 'playUrl': '', 'url': url, 'header': header}


if __name__ == '__main__':
    s = Spider()
    home = s.homeContent()
    print('分类:', [c['type_name'] for c in home['class']])
    print('首页条数:', len(home['list']))
    if home['list']:
        first = home['list'][0]
        print('第一条:', first['vod_name'], first['vod_remarks'])
        detail = s.detailContent([first['vod_id']])['list'][0]
        print('详情:', detail['vod_name'], detail['vod_remarks'])
        ep1 = detail['vod_play_url'].split('#')[0].split('$', 1)[1]
        play = s.playerContent('糖心短剧', ep1)
        print('播放 parse:', play['parse'], 'url含m3u8:', '.m3u8' in play['url'])
    print('搜索条数:', len(s.searchContent('主母')['list']))
