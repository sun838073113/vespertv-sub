# -*- coding: utf-8 -*-
import sys
import re
import json
import base64
import time
import random
import hashlib
import requests
import urllib3
from urllib.parse import quote, urljoin, unquote
from Crypto.Cipher import AES
from Crypto.Util.Padding import unpad, pad

urllib3.disable_warnings()
sys.path.append('..')
from base.spider import Spider as BaseSpider


class Spider(BaseSpider):
    hosts = ['https://www.kyp63.com', 'https://www.qw9977.com']
    host = hosts[0]

    session = requests.Session()
    _debug = True
    _categories = []
    _crypt_key = None
    _crypt_js_func = None  # 新增：存储 JS 解密函数

    def _log(self, msg):
        if self._debug:
            print(f'[kyp63] {msg}')

    def getName(self):
        return 'KY63 核基地'

    def isVideoFormat(self, url):
        return url and ('.m3u8' in url or '.mp4' in url or '.ts' in url)

    def manualVideoCheck(self):
        return False

    def destroy(self):
        if hasattr(self, 'session'):
            try:
                self.session.close()
            except:
                pass
            self.session = None

    # ---------- 本地代理 ----------
    def localProxy(self, param):
        EMPTY_GIF = b'\x47\x49\x46\x38\x39\x61\x01\x00\x01\x00\x80\x00\x00\xff\xff\xff\x00\x00\x00!\xf9\x04\x01\x00\x00\x00\x00,\x00\x00\x00\x00\x01\x00\x01\x00\x00\x02\x02D\x01\x00;'
        if 'do=m3u8' in param:
            try:
                params = dict(p.split('=', 1) for p in param.split('&') if '=' in p)
                url = unquote(params.get('url', ''))
                referer = unquote(params.get('referer', self.host))
                if not url:
                    return [404, "text/plain", "missing url"]
                raw = self._get_m3u8_content(url, referer)
                if not raw:
                    return [404, "text/plain", "m3u8 download failed"]
                cleaned = self._clean_m3u8(raw, url, referer)
                return [200, "application/vnd.apple.mpegurl", cleaned]
            except Exception as e:
                self._log(f'm3u8 清洗异常: {e}')
                return [404, "text/plain", "proxy error"]
        if not param or not param.startswith('http'):
            return [200, 'image/gif', EMPTY_GIF]
        try:
            r = self.session.get(param, headers={
                'User-Agent': 'Mozilla/5.0',
                'Referer': self.host + '/'
            }, timeout=(10, 15))
            r.raise_for_status()
            content_type = r.headers.get('Content-Type', 'application/octet-stream')
            return [200, content_type, r.content]
        except:
            return [200, 'image/gif', EMPTY_GIF]

    def _get_headers(self, referer=None):
        return {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
            'Referer': referer or self.host + '/'
        }

    def _fetch(self, url, referer=None, retries=3):
        for attempt in range(retries):
            try:
                if attempt > 0:
                    time.sleep(random.uniform(0.5, 1.5))
                r = self.session.get(url, headers=self._get_headers(referer), timeout=(10, 20), verify=False)
                r.encoding = 'utf-8'
                if r.status_code == 200:
                    return r.text
                else:
                    self._log(f'请求失败 [{r.status_code}] {url}')
                    return ''
            except Exception as e:
                self._log(f'请求异常 {e}，重试 {attempt+1}')
                continue
        return ''

    # ========== 【修复1】增强 crypt_key 获取 ==========
    def _init_crypt_key(self):
        if self._crypt_key:
            return True
        html = self._fetch(self.host + '/')
        if not html:
            # 尝试备用域名
            for h in self.hosts[1:]:
                self._log(f'尝试备用域名: {h}')
                html = self._fetch(h + '/')
                if html:
                    self.host = h
                    break
            if not html:
                return False
        
        # 多种方式尝试获取 crypt_key
        patterns = [
            r'<meta\s+name="crypt_key"\s+content="([^"]+)"',
            r'cryptKey\s*=\s*"([^"]+)"',
            r'crypt_key\s*=\s*"([^"]+)"',
            r'data-key="([^"]+)"',
            r'key\s*:\s*"([^"]{16,32})"',
            r'CryptoJS\.AES\.decrypt\s*\(\s*[^,]+,\s*"([^"]+)"',
            r'CryptoJS\.enc\.Utf8\.parse\s*\(\s*"([^"]+)"\s*\)',
            r'"([^"]{16})"',
        ]
        for pat in patterns:
            match = re.search(pat, html)
            if match:
                key = match.group(1).strip()
                if len(key) >= 8:
                    self._crypt_key = key
                    self._log(f'获取到 crypt_key: {key[:4]}*** (长度{len(key)})')
                    return True
        
        # 尝试从 JS 文件中找
        js_files = re.findall(r'<script[^>]+src="([^"]+\.js)"', html)
        for js_url in js_files:
            if js_url.startswith('http'):
                full_js = js_url
            else:
                full_js = urljoin(self.host, js_url)
            try:
                js_text = self._fetch(full_js)
                if js_text:
                    for pat in patterns:
                        match = re.search(pat, js_text)
                        if match:
                            key = match.group(1).strip()
                            if len(key) >= 8:
                                self._crypt_key = key
                                self._log(f'从 JS 获取到 crypt_key: {key[:4]}***')
                                return True
            except:
                pass
        
        self._log('无法获取 crypt_key，尝试默认密钥')
        # 尝试一些常见默认密钥
        self._crypt_key = '1234567890123456'
        return True  # 继续尝试

    # ========== 【修复2】增强 AES 解密，支持多种模式 ==========
    def _aes_decrypt(self, encrypted_base64):
        """
        增强版 AES 解密，支持多种加密方式
        """
        if not self._crypt_key:
            if not self._init_crypt_key():
                self._log('无法获取 crypt_key')
                return None
        
        # 清理输入
        b64 = encrypted_base64.strip().replace('-', '+').replace('_', '/')
        missing_padding = 4 - len(b64) % 4
        if missing_padding != 4:
            b64 += '=' * missing_padding
        
        # 尝试多种解密方式
        methods = []
        
        key = self._crypt_key.encode('utf-8')
        
        # 方法1: AES-128-CBC, IV=key
        methods.append(('AES-128-CBC IV=key', key, key))
        
        # 方法2: AES-128-CBC, IV=前16字节0
        methods.append(('AES-128-CBC IV=zero', key, b'\x00' * 16))
        
        # 方法3: 如果 key 长度不是16，截断或填充到16
        if len(key) != 16:
            key16 = key[:16] if len(key) > 16 else key + b'\x00' * (16 - len(key))
            methods.append(('AES-128-CBC key16 IV=key16', key16, key16))
            methods.append(('AES-128-CBC key16 IV=zero', key16, b'\x00' * 16))
        
        # 方法4: AES-256-CBC
        if len(key) >= 32:
            key32 = key[:32]
            methods.append(('AES-256-CBC IV=key32', key32, key32))
        
        # 方法5: AES-128-ECB
        methods.append(('AES-128-ECB', key, None))
        
        for method_name, k, iv in methods:
            try:
                if iv is None:
                    cipher = AES.new(k, AES.MODE_ECB)
                else:
                    cipher = AES.new(k, AES.MODE_CBC, iv)
                
                encrypted_data = base64.b64decode(b64)
                decrypted = cipher.decrypt(encrypted_data)
                
                # 尝试去除填充
                try:
                    result = unpad(decrypted, AES.block_size).decode('utf-8')
                except:
                    # 可能是无填充，直接去除尾部空字节
                    result = decrypted.rstrip(b'\x00').decode('utf-8')
                
                if result and len(result) > 0:
                    self._log(f'解密成功 [{method_name}]: {result[:30]}...')
                    return result
            except Exception as e:
                continue
        
        self._log(f'所有解密方式均失败，密文: {encrypted_base64[:30]}...')
        return None

    # ========== 【修复3】增强标题提取，多重兜底 ==========
    def _extract_title(self, block, vid):
        """
        从 video-card 块中提取标题，多重策略
        """
        title = ''
        
        # 策略1: 尝试 data-decrypt 属性解密
        decrypt_match = re.search(r'<a[^>]*data-decrypt="([^"]+)"[^>]*>(.*?)</a>', block, re.S)
        if decrypt_match:
            enc = decrypt_match.group(1)
            decrypted = self._aes_decrypt(enc)
            if decrypted:
                title = decrypted.strip()
                self._log(f'解密标题成功: {title}')
                return title
            else:
                # 解密失败，取标签内文本
                inner = decrypt_match.group(2).strip()
                title = re.sub(r'<[^>]+>', '', inner).strip()
                if title:
                    self._log(f'解密失败，取标签文本: {title}')
                    return title
        
        # 策略2: 查找任何 a 标签内的文本（在 video-card 内）
        # 优先匹配包含 vodplay/voddetail 的链接
        a_matches = re.findall(r'<a[^>]*href="[^"]*vod(?:play|detail)[^"]*"[^>]*>(.*?)</a>', block, re.S)
        for a_text in a_matches:
            clean = re.sub(r'<[^>]+>', '', a_text).strip()
            if clean and clean not in ('播放', '立即播放', '详情', '更多'):
                title = clean
                self._log(f'从a标签提取标题: {title}')
                return title
        
        # 策略3: 查找 h3/h4/h5 等标题标签
        h_match = re.search(r'<h[3-6][^>]*>(.*?)</h[3-6]>', block, re.S)
        if h_match:
            title = re.sub(r'<[^>]+>', '', h_match.group(1)).strip()
            if title:
                self._log(f'从h标签提取标题: {title}')
                return title
        
        # 策略4: 查找 class 包含 title 的元素
        title_match = re.search(r'class="[^"]*title[^"]*"[^>]*>(.*?)</[^>]+>', block, re.S)
        if title_match:
            title = re.sub(r'<[^>]+>', '', title_match.group(1)).strip()
            if title:
                self._log(f'从title类提取: {title}')
                return title
        
        # 策略5: 查找 alt 属性
        alt_match = re.search(r'alt="([^"]+)"', block)
        if alt_match:
            title = alt_match.group(1).strip()
            if title:
                self._log(f'从alt提取: {title}')
                return title
        
        # 策略6: 使用 vid 作为兜底
        title = f'视频 {vid}'
        self._log(f'无法提取标题，使用vid: {title}')
        return title

    # ---------- 分类解析 ----------
    def _parse_categories(self, html):
        cats = []
        menu_match = re.search(r'<div[^>]+class="menu\s+clearfix"[^>]*>(.*?)</div>\s*</div>', html, re.S)
        menu_text = menu_match.group(1) if menu_match else html
        links = re.findall(r'<a\s+[^>]*href="([^"]*)"[^>]*>(.*?)</a>', menu_text, re.S)
        for href, text in links:
            m = re.search(r'/(vodtype|arttype)/(\d+)\.html', href)
            if not m:
                continue
            type_prefix, tid = m.groups()
            name = re.sub(r'<[^>]+>', '', text).strip()
            if not name or len(name) > 15:
                continue
            if name in ('首页', '搜索', '全部', '更多', '排行', '留言', '帮助', '返回首页', '发布页', '传送门'):
                continue
            if type_prefix == 'arttype':
                continue
            cats.append({
                'type_id': tid,
                'type_name': name,
                'type': 'vod' if type_prefix == 'vodtype' else 'art'
            })
        return self._dedup(cats)

    def _dedup(self, cats):
        seen = set()
        unique = []
        for c in cats:
            tid = c['type_id']
            if tid not in seen:
                seen.add(tid)
                unique.append(c)
        return unique

    def init(self, extend=''):
        self._log('正在初始化...')
        if hasattr(self, 'session'):
            try:
                self.session.close()
            except:
                pass
        self.session = requests.Session()
        if not self._init_crypt_key():
            self._log('警告：无法获取 crypt_key')
        html = self._fetch(self.host + '/')
        if html:
            cats = self._parse_categories(html)
            if cats:
                self._categories = cats
                self._log(f'分类获取成功: {len(cats)} 个')
                return
        self._categories = [
            {'type_id': '1', 'type_name': '国产传媒', 'type': 'vod'},
            {'type_id': '2', 'type_name': '国产剧情', 'type': 'vod'},
            {'type_id': '58', 'type_name': '网曝黑料', 'type': 'vod'},
            {'type_id': '3', 'type_name': '特色仓库', 'type': 'vod'},
            {'type_id': '69', 'type_name': '精品资源', 'type': 'vod'},
            {'type_id': '78', 'type_name': '热播片库', 'type': 'vod'},
        ]
        self._log('使用硬编码分类')

    # ========== 【修复4】重构视频列表解析，使用增强标题提取 ==========
    def _parse_video_list(self, html):
        items = []
        if not html:
            return items

        # 找到所有 video-card 的起始位置，用栈匹配完整卡片
        card_starts = [m.end() for m in re.finditer(r'<div[^>]*class="[^"]*video-card[^"]*"', html)]
        for start in card_starts:
            depth = 0
            i = start
            end = -1
            while i < len(html):
                next_open = html.find('<div', i)
                next_close = html.find('</div>', i)
                if next_open == -1: next_open = len(html) + 999
                if next_close == -1: next_close = len(html) + 999
                if next_open < next_close:
                    depth += 1
                    i = next_open + 4
                else:
                    depth -= 1
                    if depth == 0:
                        end = next_close + 6
                        break
                    i = next_close + 6
            if end == -1:
                continue
            block = html[start:end]

            # 过滤广告
            if 'list-ad' in block:
                continue

            # 提取 vid
            vid = ''
            link_match = re.search(r'href="(/vodplay/(\d+)-\d+-\d+\.html)"', block)
            if link_match:
                vid = link_match.group(2)
            else:
                link_match = re.search(r'href="(/voddetail/(\d+)\.html)"', block)
                if link_match:
                    vid = link_match.group(2)
            if not vid:
                continue

            # 提取图片
            img = ''
            img_match = re.search(r'<img[^>]+data-original="([^"]+)"', block)
            if not img_match:
                img_match = re.search(r'<img[^>]+src="([^"]+)"', block)
            if img_match:
                img = img_match.group(1)
            if img and not img.startswith('http'):
                img = urljoin(self.host, img)

            # ========== 【核心修复】使用增强标题提取 ==========
            title = self._extract_title(block, vid)

            items.append({
                'vod_id': vid,
                'vod_name': title,
                'vod_pic': img,
                'vod_remarks': ''
            })

        return items

    def homeContent(self, filter=False):
        try:
            if not self._categories:
                self.init()
            video_cats = [c for c in self._categories if c.get('type') == 'vod']
            html = self._fetch(self.host + '/')
            items = self._parse_video_list(html) if html else []
            return {'class': video_cats, 'list': items[:20]}
        except Exception as e:
            self._log(f'homeContent 异常: {e}')
            return {'class': [], 'list': []}

    def homeVideoContent(self):
        html = self._fetch(self.host + '/')
        items = self._parse_video_list(html) if html else []
        return {'list': items[:20]}

    def categoryContent(self, tid, pg, filter=False, extend=''):
        try:
            page = int(pg) if pg else 1
            for c in self._categories:
                if str(c['type_id']) == str(tid):
                    if c.get('type') != 'vod':
                        return {'list': [], 'page': page, 'pagecount': 1}
                    break
            url = f'{self.host}/vodtype/{tid}-{page}.html' if page > 1 else f'{self.host}/vodtype/{tid}.html'
            html = self._fetch(url)
            items = self._parse_video_list(html) if html else []
            total_pages = page
            if html:
                page_links = re.findall(r'/vodtype/{}[-_](\d+)\.html'.format(tid), html)
                if page_links:
                    total_pages = max(int(p) for p in page_links)
                else:
                    total_pages = page + 1
            return {'list': items, 'page': page, 'pagecount': max(total_pages, page)}
        except Exception as e:
            self._log(f'categoryContent 异常: {e}')
            return {'list': [], 'page': int(pg) if pg else 1, 'pagecount': 1}

    # ---------- 播放地址提取（同样使用硬解码） ----------
    def _extract_m3u8(self, html):
        urls = []
        if not html:
            return urls

        # 新式加密 JSON.parse(aesDecryptBase64(...))
        new_pattern = r'var\s+player_aaaa\s*=\s*JSON\.parse\(aesDecryptBase64\("([^"]+)"\)\)'
        match = re.search(new_pattern, html)
        if match:
            b64_data = match.group(1)
            decrypted = self._aes_decrypt(b64_data)      # 硬解码
            if decrypted:
                try:
                    data = json.loads(decrypted)
                    raw = data.get('url', '')
                    if raw:
                        raw = unquote(raw)
                        if raw.startswith('http'):
                            urls.append(raw)
                except Exception as e:
                    self._log(f'解析 player_aaaa JSON 失败: {e}')
        else:
            # 传统格式
            match = re.search(r'var\s+player_aaaa\s*=\s*({.*?});', html, re.S)
            if match:
                try:
                    data = json.loads(match.group(1))
                    raw = data.get('url', '')
                    if raw:
                        decoded = unquote(raw)
                        if decoded.startswith('http'):
                            urls.append(decoded)
                        elif re.match(r'^[A-Za-z0-9+\-_=]+$', raw):
                            decrypted = self._aes_decrypt(raw)
                            if decrypted and decrypted.startswith('http'):
                                urls.append(decrypted)
                except:
                    pass

        # 直接匹配 m3u8
        direct = re.findall(r'(https?://[^\s"\'<>]+\.m3u8[^\s"\'<>]*)', html)
        urls.extend(direct)

        # 脚本内加密 url
        if not urls:
            scripts = re.findall(r'<script[^>]*>(.*?)</script>', html, re.S)
            for scr in scripts:
                json_urls = re.findall(r'''["\']url["\']\s*:\s*["\']([^"\']+\.m3u8[^"\']*)["\']''', scr)
                urls.extend(json_urls)
                b64_urls = re.findall(r'''["\']url["\']\s*:\s*["\']([A-Za-z0-9+\-_=]{20,})["\']''', scr)
                for b64 in b64_urls:
                    decrypted = self._aes_decrypt(b64)
                    if decrypted and decrypted.startswith('http'):
                        urls.append(decrypted)

        # 去重
        seen = set()
        clean = []
        for u in urls:
            if u.startswith('http') and u not in seen:
                seen.add(u)
                clean.append(u)
        return clean

    def detailContent(self, ids):
        try:
            vid = str(ids[0] if isinstance(ids, list) else ids)
            html = self._fetch(f'{self.host}/voddetail/{vid}.html')
            if html:
                return self._video_detail(vid, html)
            return {'list': [{'vod_id': vid, 'vod_name': '未知影片', 'vod_play_from': '错误', 'vod_play_url': ''}]}
        except Exception as e:
            self._log(f'detailContent 异常: {e}')
            return {'list': [{'vod_id': vid, 'vod_name': '错误', 'vod_play_from': '错误', 'vod_play_url': ''}]}

    def _video_detail(self, vid, html):
        title = ''
        m = re.search(r'<h1[^>]*>(.*?)</h1>', html, re.S)
        if m:
            title = re.sub(r'<[^>]+>', '', m.group(1)).strip()
        if not title:
            m = re.search(r'<title>(.*?)</title>', html)
            if m:
                title = m.group(1).strip()
        cover = ''
        m = re.search(r'<img[^>]*data-original="([^"]*)"[^>]*>', html)
        if m:
            cover = m.group(1)
        if not cover:
            m = re.search(r'<meta[^>]+property="og:image"[^>]+content="([^"]+)"', html)
            if m:
                cover = m.group(1)
        if cover and not cover.startswith('http'):
            cover = urljoin(self.host, cover)

        buttons = re.findall(
            r'<div[^>]+class="item"[^>]*>\s*<a[^>]+href="(/vodplay/' + vid + r'[-_]\d+[-_]\d+\.html)"[^>]*>(.*?)</a>',
            html, re.S
        )
        if not buttons:
            buttons = re.findall(
                r'href="(/vodplay/' + vid + r'[^"]*)"[^>]*>(.*?)</a>',
                html, re.S
            )
        if not buttons:
            buttons = [(f'/vodplay/{vid}-1-1.html', '立即播放')]

        line_map = {}
        cache = {}
        for href, btn_name in buttons:
            btn_name = re.sub(r'<[^>]+>', '', btn_name).strip() or '播放'
            play_url = urljoin(self.host, href)
            if href not in cache:
                play_html = self._fetch(play_url)
                m3u8_list = self._extract_m3u8(play_html) if play_html else []
                cache[href] = m3u8_list
            else:
                m3u8_list = cache[href]

            if m3u8_list:
                for i, m3u8 in enumerate(m3u8_list):
                    name = btn_name if i == 0 else f'{btn_name}_{i+1}'
                    line_map.setdefault(btn_name, []).append((name, m3u8))
            else:
                line_map.setdefault(btn_name, []).append((btn_name, play_url))

        if not line_map:
            return {'list': [{'vod_id': vid, 'vod_name': title, 'vod_pic': cover,
                              'vod_play_from': '错误', 'vod_play_url': '未找到播放地址'}]}

        from_lines = []
        url_lines = []
        for line_name, episodes in line_map.items():
            from_lines.append(line_name)
            ep_str = '#'.join([f'{ep_name}${ep_url}' for ep_name, ep_url in episodes])
            url_lines.append(ep_str)

        vod_play_from = '#'.join(from_lines)
        vod_play_url = '$$$'.join(url_lines)

        return {'list': [{'vod_id': vid, 'vod_name': title, 'vod_pic': cover,
                          'vod_play_from': vod_play_from, 'vod_play_url': vod_play_url}]}

    def playerContent(self, flag, id, vipFlags=None):
        if id.startswith('http') and ('.m3u8' in id or '.mp4' in id or '.ts' in id):
            if '.m3u8' in id:
                proxy_url = self._proxy_m3u8_url(id, self.host)
                return {'parse': 0, 'url': proxy_url, 'header': {'Referer': self.host, 'User-Agent': 'Mozilla/5.0'}}
            else:
                return {'parse': 0, 'url': id, 'header': {'Referer': self.host, 'User-Agent': 'Mozilla/5.0'}}
        return {'parse': 1, 'url': id, 'header': {'Referer': self.host, 'User-Agent': 'Mozilla/5.0'}}

    # ---------- m3u8 相关 ----------
    def _proxy_m3u8_url(self, url, referer=''):
        try:
            base = self.getProxyUrl()
            if '?' not in base:
                base += '?do=py'
            return base + '&do=m3u8&url=' + quote(url, safe='') + '&referer=' + quote(referer or self.host, safe='')
        except:
            return url

    def _get_m3u8_content(self, url, referer):
        try:
            headers = self.session.headers.copy()
            headers['Referer'] = referer
            resp = requests.get(url, headers=headers, timeout=15)
            if resp.status_code == 200:
                resp.encoding = 'utf-8'
                return resp.text
        except Exception as e:
            self._log(f'下载 m3u8 失败: {e}')
        return None

    def _clean_m3u8(self, m3u8_text, m3u8_url='', referer='', skip_seconds=25):
        lines = m3u8_text.splitlines()
        cleaned = []
        skip_next = False
        for line in lines:
            line = line.strip()
            if line.startswith('#EXT-X-KEY'):
                continue
            if line.startswith('#EXTINF'):
                if skip_seconds > 0:
                    try:
                        dur = float(line.split(':')[1].split(',')[0])
                        if dur <= skip_seconds:
                            skip_next = True
                            continue
                    except:
                        pass
                skip_next = False
            elif skip_next and line and not line.startswith('#'):
                skip_next = False
                continue
            if line:
                cleaned.append(line)
        return '\n'.join(cleaned)

    def searchContent(self, key, quick, pg='1'):
        try:
            page = int(pg) if pg else 1
            url = f'{self.host}/vodsearch/-------------.html?wd={quote(key)}&page={page}'
            html = self._fetch(url)
            items = self._parse_video_list(html) if html else []
            return {'list': items, 'page': page, 'pagecount': page + 1}
        except Exception as e:
            self._log(f'searchContent 异常: {e}')
            return {'list': [], 'page': int(pg) if pg else 1, 'pagecount': 1}
