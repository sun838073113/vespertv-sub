# -*- coding: utf-8 -*-
"""
91视频爬虫 (修复版)
站点: https://sexgps.cc
修复内容:
  - 实现 localProxy (原版返回404)
  - 处理防采集5秒盾 (cron.php)
  - 移除 /sdcard/ 路径依赖
  - 清理返回格式
"""
import sys, re, json, base64, html as html_mod
import requests, urllib3, time, random
from urllib.parse import quote, urljoin

urllib3.disable_warnings()
sys.path.append('..')
from base.spider import Spider as BaseSpider

class Spider(BaseSpider):
    session = requests.Session()
    host = 'https://sexgps.cc'
    _cached_categories = []
    _debug = True

    def _log(self, msg):
        if self._debug:
            print(f'[sexgps] {msg}')

    def getName(self): return 'sexgps'
    def isVideoFormat(self, url):
        if not url: return False
        return '.m3u8' in url or '.mp4' in url or '.ts' in url or url.startswith('magnet:')
    def manualVideoCheck(self): return False
    def destroy(self): pass

    def localProxy(self, param):
        if not param or not param.startswith('http'):
            return [500, 'text/plain', 'invalid url']
        try:
            r = self.session.get(param, headers={
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
                'Referer': self.host + '/',
            }, timeout=15, stream=True)
            if r.status_code != 200:
                return [r.status_code, 'text/plain', 'error']
            return [200, r.headers.get('Content-Type', 'image/jpeg'), r.content]
        except Exception as e:
            self._log(f'localProxy error: {e}')
            return [500, 'text/plain', str(e)]

    def init(self, extend=''):
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
        })
        text = self._fetch(self.host)
        if not text: return
        # 处理防采集等待页面（5秒盾）
        cron_match = re.search(r'<img\s+src="(/cron\.php\?id=\d+)"', text)
        if cron_match:
            cron_url = self.host + cron_match.group(1)
            self._log(f'检测到防采集保护，初始化会话: {cron_url}')
            self._fetch(cron_url)
            time.sleep(3)
            text = self._fetch(self.host)
        if text:
            self._load_categories(text)

    def _get_headers(self, referer=None):
        h = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
        }
        h['Referer'] = referer if referer else self.host + '/'
        return h

    def _fetch(self, url, referer=None, retries=3):
        for attempt in range(retries):
            try:
                if attempt > 0: time.sleep(random.uniform(0.5, 1.5))
                r = self.session.get(url, headers=self._get_headers(referer), timeout=30, verify=False)
                r.encoding = 'utf-8'
                if r.status_code == 200: return r.text
                elif r.status_code in [403, 429, 503]:
                    self._log(f'被拦截 [{r.status_code}]，重试 {attempt+1}')
                    continue
                else:
                    self._log(f'失败 [{r.status_code}] {url}')
                    return ''
            except requests.exceptions.Timeout:
                self._log(f'超时重试 {attempt+1}')
            except Exception as e:
                self._log(f'异常 {e} 重试 {attempt+1}')
        return ''

    @staticmethod
    def _decode_b64(encoded_str):
        try:
            padding = 4 - len(encoded_str) % 4
            if padding != 4: encoded_str += '=' * padding
            return base64.b64decode(encoded_str).decode('utf-8')
        except: return encoded_str

    def _decode_all_d(self, text):
        for _ in range(30):
            m = re.search(r"document\.write\(d\('([^']+)'\)\)", text)
            if not m: break
            decoded = self._decode_b64(m.group(1))
            text = text.replace(m.group(0), decoded)
        return text

    def _decode_all_base64(self, text):
        for _ in range(20):
            m = re.search(r'([A-Za-z0-9+/]{24,}={0,2})', text)
            if not m: break
            try:
                decoded = self._decode_b64(m.group(1))
                if any('\u4e00' <= c <= '\u9fff' for c in decoded):
                    text = text.replace(m.group(1), decoded, 1)
                else:
                    text = text.replace(m.group(1), '', 1)
            except: text = text.replace(m.group(1), '', 1)
        return text

    def _full_decode(self, text):
        if not text: return ''
        text = self._decode_all_d(text)
        text = self._decode_all_base64(text)
        text = re.sub(r'<[^>]+>', '', text)
        text = html_mod.unescape(text)
        text = text.strip(';； \t\n\r')
        text = re.sub(r'\s+', ' ', text)
        return text.strip()

    def _load_categories(self, text):
        if not text: return
        cats, seen = [], set()
        for m in re.finditer(r'<a[^>]*href="(/list/\d+-\d+\.html)"[^>]*>\s*<script[^>]*>document\.write\(d\(\'([^\']+)\'\)\);</script>', text, re.S):
            name = self._full_decode(f"document.write(d('{m.group(2)}'))")
            if not name or name in seen or '精选' in name: continue
            seen.add(name)
            cats.append({'type_id': m.group(1).split('/')[-1].split('-')[0], 'type_name': name})
        if not cats:
            for m in re.finditer(r'<a[^>]*href="(/list/\d+-\d+\.html)"[^>]*>\s*<script[^>]*>document\.write\(d\(\'([^\']+)\'\)\);</script>', text, re.S):
                name = self._full_decode(f"document.write(d('{m.group(2)}'))")
                if not name or name in seen or '精选' in name: continue
                seen.add(name)
                cats.append({'type_id': m.group(1).split('/')[-1].split('-')[0], 'type_name': name})
        cats.sort(key=lambda x: int(x['type_id']) if x['type_id'].isdigit() else 0)
        self._cached_categories = cats
        # 过滤无用分类
        skip_names = ['国产磁力', '国产', '日本BT', '日本磁力', '有码', '无码', '欧美']
        self._cached_categories = [c for c in cats if c['type_name'] not in skip_names]
        self._log(f'分类: {len(cats)} 个, 过滤后: {len(self._cached_categories)} 个')

    def _extract_cards(self, html):
        cards = []
        pos = 0
        while True:
            start = html.find('<div class="thumbnail group">', pos)
            if start == -1: break
            level, i = 0, start
            while i < len(html):
                ts = html.find('<', i)
                if ts == -1: break
                te = html.find('>', ts)
                if te == -1: break
                tag = html[ts:te+1]
                if tag.startswith('</div'):
                    level -= 1
                    if level == 0:
                        cards.append(html[start:te+1])
                        pos = te + 1
                        break
                elif re.match(r'<div\s', tag) or tag.startswith('<div>'):
                    level += 1
                i = te + 1
            else: pos = start + len('<div class="thumbnail group">')
        return cards

    def _parse_card_block(self, card_html):
        entries = []
        for a_m in re.finditer(r'<a\s[^>]*href="([^"]+)"', card_html):
            href = a_m.group(1)
            img_m = re.search(r'<img[^>]+(?:data-original|src)="([^"]+)"', card_html)
            pic = img_m.group(1) if img_m else ''
            title = ''
            sm = re.search(r"<script[^>]*>document\.write\(d\('([^']+)'\)\);</script>", card_html)
            if sm: title = self._full_decode(f"document.write(d('{sm.group(1)}'))")
            if not title:
                alt_m = re.search(r'<img[^>]+alt="([^"]+)"', card_html)
                if alt_m: title = self._full_decode(alt_m.group(1))
            if not title:
                text_m = re.search(r'<a[^>]*>(.*?)</a>', card_html, re.S)
                if text_m: title = self._full_decode(text_m.group(1))
            if not title:
                title = href.split('/')[-1].replace('.html', '')
            vid = href.split('/')[-1].replace('.html', '') if not href.startswith('magnet:') else href
            entries.append({'vod_id': vid, 'vod_name': title, 'vod_pic': pic, 'vod_remarks': 'BT' if '/torrent/' in href or href.startswith('magnet:') else ''})
        return entries

    def _parse_list(self, html):
        items = []
        seen_ids = set()
        cards = self._extract_cards(html)
        if not cards: cards = re.findall(r'<div class="thumbnail group">(.*?)</div>', html, re.S)
        if not cards: cards = re.findall(r'<div class="item">(.*?)</div>', html, re.S)
        for card in cards:
            for entry in self._parse_card_block(card):
                vid = entry.get('vod_id', '')
                if vid and vid not in seen_ids:
                    seen_ids.add(vid)
                    items.append(entry)
        return items

    def _get_list(self, tid, page):
        html = self._fetch(f'{self.host}/list/{tid}-{page}.html', referer=f'{self.host}/list/{tid}-1.html')
        return self._parse_list(html) if html else []

    def homeContent(self, filter):
        try:
            text = self._fetch(self.host)
            if text: self._load_categories(text)
            cats = self._cached_categories or []
            items = self._get_list(cats[0]['type_id'], 1) if cats else []
            return {'class': cats, 'list': items}
        except Exception as e:
            self._log(f'homeContent error: {e}')
            return {'class': [], 'list': []}

    def homeVideoContent(self):
        if self._cached_categories:
            return {'list': self._get_list(self._cached_categories[0]['type_id'], 1)}
        return {'list': []}

    def categoryContent(self, tid, pg, filter, extend):
        try:
            page = int(pg) if pg else 1
            items = self._get_list(tid, page)
            total_page = page + 1
            if page == 1:
                html = self._fetch(f'{self.host}/list/{tid}-1.html')
                if html:
                    pages = re.findall(r'/list/\d+-(\d+)\.html', html)
                    if pages: total_page = max(int(p) for p in pages)
            return {'list': items, 'page': page, 'pagecount': total_page}
        except Exception as e:
            self._log(f'categoryContent error: {e}')
            return {'list': [], 'page': int(pg) if pg else 1, 'pagecount': 1}

    def _extract_vod_content(self, html):
        content = ''
        m = re.search(r'<meta[^>]+name="description"[^>]+content="([^"]+)"', html, re.I)
        if m: content = m.group(1)
        if not content:
            m = re.search(r'<meta[^>]+property="og:description"[^>]+content="([^"]+)"', html, re.I)
            if m: content = m.group(1)
        if not content:
            m = re.search(r'<div[^>]*class="[^"]*content[^"]*"[^>]*>(.*?)</div>', html, re.S)
            if m: content = m.group(1)
        if not content:
            for s in re.findall(r'<script[^>]*>(.*?)</script>', html, re.S):
                for m in re.finditer(r'(?:var|let|const)\s+(?:desc|description|vod_content|intro)\s*=\s*["\']([^"\']+)["\']', s):
                    content += m.group(1) + ' '
        return self._full_decode(content) if content else ''

    def _extract_cover(self, html):
        for pat in [
            r'<meta[^>]+property="og:image"[^>]+content="([^"]+)"',
            r'<img[^>]+class="[^"]*thumb[^"]*"[^>]+src="([^"]+)"',
            r'<video[^>]+poster="([^"]+)"',
            r'data-poster="([^"]+)"',
        ]:
            m = re.search(pat, html, re.I)
            if m: return m.group(1)
        m = re.search(r'<img[^>]+src="([^"]+)"', html)
        if m and not any(x in m.group(1) for x in ['logo', 'icon', 'ad', 'gg']):
            return m.group(1)
        return ''

    def _extract_magnets(self, html):
        magnets = set()
        for m in re.finditer(r'magnet:\?xt=urn:btih:[A-Za-z0-9]+[^\s"\'<>]*', html):
            magnets.add(m.group(0))
        for attr in re.findall(r'data-[^=]+="([^"]+)"', html):
            if attr.startswith('magnet:'): magnets.add(attr)
            else:
                try:
                    decoded = self._decode_b64(attr)
                    if decoded.startswith('magnet:'): magnets.add(decoded)
                except: pass
        for onclick in re.findall(r'onclick="([^"]+)"', html):
            for m in re.finditer(r'magnet:\?xt=urn:btih:[^\s"\'<>]+', onclick):
                magnets.add(m.group(0))
        for m in re.finditer(r'href="(magnet:[^"]+)"', html):
            magnets.add(m.group(1))
        for m in re.finditer(r'data-clipboard-text="([^"]+)"', html):
            val = m.group(1)
            if val.startswith('magnet:'): magnets.add(val)
            else:
                try:
                    decoded = self._decode_b64(val)
                    if decoded.startswith('magnet:'): magnets.add(decoded)
                except: pass
        for script in re.findall(r'<script[^>]*>(.*?)</script>', html, re.S):
            for b64 in re.findall(r'([A-Za-z0-9+/]{30,}={0,2})', script):
                try:
                    decoded = self._decode_b64(b64)
                    if decoded.startswith('magnet:'): magnets.add(decoded)
                except: pass
            for m in re.finditer(r'(?:var|let|const)\s+\w+\s*=\s*["\']([^"\']+magnet:[^"\']+)["\']', script, re.I):
                magnets.add(m.group(1))
        for m in re.finditer(r'value="(magnet:[^"]+)"', html):
            magnets.add(m.group(1))
        return list(magnets)

    def _fetch_detail(self, vid):
        if vid.startswith('magnet:'):
            return {'vod_play_url': f'BT${vid}', 'vod_content': 'Magnet'}
        urls = [
            f'{self.host}/video/{vid}.html',
            f'{self.host}/torrent/{vid}.html',
            f'{self.host}/v/{vid}.html',
            f'{self.host}/movie/{vid}.html',
            f'{self.host}/play/{vid}.html',
        ]
        for url in urls:
            html = self._fetch(url, referer=self.host)
            if html and len(html) > 500:
                result = self._parse_detail(html, vid, url)
                if result and result.get('vod_play_url'):
                    return result
        return None

    def _parse_detail(self, html, vid, base_url):
        title = ''
        m = re.search(r'<h1[^>]*>(.*?)</h1>', html, re.S)
        if m: title = self._full_decode(m.group(1))
        if not title:
            m = re.search(r'<title>([^<]+)</title>', html)
            if m: title = self._full_decode(m.group(1))
        cover = self._extract_cover(html)
        play_urls, seen_urls = [], set()
        def _add(label, u):
            if not u or u in seen_urls: return
            seen_urls.add(u)
            play_urls.append(f'{label}${u}')
        for mag in self._extract_magnets(html):
            _add('BT', mag)
        for obj in re.findall(r'player_\w+\s*=\s*(\{.*?\});', html, re.S):
            try:
                data = json.loads(obj)
                for k in ('url', 'file', 'src', 'video'):
                    if k in data and data[k]: _add('Player', data[k])
            except: pass
        for link in set(re.findall(r'(/[^"\'<>\s]*play\.php[^"\'<>\s]*)', html)):
            _add('Play', urljoin(base_url, link))
        for src in set(re.findall(r'<iframe[^>]+(?:src|data-src)=["\']([^"\']+)["\']', html)):
            if any(k in src for k in ['play.php', 'm3u8', 'mp4', 'embed', 'player']):
                _add('Iframe', src if src.startswith('http') else urljoin(base_url, src))
        for media in set(re.findall(r'https?://[^\s"\'<>]+\.(?:m3u8|mp4|flv|mkv|ts)(?:\?[^\s"\'<>]*)?', html)):
            _add('直链', media)
        for script in re.findall(r'<script[^>]*>(.*?)</script>', html, re.S):
            for b64 in re.findall(r'["\']([A-Za-z0-9+/]{20,}={0,2})["\']', script):
                try:
                    decoded = self._decode_b64(b64)
                    if decoded.startswith('http') and any(ext in decoded for ext in ['.m3u8', '.mp4', '.flv']):
                        _add('解码', decoded)
                except: pass
        for media in set(re.findall(r'<(?:video|source)[^>]+src=["\']([^"\']+)["\']', html)):
            if any(ext in media for ext in ['.m3u8', '.mp4', '.flv', '.ts']):
                _add('HTML5', media if media.startswith('http') else urljoin(base_url, media))
        if not play_urls:
            self._log(f'无播放链接: {vid}')
            return None
        sources = [p.split('$', 1)[0] for p in play_urls]
        urls = [p for p in play_urls]
        return {
            'vod_id': vid, 'vod_name': title or vid, 'vod_pic': cover,
            'vod_play_from': '$$$'.join(sources), 'vod_play_url': '#'.join(urls),
        }

    def detailContent(self, ids):
        try:
            vid = str(ids[0] if isinstance(ids, list) else ids)
            if vid.startswith('magnet:'):
                return {'list': [{'vod_id': vid, 'vod_name': '磁力', 'vod_play_from': 'BT', 'vod_play_url': f'BT${vid}'}]}
            detail = self._fetch_detail(vid)
            return {'list': [detail]} if detail else {'list': []}
        except Exception as e:
            self._log(f'detailContent error: {e}')
            return {'list': []}

    def playerContent(self, flag, id, vipFlags=None):
        try:
            return {'parse': 0, 'url': id, 'header': {'Referer': self.host, 'User-Agent': 'Mozilla/5.0'}}
        except Exception as e:
            self._log(f'playerContent error: {e}')
            return {'parse': 0, 'url': '', 'header': {}}

    def searchContent(self, key, quick, pg='1'):
        try:
            page = int(pg) if pg else 1
            url = f'{self.host}/search.php?content={quote(key)}&type=1&page={page}'
            html = self._fetch(url, referer=self.host)
            items = self._parse_list(html) if html else []
            if not items:
                url = f'{self.host}/search.php?content={quote(key)}&type=2&page={page}'
                html = self._fetch(url, referer=self.host)
                items = self._parse_list(html) if html else []
            return {'list': items, 'page': page, 'pagecount': page + 1}
        except Exception as e:
            self._log(f'searchContent error: {e}')
            return {'list': [], 'page': int(pg) if pg else 1, 'pagecount': 1}
