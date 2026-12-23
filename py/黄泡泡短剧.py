import base64
import json
import re
import sys
import time
import uuid
from urllib.parse import quote
import requests

try:
    from base.spider import Spider as _BaseSpider
except Exception:
    try:
        sys.path.append("..")
        from base.spider import Spider as _BaseSpider
    except Exception:
        class _BaseSpider:
            pass

_BRAND_B64 = "VEct54G16aOO"
SITE = "https://hppdrama.com"
API = SITE + "/consumer/api/v1"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"
MEDIA_UA = UA
CATEGORY_TREE = [{'type_id': 'all', 'type_name': '全部', 'subcategories': None, 'groups': [{'key': 'category_id', 'name': '体裁', 'value': [['原创', '原创'], ['真人', '七猫原创'], ['AI漫剧', 'AI漫剧'], ['魔改', '二次元'], ['海外短剧', '海外短剧']]}, {'key': 'tag', 'name': '剧情', 'value': [['都市', '都市'], ['乡村', '乡村'], ['逆袭', '逆袭'], ['古装', '古装'], ['权谋', '权谋'], ['甜宠', '甜宠'], ['霸总', '霸总'], ['校园', '校园'], ['青春', '青春'], ['悬疑', '悬疑'], ['科幻', '科幻'], ['恋爱', '恋爱'], ['奇幻', '奇幻'], ['玄幻', '玄幻'], ['轻松', '轻松'], ['末日', '末日'], ['女强', '女强'], ['机甲', '机甲'], ['热血', '热血'], ['魔法', '魔法'], ['日常', '日常'], ['重生', '重生'], ['穿越', '穿越'], ['闪婚', '闪婚'], ['豪门', '豪门'], ['替身', '替身'], ['甜虐', '甜虐'], ['宫廷', '宫廷'], ['仙侠', '仙侠'], ['国风', '国风'], ['现代', '现代'], ['职场', '职场'], ['系统', '系统'], ['异能', '异能'], ['异术', '异术'], ['超能', '超能'], ['暧昧', '暧昧'], ['复仇', '复仇'], ['犯罪', '犯罪'], ['反差', '反差'], ['末世', '末世'], ['后宫', '后宫'], ['禁忌', '禁忌'], ['大神精选', '大神精选'], ['古代', '古代'], ['武侠', '武侠'], ['堕落', '堕落'], ['调教', '调教'], ['偷情', '偷情'], ['伦理', '伦理'], ['修仙', '修仙'], ['家庭', '家庭'], ['跨物种', '跨物种'], ['凌辱', '凌辱'], ['出轨', '出轨'], ['同志', '同志'], ['军旅', '军旅'], ['探花', '探花']]}, {'key': 'adult', 'name': '成人', 'value': [['野战', '野战'], ['吞精', '吞精'], ['偷拍', '偷拍'], ['探穴', '探穴'], ['双飞', '双飞'], ['人妻', '人妻'], ['群p', '群p'], ['强奸', '强奸'], ['喷水', '喷水'], ['嫩逼', '嫩逼'], ['内射', '内射'], ['迷奸', '迷奸'], ['绿帽', '绿帽'], ['乱伦', '乱伦'], ['巨乳', '巨乳'], ['后入', '后入'], ['大肉棒', '大肉棒'], ['处女', '处女'], ['出轨', '出轨'], ['痴汉', '痴汉'], ['白虎', '白虎']]}, {'key': 'access', 'name': '资费', 'value': [['会员', 'vip'], ['金币', 'coins'], ['免费', 'free']]}, {'key': 'sort', 'name': '排序', 'value': [['本周必看', 'weekly'], ['热度最高', 'today'], ['新热', 'new'], ['最多收藏', 'favorites']]}, {'key': 'audience', 'name': '受众', 'value': [['男频', 'male'], ['女频', 'female']]}]}, {'type_id': '原创', 'type_name': '原创', 'subcategories': None, 'groups': [{'key': 'tag', 'name': '剧情', 'value': [['都市', '都市'], ['乡村', '乡村'], ['逆袭', '逆袭'], ['古装', '古装'], ['权谋', '权谋'], ['甜宠', '甜宠'], ['霸总', '霸总'], ['校园', '校园'], ['青春', '青春'], ['悬疑', '悬疑'], ['科幻', '科幻'], ['恋爱', '恋爱'], ['奇幻', '奇幻'], ['玄幻', '玄幻'], ['轻松', '轻松'], ['末日', '末日'], ['女强', '女强'], ['机甲', '机甲'], ['热血', '热血'], ['魔法', '魔法'], ['日常', '日常'], ['重生', '重生'], ['穿越', '穿越'], ['闪婚', '闪婚'], ['豪门', '豪门'], ['替身', '替身'], ['甜虐', '甜虐'], ['宫廷', '宫廷'], ['仙侠', '仙侠'], ['国风', '国风'], ['现代', '现代'], ['职场', '职场'], ['系统', '系统'], ['异能', '异能'], ['异术', '异术'], ['超能', '超能'], ['暧昧', '暧昧'], ['复仇', '复仇'], ['犯罪', '犯罪'], ['反差', '反差'], ['末世', '末世'], ['后宫', '后宫'], ['禁忌', '禁忌'], ['大神精选', '大神精选'], ['古代', '古代'], ['武侠', '武侠'], ['堕落', '堕落'], ['调教', '调教'], ['偷情', '偷情'], ['伦理', '伦理'], ['修仙', '修仙'], ['家庭', '家庭'], ['跨物种', '跨物种'], ['凌辱', '凌辱'], ['出轨', '出轨'], ['同志', '同志'], ['军旅', '军旅'], ['探花', '探花']]}, {'key': 'adult', 'name': '成人', 'value': [['野战', '野战'], ['吞精', '吞精'], ['偷拍', '偷拍'], ['探穴', '探穴'], ['双飞', '双飞'], ['人妻', '人妻'], ['群p', '群p'], ['强奸', '强奸'], ['喷水', '喷水'], ['嫩逼', '嫩逼'], ['内射', '内射'], ['迷奸', '迷奸'], ['绿帽', '绿帽'], ['乱伦', '乱伦'], ['巨乳', '巨乳'], ['后入', '后入'], ['大肉棒', '大肉棒'], ['处女', '处女'], ['出轨', '出轨'], ['痴汉', '痴汉'], ['白虎', '白虎']]}, {'key': 'access', 'name': '资费', 'value': [['会员', 'vip'], ['金币', 'coins'], ['免费', 'free']]}, {'key': 'sort', 'name': '排序', 'value': [['本周必看', 'weekly'], ['热度最高', 'today'], ['新热', 'new'], ['最多收藏', 'favorites']]}, {'key': 'audience', 'name': '受众', 'value': [['男频', 'male'], ['女频', 'female']]}]}, {'type_id': '七猫原创', 'type_name': '真人', 'subcategories': None, 'groups': [{'key': 'tag', 'name': '剧情', 'value': [['都市', '都市'], ['乡村', '乡村'], ['逆袭', '逆袭'], ['古装', '古装'], ['权谋', '权谋'], ['甜宠', '甜宠'], ['霸总', '霸总'], ['校园', '校园'], ['青春', '青春'], ['悬疑', '悬疑'], ['科幻', '科幻'], ['恋爱', '恋爱'], ['奇幻', '奇幻'], ['玄幻', '玄幻'], ['轻松', '轻松'], ['末日', '末日'], ['女强', '女强'], ['机甲', '机甲'], ['热血', '热血'], ['魔法', '魔法'], ['日常', '日常'], ['重生', '重生'], ['穿越', '穿越'], ['闪婚', '闪婚'], ['豪门', '豪门'], ['替身', '替身'], ['甜虐', '甜虐'], ['宫廷', '宫廷'], ['仙侠', '仙侠'], ['国风', '国风'], ['现代', '现代'], ['职场', '职场'], ['系统', '系统'], ['异能', '异能'], ['异术', '异术'], ['超能', '超能'], ['暧昧', '暧昧'], ['复仇', '复仇'], ['犯罪', '犯罪'], ['反差', '反差'], ['末世', '末世'], ['后宫', '后宫'], ['禁忌', '禁忌'], ['大神精选', '大神精选'], ['古代', '古代'], ['武侠', '武侠'], ['堕落', '堕落'], ['调教', '调教'], ['偷情', '偷情'], ['伦理', '伦理'], ['修仙', '修仙'], ['家庭', '家庭'], ['跨物种', '跨物种'], ['凌辱', '凌辱'], ['出轨', '出轨'], ['同志', '同志'], ['军旅', '军旅'], ['探花', '探花']]}, {'key': 'adult', 'name': '成人', 'value': [['野战', '野战'], ['吞精', '吞精'], ['偷拍', '偷拍'], ['探穴', '探穴'], ['双飞', '双飞'], ['人妻', '人妻'], ['群p', '群p'], ['强奸', '强奸'], ['喷水', '喷水'], ['嫩逼', '嫩逼'], ['内射', '内射'], ['迷奸', '迷奸'], ['绿帽', '绿帽'], ['乱伦', '乱伦'], ['巨乳', '巨乳'], ['后入', '后入'], ['大肉棒', '大肉棒'], ['处女', '处女'], ['出轨', '出轨'], ['痴汉', '痴汉'], ['白虎', '白虎']]}, {'key': 'access', 'name': '资费', 'value': [['会员', 'vip'], ['金币', 'coins'], ['免费', 'free']]}, {'key': 'sort', 'name': '排序', 'value': [['本周必看', 'weekly'], ['热度最高', 'today'], ['新热', 'new'], ['最多收藏', 'favorites']]}, {'key': 'audience', 'name': '受众', 'value': [['男频', 'male'], ['女频', 'female']]}]}, {'type_id': 'AI漫剧', 'type_name': 'AI漫剧', 'subcategories': None, 'groups': [{'key': 'tag', 'name': '剧情', 'value': [['都市', '都市'], ['乡村', '乡村'], ['逆袭', '逆袭'], ['古装', '古装'], ['权谋', '权谋'], ['甜宠', '甜宠'], ['霸总', '霸总'], ['校园', '校园'], ['青春', '青春'], ['悬疑', '悬疑'], ['科幻', '科幻'], ['恋爱', '恋爱'], ['奇幻', '奇幻'], ['玄幻', '玄幻'], ['轻松', '轻松'], ['末日', '末日'], ['女强', '女强'], ['机甲', '机甲'], ['热血', '热血'], ['魔法', '魔法'], ['日常', '日常'], ['重生', '重生'], ['穿越', '穿越'], ['闪婚', '闪婚'], ['豪门', '豪门'], ['替身', '替身'], ['甜虐', '甜虐'], ['宫廷', '宫廷'], ['仙侠', '仙侠'], ['国风', '国风'], ['现代', '现代'], ['职场', '职场'], ['系统', '系统'], ['异能', '异能'], ['异术', '异术'], ['超能', '超能'], ['暧昧', '暧昧'], ['复仇', '复仇'], ['犯罪', '犯罪'], ['反差', '反差'], ['末世', '末世'], ['后宫', '后宫'], ['禁忌', '禁忌'], ['大神精选', '大神精选'], ['古代', '古代'], ['武侠', '武侠'], ['堕落', '堕落'], ['调教', '调教'], ['偷情', '偷情'], ['伦理', '伦理'], ['修仙', '修仙'], ['家庭', '家庭'], ['跨物种', '跨物种'], ['凌辱', '凌辱'], ['出轨', '出轨'], ['同志', '同志'], ['军旅', '军旅'], ['探花', '探花']]}, {'key': 'adult', 'name': '成人', 'value': [['野战', '野战'], ['吞精', '吞精'], ['偷拍', '偷拍'], ['探穴', '探穴'], ['双飞', '双飞'], ['人妻', '人妻'], ['群p', '群p'], ['强奸', '强奸'], ['喷水', '喷水'], ['嫩逼', '嫩逼'], ['内射', '内射'], ['迷奸', '迷奸'], ['绿帽', '绿帽'], ['乱伦', '乱伦'], ['巨乳', '巨乳'], ['后入', '后入'], ['大肉棒', '大肉棒'], ['处女', '处女'], ['出轨', '出轨'], ['痴汉', '痴汉'], ['白虎', '白虎']]}, {'key': 'access', 'name': '资费', 'value': [['会员', 'vip'], ['金币', 'coins'], ['免费', 'free']]}, {'key': 'sort', 'name': '排序', 'value': [['本周必看', 'weekly'], ['热度最高', 'today'], ['新热', 'new'], ['最多收藏', 'favorites']]}, {'key': 'audience', 'name': '受众', 'value': [['男频', 'male'], ['女频', 'female']]}]}, {'type_id': '二次元', 'type_name': '魔改', 'subcategories': None, 'groups': [{'key': 'tag', 'name': '剧情', 'value': [['都市', '都市'], ['乡村', '乡村'], ['逆袭', '逆袭'], ['古装', '古装'], ['权谋', '权谋'], ['甜宠', '甜宠'], ['霸总', '霸总'], ['校园', '校园'], ['青春', '青春'], ['悬疑', '悬疑'], ['科幻', '科幻'], ['恋爱', '恋爱'], ['奇幻', '奇幻'], ['玄幻', '玄幻'], ['轻松', '轻松'], ['末日', '末日'], ['女强', '女强'], ['机甲', '机甲'], ['热血', '热血'], ['魔法', '魔法'], ['日常', '日常'], ['重生', '重生'], ['穿越', '穿越'], ['闪婚', '闪婚'], ['豪门', '豪门'], ['替身', '替身'], ['甜虐', '甜虐'], ['宫廷', '宫廷'], ['仙侠', '仙侠'], ['国风', '国风'], ['现代', '现代'], ['职场', '职场'], ['系统', '系统'], ['异能', '异能'], ['异术', '异术'], ['超能', '超能'], ['暧昧', '暧昧'], ['复仇', '复仇'], ['犯罪', '犯罪'], ['反差', '反差'], ['末世', '末世'], ['后宫', '后宫'], ['禁忌', '禁忌'], ['大神精选', '大神精选'], ['古代', '古代'], ['武侠', '武侠'], ['堕落', '堕落'], ['调教', '调教'], ['偷情', '偷情'], ['伦理', '伦理'], ['修仙', '修仙'], ['家庭', '家庭'], ['跨物种', '跨物种'], ['凌辱', '凌辱'], ['出轨', '出轨'], ['同志', '同志'], ['军旅', '军旅'], ['探花', '探花']]}, {'key': 'adult', 'name': '成人', 'value': [['野战', '野战'], ['吞精', '吞精'], ['偷拍', '偷拍'], ['探穴', '探穴'], ['双飞', '双飞'], ['人妻', '人妻'], ['群p', '群p'], ['强奸', '强奸'], ['喷水', '喷水'], ['嫩逼', '嫩逼'], ['内射', '内射'], ['迷奸', '迷奸'], ['绿帽', '绿帽'], ['乱伦', '乱伦'], ['巨乳', '巨乳'], ['后入', '后入'], ['大肉棒', '大肉棒'], ['处女', '处女'], ['出轨', '出轨'], ['痴汉', '痴汉'], ['白虎', '白虎']]}, {'key': 'access', 'name': '资费', 'value': [['会员', 'vip'], ['金币', 'coins'], ['免费', 'free']]}, {'key': 'sort', 'name': '排序', 'value': [['本周必看', 'weekly'], ['热度最高', 'today'], ['新热', 'new'], ['最多收藏', 'favorites']]}, {'key': 'audience', 'name': '受众', 'value': [['男频', 'male'], ['女频', 'female']]}]}, {'type_id': '海外短剧', 'type_name': '海外短剧', 'subcategories': None, 'groups': [{'key': 'tag', 'name': '剧情', 'value': [['都市', '都市'], ['乡村', '乡村'], ['逆袭', '逆袭'], ['古装', '古装'], ['权谋', '权谋'], ['甜宠', '甜宠'], ['霸总', '霸总'], ['校园', '校园'], ['青春', '青春'], ['悬疑', '悬疑'], ['科幻', '科幻'], ['恋爱', '恋爱'], ['奇幻', '奇幻'], ['玄幻', '玄幻'], ['轻松', '轻松'], ['末日', '末日'], ['女强', '女强'], ['机甲', '机甲'], ['热血', '热血'], ['魔法', '魔法'], ['日常', '日常'], ['重生', '重生'], ['穿越', '穿越'], ['闪婚', '闪婚'], ['豪门', '豪门'], ['替身', '替身'], ['甜虐', '甜虐'], ['宫廷', '宫廷'], ['仙侠', '仙侠'], ['国风', '国风'], ['现代', '现代'], ['职场', '职场'], ['系统', '系统'], ['异能', '异能'], ['异术', '异术'], ['超能', '超能'], ['暧昧', '暧昧'], ['复仇', '复仇'], ['犯罪', '犯罪'], ['反差', '反差'], ['末世', '末世'], ['后宫', '后宫'], ['禁忌', '禁忌'], ['大神精选', '大神精选'], ['古代', '古代'], ['武侠', '武侠'], ['堕落', '堕落'], ['调教', '调教'], ['偷情', '偷情'], ['伦理', '伦理'], ['修仙', '修仙'], ['家庭', '家庭'], ['跨物种', '跨物种'], ['凌辱', '凌辱'], ['出轨', '出轨'], ['同志', '同志'], ['军旅', '军旅'], ['探花', '探花']]}, {'key': 'adult', 'name': '成人', 'value': [['野战', '野战'], ['吞精', '吞精'], ['偷拍', '偷拍'], ['探穴', '探穴'], ['双飞', '双飞'], ['人妻', '人妻'], ['群p', '群p'], ['强奸', '强奸'], ['喷水', '喷水'], ['嫩逼', '嫩逼'], ['内射', '内射'], ['迷奸', '迷奸'], ['绿帽', '绿帽'], ['乱伦', '乱伦'], ['巨乳', '巨乳'], ['后入', '后入'], ['大肉棒', '大肉棒'], ['处女', '处女'], ['出轨', '出轨'], ['痴汉', '痴汉'], ['白虎', '白虎']]}, {'key': 'access', 'name': '资费', 'value': [['会员', 'vip'], ['金币', 'coins'], ['免费', 'free']]}, {'key': 'sort', 'name': '排序', 'value': [['本周必看', 'weekly'], ['热度最高', 'today'], ['新热', 'new'], ['最多收藏', 'favorites']]}, {'key': 'audience', 'name': '受众', 'value': [['男频', 'male'], ['女频', 'female']]}]}]
LEGACY_TID = {}
_DEVICE = [""]
_SESSION = [None]


