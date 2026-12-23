# coding: utf-8
"""
BB影速播 TVBox/FongMi Python 源
主域: https://evs.bbysb.pics
架构: MacCMS (index.php/vod/...)
图片CDN: https://un.shayu260522.top (接口绝对地址，禁拼 host)
分类: /index.php/vod/type/id/{tid}.html  分页: /page/{pg}.html
详情: /index.php/vod/detail/id/{vid}.html
播放: /index.php/vod/play/id/{vid}/sid/1/nid/1.html
搜索: /index.php/vod/search.html?wd={kw}
播放格式: player_aaaa 明文 encrypt=0，url 为 m3u8 直链
去广告: 有插片广告目录，走 localProxy + M3U8AdFilter
反爬: 移动端 UA 直连 200；桌面 UA 触发 CF 403
验证日期: 2026-11-03
"""
import json
import re
import posixpath
from urllib.parse import quote, urljoin, unquote, urlparse, parse_qsl

try:
    from base.spider import Spider as BaseSpider
except ImportError:
    class BaseSpider(object):
        def __init__(self, *a, **k):
            pass
        def fetch(self, *a, **k):
            return None
        def getProxyUrl(self):
            return ''
        def log(self, *a):
            pass

IMAGE_EXT = (".png", ".jpg", ".jpeg", ".webp", ".gif", ".bmp", ".avif")
VIDEO_EXT = (".ts", ".m4s", ".mp4", ".aac", ".m4a", ".cmfv", ".cmfa", ".m4v")
_GLOBAL_TAGS = (
    "#EXTM3U", "#EXT-X-VERSION", "#EXT-X-TARGETDURATION", "#EXT-X-MEDIA-SEQUENCE",
    "#EXT-X-DISCONTINUITY-SEQUENCE", "#EXT-X-PLAYLIST-TYPE", "#EXT-X-INDEPENDENT-SEGMENTS",
    "#EXT-X-START", "#EXT-X-I-FRAMES-ONLY",
)


