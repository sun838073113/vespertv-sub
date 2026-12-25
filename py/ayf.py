                       
        
import json
import sys
import requests
import re
                                                        
try:
    from bs4 import BeautifulSoup
except ImportError:
    sys.exit("BeautifulSoup4 is required. Please install it via 'pip install beautifulsoup4'")

sys.path.append('..')
from base.spider import Spider

class Spider(Spider):
    def init(self, extend=""):
        self.host = "https://www.iyf.lv"
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Linux; Android 11; SAMSUNG SM-G973U) AppleWebKit/537.36 (KHTML, like Gecko) SamsungBrowser/14.2 Chrome/87.0.4280.141 Mobile Safari/537.36',
            'Referer': self.host + '/',
            'Origin': self.host,
            'Accept-Encoding': 'gzip, deflate'
        }

    def getName(self):
        return "爱壹帆"

    def isVideoFormat(self, url=''):
        return bool(re.search(r'\.(m3u8|mp4|flv|m4v)(?:$|[?#])', str(url or ''), re.I))

    def manualVideoCheck(self):
        return False

    def destroy(self):
        pass

    def homeContent(self, filter=False):
                                                                                      
        classes = [
            {"type_name": "更新", "type_id": "new"},
            {"type_name": "电影", "type_id": "1"},
            {"type_name": "剧集", "type_id": "2"},
            {"type_name": "综艺", "type_id": "3"},
            {"type_name": "动漫", "type_id": "4"}
           
           
        ]
                                                           
        try:
            lst=self.homeVideoContent().get('list',[])
        except Exception:
            lst=[]
        return {'class': classes, 'filters': {}, 'list': lst}

    def homeVideoContent(self):
                                                                                   
        try:
            html = self.fetch(self.host, headers=self.headers, timeout=10).text
            soup = BeautifulSoup(html, 'html.parser')
            
                                                                          
            items = soup.select('.tab-list.active a.module-poster-item.module-item')
            if not items:
                items = soup.select('a.module-poster-item.module-item')[:10]           
            
            vods = []
            for item in items:
                vod = self._parse_vod_item(item)
                if vod:
                    vods.append(vod)
            return {'list': vods}
        except Exception as e:
            return {'list': []}

    def categoryContent(self, tid='new', pg=1, filter=False, extend=None):
                    
                               
                               
                         
                                            
        
        url = ""
        if tid == 'new':
            url = f"{self.host}/label/new/"
        elif tid == 'hot':
            url = f"{self.host}/label/hot/"
        else:
            url = f"{self.host}/t/{tid}/"
            
        if int(pg) > 1:
            url += f"page/{pg}/"

        try:
            html = self.fetch(url, headers=self.headers, timeout=10).text
            soup = BeautifulSoup(html, 'html.parser')
            items = soup.select('a.module-poster-item.module-item')
            
            vods = []
            for item in items:
                vod = self._parse_vod_item(item)
                if vod:
                    vods.append(vod)
            
            return {
                'list': vods,
                'page': pg,
                'pagecount': 9999,
                'limit': 20,
                'total': 99999
            }
        except Exception as e:
            return {'list': []}

    def detailContent(self, ids=None):
                             
                   
                                         
                                            
                                
                                  
        
        try:
            if not ids:
                return {'list': []}
            url = str(ids[0])
            if not url.startswith('http'):
                url = self.host + url
                
            html = self.fetch(url, headers=self.headers, timeout=10).text
            soup = BeautifulSoup(html, 'html.parser')
            
            vod = {}
            vod['vod_id'] = ids[0]
            
                
            title_elem = soup.select_one('h1')
            vod['vod_name'] = title_elem.get_text(strip=True) if title_elem else "未知"
            
                           
            img_elem = soup.select_one('.module-info-poster img.lazyload')
            if not img_elem:
                img_elem = soup.select_one('.module-item-pic img.lazyload')
            if not img_elem:
                img_elem = soup.select_one('.lazyload')
            
            if img_elem:
                                              
                vod['vod_pic'] = img_elem.get('data-original') or img_elem.get('src') or ""
                           
                if vod['vod_pic'] and not vod['vod_pic'].startswith('http'):
                    vod['vod_pic'] = self.host + vod['vod_pic']
            else:
                vod['vod_pic'] = ""
            
                  
            desc_elem = soup.select_one('.module-info-introduction-content')
            vod['vod_content'] = desc_elem.get_text(strip=True) if desc_elem else ""
            
                    
            info_items = {}
            info_elems = soup.select('.module-info-item')
            for elem in info_elems:
                title_elem = elem.select_one('.module-info-item-title')
                content_elem = elem.select_one('.module-info-item-content')
                if title_elem and content_elem:
                    title = title_elem.get_text(strip=True).replace('：', '').replace(':', '')
                    info_items[title] = content_elem.get_text(strip=True)
            
                       
            vod['vod_actor'] = info_items.get('主演', '')
            vod['vod_director'] = info_items.get('导演', '')
            vod['vod_area'] = info_items.get('地区', '')
            vod['vod_year'] = info_items.get('年份', '') or info_items.get('上映', '')
            vod['vod_remarks'] = info_items.get('更新', '') or info_items.get('集数', '')
            
                        
            tabs = [t.get_text(strip=True) for t in soup.select('.module-tab-item')]
            play_lists = soup.select('.module-play-list')
            
            vod_play_from = []
            vod_play_url = []
            
            for i, play_list in enumerate(play_lists):
                                                                         
                from_name = tabs[i] if i < len(tabs) else f"线路{i+1}"
                vod_play_from.append(from_name)
                
                links = []
                for a in play_list.select('a'):
                    name = a.get_text(strip=True)
                    href = a.get('href')
                    if href:
                        if not href.startswith('http'):
                            href = self.host + href
                        links.append(f"{name}${href}")
                
                if links:
                    vod_play_url.append("#".join(links))
            
            if vod_play_from and vod_play_url:
                vod['vod_play_from'] = "$$$".join(vod_play_from)
                vod['vod_play_url'] = "$$$".join(vod_play_url)
            
            return {'list': [vod]}
        except Exception as e:
            return {'list': []}

    def searchContent(self, key='', quick=False, pg='1'):
                                           
        from urllib.parse import quote
        url = f"{self.host}/s/{quote(str(key))}-------------.html"
        if int(pg) > 1:
            url += f"page/{pg}/"

        try:
            html = self.fetch(url, headers=self.headers, timeout=10).text
            soup = BeautifulSoup(html, 'html.parser')
            
                       
            items = soup.select('.module-search-item, .module-poster-item, .module-item')
            if not items:
                items = soup.select('a[href*="/iyftv/"]')
            
            vods = []
            for item in items:
                vod = self._parse_vod_item(item, is_search=True)
                if vod and vod.get('vod_id'):
                    vods.append(vod)
            
            return {'list': vods, 'page': pg}
        except Exception as e:
            return {'list': []}

    def playerContent(self, flag='', id='', vipFlags=None):
                       
                        
                       
        
        url = str(id or '')
        if not url.startswith('http'):
            url = self.host + url
            
        try:
            html = self.fetch(url, headers=self.headers, timeout=10).text
            
                           
            player_match = re.search(r'var player_aaaa=({[^;]+});', html)
            if player_match:
                try:
                    player_data = json.loads(player_match.group(1))
                    if player_data.get('url'):
                        return {'parse': 0, 'url': player_data['url'], 'header': self.headers}
                except:
                    pass
            
                      
            m3u8_match = re.search(r'(https?://[^\s"\'<>]+\.m3u8[^\s"\'<>]*)', html)
            if m3u8_match:
                return {'parse': 0, 'url': m3u8_match.group(1), 'header': self.headers}
            
            mp4_match = re.search(r'(https?://[^\s"\'<>]+\.(mp4|m4a)[^\s"\'<>]*)', html)
            if mp4_match:
                return {'parse': 0, 'url': mp4_match.group(1), 'header': self.headers}
                
                                                                      
            return {'parse': 1, 'url': url, 'header': self.headers}
            
        except Exception as e:
            return {'parse': 1, 'url': url, 'header': self.headers}

    def _parse_vod_item(self, item, is_search=False):
                                                                  
        try:
            link = item if item.name == 'a' else item.select_one('a')
            if not link:
                return {}
                
            url = link.get('href')
            if not url:
                return {}
            
                             
            pic = ""
                     
            img_selectors = [
                '.lazyload',
                '.module-item-pic img',
                '.module-item-cover img',
                'img'
            ]
            
            for selector in img_selectors:
                img_elem = item.select_one(selector)
                if img_elem:
                                                  
                    pic = img_elem.get('data-original') or img_elem.get('src') or ""
                    if pic:
                        break
            
                       
            if pic and not pic.startswith('http'):
                pic = self.host + pic
            
                
            title = ""
            if is_search:
                title_selectors = ['.module-card-item-title', '.module-poster-item-title', '.module-item-title']
                for selector in title_selectors:
                    title_elem = item.select_one(selector)
                    if title_elem:
                        title = title_elem.get_text(strip=True)
                        break
            else:
                title = link.get('title') or ""
                if not title:
                    title_elem = item.select_one('.module-poster-item-title')
                    title = title_elem.get_text(strip=True) if title_elem else ""
            
                     
            remarks = ""
            remarks_selectors = ['.module-item-note', '.module-card-item-note', '.pic-text']
            for selector in remarks_selectors:
                remarks_elem = item.select_one(selector)
                if remarks_elem:
                    remarks = remarks_elem.get_text(strip=True)
                    break

            return {
                'vod_id': url,
                'vod_name': title,
                'vod_pic': pic,
                'vod_remarks': remarks
            }
        except Exception as e:
            return {}

    def localProxy(self, param=None):
        return [404, 'text/plain', b'']
