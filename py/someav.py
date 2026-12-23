# coding=utf-8
import sys
import requests
from bs4 import BeautifulSoup
import re

sys.path.append('..')
from base.spider import Spider

class Spider(Spider):
    host = "https://someav.com"
    # 模拟高度真实的移动端 Chrome 请求头
    headers = {
        'User-Agent': 'Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1',
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8',
        'Referer': "https://someav.com/",
        'Origin': "https://someav.com"
    }

    def getName(self):
        return "SomeAV"

    def init(self, extend=""):
        self.session = requests.Session()

    def homeContent(self, filter):
        # 预置 34+ 核心分类，确保 TVBox 秒开
        classes = [
            {"type_name": "国产探花", "type_id": "53"}, {"type_name": "国产乱伦", "type_id": "54"},
            {"type_name": "网曝吃瓜", "type_id": "58"}, {"type_name": "学生萝莉", "type_id": "64"},
            {"type_name": "自拍偷拍", "type_id": "65"}, {"type_name": "迷奸强奸", "type_id": "97"},
            {"type_name": "SM虐待", "type_id": "100"}, {"type_name": "主播网红", "type_id": "101"},
            {"type_name": "麻豆传媒", "type_id": "114"}, {"type_name": "天美传媒", "type_id": "115"},
            {"type_name": "蜜桃影像", "type_id": "116"}, {"type_name": "星空无限", "type_id": "117"},
            {"type_name": "日本有码", "type_id": "1"}, {"type_name": "日本无码", "type_id": "2"},
            {"type_name": "欧美精品", "type_id": "3"}, {"type_name": "中文字幕", "type_id": "4"},
            {"type_name": "最近更新", "type_id": "new"}
        ]
        return {"class": classes, "list": []}

    def categoryContent(self, tid, pg, filter, extend):
        result = {"list": [], "page": int(pg), "pagecount": 1, "limit": 20, "total": 0}
        url = f"{self.host}/vod/type/id/{tid}/page/{pg}/"
        try:
            res = self.session.get(url, headers=self.headers, timeout=15)
            res.encoding = 'utf-8'
            if res.status_code == 200:
                soup = BeautifulSoup(res.text, 'html.parser')
                items = soup.find_all('div', class_=re.compile(r'relative|group'))
                result["list"] = self.parse_list(items)
                
                pg_links = soup.select('.pagination a')
                if pg_links:
                    last_href = pg_links[-1].get('href', '')
                    m = re.search(r'/page/(\d+)', last_href)
                    if m: result["pagecount"] = int(m.group(1))
        except: pass
        return result

    def detailContent(self, ids):
        tid = ids[0]
        url = f"{self.host}/vod/detail/id/{tid}/"
        result = {"list": []}
        try:
            res = self.session.get(url, headers=self.headers, timeout=10)
            soup = BeautifulSoup(res.text, 'html.parser')
            vod = {
                "vod_id": tid,
                "vod_name": soup.find('h1').get_text().strip() if soup.find('h1') else "未知",
                "vod_pic": soup.select_one('.aspect-w-16 img')['src'] if soup.select_one('.aspect-w-16 img') else "",
                "type_name": "视频",
                "vod_play_from": "SomeAV",
                "vod_play_url": ""
            }
            # 提取所有线路
            play_urls = []
            links = soup.select('a[href*="/vod/play/id/"]')
            for a in links:
                play_urls.append(f"{a.get_text().strip()}${a['href']}")
            vod["vod_play_url"] = "#".join(play_urls)
            result["list"].append(vod)
        except: pass
        return result

    def searchContent(self, key, quick, pg=1):
        url = f"{self.host}/vod/search/page/{pg}/wd/{key}/"
        try:
            res = self.session.get(url, headers=self.headers, timeout=10)
            soup = BeautifulSoup(res.text, 'html.parser')
            items = soup.find_all('div', class_=re.compile(r'relative|group'))
            return {"list": self.parse_list(items)}
        except: return {"list": []}

    def playerContent(self, flag, id, vipFlags):
        # 针对 SomeAV 的播放地址进行初步补全
        purl = id
        if purl.startswith('/'): purl = self.host + purl
        return {"parse": 1, "url": purl, "header": self.headers}

    def parse_list(self, items):
        vod_list = []
        seen_ids = set()
        for item in items:
            try:
                a = item.find('a', href=re.compile(r'/id/\d+'))
                img = item.find('img')
                if not a or not img: continue
                
                tid = re.search(r'/id/(\d+)', a['href']).group(1)
                # 过滤重复、广告图和 ID 为 53 的干扰项
                if tid in seen_ids or tid == "53": continue
                
                name = img.get('alt') or "未知视频"
                if "logo" in name.lower() or "china" in name.lower() or "flags" in name.lower():
                    continue

                pic = img.get('data-src') or img.get('src') or ""
                if pic.startswith('/'): pic = self.host + pic
                
                vod_list.append({
                    "vod_id": tid, "vod_name": name, "vod_pic": pic,
                    "vod_remarks": item.select_one('.absolute.bottom-2').get_text().strip() if item.select_one('.absolute.bottom-2') else ""
                })
                seen_ids.add(tid)
            except: continue
        return vod_list