def _brand():
    return base64.b64decode(_BRAND_B64).decode("utf-8")


def _brand_mark(remark):
    brand = _brand()
    text = re.sub(r"[\s\u3000\u00a0]+", " ", str(remark or "")).strip()
    if not text:
        return brand
    if text.startswith(brand):
        return text
    return brand + " · " + text


def _stamp(result):
    rows = result.get("list") if isinstance(result, dict) else None
    if isinstance(rows, list):
        for row in rows:
            if isinstance(row, dict):
                row["vod_remarks"] = _brand_mark(row.get("vod_remarks"))
    return result


def _device():
    if not _DEVICE[0]:
        _DEVICE[0] = str(uuid.uuid4())
    return _DEVICE[0]


def _session():
    if _SESSION[0] is None:
        s = requests.Session()
        s.headers.update({
            "User-Agent": UA,
            "Accept-Language": "zh-CN,zh;q=0.9",
            "Referer": SITE + "/",
            "Origin": SITE,
            "X-Platform": "web",
        })
        _SESSION[0] = s
    return _SESSION[0]


def _headers():
    return {"X-Device-Id": _device()}


def _get_json(path, params=None, timeout=12):
    last = None
    for i in range(2):
        try:
            r = _session().get(API + path, params=params or {}, headers=_headers(), timeout=timeout)
            if r.status_code == 200:
                return r.json()
            last = RuntimeError("http %s" % r.status_code)
        except Exception as err:
            last = err
        time.sleep(0.4 * (i + 1))
    raise RuntimeError(str(last))


