import sys
import re
import json
import base64
import html as html_mod
import requests
import urllib3
import time
import random
import os
from urllib.parse import quote, urljoin

urllib3.disable_warnings()
sys.path.append('..')
from base.spider import Spider as BaseSpider

class Spider(BaseSpider):
    session = requests.Session()
    host = 'https://sexgps.cc'

    def __init__(self):
        super().__init__()
        self._categories_cache = None
        self._debug = True
        self._txt_path = '/sdcard/sexgps_magnets.txt'

    def _log(self, msg):
        if self._debug:
            print(f'[sexgps] {msg}')

    def getName(self):
        return 'sexgps'

    def isVideoFormat(self, url):
        if not url:
            return False
        return '.m3u8' in url or '.mp4' in url or '.ts' in url or url.startswith('magnet:') or self._is_image_url(url)

    def _is_image_url(self, url):
        if not url:
            return False
        return any(url.lower().endswith(ext) for ext in ['.jpg', '.jpeg', '.png', '.gif', '.webp', '.bmp'])

    def manualVideoCheck(self):
        return False

    def destroy(self):
        pass

    def localProxy(self, param):
        return [404, 'text/plain', '']

    def init(self, extend=''):
        self.session.verify = False
        self.session.headers.update(self._get_headers())
        try:
            with open(self._txt_path, 'w', encoding='utf-8') as f:
                f.write('')
            self._log('txt cache cleared')
        except Exception as e:
            self._log(f'Cannot create txt: {e}')
        text = self._fetch(self.host)
        if text:
            self._load_categories(text)

    def _get_headers(self, referer=None):
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
            'Accept-Encoding': 'gzip, deflate, br',
            'Cache-Control': 'max-age=0',
            'Sec-Ch-Ua': '"Not?A_Brand";v="99", "Google Chrome";v="120"',
            'Sec-Ch-Ua-Mobile': '?0',
            'Sec-Ch-Ua-Platform': '"Windows"',
            'Sec-Fetch-Dest': 'document',
            'Sec-Fetch-Mode': 'navigate',
            'Sec-Fetch-Site': 'none',
            'Sec-Fetch-User': '?1',
            'Upgrade-Insecure-Requests': '1',
        }
        if referer:
            headers['Referer'] = referer
        else:
            headers['Referer'] = self.host + '/'
        return headers

    def _fetch(self, url, referer=None, retries=3):
        for attempt in range(retries):
            try:
                if referer is None:
                    referer = self.host + '/'
                headers = self._get_headers(referer)
                if attempt > 0:
                    time.sleep(random.uniform(0.5, 1.5))
                r = self.session.get(url, headers=headers, timeout=30, verify=False)
                r.encoding = 'utf-8'
                if r.status_code == 200:
                    return r.text
                elif r.status_code in [403, 429, 503]:
                    self._log(f'Request blocked [{r.status_code}], retry {attempt+1}/{retries}')
                    continue
                else:
                    self._log(f'Request failed [{r.status_code}] {url}')
                    return ''
            except requests.exceptions.Timeout:
                self._log(f'Timeout retry {attempt+1}/{retries}')
            except Exception as e:
                self._log(f'Error {e} retry {attempt+1}/{retries}')
        return ''

    @staticmethod
    def _decode_b64(encoded_str):
        try:
            padding = 4 - len(encoded_str) % 4
            if padding != 4:
                encoded_str += '=' * padding
            return base64.b64decode(encoded_str).decode('utf-8')
        except:
            return encoded_str

    def _decode_all_d(self, text):
        for _ in range(30):
            m = re.search(r"document\.write\(d\('([^']+)'\)\)", text)
            if not m:
                break
            decoded = self._decode_b64(m.group(1))
            text = text.replace(m.group(0), decoded)
        return text

    def _decode_all_base64(self, text):
        for _ in range(20):
            m = re.search(r'([A-Za-z0-9+/]{24,}={0,2})', text)
            if not m:
                break
            try:
                decoded = self._decode_b64(m.group(1))
                if any('\u4e00' <= c <= '\u9fff' for c in decoded):
                    text = text.replace(m.group(1), decoded, 1)
                else:
                    text = text.replace(m.group(1), '', 1)
            except:
                text = text.replace(m.group(1), '', 1)
        return text

    def _full_decode(self, text):
        if not text:
            return ''
        text = self._decode_all_d(text)
        text = self._decode_all_base64(text)
        text = re.sub(r'<[^>]+>', '', text)
        text = html_mod.unescape(text)
        text = text.strip(';； \t\n\r')
        text = re.sub(r'\s+', ' ', text)
        return text.strip()

    def _load_categories(self, text):
        if not text:
            self._categories_cache = []
            return
        cats, seen = [], set()
        nav_pattern = r'<a[^>]*href="(/list/\d+-\d+\.html)"[^>]*>\s*<script[^>]*>document\.write\(d\(\'([^\']+)\'\)\);</script>'
        for href, b64 in re.findall(nav_pattern, text, re.S):
            name = self._full_decode(f"document.write(d('{b64}'))")
            if not name or name in seen:
                continue
            if '精选' in name or '精选择' in name:
                continue
            seen.add(name)
            tid = href.split('/')[-1].split('-')[0]
            cats.append({'type_id': tid, 'type_name': name})
        if not cats:
            footer_pattern = r'<a[^>]*href="(/list/\d+-\d+\.html)"[^>]*>\s*<script[^>]*>document\.write\(d\(\'([^\']+)\'\)\);</script>'
            for href, b64 in re.findall(footer_pattern, text, re.S):
                name = self._full_decode(f"document.write(d('{b64}'))")
                if not name or name in seen:
                    continue
                if '精选' in name or '精选择' in name:
                    continue
                seen.add(name)
                tid = href.split('/')[-1].split('-')[0]
                cats.append({'type_id': tid, 'type_name': name})
        cats.sort(key=lambda x: int(x['type_id']) if x['type_id'].isdigit() else 0)
        self._categories_cache = cats
        self._log(f'Categories loaded ({len(cats)}): {[c["type_name"] for c in cats]}')

    def _extract_cards(self, html):
        cards = []
        pos = 0
        while True:
            start = html.find('<div class="thumbnail group">', pos)
            if start == -1:
                break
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
            else:
                pos = start + len('<div class="thumbnail group">')
        return cards

    def _parse_card_block(self, card_html):
        entries = []
        for a_m in re.finditer(r'<a\s[^>]*href="([^"]+)"', card_html):
            href = a_m.group(1)
            img_m = re.search(r'<img[^>]+(?:data-original|src)="([^"]+)"', card_html)
            pic = img_m.group(1) if img_m else ''
            title = ''
            sm = re.search(r"<script[^>]*>document\.write\(d\('([^']+)'\)\);</script>", card_html)
            if sm:
                title = self._full_decode(f"document.write(d('{sm.group(1)}'))")
            if not title:
                alt_m = re.search(r'<img[^>]+alt="([^"]+)"', card_html)
                if alt_m:
                    title = self._full_decode(alt_m.group(1))
            if not title:
                text_m = re.search(r'<a[^>]*>(.*?)</a>', card_html, re.S)
                if text_m:
                    title = self._full_decode(text_m.group(1))
            if not title:
                title = href.split('/')[-1].replace('.html', '') if not href.startswith('magnet:') else href
            remark = 'BT' if '/torrent/' in href or href.startswith('magnet:') else ''
            vid = href.split('/')[-1].replace('.html', '') if not href.startswith('magnet:') else href
            entries.append({
                'vod_id': vid,
                'vod_name': title,
                'vod_pic': pic,
                'vod_remarks': remark,
            })
        return entries

    def _parse_list(self, html):
        items = []
        cards = self._extract_cards(html)
        if not cards:
            cards = re.findall(r'<div class="thumbnail group">(.*?)</div>', html, re.S)
        if not cards:
            cards = re.findall(r'<div class="item">(.*?)</div>', html, re.S)
        for card in cards:
            items.extend(self._parse_card_block(card))
        return items

    def _get_list(self, tid, page):
        html = self._fetch(f'{self.host}/list/{tid}-{page}.html', referer=f'{self.host}/list/{tid}-1.html')
        return self._parse_list(html) if html else []

    def homeContent(self, filter):
        try:
            text = self._fetch(self.host)
            if text: self._load_categories(text)
            cats = self._categories_cache or []
            items = self._get_list(cats[0]['type_id'], 1) if cats else []
            return {
                'class': cats,
                'filters': {},
                'type': '影视',
                'list': items,
                'page': 1,
                'pagecount': 1,
                'limit': len(items),
                'total': len(items)
            }
        except Exception as e:
            self._log(f'homeContent error: {e}')
            return {'class': [], 'filters': {}, 'type': '影视', 'list': [], 'page': 1, 'pagecount': 1, 'limit': 0, 'total': 0}

    def homeVideoContent(self):
        if self._categories_cache:
            return {'list': self._get_list(self._categories_cache[0]['type_id'], 1)}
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
            return {
                'list': items, 'page': page, 'pagecount': total_page,
                'limit': len(items), 'total': total_page * len(items)
            }
        except Exception as e:
            self._log(f'categoryContent error: {e}')
            return {'list': [], 'page': int(pg) if pg else 1, 'pagecount': 1, 'limit': 0, 'total': 0}

    def _load_txt_links(self):
        links = {}
        if not os.path.exists(self._txt_path):
            return links
        try:
            with open(self._txt_path, 'r', encoding='utf-8') as f:
                for line in f:
                    line = line.strip()
                    if '|' in line:
                        title, magnet = line.split('|', 1)
                        links[title] = magnet
        except Exception as e:
            self._log(f'Read txt failed: {e}')
        return links

    def _save_magnet_to_txt(self, title, magnet):
        if not title or not magnet:
            return
        try:
            if os.path.exists(self._txt_path):
                with open(self._txt_path, 'r', encoding='utf-8') as f:
                    if magnet in f.read():
                        return
        except:
            pass
        line = f'{title}|{magnet}\n'
        try:
            with open(self._txt_path, 'a', encoding='utf-8') as f:
                f.write(line)
            self._log(f'Magnet saved: {title}')
        except Exception as e:
            self._log(f'Write txt failed: {e}')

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
                for m in re.finditer(r"document\.write\(d\('([^']+)'\)\)", s):
                    content += self._decode_b64(m.group(1)) + ' '
        return self._full_decode(content) if content else ''

    def _extract_cover(self, html, base_url):
        for pat in [
            r'<meta[^>]+property="og:image"[^>]+content="([^"]+)"',
            r'<img[^>]+class="[^"]*thumb[^"]*"[^>]+src="([^"]+)"',
            r'<video[^>]+poster="([^"]+)"',
            r'data-poster="([^"]+)"',
        ]:
            m = re.search(pat, html, re.I)
            if m: cover = m.group(1); break
        else:
            m = re.search(r'<img[^>]+src="([^"]+)"', html)
            cover = m.group(1) if m and not any(x in m.group(1) for x in ['logo', 'icon', 'ad', 'gg']) else ''
        return urljoin(base_url, cover) if cover and not cover.startswith('http') else cover

    def _extract_magnets(self, html):
        magnets = set()
        for m in re.finditer(r'magnet:\?xt=urn:btih:[A-Za-z0-9]+[^\s"\'<>]*', html):
            magnets.add(m.group(0))
        for attr in re.findall(r'data-[^=]+="([^"]+)"', html):
            if attr.startswith('magnet:'):
                magnets.add(attr)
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
            if val.startswith('magnet:'):
                magnets.add(val)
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
            return {'vod_play_url': f'BT${vid}', 'vod_content': 'Magnet link (BT)', 'vod_pic': ''}
        urls = [
            f'{self.host}/video/{vid}.html',
            f'{self.host}/torrent/{vid}.html',
            f'{self.host}/v/{vid}.html',
            f'{self.host}/movie/{vid}.html',
            f'{self.host}/play/{vid}.html',
        ]
        for url in urls:
            self._log(f'Trying detail: {url}')
            html = self._fetch(url, referer=self.host)
            if html and len(html) > 500:
                result = self._parse_detail(html, vid, url)
                if result and (result.get('vod_play_url') or result.get('vod_pic')):
                    return result
        return None

    def _parse_detail(self, html, vid, base_url):
        title = ''
        m = re.search(r'<h1[^>]*>(.*?)</h1>', html, re.S)
        if m: title = self._full_decode(m.group(1))
        if not title:
            m = re.search(r'<title>([^<]+)</title>', html)
            if m: title = self._full_decode(m.group(1))

        cover = self._extract_cover(html, base_url)
        vod_content = self._extract_vod_content(html)

        play_urls, seen_urls = [], set()

        def _add_url(label, url):
            if not url or url in seen_urls: return
            seen_urls.add(url)
            if 'play.php' in url:
                final = self._fetch_player_page(url)
                if final and final != url:
                    play_urls.append(f'{label}${final}')
                    self._log(f'Player -> {final[:80]}')
                    return
            play_urls.append(f'{label}${url}')
            self._log(f'{label} -> {url[:80]}')

        for mag in self._extract_magnets(html):
            _add_url('BT', mag)
            self._save_magnet_to_txt(title, mag)

        for obj in re.findall(r'player_\w+\s*=\s*(\{.*?\});', html, re.S):
            try:
                data = json.loads(obj)
                for k in ('url', 'file', 'src', 'video'):
                    if k in data and data[k]: _add_url('Player', data[k])
            except: pass

        for link in set(re.findall(r'(/[^"\'<>\s]*play\.php[^"\'<>\s]*)', html)):
            _add_url('AltPlay', urljoin(base_url, link))

        for src in set(re.findall(r'<iframe[^>]+(?:src|data-src)=["\']([^"\']+)["\']', html)):
            if any(k in src for k in ['play.php', 'm3u8', 'mp4', 'embed', 'player']):
                full = urljoin(base_url, src) if not src.startswith('http') else src
                _add_url('Iframe', full)

        for media in set(re.findall(r'https?://[^\s"\'<>]+\.(?:m3u8|mp4|flv|mkv|ts)(?:\?[^\s"\'<>]*)?', html)):
            _add_url('Direct', media)

        for script in re.findall(r'<script[^>]*>(.*?)</script>', html, re.S):
            for b64 in re.findall(r'["\']([A-Za-z0-9+/]{20,}={0,2})["\']', script):
                try:
                    decoded = self._decode_b64(b64)
                    if decoded.startswith('http') and any(ext in decoded for ext in ['.m3u8', '.mp4', '.flv']):
                        _add_url('Base64', decoded)
                except: pass

        for media in set(re.findall(r'<(?:video|source)[^>]+src=["\']([^"\']+)["\']', html)):
            if any(ext in media for ext in ['.m3u8', '.mp4', '.flv', '.ts']):
                full = urljoin(base_url, media) if not media.startswith('http') else media
                _add_url('HTML5', full)

        # 如果没有找到任何播放地址，但封面存在，则添加封面展示线路
        if not play_urls and cover:
            _add_url('Cover', cover)

        if play_urls:
            sources, urls = [], []
            for i, pu in enumerate(play_urls):
                if '$' in pu:
                    name, url = pu.split('$', 1)
                else:
                    name, url = f'Line{i+1}', pu
                sources.append(name)
                urls.append(f'{name}${url}')
            vod_play_from = '$$$'.join(sources)
            vod_play_url = '#'.join(urls)
        else:
            vod_play_from = ''
            vod_play_url = ''

        return {
            'vod_id': vid,
            'vod_name': title or vid,
            'vod_pic': cover,
            'vod_play_from': vod_play_from,
            'vod_play_url': vod_play_url,
            'vod_content': vod_content or title or '',
        }

    def _fetch_player_page(self, play_url):
        self._log(f'Fetch player page: {play_url}')
        html = self._fetch(play_url, referer=self.host)
        if not html: return play_url
        for pat in [r'["\'](https?://[^"\'\s]*\.m3u8[^"\'\s]*)["\']', r'["\'](https?://[^"\'\s]*\.mp4[^"\'\s]*)["\']',
                    r'file:\s*["\']([^"\']+)["\']', r'url:\s*["\']([^"\']+)["\']']:
            m = re.search(pat, html)
            if m: return m.group(1)
        for obj in re.findall(r'player_\w+\s*=\s*(\{.*?\});', html, re.S):
            try:
                data = json.loads(obj)
                for k in ('url', 'file', 'src', 'video'):
                    if k in data and data[k]: return data[k]
            except: pass
        return play_url

    def detailContent(self, ids):
        try:
            vid = str(ids[0] if isinstance(ids, list) else ids)
            if vid.startswith('magnet:'):
                return {'list': [{
                    'vod_id': vid,
                    'vod_name': 'BT Resource',
                    'vod_pic': '',
                    'vod_play_from': 'BT',
                    'vod_play_url': f'BT${vid}',
                    'vod_content': 'Magnet link'
                }]}
            detail = self._fetch_detail(vid)
            return {'list': [detail]} if detail else {'list': []}
        except Exception as e:
            self._log(f'detailContent error: {e}')
            return {'list': []}

    def playerContent(self, flag, id, vipFlags=None):
        try:
            if id.startswith('magnet:'):
                return {'parse': 1, 'url': id, 'header': {}}
            # 处理封面展示
            if flag == 'Cover' or self._is_image_url(id):
                return {
                    'parse': 0,
                    'url': id,
                    'header': {'Referer': self.host},
                    'vod_player': '图'  # 提示播放器以图片模式展示
                }
            if 'play.php' in id:
                final = self._fetch_player_page(id)
                if final and final != id:
                    return {'parse': 0, 'url': final, 'header': {
                        'Referer': self.host, 'User-Agent': 'Mozilla/5.0', 'Origin': self.host}}
            if not id.startswith('http') and not id.startswith('magnet:'):
                txt_links = self._load_txt_links()
                for title, magnet in txt_links.items():
                    if id.lower() in title.lower() or title.lower() in id.lower():
                        return {'parse': 1, 'url': magnet, 'header': {}}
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
            return {'list': items, 'page': page, 'pagecount': page + 1, 'limit': len(items), 'total': page * len(items)}
        except Exception as e:
            self._log(f'searchContent error: {e}')
            return {'list': [], 'page': int(pg) if pg else 1, 'pagecount': 1, 'limit': 0, 'total': 0}