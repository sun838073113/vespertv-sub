# coding=utf-8
"""目标站: 4kvm  首页: https://www.4kvm.top
动态筛选、精准分集、去重列表

按 python-crawler-migration.md 迁移：
  1) 入口保持同步 def；类改为 from base.spider import Spider as BaseSpider 的子类
  2) 网络统一走 self.net.req（毫秒超时），先检查 error 再检查 code
  3) HTML 解析改用 lxml.etree（原 CSS 选择器已逐条改写为 XPath，不再依赖 bs4）
  4) detailContent 接收完整 ids，单条解析抽成 _detail，避免只取 ids[0]
  5) 业务规则、返回字段与失败边界保持与原实现一致
"""

import re
import urllib.parse

from lxml import etree

from base.spider import Spider as BaseSpider

SITE_URL = "https://www.4kvm.top"
TIMEOUT = 5000

HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
    'Referer': SITE_URL,
    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
    'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8'
}

CATEGORIES = [
    {"type_id": "1", "type_name": "电影"},
    {"type_id": "2", "type_name": "电视剧"},
    {"type_id": "3", "type_name": "动漫"}
]


def _cls(value):
    """XPath：class 属性按完整词匹配（等价于 CSS 的 .xxx 语义）"""
    return "contains(concat(' ', normalize-space(@class), ' '), ' %s ')" % value


# ---- 原 CSS 选择器改写后的 XPath ----
XP_FILTER_CONTAINER = (
    "//main//div[" + _cls("flex") + " and " + _cls("flex-wrap") + " and "
    + _cls("items-center") + " and " + _cls("gap-3") + "]"
)
XP_LINKS = ".//a[@href]"
XP_CARDS = "//div[@data-vod-id]"
XP_PLAY_LINK = ".//a[starts-with(@href, '/play/') and " + _cls("block") + "]"
XP_CARD_LINK = ".//a[starts-with(@href, '/play/')]"
XP_TITLE = ".//h3[" + _cls("text-white") + "]"
XP_TITLE_FALLBACK = ".//h3"
XP_IMG = ".//img[@data-src]"
XP_REMARK = (
    ".//*[" + _cls("text-green-500") + "] | "
    ".//*[" + _cls("text-yellow-400") + "] | "
    ".//span[contains(@class, 'px-1.5')]"
)
XP_PAGE_BLOCK = "//div[" + _cls("flex") + " and " + _cls("justify-center") + "]"
XP_PAGE_BLOCK_FALLBACK = "//*[contains(@class, 'justify-center')]"
XP_PAGE_LINKS = ".//a[contains(@href, 'page=')]"
XP_DETAIL_TITLE = "//h1[" + _cls("text-xl") + "]"
XP_DETAIL_IMG = "//img[" + _cls("w-full") + "]"
XP_INFO_BLOCK = "//*[" + _cls("rounded-lg") + "]//div[" + _cls("grid") + "]"
XP_INFO_BLOCK_FALLBACK = "//div[" + _cls("grid") + "]"
XP_EPISODE_MANAGER = "//*[contains(@x-data, 'episodeManager')]"
XP_EPISODE_LINKS = ".//a[@data-episode]"