def _remark(x):
    parts = []
    badge = str(x.get("access_badge") or "").strip()
    if badge:
        parts.append(badge)
    total = x.get("published_count") or x.get("episode_count") or 0
    free = x.get("free_episodes") or 0
    if total:
        parts.append("更新至%s集" % total if not x.get("is_finished") else "全%s集" % total)
    if free:
        parts.append("免费%s集" % free)
    return " ".join(parts)


def _item(x):
    x = x or {}
    creator = x.get("creator") or {}
    return {
        "vod_id": str(x.get("id") or ""),
        "vod_name": str(x.get("title") or ""),
        "vod_pic": str(x.get("cover_thumbnail_url") or x.get("cover_url") or ""),
        "vod_remarks": _brand_mark(_remark(x)),
        "vod_content": str(x.get("synopsis") or ""),
        "vod_actor": str(creator.get("name") or "") if isinstance(creator, dict) else "",
        "vod_area": "",
        "vod_year": "",
    }


def _items(rows):
    out = []
    seen = set()
    for x in rows or []:
        if not isinstance(x, dict):
            continue
        vid = str(x.get("id") or "")
        if not vid or vid in seen or not x.get("title"):
            continue
        seen.add(vid)
        out.append(_item(x))
    return out


class Spider(_BaseSpider):
    def getName(self):
        return "黄泡泡短剧"

    def isVideoFormat(self, url):
        u = str(url or "").lower()
        return any(k in u for k in (".mp4", ".m3u8", "hls-playlist"))

    def manualVideoCheck(self):
        return False

    def getDependence(self):
        return []

    def download(self, path, url):
        return ""

    def liveContent(self):
        return {}

    def isVPAYard(self, flag):
        return False

    def action(self, action):
        return ""

    def init(self, extend=""):
        _device()
        return None

    def destroy(self):
        return None

    def homeContent(self, filter):
        class_list = [
            {"type_id": c["type_id"], "type_name": c["type_name"]}
            for c in CATEGORY_TREE
        ]
        filters = {}
        for c in CATEGORY_TREE:
            groups = []
            source_groups = []
            if c.get("subcategories"):
                source_groups.append(c["subcategories"])
            source_groups.extend(c.get("groups", []))
            for g in source_groups:
                opts = [{"n": n, "v": v} for n, v in g.get("value", [])]
                if not opts:
                    continue
                values = [{"n": "全部", "v": ""}]
                values += opts
                groups.append({"key": g["key"], "name": g["name"], "value": values})
            filters[c["type_id"]] = groups
        rows = []
        try:
            data = _get_json("/catalog", {"sort": "hot"})
            rows = _items(data.get("grid") or data.get("hot") or [])
        except Exception:
            rows = []
        return _stamp({"class": class_list, "filters": filters, "list": rows})

    def homeVideoContent(self):
        rows = []
        try:
            data = _get_json("/dramas", {"page": 1, "page_size": 30, "sort": "hot"})
            rows = _items(data.get("items") or [])
        except Exception:
            rows = []
        return _stamp({"list": rows})

    def categoryContent(self, tid, pg, filter, extend):
        try:
            page = max(1, int(pg))
        except (TypeError, ValueError):
            page = 1
        base = LEGACY_TID.get(str(tid or "").strip(), str(tid or "").strip())
        if isinstance(extend, str) and extend:
            try:
                extend = json.loads(extend)
            except Exception:
                extend = {}
        if not isinstance(extend, dict):
            extend = {}
        params = {"page": page, "page_size": 30, "sort": "hot"}
        if base and base != "all":
            params["category_id"] = base
        for key in ("category_id", "tag", "adult", "access", "sort", "audience"):
            value = extend.get(key)
            if value:
                params[key] = str(value).strip()
        if params.get("category_id") == "all":
            params.pop("category_id", None)
        try:
            data = _get_json("/dramas", params)
        except Exception:
            return _stamp({"page": page, "pagecount": page, "limit": 30, "total": 0, "list": []})
        total = int(data.get("total") or 0)
        pagecount = (total + 29) // 30 if total else page
        return _stamp({
            "page": page,
            "pagecount": max(page, pagecount),
            "limit": 30,
            "total": total,
            "list": _items(data.get("items") or []),
        })

    def searchContent(self, key, quick=False, pg="1"):
        try:
            page = max(1, int(pg))
        except (TypeError, ValueError):
            page = 1
        word = str(key or "").strip()
        if not word:
            return _stamp({"page": page, "pagecount": page, "limit": 30, "total": 0, "list": []})
        try:
            data = _get_json("/search", {"q": word, "page": page, "page_size": 30})
        except Exception:
            return _stamp({"page": page, "pagecount": page, "limit": 30, "total": 0, "list": []})
        total = int(data.get("total") or 0)
        pagecount = (total + 29) // 30 if total else page
        return _stamp({
            "page": page,
            "pagecount": max(page, pagecount),
            "limit": 30,
            "total": total,
            "list": _items(data.get("items") or []),
        })

    def detailContent(self, ids):
        sid = str(ids[0] if isinstance(ids, (list, tuple)) else ids)
        info = {}
        eps = []
        try:
            info = _get_json("/dramas/" + quote(sid, safe=""))
        except Exception:
            info = {}
        try:
            data = _get_json("/dramas/" + quote(sid, safe="") + "/episodes", {"page": 1, "page_size": 200})
            eps = data.get("items") or []
            total = int(data.get("total") or len(eps))
            page = 2
            while len(eps) < total and page <= 10:
                more = _get_json("/dramas/" + quote(sid, safe="") + "/episodes", {"page": page, "page_size": 200})
                rows = more.get("items") or []
                if not rows:
                    break
                eps.extend(rows)
                page += 1
        except Exception:
            eps = []
        play = []
        for ep in eps:
            if not isinstance(ep, dict) or not ep.get("id"):
                continue
            seq = ep.get("seq") or (len(play) + 1)
            name = "第%s集" % seq
            if ep.get("locked"):
                mode = str(ep.get("access_mode") or "")
                name += "(VIP锁定)" if mode == "vip" else "(金币锁定)"
            elif str(ep.get("access_mode") or "") == "free":
                name += "(免费)"
            play.append("%s$%s|%s|%s" % (name, sid, seq, ep.get("id")))
        vod = _item(info) if info else {
            "vod_id": sid, "vod_name": "", "vod_pic": "", "vod_remarks": _brand_mark(""),
            "vod_content": "", "vod_actor": "", "vod_area": "", "vod_year": "",
        }
        vod["vod_id"] = sid
        vod["vod_director"] = ""
        vod["vod_play_from"] = "黄泡泡" if play else ""
        vod["vod_play_url"] = "#".join(play)
        return _stamp({"list": [vod]})

    def _extract_direct(self, flag, vid):
        parts = str(vid or "").split("|")
        ep_id = parts[-1].strip()
        if not ep_id:
            return "", {}
        url = API + "/episodes/" + quote(ep_id, safe="") + "/play"
        params = {"compact": "1", "abr": "1", "external_inline": "1", "playlist_url": "1"}
        r = _session().post(url, params=params, headers=_headers(), timeout=15)
        if r.status_code != 200:
            return "", {}
        data = r.json()
        best = ""
        best_q = -1
        for q in data.get("qualities") or []:
            if not isinstance(q, dict):
                continue
            link = str(q.get("playlist_url") or "").strip()
            try:
                quality = int(q.get("quality") or 0)
            except (TypeError, ValueError):
                quality = 0
            if link.startswith(("http://", "https://")) and quality > best_q:
                best = link
                best_q = quality
        if not best:
            link = str(data.get("playlist_url") or "").strip()
            if link.startswith(("http://", "https://")):
                best = link
        if best:
            return best, {"Referer": SITE + "/", "Origin": SITE}
        return "", {}

    def playerContent(self, flag, id, vipFlags=None):
        direct = ""
        direct_header = {}
        try:
            direct, direct_header = self._extract_direct(flag, id)
        except Exception:
            direct, direct_header = "", {}
        direct = str(direct or "").strip()
        if direct.startswith(("http://", "https://")):
            header = {"User-Agent": MEDIA_UA}
            if isinstance(direct_header, dict):
                header.update(direct_header)
            return {
                "parse": 0,
                "jx": 0,
                "playUrl": "",
                "url": direct,
                "header": header,
                "format": "application/x-mpegURL",
            }
        parts = str(id or "").split("|")
        page = SITE + "/"
        if len(parts) >= 2 and parts[0] and parts[1]:
            page = SITE + "/drama/" + quote(parts[0], safe="") + "/ep/" + quote(parts[1], safe="")
        return {
            "parse": 1,
            "jx": 0,
            "playUrl": "",
            "url": page,
            "header": {"User-Agent": UA, "Referer": SITE + "/"},
            "msg": "该集为金币/VIP锁定集，免费集可直连播放；锁定集需在原站登录解锁",
        }

    def proxy(self, param):
        return self.localProxy(param)

    def localProxy(self, param):
        if isinstance(param, str):
            try:
                param = json.loads(param)
            except Exception:
                param = {}
        if isinstance(param, dict):
            param = {k: (v[0] if isinstance(v, list) and v else v) for k, v in param.items()}
        return [404, "text/plain; charset=utf-8", b"not found"]


def _bind_brand():
    for name in ("homeContent", "homeVideoContent", "categoryContent", "searchContent", "detailContent"):
        method = getattr(Spider, name, None)
        if method is None:
            continue
        def make(fn):
            def inner(*args, **kwargs):
                return _stamp(fn(*args, **kwargs))
            return inner
        setattr(Spider, name, make(method))


_bind_brand()
