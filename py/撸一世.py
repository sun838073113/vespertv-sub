"""
@header({
  searchable: 1,
  filterable: 0,
  quickSearch: 1,
  title: '撸一天',
  lang: 'hipy',
})
"""

import re
import json
import base64
import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin, unquote

# ---------- 兼容不同环境的基类导入 ----------
try:
    from base.spider import Spider as BaseSpider
except ImportError:
    class BaseSpider:
        def fetch(self, url, headers=None, timeout=10):
            try:
                res = requests.get(url, headers=headers, timeout=timeout, allow_redirects=True)
                res.encoding = 'utf-8'
                return res
            except Exception as e:
                print(f"fetch error: {e}")
                return None


class Spider(BaseSpider):
    def getName(self):
        return "撸一天"

    def init(self, extend=""):
        self.host = "https://luyitian.com"
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
            'Connection': 'keep-alive',
        })

    # ---------- 框架要求的方法 ----------
    def homeVideoContent(self):
        return {"list": []}

    def localProxy(self, params):
        return [200, "video/MP2T", ""]

    def isVideoFormat(self, url):
        return False

    def manualVideoCheck(self):
        return False

    def fetch(self, url, headers=None, timeout=8):
        """带 Session 的请求，统一编码处理"""
        try:
            req_headers = headers or self.session.headers
            res = self.session.get(url, headers=req_headers, timeout=timeout, allow_redirects=True)
            res.encoding = 'utf-8'
            return res
        except Exception as e:
            print(f"fetch error: {e}")
            return None

    # ---------- 首页分类（完整 34 类 + 常用快捷入口） ----------
    def homeContent(self, filter):
        classes = [
            # 快捷入口（注意：网站需存在对应路径，若无数据将返回空列表）
            {"type_name": "最近更新", "type_id": "new"},
            {"type_name": "热门影片", "type_id": "hot"},
            {"type_name": "影片专题", "type_id": "topic"},
            # 以下是严格按照网站菜单的 34 个分类
            {"type_name": "国产精品", "type_id": "26"},
            {"type_name": "中文字幕", "type_id": "28"},
            {"type_name": "日本有码", "type_id": "11"},
            {"type_name": "日本无码", "type_id": "12"},
            {"type_name": "国产剧情", "type_id": "27"},
            {"type_name": "国产自拍", "type_id": "29"},
            {"type_name": "欧美精品", "type_id": "31"},
            {"type_name": "动漫视频", "type_id": "4"},
            {"type_name": "三级伦理", "type_id": "10"},
            {"type_name": "网友自拍", "type_id": "2"},
            {"type_name": "成人动漫", "type_id": "24"},
            {"type_name": "丝袜足交", "type_id": "23"},
            {"type_name": "乱伦熟女", "type_id": "21"},
            {"type_name": "制服诱惑", "type_id": "22"},
            {"type_name": "强奸乱伦", "type_id": "25"},
            {"type_name": "日本中字", "type_id": "51"},
            {"type_name": "欧美中字", "type_id": "52"},
            {"type_name": "网红明星", "type_id": "91"},
            {"type_name": "麻豆传媒", "type_id": "92"},
            {"type_name": "天美传媒", "type_id": "93"},
            {"type_name": "果冻传媒", "type_id": "94"},
            {"type_name": "星空无限", "type_id": "95"},
            {"type_name": "精东影业", "type_id": "96"},
            {"type_name": "蜜桃影像", "type_id": "97"},
            {"type_name": "九一视频", "type_id": "98"},
            {"type_name": "糖心视频", "type_id": "99"},
            {"type_name": "皇家华人", "type_id": "100"},
            {"type_name": "传媒汇总", "type_id": "101"},
            {"type_name": "偷拍自拍", "type_id": "102"},
            {"type_name": "推特网红", "type_id": "103"},
            {"type_name": "经典老片", "type_id": "81"},
            {"type_name": "国模私拍", "type_id": "85"},
            {"type_name": "国产主播", "type_id": "35"},
            {"type_name": "国产SM", "type_id": "105"},
        ]
        return {"class": classes}   # 不返回 filters，避免 key 不匹配导致筛选失效

    # ---------- 分类列表 ----------
    def categoryContent(self, tid, pg, filter, extend):
        result = {"list": [], "page": int(pg), "pagecount": 1, "limit": 20, "total": 0}

        # 特殊分类（快捷入口）
        if tid == "new":
            url = f"{self.host}/label/new/"
        elif tid == "hot":
            url = f"{self.host}/label/hot/"
        elif tid == "topic":
            url = f"{self.host}/topic/"
        else:
            # 普通分类，兼容不同分页后缀
            url = f"{self.host}/vodtype/{tid}-{pg}/"

        res = self.fetch(url, headers={'Referer': self.host})
        if not res:
            # 尝试不带分页的备用 URL
            if tid not in ("new", "hot", "topic"):
                res = self.fetch(f"{self.host}/vodtype/{tid}/", headers={'Referer': self.host})
            if not res:
                return result

        soup = BeautifulSoup(res.text, 'html.parser')

        # 解析视频列表
        items = (soup.select('.video-film-list .video-item') or
                 soup.select('.video-item'))
        result["list"] = self._parse_video_list(items)

        # 提取总页数
        last_page = soup.select_one('.pagination a:nth-last-child(2)')
        if last_page and last_page.get('href'):
            m = re.search(r'-(\d+)/', last_page['href'])
            if m:
                result["pagecount"] = int(m.group(1))

        return result

    # ---------- 视频详情（多线路、多集） ----------
    def detailContent(self, ids):
        tid = ids[0]
        url = f"{self.host}/voddetail/{tid}/"
        result = {"list": []}
        res = self.fetch(url, headers={'Referer': self.host})
        if not res:
            return result

        soup = BeautifulSoup(res.text, 'html.parser')

        # 基础信息
        name_tag = soup.select_one('.video-info-header h1') or soup.select_one('h1')
        pic_tag = soup.select_one('.video-pic img') or soup.select_one('img')
        type_tag = soup.select_one('.video-info-main .tag-link')
        desc_tag = soup.select_one('.video-info-content') or soup.select_one('.content')

        vod = {
            "vod_id": tid,
            "vod_name": name_tag.text.strip() if name_tag else "",
            "vod_pic": (pic_tag.get('data-src') or pic_tag.get('src')) if pic_tag else "",
            "type_name": type_tag.text.strip() if type_tag else "",
            "vod_content": desc_tag.text.strip() if desc_tag else "",
        }

        # 播放线路
        play_from = []
        play_url = []
        tabs = soup.select('.play-list-content') or soup.select('.playlist')
        if not tabs:
            # 兜底：整个页面当作一个线路
            tabs = [soup]

        for i, tab in enumerate(tabs):
            links = tab.select('a')
            urls = []
            for a in links:
                href = a.get('href', '')
                if href:
                    urls.append(f"{a.text.strip()}${href}")
            if urls:
                play_from.append(f"线路{i+1}")
                play_url.append("#".join(urls))

        if not play_from:   # 若未解析到任何线路，构造一个默认线路
            play_from = ["线路1"]
            play_url = [f"播放${tid}-1-1"]

        vod["vod_play_from"] = "$$$".join(play_from)
        vod["vod_play_url"] = "$$$".join(play_url)
        result["list"].append(vod)
        return result

    # ---------- 搜索 ----------
    def searchContent(self, key, quick, pg=1):
        url = f"{self.host}/vodsearch/{key}----------{pg}---/"
        res = self.fetch(url, headers={'Referer': self.host})
        if not res:
            return {"list": []}

        soup = BeautifulSoup(res.text, 'html.parser')
        items = soup.select('.video-film-list .video-item') or soup.select('.video-item')
        return {"list": self._parse_video_list(items)}

    # ---------- 播放解析（提取 m3u8） ----------
    def playerContent(self, flag, id, vipFlags=None):
        # id 格式通常是 "123" 或 "123-1-1"
        play_url = f"{self.host}/vodplay/{id}/"
        res = self.fetch(play_url, headers={'Referer': self.host}, timeout=5)
        if not res:
            return {"parse": 1, "url": play_url}

        html = res.text
        m3u8_url = None

        # 1. 尝试匹配 player_aaaa 配置
        match = re.search(r'var\s+player_aaaa\s*=\s*(\{.*?\});', html, re.DOTALL)
        if match:
            try:
                json_str = match.group(1).strip()
                if json_str.endswith(','):
                    json_str = json_str[:-1]
                config = json.loads(json_str)
                m3u8_url = config.get('url', '')
            except:
                pass

        # 2. 尝试从 JS 中解码 atob / unescape 等形式
        if not m3u8_url:
            m3u8_url = self._js_decode(html)

        # 3. 嗅探可能的 XHR 请求
        if not m3u8_url:
            m3u8_url = self._sniff_xhr(html, play_url)

        # 4. 若仍未找到，交给前端解析器处理
        if not m3u8_url:
            return {"parse": 1, "url": play_url}

        # 处理相对协议
        m3u8_url = unquote(m3u8_url)
        if m3u8_url.startswith('//'):
            m3u8_url = 'https:' + m3u8_url
        elif not m3u8_url.startswith('http'):
            m3u8_url = urljoin(self.host, m3u8_url)

        return {
            "parse": 0,
            "playUrl": "",
            "url": m3u8_url,
            "header": {
                "User-Agent": self.session.headers['User-Agent'],
                "Referer": play_url,
                "Origin": self.host
            }
        }

    # ---------- 辅助：视频列表解析 ----------
    def _parse_video_list(self, items):
        vod_list = []
        for item in items:
            a = item.select_one('a') or item.find('a')
            if not a:
                continue
            href = a.get('href', '')
            # 提取数字 ID
            vid_match = re.search(r'/voddetail/(\d+)', href)
            if not vid_match:
                vid_match = re.search(r'/vodplay/(\d+)', href)
            vid = vid_match.group(1) if vid_match else href

            # 标题
            name = ''
            title_elem = item.select_one('.video-title') or item.select_one('.title')
            if title_elem:
                name = title_elem.text.strip()
            if not name:
                name = a.get('title', '')
            if not name:
                img = item.select_one('img')
                if img and img.get('alt'):
                    name = img['alt']
            if not name:
                name = a.get_text(strip=True)
            if not name:
                name = "未知标题"

            # 封面
            img = item.select_one('img')
            pic = ''
            if img:
                pic = img.get('data-src') or img.get('src', '')
                if pic and not pic.startswith('http'):
                    pic = urljoin(self.host, pic)

            # 备注
            remark = ''
            remark_elem = item.select_one('.video-remarks') or item.select_one('.remarks')
            if remark_elem:
                remark = remark_elem.text.strip()

            vod_list.append({
                "vod_id": vid,
                "vod_name": name.strip(),
                "vod_pic": pic,
                "vod_remarks": remark
            })
        return vod_list

    # ---------- 辅助：JS 解码 (atob / unescape) ----------
    def _js_decode(self, js_str):
        # atob
        b64_match = re.search(r'atob\s*\(\s*["\']([^"\']+)["\']\s*\)', js_str)
        if b64_match:
            try:
                decoded = base64.b64decode(b64_match.group(1)).decode('utf-8')
                if '.m3u8' in decoded:
                    return decoded
            except:
                pass
        # unescape
        unescape_match = re.search(r'unescape\s*\(\s*["\']([^"\']+)["\']\s*\)', js_str)
        if unescape_match:
            try:
                decoded = unquote(unescape_match.group(1))
                if '.m3u8' in decoded:
                    return decoded
            except:
                pass
        # 直接包含 m3u8 的字符串
        url_match = re.search(r'(https?://[^\s"\']+\.m3u8[^\s"\']*)', js_str, re.I)
        if url_match:
            return url_match.group(1)
        return None

    # ---------- 辅助：XHR 嗅探 ----------
    def _sniff_xhr(self, html, page_url):
        patterns = [
            r'fetch\s*\(\s*["\']([^"\']+\.m3u8[^"\']*)["\']',
            r'XMLHttpRequest.*?\.open\s*\(\s*["\']GET["\']\s*,\s*["\']([^"\']+\.m3u8[^"\']*)["\']',
            r'\.get\s*\(\s*["\']([^"\']+\.m3u8[^"\']*)["\']',
            r'url\s*:\s*["\']([^"\']+\.m3u8[^"\']*)["\']',
            r'src\s*=\s*["\']([^"\']+\.m3u8[^"\']*)["\']',
        ]
        for pat in patterns:
            match = re.search(pat, html, re.I)
            if match:
                url = match.group(1)
                if not url.startswith('http'):
                    url = urljoin(page_url, url)
                return url

        # 遍历 <script> 内容再尝试 atob/unescape
        scripts = re.findall(r'<script[^>]*>(.*?)</script>', html, re.I | re.S)
        for script_content in scripts:
            if script_content.strip():
                found = self._js_decode(script_content)
                if found and '.m3u8' in found:
                    return found
        return None