class Spider(BaseSpider):

    def init(self, extend=""):
        self.site_url = SITE_URL
        self.headers = dict(HEADERS)
        self.categories = [dict(item) for item in CATEGORIES]
        self._filters_cache = None

    # ================= 网络 / 解析基础设施 =================
    def _request(self, url):
        """统一请求：网络层错误与非 2xx 向外抛，返回 (code, text)"""
        response = self.net.req(url, {"headers": self.headers, "timeout": TIMEOUT})
        if response.get("error"):
            raise RuntimeError(response["error"])
        code = int(response.get("code") or 0)
        # 非 2xx 一律抛出，不伪装成空列表
        if code < 200 or code >= 300:
            raise RuntimeError("HTTP %s" % code)
        return code, (response.get("content") or "")

    def _parse(self, text):
        if not text:
            return None
        try:
            return etree.HTML(text)
        except Exception:
            return None

    @staticmethod
    def _nodes(root, xpath):
        if root is None:
            return []
        try:
            return root.xpath(xpath)
        except Exception:
            return []

    def _first(self, root, xpaths):
        """按顺序尝试多个 XPath，返回第一个命中的节点"""
        for xpath in xpaths:
            nodes = self._nodes(root, xpath)
            if nodes:
                return nodes[0]
        return None

    @staticmethod
    def _text(node):
        """等价于 bs4 的 get_text(strip=True)"""
        if node is None:
            return ""
        return "".join(part.strip() for part in node.itertext()).strip()

    @staticmethod
    def _flat_text(node):
        """等价于 bs4 的 get_text(' ', strip=True)"""
        if node is None:
            return ""
        return re.sub(r"\s+", " ", " ".join(node.itertext())).strip()

    def _pic(self, src):
        value = (src or "").strip()
        if not value or value.startswith('data:'):
            return ""
        if value.startswith('http'):
            return value
        if value.startswith('//'):
            return 'https:' + value
        return self.site_url + value

    # ================= 动态筛选解析 =================
    def _fetch_filters_for_classify(self, tid):
        """请求 /filter?classify=tid，解析页面筛选区域，返回该分类的筛选列表"""
        url = "%s/filter?classify=%s" % (self.site_url, tid)
        code, text = self._request(url)
        root = self._parse(text)
        if root is None:
            return []
        filter_groups = []
        for container in self._nodes(root, XP_FILTER_CONTAINER):
            links = self._nodes(container, XP_LINKS)
            if len(links) < 2:
                continue
            first_text = self._text(links[0])
            if not first_text.startswith('全部'):
                continue
            group_name = first_text.replace('全部', '', 1).strip()
            # 从非全部的链接中提取参数键
            param_key = None
            for a in links[1:]:
                href = a.get('href', '')
                parsed = urllib.parse.urlparse(href)
                qs = urllib.parse.parse_qs(parsed.query)
                for k in qs:
                    if k not in ('classify', 'page'):
                        param_key = k
                        break
                if param_key:
                    break
            if not param_key:
                continue
            if param_key in ('sort_by', 'order'):
                continue
            options = []
            for a in links:
                text_value = self._text(a)
                href = a.get('href', '')
                parsed = urllib.parse.urlparse(href)
                qs = urllib.parse.parse_qs(parsed.query)
                val = ''
                if param_key in qs and qs[param_key]:
                    val = qs[param_key][0]
                if text_value.startswith('全部'):
                    val = ''
                options.append({"n": text_value, "v": val})
            if options:
                filter_groups.append({
                    "key": param_key,
                    "name": group_name,
                    "value": options
                })
        return filter_groups

    def _get_all_filters(self):
        if self._filters_cache is not None:
            return self._filters_cache
        filters = {}
        for cat in self.categories:
            tid = cat["type_id"]
            groups = []
            try:
                groups = self._fetch_filters_for_classify(tid)
            except Exception:
                groups = []
            if groups:
                filters[tid] = groups
        # 为没有筛选的分类复用电影分类的筛选
        if "1" in filters:
            if "3" not in filters:
                filters["3"] = filters["1"]
            if "4" not in filters:
                filters["4"] = filters["1"]
        self._filters_cache = filters
        return filters

    # ================= 列表卡片解析（首页 / 分类 / 搜索共用） =================
    def _card_items(self, root, limit=None):
        items = []
        for card in self._nodes(root, XP_CARDS):
            a = self._first(card, [XP_PLAY_LINK])
            if a is None:
                continue
            vod_id = (card.get('data-vod-id') or '').strip()
            if not vod_id:
                vod_id = (a.get('href') or '').replace('/play/', '').strip()
            if not vod_id:
                continue
            title_tag = self._first(card, [XP_TITLE, XP_TITLE_FALLBACK])
            vod_name = self._text(title_tag)
            if not vod_name:
                continue
            img = self._first(card, [XP_IMG])
            vod_pic = self._pic(img.get('data-src') if img is not None else '')
            remark_tag = self._first(card, [XP_REMARK])
            items.append({
                "vod_id": vod_id,
                "vod_name": vod_name,
                "vod_pic": vod_pic,
                "vod_remarks": self._text(remark_tag)
            })
            if limit and len(items) >= limit:
                break
        return items

    # ================= 核心业务方法 =================
    def homeContent(self, filter):
        root = self._parse(self._request(self.site_url + "/")[1])
        return {
            "class": self.categories,
            "list": self._card_items(root, 20),
            "filters": self._get_all_filters()
        }

    def homeVideoContent(self):
        root = self._parse(self._request(self.site_url + "/")[1])
        return {"list": self._card_items(root, 20)}

    def categoryContent(self, tid, pg, filter, extend):
        page = int(pg) if pg else 1
        params = {"classify": tid}
        if extend:
            for k, v in extend.items():
                if v and k != 'classify':
                    params[k] = v
        if page > 1:
            params['page'] = page
        query = urllib.parse.urlencode(params)
        url = "%s/filter?%s" % (self.site_url, query)

        code, text = self._request(url)
        root = self._parse(text)
        if root is None:
            return {"list": [], "page": page, "pagecount": 1, "limit": 24, "total": 0}

        video_list = self._card_items(root)

        # 分页处理
        pagecount = page
        page_text = None
        for node in self._nodes(root, "//text()"):
            value = str(node)
            if re.search(r'共\s*\d+\s*页', value):
                page_text = value
                break
        if page_text:
            nums = re.findall(r'\d+', page_text)
            if nums:
                pagecount = int(nums[-1])
        else:
            page_block = self._first(root, [XP_PAGE_BLOCK, XP_PAGE_BLOCK_FALLBACK])
            if page_block is not None:
                for a in self._nodes(page_block, XP_PAGE_LINKS):
                    value = self._text(a)
                    if value.isdigit():
                        pagecount = max(pagecount, int(value))

        return {
            "list": video_list,
            "page": page,
            "pagecount": pagecount,
            "limit": 24,
            "total": len(video_list) * pagecount
        }

    def detailContent(self, ids):
        values = [str(v) for v in ids] if ids else []
        if not values:
            return {"list": []}
        merged = []
        for vod_id in values:
            for item in self._detail(vod_id).get("list") or []:
                merged.append(item)
        return {"list": merged}

    def _detail(self, vod_id):
        if vod_id.startswith('http'):
            url = vod_id
        else:
            url = "%s/play/%s" % (self.site_url, vod_id)
        code, text = self._request(url)
        root = self._parse(text)
        if root is None:
            return {"list": []}

        # 标题
        title_elem = self._first(root, [XP_DETAIL_TITLE, "//h1", "//h2"])
        vod_name = self._text(title_elem) or vod_id

        # 图片
        img_elem = self._first(root, [XP_DETAIL_IMG, "//img[@src]"])
        vod_pic = ''
        if img_elem is not None:
            vod_pic = self._pic(img_elem.get('src') or img_elem.get('data-src') or '')

        # 导演、主演、简介
        vod_director = ''
        vod_actor = ''
        vod_content = ''
        info_block = self._first(root, [XP_INFO_BLOCK, XP_INFO_BLOCK_FALLBACK])
        if info_block is not None:
            info_text = self._flat_text(info_block)
            dir_match = re.search(r'导演\s*([^主\n]+)', info_text)
            if dir_match:
                vod_director = dir_match.group(1).strip()
            act_match = re.search(r'主演\s*([^剧\n]+)', info_text)
            if act_match:
                vod_actor = act_match.group(1).strip()
            desc_match = re.search(r'剧情简介\s*(.+)', info_text, re.DOTALL)
            if desc_match:
                vod_content = desc_match.group(1).strip()
            else:
                short_desc = re.search(r'简介\s*(.+)', info_text, re.DOTALL)
                if short_desc:
                    vod_content = short_desc.group(1).strip()

        # ================= 分集解析 (基于 episodeManager) =================
        play_from_list = []
        play_url_list = []

        episode_manager = self._first(root, [XP_EPISODE_MANAGER])
        if episode_manager is not None:
            xdata = episode_manager.get('x-data', '') or ''
            lines_raw = re.findall(r"\{[^}]*lineName\s*:\s*'([^']+)'[^}]*episodeCount\s*:\s*(\d+)[^}]*\}", xdata)
            lines_info = [{'lineName': name, 'episodeCount': int(count)} for name, count in lines_raw]

            lines_eps = {}
            for a in self._nodes(episode_manager, XP_EPISODE_LINKS):
                line = a.get('data-line', '1') or '1'
                ep = a.get('data-episode', '')
                href = a.get('href', '')
                if not href or not ep:
                    continue
                try:
                    episode = int(ep)
                except Exception:
                    continue
                full_url = href if href.startswith('http') else self.site_url + href
                lines_eps.setdefault(line, []).append((episode, full_url))

            for line_key in sorted(lines_eps.keys()):
                eps = sorted(lines_eps[line_key], key=lambda x: x[0])
                line_name = '线路%s' % line_key
                for info in lines_info:
                    line_name = info['lineName']
                    break  # 目前只用第一个线路名
                if not eps:
                    continue
                episode_strs = ["第%s集$%s" % (ep[0], ep[1]) for ep in eps]
                play_from_list.append(line_name)
                play_url_list.append('#'.join(episode_strs))

        # 回退：无分集则直接播放当前页
        if not play_url_list:
            play_from_list.append('播放')
            play_url_list.append("播放$%s" % vod_id)

        result = [{
            "vod_id": vod_id,
            "vod_name": vod_name,
            "vod_pic": vod_pic,
            "vod_content": vod_content,
            "vod_actor": vod_actor,
            "vod_director": vod_director,
            "vod_area": "",
            "vod_year": "",
            "vod_play_from": '$$$'.join(play_from_list),
            "vod_play_url": '$$$'.join(play_url_list)
        }]
        return {"list": result}

    def searchContent(self, key, quick, pg="1"):
        page = int(pg) if pg else 1
        params = {"q": key}
        if page > 1:
            params['page'] = page
        query = urllib.parse.urlencode(params)
        url = "%s/search?%s" % (self.site_url, query)
        code, text = self._request(url)
        root = self._parse(text)
        if root is None:
            return {"list": [], "page": page, "pagecount": 1}

        video_list = []
        cards = self._nodes(root, XP_CARDS)
        if not cards:
            # 搜索页可能没有 data-vod-id，降级处理
            for a in self._nodes(root, "//a[starts-with(@href, '/play/') and " + _cls("block") + "]"):
                href = a.get('href', '')
                vod_id = href.replace('/play/', '').strip()
                if not vod_id:
                    continue
                h3 = self._first(a, [".//h3"])
                vod_name = self._text(h3) or href
                if not vod_name:
                    continue
                img = self._first(a, [XP_IMG])
                video_list.append({
                    "vod_id": vod_id,
                    "vod_name": vod_name,
                    "vod_pic": self._pic(img.get('data-src') if img is not None else ''),
                    "vod_remarks": ''
                })
        else:
            video_list = self._card_items(root, 30)
        return {"list": video_list, "page": page, "pagecount": 1}

    def playerContent(self, flag, id, vipFlags):
        if not id.startswith('http'):
            url = "%s/play/%s" % (self.site_url, id)
        else:
            url = id
        return {"parse": 1, "url": url, "header": self.headers}
