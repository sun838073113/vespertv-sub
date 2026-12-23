# -*- coding: utf-8 -*-
"""
TVBox 在线观看爬虫 - 适配 https://vip.aqdm749.com:20844
特性：
- 自动解密反转混淆 (crypt_html_js)
- 提取所有分类（不遗漏、不过滤）
- 支持列表、详情、播放、搜索
- 内置 AES-128-CBC 工具（备用）
- 兼容 TVBox 标准接口
"""
import sys
import re
import json
import base64
import html as html_mod
import requests
import urllib3
import time
import random
from urllib.parse import urljoin, quote, unquote

urllib3.disable_warnings()
sys.path.append('..')
from base.spider import Spider as BaseSpider

# ============= AES-128-CBC 工具（纯 Python，备用） =============
_sbox = bytes([
    0x63,0x7c,0x77,0x7b,0xf2,0x6b,0x6f,0xc5,0x30,0x01,0x67,0x2b,0xfe,0xd7,0xab,0x76,
    0xca,0x82,0xc9,0x7d,0xfa,0x59,0x47,0xf0,0xad,0xd4,0xa2,0xaf,0x9c,0xa4,0x72,0xc0,
    0xb7,0xfd,0x93,0x26,0x36,0x3f,0xf7,0xcc,0x34,0xa5,0xe5,0xf1,0x71,0xd8,0x31,0x15,
    0x04,0xc7,0x23,0xc3,0x18,0x96,0x05,0x9a,0x07,0x12,0x80,0xe2,0xeb,0x27,0xb2,0x75,
    0x09,0x83,0x2c,0x1a,0x1b,0x6e,0x5a,0xa0,0x52,0x3b,0xd6,0xb3,0x29,0xe3,0x2f,0x84,
    0x53,0xd1,0x00,0xed,0x20,0xfc,0xb1,0x5b,0x6a,0xcb,0xbe,0x39,0x4a,0x4c,0x58,0xcf,
    0xd0,0xef,0xaa,0xfb,0x43,0x4d,0x33,0x85,0x45,0xf9,0x02,0x7f,0x50,0x3c,0x9f,0xa8,
    0x51,0xa3,0x40,0x8f,0x92,0x9d,0x38,0xf5,0xbc,0xb6,0xda,0x21,0x10,0xff,0xf3,0xd2,
    0xcd,0x0c,0x13,0xec,0x5f,0x97,0x44,0x17,0xc4,0xa7,0x7e,0x3d,0x64,0x5d,0x19,0x73,
    0x60,0x81,0x4f,0xdc,0x22,0x2a,0x90,0x88,0x46,0xee,0xb8,0x14,0xde,0x5e,0x0b,0xdb,
    0xe0,0x32,0x3a,0x0a,0x49,0x06,0x24,0x5c,0xc2,0xd3,0xac,0x62,0x91,0x95,0xe4,0x79,
    0xe7,0xc8,0x37,0x6d,0x8d,0xd5,0x4e,0xa9,0x6c,0x56,0xf4,0xea,0x65,0x7a,0xae,0x08,
    0xba,0x78,0x25,0x2e,0x1c,0xa6,0xb4,0xc6,0xe8,0xdd,0x74,0x1f,0x4b,0xbd,0x8b,0x8a,
    0x70,0x3e,0xb5,0x66,0x48,0x03,0xf6,0x0e,0x61,0x35,0x57,0xb9,0x86,0xc1,0x1d,0x9e,
    0xe1,0xf8,0x98,0x11,0x69,0xd9,0x8e,0x94,0x9b,0x1e,0x87,0xe9,0xce,0x55,0x28,0xdf,
    0x8c,0xa1,0x89,0x0d,0xbf,0xe6,0x42,0x68,0x41,0x99,0x2d,0x0f,0xb0,0x54,0xbb,0x16])
