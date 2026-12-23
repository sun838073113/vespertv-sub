# coding: utf-8
import re
import sys
import urllib.parse
import time
import requests
from pyquery import PyQuery as pq
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
from urllib.parse import urljoin, urlparse, quote

sys.path.append('..')
from base.spider import Spider

class Spider(Spider):
    def getName(self):
        return "私藏影院"

    def init(self, extend):
        # 支持外部传入 host，默认为私藏影院首页
        self.host = extend.get('host', 'https://sjsfsjsf.sicang15.cc') if extend else 'https://sjsfsjsf.sicang15.cc'
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
            'Connection': 'keep-alive',
        }
        # 备用分类列表（当自动获取失败时使用）
        self.fallback_categories = extend.get('categories', [
            {'type_id': '1', 'type_name': '电影'},
            {'type_id': '2', 'type_name': '电视剧'},
            {'type_id': '3', 'type_name': '动漫'},
            {'type_id': '4', 'type_name': '综艺'},
        ]) if extend else [
            
            {'type_id':'12','type_name':'国产色情'},
            {'type_id':'20','type_name':'日本无码'},
            {'type_id':'21','type_name':'自拍偷拍'},
            {'type_id':'22','type_name':'人妻熟女'},
            {'type_id':'23','type_name':'黑人洋屌'},
            {'type_id':'24','type_name':'欧美精品'},
            {'type_id':'25','type_name':'岛国女优'},
            {'type_id':'26','type_name':'萝莉少女'},
            {'type_id':'55','type_name':'国产精品'},
            {'type_id':'56','type_name':'国产直播'},
            {'type_id':'57','type_name':'动漫禁漫'},
            {'type_id':'58','type_name':'黑料吃瓜'},
            {'type_id':'60','type_name':'欧美大屌'},
            {'type_id':'61','type_name':'探花约炮'},
            {'type_id':'63','type_name':'华语精品'},
            {'type_id':'64','type_name':'乱伦精品'},
            {'type_id':'65','type_name':'学生合集'},
            {'type_id':'69','type_name':'卡通动漫'},
            {'type_id':'70','type_name':'乱伦中出'},
            {'type_id':'71','type_name':'传媒原创'},
            {'type_id':'72','type_name':'口爆颜射'},
            {'type_id':'73','type_name':'岛国群交'},
            {'type_id':'74','type_name':'日本有码'},
            {'type_id':'75','type_name':'中文字幕'},
            {'type_id':'76','type_name':'吃瓜爆料'},
            {'type_id':'77','type_name':'角色扮演'},
            {'type_id':'78','type_name':'淫娃自慰'},
            {'type_id':'80','type_name':'日本有码'},
            {'type_id':'81','type_name':'主播网红'},
            {'type_id':'84','type_name':'韩国直播'},
            {'type_id':'85','type_name':'公开漏出'},
            {'type_id':'88','type_name':'重口调教'},
        ]
        self.session = self._create_session()
        self._categories = None  # 缓存分类

    def _create_session(self):
        session = requests.Session()
        session.headers.update(self.headers)
        retry = Retry(total=3, backoff_factor=0.5, status_forcelist=[500, 502, 503, 504])
        adapter = HTTPAdapter(max_retries=retry)
        session.mount('http://', adapter)
        session.mount('https://', adapter)
        return session

    def fetch(self, url, retry=3):
        """发送请求，处理简单的JS挑战（Cloudflare）"""
        for i in range(retry):
            try:
                resp = self.session.get(url, timeout=15)
                if resp.status_code == 200:
                    return resp
                if resp.status_code == 403:
                    # 尝试提取 document.cookie 设置
                    pattern = r'document\.cookie\s*=\s*"([^"]+)"'
                    match = re.search(pattern, resp.text)
                    if match:
                        cookie_line = match.group(1)
                        parts = [p.strip() for p in cookie_line.split(';')]
                        name_value = parts[0]
                        if '=' in name_value:
                            name, value = name_value.split('=', 1)
                            path = '/'
                            for part in parts[1:]:
                                if part.lower().startswith('path='):
                                    path = part.split('=', 1)[1]
                                    break
                            parsed = urlparse(url)
                            self.session.cookies.set(name, value, path=path, domain=parsed.netloc)
                            resp2 = self.session.get(url, timeout=15)
                            if resp2.status_code == 200:
                                return resp2
                time.sleep(1)
            except Exception as e:
                print(f"fetch error ({i+1}/{retry}): {e}")
                time.sleep(2)
        return None

    def homeContent(self, filter):
        """获取首页分类列表，自动获取失败则使用备用分类"""
        result = {'class': []}
        if self._categories is not None:
            result['class'] = self._categories
            return result

        # 尝试自动获取分类
        try:
            rsp = self.fetch(self.host)
            if rsp and rsp.text:
                doc = pq(rsp.text)
                # 多种选择器尝试匹配分类链接
                selectors = [
                    'a[href^="/vodtype/"]',
                    'a[href^="/type/"]',
                    'a[href*="/list/"]',
                    '.nav a[href*="/vodtype/"]',
                    '.menu a[href*="/vodtype/"]'
                ]
                categories = []
                for sel in selectors:
                    for a in doc(sel).items():
                        href = a.attr('href')
                        name = a.text().strip()
                        if not href or not name:
                            continue
                        # 提取数字ID
                        match = re.search(r'/(?:vodtype|type|list)/(\d+)', href)
                        if match:
                            tid = match.group(1)
                            categories.append({'type_id': tid, 'type_name': name})
                    if categories:
                        break
                if categories:
                    # 去重
                    seen = set()
                    unique = []
                    for c in categories:
                        if c['type_id'] not in seen:
                            seen.add(c['type_id'])
                            unique.append(c)
                    self._categories = unique
                    result['class'] = unique
                    return result
        except Exception as e:
            print(f"自动获取分类失败: {e}")

        # 使用备用分类
        print("使用备用分类列表")
        self._categories = self.fallback_categories
        result['class'] = self.fallback_categories
        return result

    def homeVideoContent(self):
        return {'list': []}

    def categoryContent(self, tid, pg, filter, extend):
        """分类分页内容 - 修复翻页"""
        result = {'list': [], 'page': pg, 'pagecount': 1, 'limit': 24, 'total': 1}
        try:
            # 构造URL：第一页可能没有 -1，尝试两种格式
            if pg == 1:
                url1 = f"{self.host}/vodtype/{tid}.html"
                url2 = f"{self.host}/vodtype/{tid}-1.html"
            else:
                url1 = f"{self.host}/vodtype/{tid}-{pg}.html"
                url2 = None
            
            rsp = self.fetch(url1)
            if (not rsp or not rsp.text) and url2:
                rsp = self.fetch(url2)
            if not rsp or not rsp.text:
                return result
    
            doc = pq(rsp.text)
            videos = []
            # 视频列表选择器（兼容多种）
            item_selectors = [
                '.models-videos__col',
                '.macplus-vodlist li',
                '.video-item',
                '.movie-item',
                '.col-md-7'  # 增加常见选择器
            ]
            items = None
            for sel in item_selectors:
                items = doc(sel)
                if items and len(items) > 0:
                    break
            if not items:
                return result
    
            for item in items.items():
                a_tag = item('a') if item('a').attr('href') else item('a.models-image.js-video-load')
                if not a_tag:
                    a_tag = item.find('a').eq(0)
                href = a_tag.attr('href')
                if not href:
                    continue
                vod_id = href.split('.html')[0] if '.html' in href else href
                if not vod_id.startswith('/'):
                    vod_id = '/' + vod_id
                img = a_tag('img').attr('data-src') or a_tag('img').attr('src') or ''
                title_elem = item.find('.title, .name, p.mb-1, h3')
                name = title_elem.text().strip() if title_elem else a_tag.attr('title') or ''
                if not name:
                    name = item.text().strip()[:50]
                remark = item.find('.pic-text, .remarks').text().strip() or ''
                videos.append({
                    'vod_id': vod_id,
                    'vod_name': name,
                    'vod_pic': img,
                    'vod_remarks': remark
                })
            result['list'] = videos
    
            # ========== 关键修复：分页信息提取 ==========
            max_page = 1
            # 查找分页容器
            pagination = doc('.pagination, .macplus-page, .page, .pages')
            if pagination:
                # 方法1：提取所有页码链接，取最大值
                page_links = pagination.find('a')
                page_numbers = []
                for link in page_links.items():
                    href = link.attr('href')
                    if href:
                        # 匹配 /vodtype/数字-数字.html 或 ?page=数字
                        match = re.search(r'-(\d+)\.html', href)
                        if match:
                            page_numbers.append(int(match.group(1)))
                        else:
                            match2 = re.search(r'[?&]page=(\d+)', href)
                            if match2:
                                page_numbers.append(int(match2.group(1)))
                if page_numbers:
                    max_page = max(page_numbers)
                else:
                    # 方法2：查找“尾页”或“最后一页”文字
                    last_link = pagination.find('a:contains("尾页"), a:contains("最后一页"), a:contains("»"), a:last-child')
                    if last_link and last_link.attr('href'):
                        last_href = last_link.attr('href')
                        match = re.search(r'-(\d+)\.html', last_href)
                        if match:
                            max_page = int(match.group(1))
                        else:
                            match2 = re.search(r'[?&]page=(\d+)', last_href)
                            if match2:
                                max_page = int(match2.group(1))
            # 如果仍然没获取到，但当前页有视频，假设总页数为当前页+1（让TVBox尝试下一页）
            if max_page == 1 and len(videos) > 0:
                # 检查是否有“下一页”链接
                next_link = pagination.find('a:contains("下一页"), a:contains("»")') if pagination else None
                if next_link and next_link.attr('href'):
                    max_page = pg + 1  # 试探下一页
            # 确保 pagecount 不小于当前页
            result['pagecount'] = max(max_page, int(pg))
            result['total'] = result['pagecount'] * len(videos) if len(videos) > 0 else 1
    
        except Exception as e:
            print(f"categoryContent error: {e}")
            import traceback
            traceback.print_exc()
        return result

    def detailContent(self, array):
        """视频详情页，构建播放列表"""
        result = {}
        if not array or not array[0]:
            return result
        vod_id = array[0]
        # 确保 vod_id 以 /voddetail/ 或 /detail/ 开头
        if not vod_id.startswith('/voddetail/') and not vod_id.startswith('/detail/'):
            if vod_id.startswith('/'):
                vod_id = '/voddetail' + vod_id
            else:
                vod_id = f'/voddetail/{vod_id}'
        url = self.host + vod_id
        try:
            rsp = self.fetch(url)
            if not rsp or not rsp.text:
                return result
            doc = pq(rsp.text)

            # 基本信息
            vod_name = doc('h1').text().strip() or doc('.video-title').text().strip() or doc('.title').text().strip() or ''
            vod_pic = doc('.models-image img').attr('data-src') or doc('.models-image img').attr('src') or doc('.poster img').attr('src') or ''
            vod_content = doc('.content-detail, .vod_content, .intro').text().strip() or ''
            # 导演、演员等（可选，根据网站结构调整）
            vod_director = ''
            vod_actor = ''
            vod_area = ''
            vod_year = ''
            vod_type = ''

            # 提取视频ID，构造播放页链接
            video_id_match = re.search(r'/(?:voddetail|detail)/(\d+)', vod_id)
            if video_id_match:
                vid = video_id_match.group(1)
                play_url = f"/vodplay/{vid}-1-1.html"
            else:
                # 从页面中找播放链接
                play_link = doc('a[href^="/vodplay/"]').attr('href')
                if play_link:
                    play_url = play_link
                else:
                    play_url = ''

            play_from = ['默认线路']
            if play_url:
                full_play_url = play_url if play_url.startswith('http') else self.host + play_url
                play_urls = [f"正片${full_play_url}"]
            else:
                play_urls = []

            vod = {
                'vod_id': vod_id,
                'vod_name': vod_name,
                'vod_pic': vod_pic,
                'vod_director': vod_director,
                'vod_actor': vod_actor,
                'vod_area': vod_area,
                'vod_year': vod_year,
                'vod_type': vod_type,
                'vod_content': vod_content,
                'vod_play_from': '$$$'.join(play_from) if play_from else '',
                'vod_play_url': '$$$'.join(play_urls) if play_urls else ''
            }
            result['list'] = [vod]
        except Exception as e:
            print(f"detailContent error: {e}")
        return result

    def searchContent(self, key, quick, pg='1'):
        """搜索"""
        result = {'list': []}
        try:
            encoded_key = quote(key, safe='')
            url = f"{self.host}/vodsearch/{encoded_key}----------{pg}---.html"
            rsp = self.fetch(url)
            if not rsp or not rsp.text:
                return result
            doc = pq(rsp.text)
            videos = []
            # 同样的列表选择器
            item_selectors = ['.models-videos__col', '.macplus-vodlist li', '.video-item']
            items = None
            for sel in item_selectors:
                items = doc(sel)
                if items:
                    break
            if not items:
                return result
            for item in items.items():
                a_tag = item('a') if item('a').attr('href') else item('a.models-image')
                if not a_tag:
                    continue
                href = a_tag.attr('href')
                if not href:
                    continue
                vod_id = href.split('.html')[0] if '.html' in href else href
                if not vod_id.startswith('/'):
                    vod_id = '/' + vod_id
                img = a_tag('img').attr('data-src') or a_tag('img').attr('src') or ''
                name = item.find('.title, .name, p.mb-1').text().strip() or a_tag.attr('title') or ''
                videos.append({
                    'vod_id': vod_id,
                    'vod_name': name,
                    'vod_pic': img,
                    'vod_remarks': ''
                })
            result['list'] = videos
        except Exception as e:
            print(f"searchContent error: {e}")
        return result

    def playerContent(self, flag, id, vipFlags):
        """解析播放页，获取真实 m3u8 地址"""
        result = {"parse": 0, "playUrl": "", "url": "", "header": {}}
        try:
            if id.startswith('http') and ('.m3u8' in id or '.mp4' in id):
                result["url"] = id
                result["header"] = {'User-Agent': self.headers['User-Agent'], 'Referer': self.host}
                return result

            if not id.startswith('http'):
                play_url = self.host + id if id.startswith('/') else self.host + '/' + id
            else:
                play_url = id

            rsp = self.fetch(play_url)
            if not rsp or not rsp.text:
                return result
            html = rsp.text

            # 多种匹配模式
            patterns = [
                r'var\s+player_data\s*=\s*({.*?});',
                r'var\s+video\s*=\s*({.*?});',
                r'"url"\s*:\s*"([^"]+\.m3u8[^"]*)"',
                r"'url'\s*:\s*'([^']+\.m3u8[^']*)'",
                r'https?://[^\s"\']+\.m3u8[^\s"\']*',
                r'https?://[^\s"\']+\.mp4[^\s"\']*'
            ]
            video_url = None
            for pat in patterns:
                if pat.startswith('var') or pat.startswith('"url"'):
                    # JSON 匹配
                    match = re.search(pat, html, re.DOTALL)
                    if match:
                        if 'player_data' in pat or 'video' in pat:
                            data_str = match.group(1)
                            url_match = re.search(r'"url"\s*:\s*"([^"]+)"', data_str)
                            if url_match:
                                video_url = url_match.group(1).replace('\\/', '/')
                                break
                        else:
                            video_url = match.group(1).replace('\\/', '/')
                            break
                else:
                    # 直接URL匹配
                    match = re.search(pat, html)
                    if match:
                        video_url = match.group(0)
                        break
            if video_url:
                result["url"] = video_url
                result["header"] = {'User-Agent': self.headers['User-Agent'], 'Referer': play_url}
                return result

            # 未找到，标记需要外部解析
            result["parse"] = 1
            result["url"] = id
        except Exception as e:
            print(f"playerContent error: {e}")
        return result

    def isVideoFormat(self, url):
        return False

    def manualVideoCheck(self):
        return False

    def localProxy(self, param):
        return {}