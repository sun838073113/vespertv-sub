import sys
import json
import re
import requests
from bs4 import BeautifulSoup
from base.spider import Spider

class Spider(Spider):
    def getName(self):
        return "周六影库"

    def init(self, extend=""):
        pass

    def isVideoFormat(self, url):
        return bool(re.search(r"\.(m3u8|mp4|flv|mkv)(\?|$)", str(url), re.I))

    def manualVideoCheck(self):
        return True

    def homeContent(self, filter):
        result = {}
        cateManual = {
            "电影": "1",
            "电视剧": "2",
            "综艺": "3",
            "动漫": "4",
            "动画片": "25",
            "体育赛事": "28"
        }
        classes = []
        for k in cateManual:
            classes.append({
                'type_name': k,
                'type_id': cateManual[k]
            })
        result['class'] = classes
        if filter:
            result['filters'] = {}
        result['list'] = self.homeVideoContent().get('list', [])
        return result

    def homeVideoContent(self):
        headers = {"Accept-Encoding": "gzip, deflate", "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/116.0.0.0 Safari/537.36"}
        try:
            res = requests.get("https://www.zlykw.com/", headers=headers, timeout=8)
            res.encoding = 'utf-8'
            return {"list": self.jar_list_from_html(res.text)[:24]}
        except Exception:
            return {"list": []}

    def jar_list_from_html(self, html_text):
        soup = BeautifulSoup(html_text, 'html.parser')
        vods = []
        items = soup.select('.stui-vodlist li')
        for item in items:
            a_tag = item.select_one('a.stui-vodlist__thumb')
            if not a_tag:
                continue
            
            href = a_tag.get('href', '')
            title = a_tag.get('title', '')
            
            if not href or href == '#' or '红包' in title or '广告' in title:
                continue
                
            if not title:
                h4_a = item.select_one('.stui-vodlist__title a')
                if h4_a:
                    title = h4_a.get_text(strip=True)
            
            img = a_tag.get('data-original', '')
            if img.startswith('//'):
                img = 'https:' + img
            elif img.startswith('/'):
                img = 'https://www.zlykw.com' + img
                
            remarks = ''
            remark_tag = a_tag.select_one('.pic-text')
            if remark_tag:
                remarks = remark_tag.get_text(strip=True)
                
            vods.append({
                "vod_id": href,
                "vod_name": title,
                "vod_pic": img,
                "vod_remarks": remarks
            })
        return vods

    def categoryContent(self, tid, pg, filter, extend):
        if int(pg) <= 1:
            url = f"https://www.zlykw.com/vodtype/{tid}.html"
        else:
            url = f"https://www.zlykw.com/vodtype/{tid}-{pg}.html"
            
        headers = {
            "Accept-Encoding": "gzip, deflate",
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/116.0.0.0 Safari/537.36"
        }
        try:
            res = requests.get(url, headers=headers, timeout=8)
            res.encoding = 'utf-8'
            vods = self.jar_list_from_html(res.text)
            return {
                "page": pg,
                "pagecount": int(pg) + 1,
                "limit": len(vods),
                "total": len(vods) * int(pg),
                "list": vods
            }
        except Exception as e:
            return {"list": []}

    def detailContent(self, array):
        vod_id = array[0]
        if not vod_id.startswith('http'):
            url = "https://www.zlykw.com" + vod_id
        else:
            url = vod_id
            
        headers = {
            "Accept-Encoding": "gzip, deflate",
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/116.0.0.0 Safari/537.36"
        }
        try:
            res = requests.get(url, headers=headers, timeout=8)
            res.encoding = 'utf-8'
            soup = BeautifulSoup(res.text, 'html.parser')
            
            title_tag = soup.select_one('.stui-content__detail .title')
            title = title_tag.get_text(strip=True) if title_tag else ""
            
            pic_tag = soup.select_one('.stui-content__thumb img')
            pic = pic_tag.get('data-original', '') if pic_tag else ""
            if pic.startswith('//'):
                pic = 'https:' + pic
            elif pic.startswith('/'):
                pic = 'https://www.zlykw.com' + pic
                
            actor, director, remarks, desc = "", "", "", ""
            detail_p = soup.select('.stui-content__detail p')
            for p in detail_p:
                text = p.get_text(strip=True)
                if "主演" in text:
                    actor = text.replace("主演：", "").replace("主演:", "")
                elif "导演" in text:
                    director = text.replace("导演：", "").replace("导演:", "")
                elif "类型" in text or "分类" in text:
                    remarks = text
                    
            desc_tag = soup.select_one('.stui-pannel_detail .detail') or soup.select_one('.detail-content')
            if desc_tag:
                desc = desc_tag.get_text(strip=True)
                
            vod = {
                "vod_id": vod_id,
                "vod_name": title,
                "vod_pic": pic,
                "type_name": remarks,
                "vod_remarks": remarks,
                "vod_actor": actor,
                "vod_director": director,
                "vod_content": desc
            }
            
            play_froms = []
            play_urls = []
            panels = soup.select('.stui-pannel')
            source_idx = 1
            for panel in panels:
                playlist_ul = panel.select_one('ul.stui-content__playlist')
                if playlist_ul:
                    head = panel.select_one('.stui-pannel__head .title')
                    from_name = head.get_text(strip=True) if head else f"播放源 {source_idx}"
                    source_idx += 1
                    
                    links = playlist_ul.select('li a')
                    urls = []
                    for link in links:
                        name = link.get_text(strip=True)
                        href = link.get('href', '')
                        urls.append(f"{name}${href}")
                    
                    if urls:
                        play_froms.append(from_name)
                        play_urls.append("#".join(urls))
                        
            vod['vod_play_from'] = "$$$".join(play_froms)
            vod['vod_play_url'] = "$$$".join(play_urls)
            return {"list": [vod]}
        except Exception as e:
            return {"list": []}

    def searchContent(self, key, quick, pg='1'):
        search_url = "https://www.zlykw.com/vodsearch/-------------.html"
        headers = {
            "Accept-Encoding": "gzip, deflate",
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/116.0.0.0 Safari/537.36",
            "Origin": "https://www.zlykw.com",
            "Referer": "https://www.zlykw.com/vodsearch/-------------.html"
        }
        data = {
            "wd": key,
            "submit": ""
        }
        try:
            session = requests.Session()
            session.get(search_url, headers=headers, timeout=8)
            res = session.post(search_url, headers=headers, data=data, timeout=8)
            res.encoding = 'utf-8'
            
            vods = self.jar_list_from_html(res.text)
            return {"list": vods}
        except Exception as e:
            return {"list": []}

    def playerContent(self, flag, id, vip):
        if not id.startswith('http'):
            url = "https://www.zlykw.com" + id
        else:
            url = id
            
        headers = {
            "Accept-Encoding": "gzip, deflate",
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/116.0.0.0 Safari/537.36"
        }
        try:
            res = requests.get(url, headers=headers, timeout=8)
            res.encoding = 'utf-8'
            
            match = re.search(r'var\s+MacPlayer\s*=\s*({.*?});', res.text)
            if match:
                player_json = json.loads(match.group(1))
                play_url = player_json.get('url', '')
                
                parse = 1
                if play_url.startswith('http') and ('.m3u8' in play_url or '.mp4' in play_url):
                    parse = 0
                    
                return {
                    "parse": parse,
                    "url": play_url,
                    "header": {
                        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/116.0.0.0 Safari/537.36"
                    }
                }
            return {"parse": 1, "url": url, "header": ""}
        except Exception as e:
            return {"parse": 1, "url": url, "header": ""}