_inv_sbox = bytes([
    0x52,0x09,0x6a,0xd5,0x30,0x36,0xa5,0x38,0xbf,0x40,0xa3,0x9e,0x81,0xf3,0xd7,0xfb,
    0x7c,0xe3,0x39,0x82,0x9b,0x2f,0xff,0x87,0x34,0x8e,0x43,0x44,0xc4,0xde,0xe9,0xcb,
    0x54,0x7b,0x94,0x32,0xa6,0xc2,0x23,0x3d,0xee,0x4c,0x95,0x0b,0x42,0xfa,0xc3,0x4e,
    0x08,0x2e,0xa1,0x66,0x28,0xd9,0x24,0xb2,0x76,0x5b,0xa2,0x49,0x6d,0x8b,0xd1,0x25,
    0x72,0xf8,0xf6,0x64,0x86,0x68,0x98,0x16,0xd4,0xa4,0x5c,0xcc,0x5d,0x65,0xb6,0x92,
    0x6c,0x70,0x48,0x50,0xfd,0xed,0xb9,0xda,0x5e,0x15,0x46,0x57,0xa7,0x8d,0x9d,0x84,
    0x90,0xd8,0xab,0x00,0x8c,0xbc,0xd3,0x0a,0xf7,0xe4,0x58,0x05,0xb8,0xb3,0x45,0x06,
    0xd0,0x2c,0x1e,0x8f,0xca,0x3f,0x0f,0x02,0xc1,0xaf,0xbd,0x03,0x01,0x13,0x8a,0x6b,
    0x3a,0x91,0x11,0x41,0x4f,0x67,0xdc,0xea,0x97,0xf2,0xcf,0xce,0xf0,0xb4,0xe6,0x73,
    0x96,0xac,0x74,0x22,0xe7,0xad,0x35,0x85,0xe2,0xf9,0x37,0xe8,0x1c,0x75,0xdf,0x6e,
    0x47,0xf1,0x1a,0x71,0x1d,0x29,0xc5,0x89,0x6f,0xb7,0x62,0x0e,0xaa,0x18,0xbe,0x1b,
    0xfc,0x56,0x3e,0x4b,0xc6,0xd2,0x79,0x20,0x9a,0xdb,0xc0,0xfe,0x78,0xcd,0x5a,0xf4,
    0x1f,0xdd,0xa8,0x33,0x88,0x07,0xc7,0x31,0xb1,0x12,0x10,0x59,0x27,0x80,0xec,0x5f,
    0x60,0x51,0x7f,0xa9,0x19,0xb5,0x4a,0x0d,0x2d,0xe5,0x7a,0x9f,0x93,0xc9,0x9c,0xef,
    0xa0,0xe0,0x3b,0x4d,0xae,0x2a,0xf5,0xb0,0xc8,0xeb,0xbb,0x3c,0x83,0x53,0x99,0x61,
    0x17,0x2b,0x04,0x7e,0xba,0x77,0xd6,0x26,0xe1,0x69,0x14,0x63,0x55,0x21,0x0c,0x7d])
_rcon = [0x01,0x02,0x04,0x08,0x10,0x20,0x40,0x80,0x1b,0x36]

def _xtime(a):
    return ((a << 1) ^ 0x1b) & 0xff if a & 0x80 else (a << 1) & 0xff

def _gf_mul(a, b):
    r = 0
    for _ in range(8):
        if b & 1:
            r ^= a
        a = _xtime(a)
        b >>= 1
    return r

_mul_e = bytes(_gf_mul(0x0e, i) for i in range(256))
_mul_b = bytes(_gf_mul(0x0b, i) for i in range(256))
_mul_d = bytes(_gf_mul(0x0d, i) for i in range(256))
_mul_9 = bytes(_gf_mul(0x09, i) for i in range(256))
_key_schedules = {}

