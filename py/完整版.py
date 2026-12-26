import json
import requests
import re
import urllib3
import base64
import urllib.parse
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
try:
    from base.spider import Spider
except ImportError:
    class Spider:
        def init(self, extend=""): pass
class Spider(Spider):
    def init(self, extend=""):
        self.api = "https://gnjk1.spylbx.com"
        self.fallback_api = "https://gnjk2.spylbx.com"
        self.tabs_config = {
            33: '直播',
            34: '短视频',
            35: '福利姬',
            28: '家庭乱',
            3: '热点',
            8: '华语原创',
            22: '国产精选',
            12: '日本AV',
            17: '日本无码',
            10: 'AV保存',
            51: '里番3',
            19: '国产传媒',
            23: '香蕉视频',
            16: '里番',
            20: '综艺',
            24: '黑料',
             26: '热门',
             39: '欧美',
        }
        print(f"[Spider] 初始化，API: {self.api}")
        print(f"[Spider] 已配置 {len(self.tabs_config)} 个tab分类")
    def getHeaders(self):
        return {
            "User-Agent": "okhttp/3.12.1",
            "Accept": "*/*",
            "Connection": "keep-alive",
            "Accept-Encoding": "gzip, deflate"
        }
    def getName(self):
        return "视频聚合"
    def isVideoFormat(self, url):
        pass
    def manualVideoCheck(self):
        pass
    def destroy(self):
        pass
    def _decode_response(self, text):
        if not text:
            return {}
        try:
            decoded = base64.b64decode(text).decode('utf-8')
            return json.loads(decoded)
        except:
            pass
        try:
            return json.loads(text)
        except:
            return {}
    def _build_class_array(self, filters_dict):
        class_array = [0, 0, 0, 0, 0, 0, 0, 0]
        for key, value in filters_dict.items():
            if key.startswith('group') and value:
                try:
                    group_idx = int(key.replace('group', ''))
                    class_array[group_idx] = int(value)
                except:
                    pass
        return class_array
    def _get_tab_categories(self, tab_id):
        categories = []
        try:
            url = f"{self.fallback_api}/api/visualization/get?uid=1&tab_id={tab_id}"
            print(f"[Tab{tab_id}] 请求分类: {url}")
            res = requests.get(url, headers=self.getHeaders(), verify=False, timeout=10)
            if res.status_code != 200:
                print(f"[Tab{tab_id}] HTTP {res.status_code}")
                return categories
            data = self._decode_response(res.text)
            if not data or 'data' not in data:
                print(f"[Tab{tab_id}] 数据格式错误")
                return categories
            for module in data['data']:
                if module.get('type') == 'ad240':
                    continue
                category_name = module.get('name') or module.get('desc', '')
                source_id = module.get('sourceId', '')
                if category_name and source_id:
                    categories.append({
                        'name': category_name,
                        'id': str(source_id)
                    })
            print(f"[Tab{tab_id}] 找到 {len(categories)} 个分类")
        except Exception as e:
            print(f"[Tab{tab_id}] 错误: {e}")
        return categories
    def _get_category_videos(self, source_id, page=1):
        videos = []
        try:
            url = f"{self.fallback_api}/api/zone/videolist?uid=1&id={source_id}&page={page}"
            print(f"[视频列表] 请求URL: {url}")
            res = requests.get(url, headers=self.getHeaders(), verify=False, timeout=10)
            if res.status_code != 200:
                print(f"[视频列表] HTTP {res.status_code}")
                return videos
            data = self._decode_response(res.text)
            if not data or 'data' not in data:
                print(f"[视频列表] 数据格式错误")
                return videos
            video_list = data['data'].get('list', [])
            print(f"[视频列表] sourceId={source_id}, 找到 {len(video_list)} 个视频")
            for item in video_list:
                vid = item.get('id')
                title = item.get('name', '')
                img = item.get('img', '')
                time_len = item.get('time_len', '')
                is_vip = item.get('is_vip', 0)
                plays = item.get('plays', '')
                if not vid or not title:
                    continue
                remark = time_len
                if is_vip == 1:
                    remark += " ☀"
                if plays:
                    remark = f"{plays} | {remark}"
                videos.append({
                    'vod_id': str(vid),
                    'vod_name': title,
                    'vod_pic': img,
                    'vod_remarks': remark
                })
        except Exception as e:
            print(f"[视频列表] 错误: {e}")
            import traceback
            traceback.print_exc()
        return videos
    def homeContent(self, filter):
        result = {}
        classes = []
        filters = {}
        print("[首页] 开始获取分类和筛选器")
        try:
            url = f"{self.api}/api/video/video_class"
            print(f"[首页] 请求片库分类URL: {url}")
            res = requests.get(url, headers=self.getHeaders(), verify=False, timeout=10)
            library_filters = []
            if res.status_code == 200:
                data = self._decode_response(res.text)
                if data and 'data' in data and 'list' in data['data']:
                    category_groups = data['data']['list']
                    print(f"[首页] 找到 {len(category_groups)} 个片库分类组")
                    group_names = [
                        "国产片", "家庭乱伦", "91原创", "网黄",
                        "日本片", "欧美片", "排序", "类型"
                    ]
                    for group_idx, group in enumerate(category_groups):
                        if group_idx >= len(group_names):
                            break
                        group_name = group_names[group_idx]
                        filter_values = []
                        for item in group:
                            name = item.get('name')
                            cid = str(item.get('id'))
                            if name and cid:
                                filter_values.append({
                                    'n': name,
                                    'v': cid
                                })
                        if filter_values:
                            library_filters.append({
                                'key': f'group{group_idx}',
                                'name': group_name,
                                'value': filter_values
                            })
            classes.append({'type_name': '片库', 'type_id': 'library'})
            filters['library'] = library_filters
            print(f"[首页] 片库: {len(library_filters)} 组筛选器")
            for tab_id, tab_name in self.tabs_config.items():
                print(f"[首页] 处理 tab_id={tab_id}: {tab_name}")
                categories = self._get_tab_categories(tab_id)
                if not categories:
                    print(f"[首页] tab_id={tab_id} 没有分类，跳过")
                    continue
                type_id = f'tab_{tab_id}'
                classes.append({
                    'type_name': tab_name,
                    'type_id': type_id
                })
                filter_values = []
                for cat in categories:
                    filter_values.append({
                        'n': cat['name'],
                        'v': cat['id']
                    })
                filters[type_id] = [{
                    'key': 'category',
                    'name': '分类',
                    'value': filter_values
                }]
                print(f"[首页] {tab_name}: {len(categories)} 个子分类")
            print(f"[首页] 完成：共 {len(classes)} 个主分类")
        except Exception as e:
            print(f"[首页] 错误: {e}")
            import traceback
            traceback.print_exc()
            classes = [{'type_name': '片库', 'type_id': 'library'}]
            filters = {}
        result['class'] = classes
        result['filters'] = filters
        result['list'] = self.homeVideoContent().get('list', [])
        return result
    def homeVideoContent(self):
        videos = []
        print("[推荐] 开始获取推荐视频")
        try:
            url = f"{self.api}/api/short_movie_info?uid=1"
            print(f"[推荐] 请求URL: {url}")
            res = requests.get(url, headers=self.getHeaders(), verify=False, timeout=10)
            if res.status_code != 200:
                return {'list': videos}
            data = self._decode_response(res.text)
            if 'data' in data and 'video_info' in data['data']:
                video_list = data['data']['video_info']
                for item in video_list:
                    if item.get('type') == 1:
                        continue
                    vid = item.get('video_id')
                    if not vid:
                        continue
                    title = item.get('name', '')
                    img = item.get('image') or item.get('img', '')
                    remark = item.get('time_len', '')
                    videos.append({
                        'vod_id': str(vid),
                        'vod_name': title,
                        'vod_pic': img,
                        'vod_remarks': remark
                    })
                print(f"[推荐] 返回 {len(videos)} 个视频")
        except Exception as e:
            print(f"[推荐] 错误: {e}")
        return {'list': videos}
    def categoryContent(self, tid, pg, filter, extend):
        result = {}
        videos = []
        print(f"[分类] tid={tid}, page={pg}")
        print(f"[分类] 筛选条件 extend={extend}")
        try:
            if tid == 'library':
                class_array = self._build_class_array(extend)
                class_param = json.dumps(class_array)
                url = f"{self.api}/api/video/video_class_search?class={urllib.parse.quote(class_param)}&page={pg}"
                print(f"[片库] class数组={class_param}")
                print(f"[片库] 请求URL: {url}")
                res = requests.get(url, headers=self.getHeaders(), verify=False, timeout=10)
                print(f"[片库] HTTP状态码: {res.status_code}")
                if res.status_code != 200:
                    result['list'] = videos
                    result['page'] = int(pg)
                    result['pagecount'] = int(pg)
                    result['limit'] = 20
                    result['total'] = 0
                    return result
                json_data = self._decode_response(res.text)
                data_list = []
                if 'data' in json_data and 'list' in json_data['data']:
                    data_list = json_data['data']['list']
                print(f"[片库] 找到 {len(data_list)} 个视频")
                for item in data_list:
                    vid = item.get('id')
                    title = item.get('name')
                    img = item.get('image')
                    time_len = item.get('time_len', '')
                    if not title or not vid:
                        continue
                    remark = time_len
                    if str(item.get('is_vip')) == "1":
                        remark += " ☀"
                    videos.append({
                        'vod_id': str(vid),
                        'vod_name': title,
                        'vod_pic': img,
                        'vod_remarks': remark
                    })
            elif tid.startswith('tab_'):
                tab_id = int(tid.replace('tab_', ''))
                print(f"[分类] 检测到tab分类: tab_id={tab_id}")
                source_id = extend.get('category', '')
                if not source_id:
                    print(f"[分类] 未指定分类，获取第一个分类")
                    categories = self._get_tab_categories(tab_id)
                    if categories:
                        source_id = categories[0]['id']
                        print(f"[分类] 使用默认分类: {categories[0]['name']} (id={source_id})")
                    else:
                        print(f"[分类] 无法获取分类列表")
                        result['list'] = []
                        result['page'] = 1
                        result['pagecount'] = 1
                        result['limit'] = 0
                        result['total'] = 0
                        return result
                print(f"[分类] 获取分类 {source_id} 的视频")
                videos = self._get_category_videos(source_id, page=int(pg))
                print(f"[分类] 返回 {len(videos)} 个视频")
        except Exception as e:
            print(f"[分类] 错误: {e}")
            import traceback
            traceback.print_exc()
        result['list'] = videos
        result['page'] = int(pg)
        if tid.startswith('tab_'):
            result['pagecount'] = 999 if len(videos) > 0 else int(pg)
            result['limit'] = 10
            result['total'] = 9999
        else:
            result['pagecount'] = 999 if len(videos) > 0 else int(pg)
            result['limit'] = 20
            result['total'] = 9999
        return result
    def detailContent(self, ids):
        vid = ids[0] if isinstance(ids, list) else ids
        print(f"[详情] vid={vid}")
        try:
            url = f"{self.api}/api/video/info?uid=1&vid={vid}"
            print(f"[详情] 请求URL: {url}")
            res = requests.get(url, headers=self.getHeaders(), verify=False, timeout=10)
            if res.status_code != 200:
                raise Exception(f"HTTP {res.status_code}")
            data = self._decode_response(res.text)
            if not data or 'data' not in data:
                raise Exception("数据格式错误")
            info = data['data'].get('info', {})
            title = info.get('name') or '未知标题'
            pic = info.get('img') or info.get('image') or ''
            desc = info.get('desc') or ''
            play_url = ""
            media = data['data'].get('media', {})
            if media:
                if 'free_media_url' in media and media['free_media_url']:
                    play_url = media['free_media_url']
                elif 'media_url' in media and isinstance(media['media_url'], list) and len(media['media_url']) > 0:
                    play_url = media['media_url'][0].get('src') or media['media_url'][0].get('url') or ''
            if not play_url and 'media_url' in info:
                play_url = info['media_url']
            print(f"[详情] 播放URL: {play_url[:80]}..." if play_url else "[详情] 无播放地址")
            vod = {
                'vod_id': str(vid),
                'vod_name': title,
                'vod_pic': pic,
                'vod_content': desc,
                'type_name': '视频',
                'vod_play_from': '默认',
                'vod_play_url': f"播放${play_url}" if play_url else "无地址$"
            }
            return {'list': [vod]}
        except Exception as e:
            print(f"[详情] 错误: {e}")
        return {
            'list': [{
                'vod_id': str(vid),
                'vod_name': '获取失败',
                'vod_pic': '',
                'vod_play_from': '默认',
                'vod_play_url': '错误$'
            }]
        }
    def searchContent(self, key, quick, pg="1"):
        videos = []
        print(f"[搜索] 关键词={key}, page={pg}")
        try:
            url = f"{self.api}/api/video/video_search?keyword={urllib.parse.quote(key)}&page={pg}"
            print(f"[搜索] 请求URL: {url}")
            res = requests.get(url, headers=self.getHeaders(), verify=False, timeout=10)
            if res.status_code != 200:
                return {'list': videos}
            json_data = self._decode_response(res.text)
            data_list = []
            if 'data' in json_data:
                d = json_data['data']
                if isinstance(d, list):
                    data_list = d
                elif isinstance(d, dict) and 'list' in d:
                    data_list = d['list']
            print(f"[搜索] 找到 {len(data_list)} 条")
            for item in data_list:
                title = item.get('name') or item.get('title')
                vid = item.get('id')
                img = item.get('image') or item.get('img')
                if not title or not vid:
                    continue
                videos.append({
                    'vod_id': str(vid),
                    'vod_name': title,
                    'vod_pic': img,
                    'vod_remarks': item.get('time_len') or ''
                })
            print(f"[搜索] 返回 {len(videos)} 条")
        except Exception as e:
            print(f"[搜索] 错误: {e}")
        return {'list': videos}
    def playerContent(self, flag, id, vipFlags):
        return {
            'parse': 0,
            'url': id,
            'header': {
                'User-Agent': 'okhttp/3.12.1',
                'Referer': self.api
            }
        }
    def localProxy(self, param):
        pass