class Spider(BaseSpider):

    TITLE_PATS = [
        r'<h1[^>]*class="[^"]*(?:title|video-title)[^"]*"[^>]*>(.*?)</h1>',
        r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"',
        r'<title>([^<]+)</title>',
    ]
    PIC_PATS = [
        r'<meta[^>]+property="og:image"[^>]+content="([^"]+)"',
        r'<img[^>]+class="[^"]*img_thumb[^"]*"[^>]+src="([^"]+)"',
        r'(?:data-original|data-src)="([^"]+)"',
    ]
    DESC_PATS = [
        r'<meta[^>]+name="description"[^>]+content="([^"]*)"',
        r'<div[^>]*class="[^"]*(?:desc|content|intro)[^"]*"[^>]*>(.*?)</div>',
    ]

    def __init__(self):
        self.host = 'https://evs.bbysb.pics'
        self.name = 'BB影速播'
        self.ua = ('Mozilla/5.0 (iPhone; CPU iPhone OS 17_5 like Mac OS X) '
                   'AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.5 '
                   'Mobile/15E148 Safari/604.1')
        self.headers = {
            'User-Agent': self.ua,
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
            'Accept-Language': 'zh-CN,zh;q=0.9',
            'Accept-Encoding': 'gzip, deflate',
        }
        self.classes = [{"type_id": "20", "type_name": "国产一区"}, {"type_id": "21", "type_name": "学生少女"}, {"type_id": "22", "type_name": "技师风采"}, {"type_id": "23", "type_name": "熟女少妇"}, {"type_id": "24", "type_name": "国产热播"}, {"type_id": "25", "type_name": "反差母狗"}, {"type_id": "26", "type_name": "美脚丝足"}, {"type_id": "27", "type_name": "情侣自拍"}, {"type_id": "28", "type_name": "偷情约炮"}, {"type_id": "29", "type_name": "真实偷拍"}, {"type_id": "30", "type_name": "高潮喷水"}, {"type_id": "31", "type_name": "国产二区"}, {"type_id": "32", "type_name": "强奸迷奸"}, {"type_id": "33", "type_name": "户外露出"}, {"type_id": "34", "type_name": "SM调教"}, {"type_id": "35", "type_name": "情趣内衣"}, {"type_id": "36", "type_name": "精选探花"}, {"type_id": "37", "type_name": "黑料曝光"}, {"type_id": "38", "type_name": "网曝门事件"}, {"type_id": "39", "type_name": "校园猛料"}, {"type_id": "40", "type_name": "网红流出"}, {"type_id": "41", "type_name": "明星黑料"}, {"type_id": "42", "type_name": "裸贷肉偿"}, {"type_id": "43", "type_name": "婚闹恶俗"}, {"type_id": "44", "type_name": "抓奸名场面"}, {"type_id": "45", "type_name": "男同女同"}, {"type_id": "46", "type_name": "制服诱惑"}, {"type_id": "47", "type_name": "JK少女"}, {"type_id": "48", "type_name": "黑丝白丝"}, {"type_id": "49", "type_name": "女仆"}, {"type_id": "50", "type_name": "cosplay"}, {"type_id": "51", "type_name": "OL制服"}, {"type_id": "52", "type_name": "旗袍"}, {"type_id": "53", "type_name": "空姐制服"}, {"type_id": "54", "type_name": "护士医生"}, {"type_id": "55", "type_name": "伦理之爱"}, {"type_id": "56", "type_name": "禁忌母子"}, {"type_id": "57", "type_name": "兄弟姐妹"}, {"type_id": "58", "type_name": "爱上嫂子"}, {"type_id": "59", "type_name": "狂操阿姨"}, {"type_id": "60", "type_name": "换夫换妻"}, {"type_id": "61", "type_name": "淫荡儿媳"}, {"type_id": "62", "type_name": "爷爷奶奶"}, {"type_id": "63", "type_name": "直播"}, {"type_id": "64", "type_name": "啪啪直播"}, {"type_id": "65", "type_name": "学生直播"}, {"type_id": "66", "type_name": "自慰诱惑"}, {"type_id": "67", "type_name": "乱伦直播"}, {"type_id": "68", "type_name": "户外勾搭"}, {"type_id": "69", "type_name": "车震直播"}, {"type_id": "70", "type_name": "国产AV"}, {"type_id": "71", "type_name": "欧美"}, {"type_id": "72", "type_name": "欧美精选"}, {"type_id": "73", "type_name": "户外搭讪"}, {"type_id": "74", "type_name": "美女自慰"}, {"type_id": "75", "type_name": "成人剧情"}, {"type_id": "76", "type_name": "黑人大屌"}, {"type_id": "77", "type_name": "群P大作战"}, {"type_id": "78", "type_name": "欧美重口"}, {"type_id": "79", "type_name": "重口猎奇"}, {"type_id": "80", "type_name": "人兽性交"}, {"type_id": "81", "type_name": "SM性虐"}, {"type_id": "82", "type_name": "人妖伪娘"}, {"type_id": "83", "type_name": "孕妇内射"}, {"type_id": "84", "type_name": "吃屎喝尿"}, {"type_id": "85", "type_name": "扩阴拳交"}, {"type_id": "86", "type_name": "阳具巨物"}, {"type_id": "87", "type_name": "动漫"}, {"type_id": "88", "type_name": "3D动漫"}, {"type_id": "89", "type_name": "同人动漫"}, {"type_id": "90", "type_name": "日本"}, {"type_id": "91", "type_name": "日本中文"}, {"type_id": "92", "type_name": "无码流出"}, {"type_id": "93", "type_name": "FC2"}, {"type_id": "94", "type_name": "HEYZO"}, {"type_id": "95", "type_name": "东京热"}, {"type_id": "96", "type_name": "一本道"}, {"type_id": "97", "type_name": "人妻斩"}, {"type_id": "98", "type_name": "网红主播"}, {"type_id": "99", "type_name": "乱伦精选"}, {"type_id": "100", "type_name": "剧情故事"}, {"type_id": "101", "type_name": "韩国"}, {"type_id": "102", "type_name": "主播网黄"}, {"type_id": "103", "type_name": "色情综艺"}, {"type_id": "104", "type_name": "情色AV"}, {"type_id": "105", "type_name": "伦理精选"}, {"type_id": "106", "type_name": "私房俱乐部"}, {"type_id": "107", "type_name": "国产动漫"}, {"type_id": "108", "type_name": "日韩动漫"}, {"type_id": "109", "type_name": "欧美动漫"}, {"type_id": "110", "type_name": "港台动漫"}, {"type_id": "111", "type_name": "海外动漫"}]
        self.filters = {}
        self.extend = ''
        self.adf = None
        self._adf_inited = False

    def _adf_inst(self):
        if not self._adf_inited:
            try:
                self.adf = M3U8AdFilter(spider=self, need_clean=True, ad_dirs=[])
            except Exception:
                self.adf = None
            self._adf_inited = True
        return self.adf

    def getName(self):
        return self.name

    def getDependence(self):
        return []

    def init(self, extend=''):
        self.extend = extend or ''

    def destroy(self):
        self.adf = None

    def _get(self, url, referer=None, timeout=15):
        h = dict(self.headers)
        if referer:
            h['Referer'] = referer
        try:
            r = self.fetch(url, headers=h, timeout=timeout)
        except Exception:
            return ''
        if not r or getattr(r, 'status_code', 0) != 200:
            return ''
        return getattr(r, 'text', '') or ''

    def homeContent(self, filter):
        if filter:
            return {'class': self.classes, 'filters': self.filters}
        return {'class': self.classes}

    def getHomeContent(self, filter):
        return self.homeContent(filter)

    @staticmethod
    def _norm_ids(ids):
        if ids is None:
            return ''
        if isinstance(ids, (list, tuple)):
            if not ids:
                return ''
            ids = ids[0]
        if isinstance(ids, bytes):
            ids = ids.decode('utf-8', errors='ignore')
        return str(ids).strip()

    @staticmethod
    def _clean_text(v):
        v = re.sub(r'<[^>]+>', '', v or '')
        v = v.replace('&amp;', '&').replace('&lt;', '<').replace('&gt;', '>')
        v = v.replace('&quot;', chr(34)).replace('&#39;', chr(39)).replace('&nbsp;', ' ')
        return v.strip()

    def _pick(self, html, pats, clean=True):
        for p in pats:
            try:
                m = re.search(p, html, re.S | re.I)
            except Exception:
                continue
            if not m:
                continue
            v = m.group(1)
            if clean:
                v = self._clean_text(v)
            if v:
                return v
        return ''

    def _parse_cards(self, html):
        out, seen = [], set()
        pat = re.compile('href="(/index[.]php/vod/play/id/([0-9]+)/sid/[0-9]+/nid/[0-9]+[.]html)"')
        img_pat = re.compile('<img[^>]+class="[^"]*img_thumb[^"]*"[^>]+src="([^"]+)"')
        title_pat = re.compile('<a[^>]+title="([^"]+)"')
        for m in pat.finditer(html):
            vid = m.group(2)
            if vid in seen:
                continue
            seen.add(vid)
            start = max(0, m.start() - 1600)
            win = html[start:m.start() + 200]
            name = ''
            tms = title_pat.findall(win)
            if tms:
                name = self._clean_text(tms[-1])
            pic = ''
            im = img_pat.search(win)
            if im:
                pic = im.group(1)
            if not name or not pic:
                continue
            if not pic.startswith('http'):
                pic = urljoin(self.host + '/', pic)
            out.append({'vod_id': vid, 'vod_name': name, 'vod_pic': pic, 'vod_remarks': ''})
        return out

    def _cat_url(self, tid, pg):
        if int(pg) <= 1:
            return '%s/index.php/vod/type/id/%s.html' % (self.host, tid)
        return '%s/index.php/vod/type/id/%s/page/%s.html' % (self.host, tid, pg)

    def homeVideoContent(self):
        html = self._get(self.host + '/', referer=self.host + '/')
        if not html:
            return {'list': []}
        return {'list': self._parse_cards(html)}

    def categoryContent(self, tid, pg, filter, extend):
        pg = str(pg or '1')
        url = self._cat_url(tid, pg)
        html = self._get(url, referer=self.host + '/')
        items = self._parse_cards(html) if html else []
        return {'list': items, 'page': int(pg), 'pagecount': 9999,
                'limit': 20, 'total': 9999}

    def _detail_urls(self, vid):
        if vid.startswith('http'):
            return [vid]
        if vid.startswith('/'):
            return [urljoin(self.host + '/', vid)]
        return ['%s/index.php/vod/detail/id/%s.html' % (self.host, vid),
                '%s/index.php/vod/play/id/%s/sid/1/nid/1.html' % (self.host, vid)]

    @staticmethod
    def _grab_json_object(html, var):
        m = re.search(r'(?:var|let|const)?[ ]*' + re.escape(var) + r'[ ]*=[ ]*[{]', html)
        if not m:
            return None
        i = html.index('{', m.start())
        depth, in_str, esc, q = 0, False, False, ''
        for j in range(i, len(html)):
            c = html[j]
            if in_str:
                if esc:
                    esc = False
                elif c == chr(92):
                    esc = True
                elif c == q:
                    in_str = False
                continue
            if c in (chr(34), chr(39)):
                in_str, q = True, c
            elif c == '{':
                depth += 1
            elif c == '}':
                depth -= 1
                if depth == 0:
                    raw = html[i:j + 1]
                    try:
                        return json.loads(raw)
                    except Exception:
                        fix = raw.replace(chr(92) + '/', '/')
                        fix = re.sub(r',[ ]*([}\]])', r'\1', fix)
                        try:
                            return json.loads(fix)
                        except Exception:
                            return None
        return None

    def _sniff_media(self, html):
        for var in ('player_aaaa', 'player_data', 'MacPlayer', 'urlplay'):
            obj = self._grab_json_object(html, var)
            if isinstance(obj, dict):
                for k in ('url', 'src', 'link', 'play_url'):
                    v = obj.get(k)
                    if isinstance(v, str) and v:
                        return self._normalize_url(v)
        _q = chr(34)
        _s = chr(39)
        m = re.search('https?://[^' + chr(92) + 's' + _q + _s + '<>' + chr(92) + chr(92) + ']+[.]m3u8', html)
        if m:
            return self._normalize_url(m.group(0))
        return ''

    @staticmethod
    def _normalize_url(u):
        u = str(u or '').strip()
        u = u.replace(chr(92) + '/', '/')
        u = u.replace('&amp;', '&')
        if u.startswith('//'):
            u = 'https:' + u
        return u

    @staticmethod
    def _align(froms, urls):
        pairs = [(f, u) for f, u in zip(froms, urls) if f and u and u.strip()]
        if not pairs:
            return '', ''
        return '$$$'.join(p[0] for p in pairs), '$$$'.join(p[1] for p in pairs)

    def _skeleton(self, vid, title='', pic='', remarks='解析中'):
        pid = str(vid).split('|$|')[0].replace('$', '|')
        return {'list': [{
            'vod_id': vid, 'vod_name': title or '未知标题', 'vod_pic': pic or '',
            'vod_remarks': remarks, 'vod_content': '',
            'vod_play_from': '默认', 'vod_play_url': '默认$' + pid}]}

    def detailContent(self, ids):
        vid = self._norm_ids(ids)
        if not vid:
            return {'list': []}
        vid = vid.split('|$|')[0]
        title = pic = desc = ''
        page_url = ''
        try:
            html = ''
            for u in self._detail_urls(vid):
                h = self._get(u, referer=self.host + '/')
                if h and len(h) > 500:
                    html, page_url = h, u
                    break
            if not html:
                return self._skeleton(vid)
            title = self._pick(html, self.TITLE_PATS)
            pic = self._pick(html, self.PIC_PATS, clean=False)
            if pic and not pic.startswith('http'):
                pic = urljoin(page_url or self.host + '/', pic)
            desc = self._pick(html, self.DESC_PATS)
            direct = self._sniff_media(html)
            play_url = direct or ('%s/index.php/vod/play/id/%s/sid/1/nid/1.html' % (self.host, vid))
            label = '默认'
            from_str, url_str = self._align([label], [label + '$' + str(play_url).replace('$', '|')])
            if not url_str:
                return self._skeleton(vid, title, pic)
            return {'list': [{
                'vod_id': vid, 'vod_name': title or '未知标题', 'vod_pic': pic or '',
                'vod_remarks': '', 'vod_content': desc,
                'vod_actor': '', 'vod_director': '',
                'vod_play_from': from_str, 'vod_play_url': url_str}]}
        except Exception as e:
            self.log({'detail': 'exception', 'error': type(e).__name__})
            return self._skeleton(vid, title, pic)

    def searchContent(self, key, quick, pg='1'):
        url = '%s/index.php/vod/search.html?wd=%s' % (self.host, quote(str(key or '')))
        html = self._get(url, referer=self.host + '/')
        items = self._parse_cards(html) if html else []
        return {'list': items, 'page': int(pg or 1)}

    def playerContent(self, flag, id, vipFlags):
        raw = str(id or '')
        if '$' in raw:
            raw = raw.split('$', 1)[1]
        raw = self._normalize_url(raw)
        if not raw:
            return {'parse': 0, 'url': '', 'header': {}}
        if raw.startswith('http') and ('.m3u8' in raw.lower() or '.mp4' in raw.lower()):
            return self._play_result(raw)
        if not raw.startswith('http'):
            raw = urljoin(self.host + '/', raw)
        html = self._get(raw, referer=self.host + '/')
        real = self._sniff_media(html) if html else ''
        if real:
            return self._play_result(real)
        return {'parse': 1, 'url': raw,
                'header': {'User-Agent': self.ua, 'Referer': self.host + '/'}}

    def _play_result(self, url):
        header = {'User-Agent': self.ua, 'Referer': self.host + '/'}
        if '.m3u8' in url.lower():
            adf = self._adf_inst()
            if adf is not None and adf.need_clean:
                try:
                    return {'parse': 0, 'url': adf.proxy_url(url), 'header': header}
                except Exception:
                    pass
        return {'parse': 0, 'url': url, 'header': header}

    def localProxy(self, param):
        adf = self._adf_inst()
        if adf is None:
            return [500, 'text/plain', b'adf unavailable']
        return adf.local_proxy(param)

    def recommendContent(self, ids, pg='1'):
        return {'list': []}