def _key_schedule(key):
    k = bytes(key)
    if k in _key_schedules:
        return _key_schedules[k]
    w = []
    for i in range(4):
        w.append([key[4*i], key[4*i+1], key[4*i+2], key[4*i+3]])
    for i in range(4, 44):
        temp = w[i-1][:]
        if i % 4 == 0:
            temp = temp[1:] + temp[:1]
            temp = [_sbox[b] for b in temp]
            temp[0] ^= _rcon[i//4 - 1]
        w.append([w[i-4][j] ^ temp[j] for j in range(4)])
    _key_schedules[k] = w
    return w

def _dec_block(block, w):
    s0,s1,s2,s3,s4,s5,s6,s7,s8,s9,s10,s11,s12,s13,s14,s15 = block
    s0 ^= w[40][0]; s1 ^= w[40][1]; s2 ^= w[40][2]; s3 ^= w[40][3]
    s4 ^= w[41][0]; s5 ^= w[41][1]; s6 ^= w[41][2]; s7 ^= w[41][3]
    s8 ^= w[42][0]; s9 ^= w[42][1]; s10^= w[42][2]; s11^= w[42][3]
    s12^= w[43][0]; s13^= w[43][1]; s14^= w[43][2]; s15^= w[43][3]
    box = _inv_sbox
    for rnd in range(9, 0, -1):
        t0=box[s0]; t1=box[s13]; t2=box[s10]; t3=box[s7]
        t4=box[s4]; t5=box[s1]; t6=box[s14]; t7=box[s11]
        t8=box[s8]; t9=box[s5]; t10=box[s2]; t11=box[s15]
        t12=box[s12]; t13=box[s9]; t14=box[s6]; t15=box[s3]
        rk=w[rnd*4]; t0^=rk[0]; t1^=rk[1]; t2^=rk[2]; t3^=rk[3]
        rk=w[rnd*4+1]; t4^=rk[0]; t5^=rk[1]; t6^=rk[2]; t7^=rk[3]
        rk=w[rnd*4+2]; t8^=rk[0]; t9^=rk[1]; t10^=rk[2]; t11^=rk[3]
        rk=w[rnd*4+3]; t12^=rk[0]; t13^=rk[1]; t14^=rk[2]; t15^=rk[3]
        s0 =_mul_e[t0]^_mul_b[t1]^_mul_d[t2]^_mul_9[t3]
        s1 =_mul_9[t0]^_mul_e[t1]^_mul_b[t2]^_mul_d[t3]
        s2 =_mul_d[t0]^_mul_9[t1]^_mul_e[t2]^_mul_b[t3]
        s3 =_mul_b[t0]^_mul_d[t1]^_mul_9[t2]^_mul_e[t3]
        s4 =_mul_e[t4]^_mul_b[t5]^_mul_d[t6]^_mul_9[t7]
        s5 =_mul_9[t4]^_mul_e[t5]^_mul_b[t6]^_mul_d[t7]
        s6 =_mul_d[t4]^_mul_9[t5]^_mul_e[t6]^_mul_b[t7]
        s7 =_mul_b[t4]^_mul_d[t5]^_mul_9[t6]^_mul_e[t7]
        s8 =_mul_e[t8]^_mul_b[t9]^_mul_d[t10]^_mul_9[t11]
        s9 =_mul_9[t8]^_mul_e[t9]^_mul_b[t10]^_mul_d[t11]
        s10=_mul_d[t8]^_mul_9[t9]^_mul_e[t10]^_mul_b[t11]
        s11=_mul_b[t8]^_mul_d[t9]^_mul_9[t10]^_mul_e[t11]
        s12=_mul_e[t12]^_mul_b[t13]^_mul_d[t14]^_mul_9[t15]
        s13=_mul_9[t12]^_mul_e[t13]^_mul_b[t14]^_mul_d[t15]
        s14=_mul_d[t12]^_mul_9[t13]^_mul_e[t14]^_mul_b[t15]
        s15=_mul_b[t12]^_mul_d[t13]^_mul_9[t14]^_mul_e[t15]
    t0=box[s0]; t1=box[s13]; t2=box[s10]; t3=box[s7]
    t4=box[s4]; t5=box[s1]; t6=box[s14]; t7=box[s11]
    t8=box[s8]; t9=box[s5]; t10=box[s2]; t11=box[s15]
    t12=box[s12]; t13=box[s9]; t14=box[s6]; t15=box[s3]
    rk=w[0]; t0^=rk[0]; t1^=rk[1]; t2^=rk[2]; t3^=rk[3]
    rk=w[1]; t4^=rk[0]; t5^=rk[1]; t6^=rk[2]; t7^=rk[3]
    rk=w[2]; t8^=rk[0]; t9^=rk[1]; t10^=rk[2]; t11^=rk[3]
    rk=w[3]; t12^=rk[0]; t13^=rk[1]; t14^=rk[2]; t15^=rk[3]
    return bytes([t0,t1,t2,t3,t4,t5,t6,t7,t8,t9,t10,t11,t12,t13,t14,t15])

def aes_cbc_decrypt(data, key, iv):
    """AES-128-CBC 解密（备用）"""
    if not data or len(data) % 16:
        return data
    n = len(data) // 16
    w = _key_schedule(key)
    out = bytearray(len(data))
    prev = iv
    for i in range(n):
        block = data[i*16:(i+1)*16]
        dec = _dec_block(block, w)
        for j in range(16):
            out[i*16+j] = dec[j] ^ prev[j]
        prev = block
    pad = out[-1]
    if 1 <= pad <= 16:
        return bytes(out[:-pad])
    return bytes(out)

# ============= 主爬虫类 =============
class Spider(BaseSpider):
    session = requests.Session()
    base_url = 'https://vip.aqdm749.com:20844'
    sitemap_url = '/videos/sitemap.html'   # 首页入口（加密）
    _cached_categories = []
    _debug = True

    def _log(self, msg):
        if self._debug:
            print(f'[aqdm] {msg}')

    def getName(self):
        return 'aqdm'

    def isVideoFormat(self, url):
        if not url:
            return False
        return '.m3u8' in url or '.mp4' in url or '.ts' in url or url.startswith('magnet:')

    def manualVideoCheck(self):
        return False

    def destroy(self):
        pass

    def localProxy(self, param):
        if not param or not param.startswith('http'):
            return [500, 'text/plain', 'invalid url']
        try:
            r = self.session.get(param, headers={
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
                'Referer': self.base_url + '/',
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
        html = self._fetch(self.base_url + self.sitemap_url)
        if html:
            self._load_categories(html)
        else:
            self._log('❌ 无法获取首页，请检查站点可用性')

    def _get_headers(self, referer=None):
        h = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
        }
        h['Referer'] = referer if referer else self.base_url + '/'
        return h

    # ---------- 解密反转混淆 ----------
    def _decrypt_reverse_obfuscation(self, raw_html):
        match = re.search(r"var\s+html\s*=\s*'([^']*)'", raw_html)
        if not match:
            return raw_html
        encoded = match.group(1)
        reversed_str = encoded[::-1]
        try:
            decoded = unquote(reversed_str)
            return decoded
        except Exception as e:
            self._log(f'反转解密失败: {e}')
            return raw_html

    @staticmethod
    def _decode_b64(encoded_str):
        """模拟网站的 d() 函数：base64 + urldecode"""
        try:
            padding = 4 - len(encoded_str) % 4
            if padding != 4:
                encoded_str += '=' * padding
            raw = base64.b64decode(encoded_str)
            try:
                return unquote(raw.decode('utf-8'))
            except:
                return raw.decode('utf-8')
        except:
            return encoded_str

    def _fetch(self, url, referer=None, retries=3):
        for attempt in range(retries):
            try:
                if attempt > 0:
                    time.sleep(random.uniform(0.5, 1.5))
                r = self.session.get(url, headers=self._get_headers(referer), timeout=30, verify=False)
                r.encoding = 'utf-8'
                if r.status_code != 200:
                    if r.status_code in [403, 429, 503]:
                        self._log(f'被拦截 [{r.status_code}]，重试 {attempt+1}')
                        continue
                    else:
                        self._log(f'请求失败 [{r.status_code}] {url}')
                        return ''
                raw = r.text
                # 检测反转混淆
                if 'crypt_html_js' in raw and "var html = '" in raw:
                    self._log('🔓 检测到反转混淆，正在解密...')
                    raw = self._decrypt_reverse_obfuscation(raw)
                    # 保存解密后内容到文件（调试用）
                    # with open('/sdcard/decoded.html', 'w', encoding='utf-8') as f:
                    #     f.write(raw)
                    self._log(f'✅ 解密完成，长度 {len(raw)} 字符')
                return raw
            except requests.exceptions.Timeout:
                self._log(f'超时重试 {attempt+1}')
            except Exception as e:
                self._log(f'异常 {e} 重试 {attempt+1}')
        return ''

    def _full_decode(self, text):
        """清理页面中 document.write(d('...')) 等混淆"""
        if not text:
            return ''
        # 处理 document.write(d('...'))
        for _ in range(30):
            m = re.search(r"document\.write\(d\('([^']+)'\)\)", text)
            if not m:
                break
            decoded = self._decode_b64(m.group(1))
            text = text.replace(m.group(0), decoded)
        # 处理可能残留的base64（但较少）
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
        # 移除标签、转义
        text = re.sub(r'<[^>]+>', '', text)
        text = html_mod.unescape(text)
        text = text.strip(';； \t\n\r')
        text = re.sub(r'\s+', ' ', text)
        return text.strip()

    # ---------- 🔥 增强版分类加载（万能提取） ----------
    def _load_categories(self, html):
        if not html:
            self._log('⚠️ HTML为空，无法加载分类')
            return

        cats = []
        seen = set()

        # 方法1：直接查找所有包含 /list/数字-数字.html 的 <a> 标签
        # 使用更宽松的匹配，提取 href 和 标签内所有文本（包括 script）
        for m in re.finditer(r'<a\s+[^>]*href="([^"]*\/list\/\d+-\d+\.html)"[^>]*>(.*?)</a>', html, re.S):
            href = m.group(1)
            raw_text = m.group(2).strip()
            name = ''
            # 检查是否有 script 包裹的 d('...')
            sm = re.search(r"document\.write\(d\('([^']+)'\)\)", raw_text)
            if sm:
                name = self._full_decode(f"document.write(d('{sm.group(1)}'))")
            else:
                # 直接清理标签，获取纯文本
                name = re.sub(r'<[^>]+>', '', raw_text).strip()
                name = self._full_decode(name)  # 再解码可能的base64

            if not name:
                # 如果文本为空，尝试从 href 中提取（如 /list/1-1.html -> 1）
                tid = href.split('/')[-1].split('-')[0]
                name = f'分类{tid}'
                self._log(f'⚠️ 无法提取名称，使用默认: {name}')

            # 提取分类ID
            tid_match = re.search(r'/list/(\d+)-\d+\.html', href)
            if not tid_match:
                continue
            tid = tid_match.group(1)

            # 去重
            if name in seen:
                continue
            seen.add(name)
            cats.append({'type_id': tid, 'type_name': name})

        # 方法2：如果方法1没抓到，尝试直接提取所有 /list/ 链接并生成名称
        if not cats:
            self._log('⚠️ 常规匹配未找到分类，尝试备用方案：提取所有 /list/ 链接并生成名称')
            for href in set(re.findall(r'href="([^"]*\/list\/\d+-\d+\.html)"', html)):
                tid = href.split('/')[-1].split('-')[0]
                if tid in seen:
                    continue
                seen.add(tid)
                cats.append({'type_id': tid, 'type_name': f'分类{tid}'})

        # 排序（按ID数字）
        cats.sort(key=lambda x: int(x['type_id']) if x['type_id'].isdigit() else 0)

        self._cached_categories = cats
        self._log(f'✅ 成功加载分类: {len(cats)} 个')
        if cats:
            self._log(f'📋 前5个分类: {[c["type_name"] for c in cats[:5]]}')
        else:
            self._log('❌ 未能提取任何分类，请检查解密后的HTML结构')

    # ---------- 列表解析（通用） ----------
    def _extract_cards(self, html):
        """尝试多种可能的卡片容器"""
        cards = []
        # 尝试 class="thumbnail group" (91风格)
        pos = 0
        while True:
            start = html.find('<div class="thumbnail group">', pos)
            if start == -1:
                break
            level, i = 0, start
            while i < len(html):
                ts = html.find('<', i)
                if ts == -1:
                    break
                te = html.find('>', ts)
                if te == -1:
                    break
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
        # 如果未找到，尝试 .item 或 .video-item
        if not cards:
            items = re.findall(r'<div class="item">(.*?)</div>', html, re.S)
            cards = items
        if not cards:
            # 更通用的：查找包含 /video/ 数字链接的 li
            for li in re.findall(r'<li>(.*?)</li>', html, re.S):
                if '/video/' in li:
                    cards.append(li)
        return cards

    def _parse_card_block(self, card_html):
        entries = []
        # 查找所有 a 标签，提取 href
        for a_m in re.finditer(r'<a\s[^>]*href="([^"]+)"', card_html):
            href = a_m.group(1)
            if not ('/video/' in href or '/torrent/' in href or href.startswith('magnet:')):
                continue
            pic = ''
            img_m = re.search(r'<img[^>]+(?:data-original|src)="([^"]+)"', card_html)
            if img_m:
                pic = img_m.group(1)
            title = ''
            # 尝试从 <script>document.write(d('...'))</script> 获取
            sm = re.search(r"<script[^>]*>document\.write\(d\('([^']+)'\)\);</script>", card_html)
            if sm:
                title = self._full_decode(f"document.write(d('{sm.group(1)}'))")
            if not title:
                # 从 img 的 alt 属性
                alt_m = re.search(r'<img[^>]+alt="([^"]+)"', card_html)
                if alt_m:
                    title = self._full_decode(alt_m.group(1))
            if not title:
                # 从 a 标签的文本（或 title 属性）
                text_m = re.search(r'<a[^>]*>(.*?)</a>', card_html, re.S)
                if text_m:
                    title = self._full_decode(text_m.group(1))
            if not title:
                # 从 title 属性
                title_attr = re.search(r'<a[^>]+title="([^"]+)"', card_html)
                if title_attr:
                    title = self._full_decode(title_attr.group(1))
            if not title:
                title = href.split('/')[-1].replace('.html', '')
            vid = href.split('/')[-1].replace('.html', '') if not href.startswith('magnet:') else href
            entries.append({
                'vod_id': vid,
                'vod_name': title,
                'vod_pic': pic,
                'vod_remarks': 'BT' if '/torrent/' in href or href.startswith('magnet:') else ''
            })
        return entries

    def _parse_list(self, html):
        items = []
        seen_ids = set()
        cards = self._extract_cards(html)
        for card in cards:
            for entry in self._parse_card_block(card):
                vid = entry.get('vod_id', '')
                if vid and vid not in seen_ids:
                    seen_ids.add(vid)
                    items.append(entry)
        return items

    def _get_list(self, tid, page):
        url = f'{self.base_url}/list/{tid}-{page}.html'
        html = self._fetch(url, referer=f'{self.base_url}/list/{tid}-1.html')
        return self._parse_list(html) if html else []

    # ---------- TVBox 接口 ----------
    def homeContent(self, filter):
        try:
            if not self._cached_categories:
                html = self._fetch(self.base_url + self.sitemap_url)
                if html:
                    self._load_categories(html)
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
                html = self._fetch(f'{self.base_url}/list/{tid}-1.html')
                if html:
                    pages = re.findall(r'/list/\d+-(\d+)\.html', html)
                    if pages:
                        total_page = max(int(p) for p in pages)
            return {'list': items, 'page': page, 'pagecount': total_page}
        except Exception as e:
            self._log(f'categoryContent error: {e}')
            return {'list': [], 'page': int(pg) if pg else 1, 'pagecount': 1}

    # ---------- 详情 ----------
    def _extract_vod_content(self, html):
        content = ''
        m = re.search(r'<meta[^>]+name="description"[^>]+content="([^"]+)"', html, re.I)
        if m:
            content = m.group(1)
        if not content:
            m = re.search(r'<meta[^>]+property="og:description"[^>]+content="([^"]+)"', html, re.I)
            if m:
                content = m.group(1)
        if not content:
            m = re.search(r'<div[^>]*class="[^"]*content[^"]*"[^>]*>(.*?)</div>', html, re.S)
            if m:
                content = m.group(1)
        return self._full_decode(content) if content else ''

    def _extract_cover(self, html):
        for pat in [
            r'<meta[^>]+property="og:image"[^>]+content="([^"]+)"',
            r'<img[^>]+class="[^"]*thumb[^"]*"[^>]+src="([^"]+)"',
            r'<video[^>]+poster="([^"]+)"',
            r'data-poster="([^"]+)"',
        ]:
            m = re.search(pat, html, re.I)
            if m:
                return m.group(1)
        m = re.search(r'<img[^>]+src="([^"]+)"', html)
        if m and not any(x in m.group(1) for x in ['logo', 'icon', 'ad', 'gg']):
            return m.group(1)
        return ''

    def _extract_magnets(self, html):
        magnets = set()
        for m in re.finditer(r'magnet:\?xt=urn:btih:[A-Za-z0-9]+[^\s"\'<>]*', html):
            magnets.add(m.group(0))
        return list(magnets)

    def _fetch_detail(self, vid):
        if vid.startswith('magnet:'):
            return {'vod_play_url': f'BT${vid}', 'vod_content': 'Magnet'}
        urls = [
            f'{self.base_url}/video/{vid}.html',
            f'{self.base_url}/torrent/{vid}.html',
            f'{self.base_url}/v/{vid}.html',
            f'{self.base_url}/movie/{vid}.html',
            f'{self.base_url}/play/{vid}.html',
        ]
        for url in urls:
            html = self._fetch(url, referer=self.base_url)
            if html and len(html) > 500:
                result = self._parse_detail(html, vid, url)
                if result and result.get('vod_play_url'):
                    return result
        return None

    def _parse_detail(self, html, vid, base_url):
        title = ''
        m = re.search(r'<h1[^>]*>(.*?)</h1>', html, re.S)
        if m:
            title = self._full_decode(m.group(1))
        if not title:
            m = re.search(r'<title>([^<]+)</title>', html)
            if m:
                title = self._full_decode(m.group(1))
        cover = self._extract_cover(html)
        play_urls = []
        seen_urls = set()
        def _add(label, u):
            if not u or u in seen_urls:
                return
            seen_urls.add(u)
            play_urls.append(f'{label}${u}')
        for mag in self._extract_magnets(html):
            _add('BT', mag)
        for obj in re.findall(r'player_\w+\s*=\s*(\{.*?\});', html, re.S):
            try:
                data = json.loads(obj)
                for k in ('url', 'file', 'src', 'video'):
                    if k in data and data[k]:
                        _add('Player', data[k])
            except:
                pass
        for src in set(re.findall(r'<iframe[^>]+(?:src|data-src)=["\']([^"\']+)["\']', html)):
            if any(k in src for k in ['play.php', 'm3u8', 'mp4', 'embed', 'player']):
                _add('Iframe', src if src.startswith('http') else urljoin(base_url, src))
        for media in set(re.findall(r'https?://[^\s"\'<>]+\.(?:m3u8|mp4|flv|mkv|ts)(?:\?[^\s"\'<>]*)?', html)):
            _add('直链', media)
        for media in set(re.findall(r'<(?:video|source)[^>]+src=["\']([^"\']+)["\']', html)):
            if any(ext in media for ext in ['.m3u8', '.mp4', '.flv', '.ts']):
                _add('HTML5', media if media.startswith('http') else urljoin(base_url, media))
        if not play_urls:
            self._log(f'无播放链接: {vid}')
            return None
        sources = [p.split('$', 1)[0] for p in play_urls]
        urls = [p.split('$', 1)[1] for p in play_urls]
        return {
            'vod_id': vid,
            'vod_name': title or vid,
            'vod_pic': cover,
            'vod_play_from': '$$$'.join(sources),
            'vod_play_url': '#'.join(urls),
            'vod_content': self._extract_vod_content(html)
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
            return {'parse': 0, 'url': id, 'header': {'Referer': self.base_url, 'User-Agent': 'Mozilla/5.0'}}
        except Exception as e:
            self._log(f'playerContent error: {e}')
            return {'parse': 0, 'url': '', 'header': {}}

    def searchContent(self, key, quick, pg='1'):
        try:
            page = int(pg) if pg else 1
            url = f'{self.base_url}/search.php?content={quote(key)}&type=1&page={page}'
            html = self._fetch(url, referer=self.base_url)
            items = self._parse_list(html) if html else []
            if not items:
                url = f'{self.base_url}/search.php?content={quote(key)}&type=2&page={page}'
                html = self._fetch(url, referer=self.base_url)
                items = self._parse_list(html) if html else []
            return {'list': items, 'page': page, 'pagecount': page + 1}
        except Exception as e:
            self._log(f'searchContent error: {e}')
            return {'list': [], 'page': int(pg) if pg else 1, 'pagecount': 1}