class M3U8AdFilter(object):
    """m3u8 广告分片过滤器。spider 只需提供 getProxyUrl() 与 fetch()。"""

    def __init__(self, spider=None, need_clean=True, ad_dirs=None, anchor_dirs=None,
                 min_coverage=0.30, long_factor=3.0, long_floor=25.0,
                 max_depth=2, logger=None):
        self.spider = spider
        self.need_clean = bool(need_clean)
        # 已知广告目录 / 已知正片目录（都可为空，留空则动态推导）
        self.ad_dirs = [self._norm_dir(d) for d in (ad_dirs or []) if d]
        self.anchor_dirs = [self._norm_dir(d) for d in (anchor_dirs or []) if d]
        self.min_coverage = float(min_coverage)   # 目录覆盖率门槛
        self.long_factor = float(long_factor)     # 长片判据倍数
        self.long_floor = float(long_floor)       # 长片判据秒数下限
        self.max_depth = int(max_depth)           # 主表/子表递归上限
        self.logger = logger

    # ================= 接入适配层 =================
    def _log(self, data):
        if self.logger:
            try:
                self.logger(data)
            except Exception:
                pass

    def _proxy_base(self):
        sp = self.spider
        if sp is None:
            return ''
        for name in ('getProxyUrl', 'get_proxy_url'):
            fn = getattr(sp, name, None)
            if callable(fn):
                try:
                    return str(fn() or '')
                except Exception:
                    return ''
        return ''

    def _fetch(self, url, timeout=20, referer=None):
        sp = self.spider
        if sp is None:
            return b''
        headers = {}
        for name in ('headers', '_headers'):
            h = getattr(sp, name, None)
            if isinstance(h, dict):
                headers.update(h)
                break
        if referer:
            headers.setdefault('Referer', referer)
            headers.setdefault('Origin', referer.split('/', 3)[0] + '//' + referer.split('/', 3)[2])
        fn = getattr(sp, 'fetch', None)
        if not callable(fn):
            return b''
        resp = None
        try:
            resp = fn(url, headers=headers, timeout=timeout)
        except Exception as e:
            # SSLError：部分 CDN 证书链不完整，宿主默认验证会失败。
            # 降级为不验证证书重试（先 requests，再 urllib），仅此异常类型触发。
            if type(e).__name__ == 'SSLError':
                try:
                    import requests as _rq
                    import urllib3 as _u3
                    _u3.disable_warnings()
                    resp = _rq.get(url, headers=headers, timeout=timeout, verify=False)
                except Exception:
                    resp = None
                if resp is None:
                    try:
                        import ssl as _ssl
                        import urllib.request as _ur
                        ctx = _ssl.create_default_context()
                        ctx.check_hostname = False
                        ctx.verify_mode = _ssl.CERT_NONE
                        _x = _ur.urlopen(_ur.Request(url, headers=headers), timeout=timeout, context=ctx)
                        _b = _x.read()

                        class _R(object):
                            pass

                        resp = _R()
                        resp.content = _b
                    except Exception:
                        return b''
            else:
                return b''
        if resp is None:
            return b''
        content = getattr(resp, 'content', None)
        if content is None:
            content = getattr(resp, 'text', None)
        if isinstance(content, str):
            content = content.encode('utf-8', 'ignore')
        return content or b''

    # ================= 工具 =================
    @staticmethod
    def _norm_dir(d):
        d = str(d or '').strip()
        if not d:
            return ''
        return d if d.endswith('/') else d + '/'

    @staticmethod
    def _path(url, source_url):
        u = url if url.startswith(('http://', 'https://')) else urljoin(source_url, url)
        return urlparse(u).path

    @staticmethod
    def _parse_duration(line):
        m = re.match(r'#EXTINF:\s*([\d.]+)', line or '')
        if not m:
            return None
        try:
            return float(m.group(1))
        except Exception:
            return None

    def proxy_url(self, url, depth=0):
        """生成代理地址。已编码字符不再二次编码，避免签名 URL 失效。"""
        u = str(url or '').strip().replace('\\/', '/')
        base = self._proxy_base()
        if not base:
            return u
        sep = '&' if '?' in base else '?'
        parts = []
        if 'do=py' not in base:
            parts.append('do=py')
        parts.append('url=' + quote(u, safe=''))
        if depth:
            parts.append('d=%d' % int(depth))
        return base + sep + '&'.join(parts)

    # ================= 取证（第 0 步）=================
    def probe(self, text, source_url):
        """不上代理也能先看清结构：返回证据 dict，据此决定 need_clean。"""
        lines = self._lines(text)
        evidence = {
            'segment_count': 0, 'is_multi_bitrate': False, 'is_fake_image_stream': False,
            'dirs': {}, 'key_uris': [], 'suspicious_ad_dirs': [], 'anchor_dirs': [],
            'dur_median': None, 'cue_segments': 0,
        }
        if any(l.startswith('#EXT-X-STREAM-INF') for l in lines):
            evidence['is_multi_bitrate'] = True
            evidence['sub_streams'] = [l for l in lines if not l.startswith('#') and '.m3u8' in l.lower()]
        pre, entries, _ = self._split(lines)
        evidence['segment_count'] = len(entries)
        if not entries:
            return evidence

        counter = self._dir_counter(entries, source_url)
        evidence['dirs'] = dict(sorted(counter.items(), key=lambda kv: -kv[1]))
        total = len(entries) or 1
        evidence['is_fake_image_stream'] = self._is_image_stream(entries, source_url)
        evidence['key_uris'] = [self._tag_uri(t) for t in pre + [x for e in entries for x in e['tags']]
                                if t.startswith(('#EXT-X-KEY', '#EXT-X-MAP')) and 'URI=' in t]
        evidence['cue_segments'] = sum(1 for e in entries if e.get('cue'))
        anchors, strength = self._resolve_anchors(entries, source_url, evidence['is_fake_image_stream'], pre)
        evidence['anchor_dirs'] = anchors
        evidence['anchor_strength'] = strength
        evidence['suspicious_ad_dirs'] = [d for d, c in counter.items()
                                          if d not in anchors and not any(d.startswith(a) for a in anchors)]
        durs = sorted(e['dur'] for e in entries
                      if e.get('dur') and any(self._path(e['url'], source_url).startswith(a) for a in anchors))
        evidence['dur_median'] = durs[len(durs) // 2] if durs else None
        evidence['need_clean'] = bool(evidence['suspicious_ad_dirs'] or evidence['is_fake_image_stream']
                                      or evidence['cue_segments'])
        return evidence

    @staticmethod
    def _tag_uri(tag):
        m = re.search(r'URI="([^"]+)"', tag or '')
        return m.group(1) if m else ''

    # ================= 解析 =================
    @staticmethod
    def _lines(text):
        return [l.strip() for l in str(text or '').replace('\r', '').split('\n') if l.strip()]

    def _split(self, lines):
        """拆成 (头部全局标签, 分片条目, 尾部标签)。

        关键点：分片之间出现的标签（KEY / MAP / DISCONTINUITY / CUE）属于**下一条**分片，
        不能丢到尾部，否则中途换 KEY 的流会整段解不开。
        """
        pre, entries, pending = [], [], []
        cur_inf, cur_tags = None, []
        cue_on = False
        seen_entry = False

        for line in lines:
            if line.startswith('#'):
                if line.startswith('#EXTINF'):
                    if cur_inf is not None:          # 缺媒体行的残条，丢弃
                        cur_inf, cur_tags = None, []
                    cur_inf = line
                    continue
                if cur_inf is not None:              # EXTINF 之后的标签归本条分片
                    cur_tags.append(line)
                elif seen_entry:                     # 分片之间的标签归下一条分片
                    pending.append(line)
                else:                                # 首个 EXTINF 之前：全局头
                    pre.append(line)
                if line.startswith('#EXT-X-CUE-OUT'):
                    cue_on = True
                elif line.startswith('#EXT-X-CUE-IN'):
                    cue_on = False
                continue

            # 媒体行
            if cur_inf is None:
                pre.append(line)                     # 少见的伪 m3u：无 EXTINF 的裸地址
                continue
            entries.append({'dur': self._parse_duration(cur_inf), 'inf': cur_inf,
                            'tags': pending + cur_tags, 'url': line, 'cue': cue_on})
            seen_entry = True
            pending, cur_inf, cur_tags = [], None, []

        trailer = pending + cur_tags
        # cue 标记过半时不可信，整体作废（防止把正片当广告区间）
        if entries:
            cue_n = sum(1 for e in entries if e['cue'])
            if cue_n * 2 >= len(entries):
                for e in entries:
                    e['cue'] = False
        return pre, entries, trailer

    def _dir_counter(self, entries, source_url):
        counter = {}
        for e in entries:
            d = posixpath.dirname(self._path(e['url'], source_url))
            if d and d != '/':
                d += '/'
                counter[d] = counter.get(d, 0) + 1
        return counter

    def _is_image_stream(self, entries, source_url):
        """强证据：有图片后缀分片且无视频后缀分片。不做域名特征猜测。"""
        has_video = has_image = False
        for e in entries:
            p = self._path(e['url'], source_url).lower()
            if p.endswith(VIDEO_EXT):
                has_video = True
            elif p.endswith(IMAGE_EXT):
                has_image = True
        return has_image and not has_video

    def _resolve_anchors(self, entries, source_url, is_img, pre=None):
        """返回 (锚点目录列表, 强度)。强度: config/key/dir/weak/none"""
        if self.anchor_dirs:
            return self.anchor_dirs, 'config'
        if not entries:
            return [], 'none'
        total = len(entries)
        counter = self._dir_counter(entries, source_url)
        if not counter:
            return [], 'none'

        # 强锚点：KEY / MAP 目录。多条 KEY 时取覆盖分片最多的那条，
        # 否则广告段自带的 KEY 目录会被误当成锚点（把广告一起放行）。
        key_dirs = []
        tags_all = list(pre or []) + [t for e in entries for t in e['tags']]
        for t in tags_all:
            if t.startswith(('#EXT-X-KEY', '#EXT-X-MAP')) and 'URI=' in t:
                kp = self._path(self._tag_uri(t), source_url)
                kd = posixpath.dirname(kp)
                if kd and kd != '/':
                    key_dirs.append(kd + '/')
        if key_dirs:
            best, best_n = None, 0
            for kd in sorted(set(key_dirs)):
                n = sum(1 for e in entries if self._path(e['url'], source_url).startswith(kd))
                if n > best_n:
                    best, best_n = kd, n
            if best:
                return [best], 'key'

        # 覆盖率锚点：以占比最高的目录为主锚点，
        # 同层数量不低于主目录一半的（分库正片）以及其子/父目录一并纳入。
        # 广告目录通常只占零头，不会进来；万一进来也是漏广告，不会误杀。
        top = max(counter.items(), key=lambda kv: kv[1])[0]
        topn = counter[top]
        anchors = [top]
        for d, c in counter.items():
            if d == top:
                continue
            if c * 2 > topn or d.startswith(top) or top.startswith(d):
                anchors.append(d)
        if anchors == [top] and topn * 2 < total:
            # 主目录都不到一半 -> 结构太散，退化为弱锚点
            return sorted(set(anchors)), 'weak'
        return sorted(set(anchors)), 'dir'

    # ================= 主入口 =================
    def clean(self, text, source_url, depth=0):
        lines = self._lines(text)
        if not lines:
            return '#EXTM3U\n'

        # 主表：子流改代理地址，音轨 / I-FRAME 的 URI 也要处理
        if any(l.startswith('#EXT-X-STREAM-INF') for l in lines):
            return self._rewrite_master(lines, source_url, depth)

        pre, entries, trailer = self._split(lines)
        if not entries:
            return '\n'.join(self._rewrite_tag(l, source_url) for l in lines) + '\n'

        is_img = self._is_image_stream(entries, source_url)
        anchors, strength = self._resolve_anchors(entries, source_url, is_img, pre)
        check = {'url': lambda u: self._path(u, source_url)}
        ctx = {'ad_dirs': self.ad_dirs, 'anchors': anchors, 'median': None,
               'path': check['url']}

        # 时长基线：只统计锚点内分片
        durs = sorted(e['dur'] for e in entries
                      if e.get('dur') and (not anchors or any(check['url'](e['url']).startswith(a) for a in anchors)))
        ctx['median'] = durs[len(durs) // 2] if durs else None

        last_idx = len(entries) - 1
        reasons, kept = {}, []
        for i, e in enumerate(entries):
            r = self._decide(e, ctx, i == last_idx)
            if r:
                reasons[r] = reasons.get(r, 0) + 1
            else:
                kept.append(e)

        removed = len(entries) - len(kept)

        # 误杀保护：一条不留、或滤掉一半以上 -> 整体回退
        if removed:
            suspicious = (not kept) or (removed * 2 >= len(entries))
            if suspicious:
                self._log({'stage': 'clean', 'fallback': 'no_filter', 'removed': removed,
                           'kept': len(kept), 'anchor': anchors, 'strength': strength,
                           'reasons': reasons})
                return '\n'.join(self._rewrite_tag(l, source_url) for l in lines) + '\n'
            self._log({'stage': 'clean', 'removed': removed, 'kept': len(kept),
                       'anchor': anchors, 'strength': strength, 'image': is_img,
                       'reasons': reasons})

        out = [t for t in pre if t.split(':')[0] in _GLOBAL_TAGS]
        if not out or out[0] != '#EXTM3U':
            out.insert(0, '#EXTM3U')

        cur_key, cur_map = self._initial_state(pre)
        emit_key, emit_map = None, None
        for e in entries:
            k, m = self._scan_state(e['tags'])
            if k is not None:
                cur_key = k
            if m is not None:
                cur_map = m
            if e not in kept:
                continue                                  # 状态照样更新，只是不输出
            if cur_key and cur_key != emit_key:
                out.extend(self._rewrite_tag(t, source_url) for t in cur_key)
                emit_key = cur_key
            if cur_map and cur_map != emit_map:
                out.append(self._rewrite_tag(cur_map, source_url))
                emit_map = cur_map
            out.append(e['inf'])
            out.extend(self._rewrite_tag(t, source_url) for t in e['tags']
                       if not t.startswith(('#EXT-X-KEY', '#EXT-X-MAP',
                                            '#EXT-X-CUE-', '#EXT-X-SCTE35')))
            out.append(e['url'] if e['url'].startswith(('http://', 'https://'))
                       else urljoin(source_url, e['url']))

        for t in trailer:
            if t.startswith(_GLOBAL_TAGS):
                out.append(self._rewrite_tag(t, source_url))
        if not any(t.startswith('#EXT-X-ENDLIST') for t in out) and any(
                t.startswith('#EXT-X-ENDLIST') for t in lines):
            out.append('#EXT-X-ENDLIST')

        return '\n'.join(self._dedup(out)) + '\n'

    def _decide(self, e, ctx, is_last):
        if e.get('cue'):
            return 'cue'
        p = ctx['path'](e['url'])
        if self.ad_dirs and any(p.startswith(d) for d in self.ad_dirs):
            return 'ad_dir'
        if ctx['anchors'] and not any(p.startswith(a) for a in ctx['anchors']):
            return 'off_anchor'
        dur, median = e.get('dur'), ctx.get('median')
        if median and dur is not None and not is_last:
            if dur > max(median * self.long_factor, self.long_floor):
                return 'long'
            if dur < min(2.0, median * 0.25):
                return 'short'
        return None

    @staticmethod
    def _scan_state(tags):
        key, mp = None, None
        for t in tags:
            if t.startswith('#EXT-X-KEY'):
                if key is None:
                    key = [t]
                else:
                    key.append(t)
            elif t.startswith('#EXT-X-MAP'):
                mp = t
        return key, mp

    @staticmethod
    def _initial_state(pre):
        key_lines, mp = [], None
        for t in pre:
            if t.startswith('#EXT-X-KEY'):
                if not key_lines or not key_lines[-1].startswith('#EXT-X-KEY'):
                    key_lines = [t]
                else:
                    key_lines.append(t)
            elif t.startswith('#EXT-X-MAP'):
                mp = t
        return (key_lines or None), mp

    def _rewrite_master(self, lines, source_url, depth):
        out = []
        for line in lines:
            if line.startswith('#'):
                if 'URI="' in line:
                    def repl(m):
                        uri = m.group(1)
                        full = uri if uri.startswith(('http://', 'https://')) else urljoin(source_url, uri)
                        if '.m3u8' in full.lower() and depth < self.max_depth:
                            return 'URI="' + self.proxy_url(full, depth + 1) + '"'
                        return 'URI="' + full + '"'
                    line = re.sub(r'URI="([^"]+)"', repl, line)
                out.append(line)
                continue
            child = line if line.startswith(('http://', 'https://')) else urljoin(source_url, line)
            if '.m3u8' in child.lower() and depth < self.max_depth:
                out.append(self.proxy_url(child, depth + 1))
            else:
                out.append(child)
        return '\n'.join(out) + '\n'

    def _rewrite_tag(self, line, source_url):
        if 'URI="' in line:
            def repl(m):
                uri = m.group(1)
                if uri.startswith(('http://', 'https://')):
                    return 'URI="' + uri + '"'
                return 'URI="' + urljoin(source_url, uri) + '"'
            return re.sub(r'URI="([^"]+)"', repl, line)
        if line and not line.startswith('#'):
            return line if line.startswith(('http://', 'https://')) else urljoin(source_url, line)
        return line

    @staticmethod
    def _dedup(lines):
        """清孤立噪声：连续 DISCONTINUITY、METHOD=NONE、断层 PDT。"""
        noise = ('#EXT-X-DISCONTINUITY', '#EXT-X-KEY:METHOD=NONE')
        out = []
        for i, line in enumerate(lines):
            if line in noise:
                prev = out[-1] if out else ''
                nxt = lines[i + 1] if i + 1 < len(lines) else ''
                if prev in noise or not nxt or nxt.startswith('#EXT-X-ENDLIST'):
                    continue
            out.append(line)
        while len(out) > 1 and out[-1] in noise:
            out.pop()
        return out

    # ================= localProxy =================
    def local_proxy(self, param):
        try:
            target, depth = self._parse_param(param)
            if not target or not re.match(r'^https?://', target, re.I):
                return [400, 'text/plain', 'invalid url']
            content = self._fetch(target, timeout=20)
            if not content:
                # 二次尝试：带 Referer 再拉一次（不少 CDN 首次裸拉 403）
                p = urlparse(target)
                content = self._fetch(target, timeout=20, referer=p.scheme + '://' + p.netloc + '/')
            if not content:
                return [502, 'text/plain', 'fetch failed']
            head = content[:1024].lstrip(b'\xef\xbb\xbf').lstrip()
            if not head.startswith(b'#EXTM3U'):
                # 不是 m3u8（key / 分片等）原样透传，不碰内容
                return [200, 'application/octet-stream', content]
            text = content.decode('utf-8', 'ignore')
            return [200, 'application/vnd.apple.mpegurl', self.clean(text, target, depth).encode('utf-8')]
        except Exception as e:
            self._log({'stage': 'localProxy', 'error': type(e).__name__})
            return [500, 'text/plain', 'proxy error']

    @staticmethod
    def _parse_param(param):
        raw = {}
        if isinstance(param, dict):
            raw = dict(param)
        else:
            s = str(param or '').lstrip('?')
            for kv in s.split('&'):
                if '=' in kv:
                    k, v = kv.split('=', 1)
                    raw[k] = v
        target = raw.get('url') or raw.get('source') or ''
        if isinstance(target, str) and '%' in target:
            target = unquote(target)             # 只解一次
        depth = 0
        try:
            depth = int(raw.get('d') or 0)
        except Exception:
            depth = 0
        return target, depth
