from __future__ import annotations
import base64
import json
import os
import re
import sys
import tempfile
import time
from urllib.parse import parse_qs, urlencode, urlparse
import requests

try:
    import urllib3
    urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
except Exception:
    pass
try:
    from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
except ImportError:
    Cipher = algorithms = modes = None
try:
    from Crypto.Cipher import AES as CryptoAES
except ImportError:
    CryptoAES = None
try:
    from base.spider import Spider as _BaseSpider
except Exception:
    try:
        sys.path.append("..")
        from base.spider import Spider as _BaseSpider
    except Exception:
        class _BaseSpider:
            pass

if Cipher is not None:
    AES_BACKEND = "cryptography"
elif CryptoAES is not None:
    AES_BACKEND = "pycryptodome"
else:
    AES_BACKEND = "none"

_BRAND_B64 = "VEct54G16aOO"
SITE = "https://sesedrama.com"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36"
MEDIA_UA = UA
CATEGORY_TREE = [{'type_id': 'browse', 'type_name': '全部短劇', 'subcategories': None, 'groups': []}, {'type_id': 'free', 'type_name': '免費短劇', 'subcategories': None, 'groups': []}, {'type_id': 'vip', 'type_name': 'VIP短劇', 'subcategories': None, 'groups': []}, {'type_id': 'genres', 'type_name': '分類', 'subcategories': {'key': 'genre', 'name': '分類', 'value': [['成人', 'cheng-ren'], ['都市', 'du-shi'], ['後宮', 'hou-gong'], ['禁忌', 'jin-ji'], ['熟女', 'shu-nv'], ['人妻', 'ren-qi'], ['校園', 'xiao-yuan'], ['大男主', 'da-nan-zhu'], ['綠帽', 'lv-mao'], ['逆襲', 'ni-xi'], ['調教', 'tiao-jiao'], ['奇幻', 'qi-huan'], ['亂倫', 'luan-lun'], ['腦洞', 'nao-dong'], ['倫理', 'lun-li'], ['強制', 'qiang-zhi'], ['曖昧', 'ai-mei'], ['出軌', 'chu-gui'], ['戀愛', 'lian-ai'], ['系統', 'xi-tong'], ['古裝', 'gu-zhuang'], ['職場', 'zhi-chang'], ['超能力', 'chao-neng-li'], ['穿越', 'chuan-yue'], ['擦邊', 'ca-bian'], ['犯罪', 'fan-zui'], ['甜寵', 'tian-chong'], ['母子', 'mu-zi'], ['SM', 'sm-2'], ['學生', 'xue-sheng'], ['懸疑', 'xuan-yi'], ['主僕', 'zhu-pu'], ['復仇', 'fu-chou'], ['男同', 'nan-tong'], ['求生', 'qiu-sheng'], ['豪門', 'hao-men'], ['年下', 'nian-xia'], ['遊戲', 'you-xi'], ['同人', 'tong-ren'], ['絲襪', 'si-wa'], ['娛樂圈', 'yu-le-quan'], ['重生', 'chong-sheng'], ['玄幻', 'xuan-huan'], ['靈異', 'ling-yi'], ['魔改', 'mo-gai'], ['科幻', 'ke-huan'], ['權謀', 'quan-mou'], ['仙俠', 'xian-xia'], ['冒險', 'mao-xian'], ['虐戀', 'nve-lian'], ['鄉村', 'xiang-cun'], ['網紅', 'wang-hong'], ['御姐', 'yu-jie'], ['動作', 'dong-zuo'], ['反差', 'fan-cha'], ['少女', 'shao-nv'], ['大女主', 'da-nv-zhu'], ['恐怖', 'kong-bu'], ['喜劇', 'xi-ju'], ['末世', 'mo-shi'], ['霸總', 'ba-zong'], ['女神', 'nv-shen'], ['契約', 'qi-yue'], ['反轉', 'fan-zhuan'], ['武俠', 'wu-xia'], ['百合', 'bai-he'], ['校花', 'xiao-hua'], ['性轉', 'xing-zhuan'], ['激情', 'ji-qing'], ['姐弟', 'jie-di'], ['濫交', 'lan-jiao'], ['修仙', 'xiu-xian'], ['淫亂', 'yin-luan'], ['制服', 'zhi-fu'], ['女總裁', 'nv-zong-cai'], ['家庭', 'jia-ting'], ['體育', 'ti-yu'], ['打臉', 'da-lian'], ['多人', 'duo-ren'], ['宮廷', 'gong-ting'], ['美腿', 'mei-tui'], ['同事', 'tong-shi'], ['亂倫精選', 'luan-lun-jing-xuan'], ['讀心術', 'du-xin-shu'], ['美乳', 'mei-ru'], ['無套', 'wu-tao'], ['誘惑', 'you-huo'], ['1VN', '1vn'], ['Cosplay', 'cosplay-2'], ['民國', 'min-guo'], ['前任', 'qian-ren'], ['群P', 'qun-p'], ['異界', 'yi-jie'], ['慾望', 'yu-wang'], ['越界', 'yue-jie'], ['AI漫劇', 'ai-man-ju'], ['動漫', 'dong-man'], ['媽媽', 'ma-ma'], ['年代', 'nian-dai'], ['潛規則', 'qian-gui-ze'], ['神醫', 'shen-yi'], ['雙飛', 'shuang-fei'], ['偷情', 'tou-qing'], ['豔遇', 'yan-yu'], ['醫院', 'yi-yuan'], ['直播', 'zhi-bo'], ['專屬母狗', 'zhuan-shu-mu-gou'], ['父女', 'fu-nv'], ['後入', 'hou-ru'], ['換妻', 'huan-qi'], ['覺醒', 'jue-xing'], ['口交', 'kou-jiao'], ['內射', 'nei-she'], ['女性向', 'nv-xing-xiang'], ['侵犯', 'qin-fan'], ['情感', 'qing-gan'], ['兄妹', 'xiong-mei'], ['3P', '3p'], ['暗戀', 'an-lian'], ['穿書', 'chuan-shu'], ['東北雨姐', 'dong-bei-yu-jie'], ['夫妻', 'fu-qi'], ['高潮', 'gao-chao'], ['宮鬥', 'gong-dou'], ['怪物', 'guai-wu'], ['黑幫', 'hei-bang'], ['黑道千金', 'hei-dao-qian-jin'], ['護士', 'hu-shi'], ['狐妖', 'hu-yao'], ['健身', 'jian-shen'], ['姐妹', 'jie-mei'], ['老師', 'lao-shi'], ['蕾絲', 'lei-si'], ['獵奇', 'lie-qi'], ['鄰居', 'lin-ju'], ['蘿莉', 'luo-li'], ['矇眼', 'meng-yan'], ['孟以欽', 'meng-yi-qin'], ['萌宅', 'meng-zhai'], ['魔法', 'mo-fa'], ['母女', 'mu-nv'], ['年上', 'nian-shang'], ['OL', 'ol'], ['熟母', 'shu-mu'], ['雙修', 'shuang-xiu'], ['系統覺醒', 'xi-tong-jue-xing'], ['西遊', 'xi-you'], ['野外', 'ye-wai'], ['異世', 'yi-shi'], ['遊輪', 'you-lun'], ['贅婿', 'zhui-xu'], ['總裁', 'zong-cai'], ['暗黑', 'an-hei'], ['保安', 'bao-an'], ['暴富', 'bao-fu-2'], ['暴力', 'bao-li'], ['背叛復仇', 'bei-pan-fu-chou'], ['備胎', 'bei-tai'], ['逼婚', 'bi-hun'], ['變身', 'bian-shen'], ['病毒', 'bing-du'], ['布丁大法', 'bu-ding-da-fa'], ['車震', 'che-zhen'], ['沉淪', 'chen-lun'], ['吃瓜', 'chi-gua'], ['赤裸特工', 'chi-luo-te-gong'], ['重逢', 'chong-feng'], ['處女', 'chu-nv'], ['觸手', 'chu-shou'], ['穿搭', 'chuan-da'], ['傳說', 'chuan-shuo'], ['大碼', 'da-ma'], ['大胃袋', 'da-wei-dai'], ['道德', 'dao-de'], ['第1集', 'di-1-ji'], ['電競主播', 'dian-jing-zhu-bo'], ['東航', 'dong-hang'], ['惡魔契約', 'e-mo-qi-yue'], ['房東', 'fang-dong'], ['飛機杯', 'fei-ji-bei'], ['封神杯', 'feng-shen-bei'], ['改編', 'gai-bian'], ['鋼琴', 'gang-qin'], ['高冷', 'gao-leng'], ['古風', 'gu-feng'], ['古惑仔', 'gu-huo-zai'], ['閨蜜', 'gui-mi'], ['詭異求生', 'gui-yi-qiu-sheng'], ['規則怪談', 'gui-ze-guai-tan'], ['海賊王', 'hai-zei-wang'], ['合租', 'he-zu'], ['黑紅', 'hei-hong'], ['黑人', 'hei-ren'], ['黑潤潤', 'hei-run-run'], ['紅果翻車記', 'hong-guo-fan-che-ji'], ['畫皮', 'hua-pi'], ['婚姻', 'hun-yin'], ['家教', 'jia-jiao'], ['家庭倫理', 'jia-ting-lun-li'], ['教練', 'jiao-lian'], ['姐姐', 'jie-jie'], ['姐妹花', 'jie-mei-hua'], ['金手指', 'jin-shou-zhi'], ['酒店', 'jiu-dian'], ['糾葛', 'jiu-ge'], ['舊情', 'jiu-qing'], ['巨乳', 'ju-ru'], ['巨乳肥臀', 'ju-ru-fei-tun'], ['空姐', 'kong-jie'], ['空少', 'kong-shao'], ['控制', 'kong-zhi'], ['捆綁', 'kun-bang'], ['蠟燭', 'la-zhu'], ['老闆', 'lao-ban'], ['老外', 'lao-wai'], ['良子', 'liang-zi'], ['獵手', 'lie-shou'], ['領居', 'ling-ju'], ['凌辱', 'ling-ru'], ['劉大炮', 'liu-da-pao'], ['亂叫', 'luan-jiao'], ['賣身', 'mai-shen'], ['貓咪', 'mao-mi'], ['美女', 'mei-nv'], ['媚者無疆', 'mei-zhe-wu-jiang'], ['米娜', 'mi-na'], ['末世重生', 'mo-shi-chong-sheng'], ['母子亂倫', 'mu-zi-luan-lun'], ['奶露拖', 'nai-lu-tuo'], ['男頻', 'nan-pin'], ['年齡反差太奶', 'nian-ling-fan-cha-tai-nai'], ['女帝', 'nv-di'], ['女性成長', 'nv-xing-cheng-zhang'], ['女裝', 'nv-zhuang'], ['偶像', 'ou-xiang'], ['胖熊', 'pang-xiong'], ['炮友', 'pao-you'], ['騎乘', 'qi-cheng'], ['奇遇', 'qi-yu'], ['潛伏', 'qian-fu'], ['千金', 'qian-jin'], ['前妻', 'qian-qi'], ['潛入', 'qian-ru'], ['青樓', 'qing-lou'], ['青梅竹馬', 'qing-mei-zhu-ma'], ['情慾', 'qing-yu'], ['囚禁', 'qiu-jin'], ['秋香', 'qiu-xiang'], ['球星', 'qiu-xing'], ['權色', 'quan-se'], ['熱搜', 're-sou'], ['熱血欲漫', 're-xue-yu-man'], ['人體實驗', 'ren-ti-shi-yan'], ['任務翻車', 'ren-wu-fan-che'], ['日久生情', 'ri-jiu-sheng-qing'], ['肉慾', 'rou-yu'], ['乳交', 'ru-jiao'], ['賽車', 'sai-che'], ['三國', 'san-guo'], ['殺手', 'sha-shou'], ['商K', 'shang-k'], ['上位', 'shang-wei'], ['商戰', 'shang-zhan'], ['神明足球大戰', 'shen-ming-zu-qiu-da-zhan'], ['身體交易', 'shen-ti-jiao-yi'], ['沈萬山', 'shen-wan-shan'], ['沈硯', 'shen-yan'], ['聖誕夜', 'sheng-dan-ye'], ['時間', 'shi-jian'], ['事件門', 'shi-jian-men'], ['世界盃', 'shi-jie-bei'], ['師母', 'shi-mu'], ['師徒', 'shi-tu'], ['室友', 'shi-you'], ['數碼寶貝', 'shu-ma-bao-bei'], ['雙重身份', 'shuang-chong-shen-fen'], ['雙語', 'shuang-yu'], ['四大才子', 'si-da-cai-zi'], ['司機', 'si-ji'], ['私教', 'si-jiao'], ['特斯拉', 'te-si-la'], ['體液', 'ti-ye'], ['體育生', 'ti-yu-sheng'], ['天才男主', 'tian-cai-nan-zhu'], ['天女獸', 'tian-nv-shou'], ['貼身', 'tie-shen'], ['同居', 'tong-ju'], ['同性', 'tong-xing'], ['偷奸', 'tou-jian'], ['偷窺', 'tou-kui'], ['投資', 'tou-zi'], ['外賣', 'wai-mai'], ['外賣小哥', 'wai-mai-xiao-ge'], ['王者榮耀', 'wang-zhe-rong-yao'], ['偽裝', 'wei-zhuang'], ['悟空', 'wu-kong'], ['舞女', 'wu-nv'], ['西部', 'xi-bu'], ['系統故障', 'xi-tong-gu-zhang'], ['閒魚', 'xian-yu'], ['香水', 'xiang-shui'], ['寫真', 'xie-zhen'], ['性感', 'xing-gan'], ['虛幻', 'xu-huan'], ['學姐', 'xue-jie'], ['妖女', 'yao-nv'], ['醫生', 'yi-sheng'], ['意外挑戰', 'yi-wai-tiao-zhan'], ['硬核科技', 'ying-he-ke-ji'], ['泳裝', 'yong-zhuang'], ['遊街示眾', 'you-jie-shi-zhong'], ['幼師', 'you-shi'], ['慾望沉淪', 'yu-wang-chen-lun'], ['約拍', 'yue-pai'], ['約炮', 'yue-pao'], ['榨精', 'zha-jing'], ['宅鬥', 'zhai-dou'], ['戰神', 'zhan-shen'], ['震動棒', 'zhen-dong-bang'], ['中國神明VS英雄', 'zhong-guo-shen-ming-vs-ying-xiong'], ['主婦', 'zhu-fu'], ['主人', 'zhu-ren'], ['狀如死狗', 'zhuang-ru-si-gou'], ['自慰', 'zi-wei']]}, 'groups': []}, {'type_id': 'studios', 'type_name': '片商', 'subcategories': {'key': 'studio', 'name': '片商', 'value': [['黃果ai短劇', '4'], ['野果短劇', '2'], ['黃豆魔改短劇', '8'], ['2048AI短劇', '5'], ['荔枝短劇', '7'], ['51短劇', '3'], ['91成人短劇', '6'], ['橙果短劇', '1']]}, 'groups': []}, {'type_id': 'ranking', 'type_name': '排行榜', 'subcategories': None, 'groups': []}]
GENRE_COUNTS = {'cheng-ren': 492, 'du-shi': 439, 'hou-gong': 214, 'jin-ji': 213, 'shu-nv': 199, 'ren-qi': 131, 'xiao-yuan': 121, 'da-nan-zhu': 120, 'lv-mao': 104, 'ni-xi': 101, 'tiao-jiao': 100, 'qi-huan': 98, 'luan-lun': 97, 'nao-dong': 96, 'lun-li': 94, 'qiang-zhi': 87, 'ai-mei': 83, 'chu-gui': 78, 'lian-ai': 75, 'xi-tong': 75, 'gu-zhuang': 71, 'zhi-chang': 65, 'chao-neng-li': 62, 'chuan-yue': 59, 'ca-bian': 51, 'fan-zui': 50, 'tian-chong': 47, 'mu-zi': 46, 'sm-2': 46, 'xue-sheng': 46, 'xuan-yi': 45, 'zhu-pu': 43, 'fu-chou': 40, 'nan-tong': 40, 'qiu-sheng': 40, 'hao-men': 38, 'nian-xia': 38, 'you-xi': 38, 'tong-ren': 37, 'si-wa': 36, 'yu-le-quan': 34, 'chong-sheng': 33, 'xuan-huan': 33, 'ling-yi': 31, 'mo-gai': 31, 'ke-huan': 28, 'quan-mou': 28, 'xian-xia': 28, 'mao-xian': 27, 'nve-lian': 26, 'xiang-cun': 26, 'wang-hong': 25, 'yu-jie': 25, 'dong-zuo': 23, 'fan-cha': 23, 'shao-nv': 23, 'da-nv-zhu': 22, 'kong-bu': 22, 'xi-ju': 22, 'mo-shi': 21, 'ba-zong': 20, 'nv-shen': 20, 'qi-yue': 20, 'fan-zhuan': 19, 'wu-xia': 18, 'bai-he': 17, 'xiao-hua': 17, 'xing-zhuan': 17, 'ji-qing': 16, 'jie-di': 16, 'lan-jiao': 15, 'xiu-xian': 15, 'yin-luan': 14, 'zhi-fu': 14, 'nv-zong-cai': 13, 'jia-ting': 12, 'ti-yu': 12, 'da-lian': 10, 'duo-ren': 10, 'gong-ting': 9, 'mei-tui': 9, 'tong-shi': 9, 'luan-lun-jing-xuan': 8, 'du-xin-shu': 6, 'mei-ru': 6, 'wu-tao': 6, 'you-huo': 6, '1vn': 5, 'cosplay-2': 5, 'min-guo': 5, 'qian-ren': 5, 'qun-p': 5, 'yi-jie': 5, 'yu-wang': 5, 'yue-jie': 5, 'ai-man-ju': 4, 'dong-man': 4, 'ma-ma': 4, 'nian-dai': 4, 'qian-gui-ze': 4, 'shen-yi': 4, 'shuang-fei': 4, 'tou-qing': 4, 'yan-yu': 4, 'yi-yuan': 4, 'zhi-bo': 4, 'zhuan-shu-mu-gou': 4, 'fu-nv': 3, 'hou-ru': 3, 'huan-qi': 3, 'jue-xing': 3, 'kou-jiao': 3, 'nei-she': 3, 'nv-xing-xiang': 3, 'qin-fan': 3, 'qing-gan': 3, 'xiong-mei': 3, '3p': 2, 'an-lian': 2, 'chuan-shu': 2, 'dong-bei-yu-jie': 2, 'fu-qi': 2, 'gao-chao': 2, 'gong-dou': 2, 'guai-wu': 2, 'hei-bang': 2, 'hei-dao-qian-jin': 2, 'hu-shi': 2, 'hu-yao': 2, 'jian-shen': 2, 'jie-mei': 2, 'lao-shi': 2, 'lei-si': 2, 'lie-qi': 2, 'lin-ju': 2, 'luo-li': 2, 'meng-yan': 2, 'meng-yi-qin': 2, 'meng-zhai': 2, 'mo-fa': 2, 'mu-nv': 2, 'nian-shang': 2, 'ol': 2, 'shu-mu': 2, 'shuang-xiu': 2, 'xi-tong-jue-xing': 2, 'xi-you': 2, 'ye-wai': 2, 'yi-shi': 2, 'you-lun': 2, 'zhui-xu': 2, 'zong-cai': 2, 'an-hei': 1, 'bao-an': 1, 'bao-fu-2': 1, 'bao-li': 1, 'bei-pan-fu-chou': 1, 'bei-tai': 1, 'bi-hun': 1, 'bian-shen': 1, 'bing-du': 1, 'bu-ding-da-fa': 1, 'che-zhen': 1, 'chen-lun': 1, 'chi-gua': 1, 'chi-luo-te-gong': 1, 'chong-feng': 1, 'chu-nv': 1, 'chu-shou': 1, 'chuan-da': 1, 'chuan-shuo': 1, 'da-ma': 1, 'da-wei-dai': 1, 'dao-de': 1, 'di-1-ji': 1, 'dian-jing-zhu-bo': 1, 'dong-hang': 1, 'e-mo-qi-yue': 1, 'fang-dong': 1, 'fei-ji-bei': 1, 'feng-shen-bei': 1, 'gai-bian': 1, 'gang-qin': 1, 'gao-leng': 1, 'gu-feng': 1, 'gu-huo-zai': 1, 'gui-mi': 1, 'gui-yi-qiu-sheng': 1, 'gui-ze-guai-tan': 1, 'hai-zei-wang': 1, 'he-zu': 1, 'hei-hong': 1, 'hei-ren': 1, 'hei-run-run': 1, 'hong-guo-fan-che-ji': 1, 'hua-pi': 1, 'hun-yin': 1, 'jia-jiao': 1, 'jia-ting-lun-li': 1, 'jiao-lian': 1, 'jie-jie': 1, 'jie-mei-hua': 1, 'jin-shou-zhi': 1, 'jiu-dian': 1, 'jiu-ge': 1, 'jiu-qing': 1, 'ju-ru': 1, 'ju-ru-fei-tun': 1, 'kong-jie': 1, 'kong-shao': 1, 'kong-zhi': 1, 'kun-bang': 1, 'la-zhu': 1, 'lao-ban': 1, 'lao-wai': 1, 'liang-zi': 1, 'lie-shou': 1, 'ling-ju': 1, 'ling-ru': 1, 'liu-da-pao': 1, 'luan-jiao': 1, 'mai-shen': 1, 'mao-mi': 1, 'mei-nv': 1, 'mei-zhe-wu-jiang': 1, 'mi-na': 1, 'mo-shi-chong-sheng': 1, 'mu-zi-luan-lun': 1, 'nai-lu-tuo': 1, 'nan-pin': 1, 'nian-ling-fan-cha-tai-nai': 1, 'nv-di': 1, 'nv-xing-cheng-zhang': 1, 'nv-zhuang': 1, 'ou-xiang': 1, 'pang-xiong': 1, 'pao-you': 1, 'qi-cheng': 1, 'qi-yu': 1, 'qian-fu': 1, 'qian-jin': 1, 'qian-qi': 1, 'qian-ru': 1, 'qing-lou': 1, 'qing-mei-zhu-ma': 1, 'qing-yu': 1, 'qiu-jin': 1, 'qiu-xiang': 1, 'qiu-xing': 1, 'quan-se': 1, 're-sou': 1, 're-xue-yu-man': 1, 'ren-ti-shi-yan': 1, 'ren-wu-fan-che': 1, 'ri-jiu-sheng-qing': 1, 'rou-yu': 1, 'ru-jiao': 1, 'sai-che': 1, 'san-guo': 1, 'sha-shou': 1, 'shang-k': 1, 'shang-wei': 1, 'shang-zhan': 1, 'shen-ming-zu-qiu-da-zhan': 1, 'shen-ti-jiao-yi': 1, 'shen-wan-shan': 1, 'shen-yan': 1, 'sheng-dan-ye': 1, 'shi-jian': 1, 'shi-jian-men': 1, 'shi-jie-bei': 1, 'shi-mu': 1, 'shi-tu': 1, 'shi-you': 1, 'shu-ma-bao-bei': 1, 'shuang-chong-shen-fen': 1, 'shuang-yu': 1, 'si-da-cai-zi': 1, 'si-ji': 1, 'si-jiao': 1, 'te-si-la': 1, 'ti-ye': 1, 'ti-yu-sheng': 1, 'tian-cai-nan-zhu': 1, 'tian-nv-shou': 1, 'tie-shen': 1, 'tong-ju': 1, 'tong-xing': 1, 'tou-jian': 1, 'tou-kui': 1, 'tou-zi': 1, 'wai-mai': 1, 'wai-mai-xiao-ge': 1, 'wang-zhe-rong-yao': 1, 'wei-zhuang': 1, 'wu-kong': 1, 'wu-nv': 1, 'xi-bu': 1, 'xi-tong-gu-zhang': 1, 'xian-yu': 1, 'xiang-shui': 1, 'xie-zhen': 1, 'xing-gan': 1, 'xu-huan': 1, 'xue-jie': 1, 'yao-nv': 1, 'yi-sheng': 1, 'yi-wai-tiao-zhan': 1, 'ying-he-ke-ji': 1, 'yong-zhuang': 1, 'you-jie-shi-zhong': 1, 'you-shi': 1, 'yu-wang-chen-lun': 1, 'yue-pai': 1, 'yue-pao': 1, 'zha-jing': 1, 'zhai-dou': 1, 'zhan-shen': 1, 'zhen-dong-bang': 1, 'zhong-guo-shen-ming-vs-ying-xiong': 1, 'zhu-fu': 1, 'zhu-ren': 1, 'zhuang-ru-si-gou': 1, 'zi-wei': 1}
STUDIO_COUNTS = {'4': 351, '2': 176, '8': 139, '5': 112, '7': 75, '3': 51, '6': 36, '1': 32}
LEGACY_TID = {}
QUALITY_ORDER = ("1080", "720", "540", "480", "360")
_CACHE_DIR = None
_CACHE_MAX_FILES = 8
_CACHE_MAX_BYTES = 400 * 1024 * 1024
_CACHE_MAX_AGE = 6 * 3600
_STREAM_PORT = 0


class _PureAES128:
    _S = (
        99,124,119,123,242,107,111,197,48,1,103,43,254,215,171,118,202,130,201,125,250,89,71,240,
        173,212,162,175,156,164,114,192,183,253,147,38,54,63,247,204,52,165,229,241,113,216,49,21,
        4,199,35,195,24,150,5,154,7,18,128,226,235,39,178,117,9,131,44,26,27,110,90,160,82,59,214,
        179,41,227,47,132,83,209,0,237,32,252,177,91,106,203,190,57,74,76,88,207,208,239,170,251,67,
        77,51,133,69,249,2,127,80,60,159,168,81,163,64,143,146,157,56,245,188,182,218,33,16,255,243,
        210,205,12,19,236,95,151,68,23,196,167,126,61,100,93,25,115,96,129,79,220,34,42,144,136,70,
        238,184,20,222,94,11,219,224,50,58,10,73,6,36,92,194,211,172,98,145,149,228,121,231,200,55,
        109,141,213,78,169,108,86,244,234,101,122,174,8,186,120,37,46,28,166,180,198,232,221,116,31,
        75,189,139,138,112,62,181,102,72,3,246,14,97,53,87,185,134,193,29,158,225,248,152,17,105,
        217,142,148,155,30,135,233,206,85,40,223,140,161,137,13,191,230,66,104,65,153,45,15,176,84,
        187,22
    )
    _RCON = (0x00,0x01,0x02,0x04,0x08,0x10,0x20,0x40,0x80,0x1B,0x36)

    def __init__(self, key):
        if len(key) != 16:
            raise ValueError("AES-128 only")
        self._rk = self._expand(key)

    def _expand(self, key):
        s = self._S
        w = list(key)
        for i in range(4, 44):
            t0, t1, t2, t3 = w[-4], w[-3], w[-2], w[-1]
            if i % 4 == 0:
                t0, t1, t2, t3 = s[t1], s[t2], s[t3], s[t0]
                t0 ^= self._RCON[i // 4]
            base = (i - 4) * 4
            w.extend((w[base] ^ t0, w[base + 1] ^ t1, w[base + 2] ^ t2, w[base + 3] ^ t3))
        return w

    @staticmethod
    def _xtime(a):
        return ((a << 1) ^ 0x1B) & 0xFF if (a & 0x80) else ((a << 1) & 0xFF)

    def encrypt_block(self, block):
        s = list(block)
        rk = self._rk
        for i in range(16):
            s[i] ^= rk[i]
        for rnd in range(1, 10):
            s = [self._S[b] for b in s]
            s = [s[0], s[5], s[10], s[15], s[4], s[9], s[14], s[3],
                 s[8], s[13], s[2], s[7], s[12], s[1], s[6], s[11]]
            for c in range(4):
                i = c * 4
                a, b, c0, d = s[i], s[i + 1], s[i + 2], s[i + 3]
                t = a ^ b ^ c0 ^ d
                u = a
                a ^= t ^ self._xtime(a ^ b)
                b ^= t ^ self._xtime(b ^ c0)
                c0 ^= t ^ self._xtime(c0 ^ d)
                d ^= t ^ self._xtime(d ^ u)
                s[i], s[i + 1], s[i + 2], s[i + 3] = a, b, c0, d
            off = rnd * 16
            for i in range(16):
                s[i] ^= rk[off + i]
        s = [self._S[b] for b in s]
        s = [s[0], s[5], s[10], s[15], s[4], s[9], s[14], s[3],
             s[8], s[13], s[2], s[7], s[12], s[1], s[6], s[11]]
        for i in range(16):
            s[i] ^= rk[160 + i]
        return bytes(s)

    def decrypt_block(self, block):
        def mul(a, b):
            p = 0
            for _ in range(8):
                if b & 1:
                    p ^= a
                hi = a & 0x80
                a = (a << 1) & 0xFF
                if hi:
                    a ^= 0x1B
                b >>= 1
            return p

        s = list(block)
        rk = self._rk
        for i in range(16):
            s[i] ^= rk[160 + i]
        for rnd in range(9, 0, -1):
            s = [s[0], s[13], s[10], s[7], s[4], s[1], s[14], s[11],
                 s[8], s[5], s[2], s[15], s[12], s[9], s[6], s[3]]
            s = [self._SI[b] for b in s]
            off = rnd * 16
            for i in range(16):
                s[i] ^= rk[off + i]
            for c in range(4):
                i = c * 4
                a, b, c0, d = s[i], s[i + 1], s[i + 2], s[i + 3]
                s[i] = mul(a, 0x0E) ^ mul(b, 0x0B) ^ mul(c0, 0x0D) ^ mul(d, 0x09)
                s[i + 1] = mul(a, 0x09) ^ mul(b, 0x0E) ^ mul(c0, 0x0B) ^ mul(d, 0x0D)
                s[i + 2] = mul(a, 0x0D) ^ mul(b, 0x09) ^ mul(c0, 0x0E) ^ mul(d, 0x0B)
                s[i + 3] = mul(a, 0x0B) ^ mul(b, 0x0D) ^ mul(c0, 0x09) ^ mul(d, 0x0E)
        s = [s[0], s[13], s[10], s[7], s[4], s[1], s[14], s[11],
             s[8], s[5], s[2], s[15], s[12], s[9], s[6], s[3]]
        s = [self._SI[b] for b in s]
        for i in range(16):
            s[i] ^= rk[i]
        return bytes(s)


_PureAES128._SI = tuple({v: i for i, v in enumerate(_PureAES128._S)}[i] for i in range(256))


def _aes_is_fast():
    return AES_BACKEND in ("cryptography", "pycryptodome")


def _pure_ctr_decrypt(key, counter, data):
    if not data:
        return b""
    counter = counter[:16].ljust(16, b"\0") if len(counter) >= 16 else counter.ljust(16, b"\0")
    aes = _PureAES128(key)
    ctr = int.from_bytes(counter, "big")
    out = bytearray()
    for offset in range(0, len(data), 16):
        ks = aes.encrypt_block(ctr.to_bytes(16, "big"))
        ctr = (ctr + 1) & ((1 << 128) - 1)
        chunk = data[offset:offset + 16]
        out.extend(c ^ k for c, k in zip(chunk, ks))
    return bytes(out)


def _pure_cbc_decrypt(key, iv, data):
    if not data:
        return b""
    if len(data) % 16:
        data = data[:len(data) - (len(data) % 16)]
    aes = _PureAES128(key)
    prev = (iv[:16] if len(iv) >= 16 else iv).ljust(16, b"\0")
    out = bytearray()
    for i in range(0, len(data), 16):
        block = data[i:i + 16]
        dec = aes.decrypt_block(block)
        out.extend(d ^ p for d, p in zip(dec, prev))
        prev = block
    return bytes(out)


def _aes_ctr_decrypt(key, counter, data):
    if AES_BACKEND == "cryptography":
        decryptor = Cipher(algorithms.AES(key), modes.CTR(counter)).decryptor()
        return decryptor.update(data) + decryptor.finalize()
    if AES_BACKEND == "pycryptodome":
        return CryptoAES.new(key, CryptoAES.MODE_CTR, nonce=b"", initial_value=counter).decrypt(data)
    return _pure_ctr_decrypt(key, counter, data)


def _aes_cbc_decrypt(key, iv, data):
    if AES_BACKEND == "cryptography":
        decryptor = Cipher(algorithms.AES(key), modes.CBC(iv)).decryptor()
        return decryptor.update(data) + decryptor.finalize()
    if AES_BACKEND == "pycryptodome":
        return CryptoAES.new(key, CryptoAES.MODE_CBC, iv).decrypt(data)
    return _pure_cbc_decrypt(key, iv, data)


def _cache_dir():
    global _CACHE_DIR
    if _CACHE_DIR and os.path.isdir(_CACHE_DIR):
        return _CACHE_DIR
    roots = (
        "/data/user/0/com.fongmi.android.oktv/cache",
        "/data/data/com.fongmi.android.oktv/cache",
        "/data/user/0/com.fongmi.android.tv/cache",
        "/data/data/com.fongmi.android.tv/cache",
        "/sdcard/Android/data/com.fongmi.android.oktv/cache",
        "/sdcard/Android/data/com.fongmi.android.tv/cache",
        "/sdcard/Download",
    )
    candidates = [os.path.join(root, "spider_cache") for root in roots]
    try:
        candidates.append(os.path.join(tempfile.gettempdir(), "spider_cache"))
    except Exception:
        pass
    try:
        candidates.append(os.path.join(os.getcwd(), "spider_cache"))
    except Exception:
        pass
    for path in candidates:
        try:
            os.makedirs(path, exist_ok=True)
            test = os.path.join(path, ".w")
            with open(test, "wb") as fh:
                fh.write(b"1")
            os.remove(test)
            _CACHE_DIR = path
            return path
        except Exception:
            continue
    _CACHE_DIR = tempfile.mkdtemp(prefix="spider_cache_")
    return _CACHE_DIR


def _get(url, headers=None, timeout=12, attempts=2):
    h = {"User-Agent": UA, "Accept-Language": "zh-CN,zh;q=0.9", "Referer": SITE + "/"}
    if headers:
        h.update(headers)
    last = None
    for i in range(attempts):
        try:
            r = requests.get(url, headers=h, timeout=timeout, verify=False)
            r.raise_for_status()
            r.encoding = r.encoding or "utf-8"
            if not r.text:
                raise RuntimeError("empty response")
            return r.text
        except Exception as err:
            last = err
            time.sleep(0.6 * (i + 1))
    raise RuntimeError("fetch failed: %s %s" % (url, last))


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


def _item(x):
    x = x or {}
    return {
        "vod_id": str(x.get("vod_id") or ""),
        "vod_name": str(x.get("vod_name") or ""),
        "vod_pic": str(x.get("vod_pic") or ""),
        "vod_remarks": _brand_mark(x.get("vod_remarks")),
        "vod_content": str(x.get("vod_content") or ""),
    }


def _deref(data, idx, seen):
    if not isinstance(idx, int) or idx in seen or idx < 0 or idx >= len(data):
        return idx
    seen = seen | {idx}
    value = data[idx]
    if isinstance(value, dict):
        return {k: _deref(data, x, seen) for k, x in value.items()}
    if isinstance(value, list):
        if len(value) == 2 and isinstance(value[0], str) and isinstance(value[1], int):
            return _deref(data, value[1], seen)
        return [_deref(data, x, seen) for x in value]
    return value


def _nuxt_values(page):
    m = re.search(r'id="__NUXT_DATA__"[^>]*>(.*?)</script>', page or "", re.S)
    if not m:
        return []
    data = json.loads(m.group(1))
    root = _deref(data, 1, frozenset())
    payload = root.get("data") if isinstance(root, dict) else None
    if isinstance(payload, dict):
        return list(payload.values())
    return []


def _fetch(path):
    return _nuxt_values(_get(SITE + path))


def _pick(values, key):
    for value in values:
        if isinstance(value, dict) and key in value:
            return value
    return {}


def _rows(items):
    rows = []
    seen = set()
    for x in items or []:
        if not isinstance(x, dict):
            continue
        vid = str(x.get("id") or "").strip()
        name = str(x.get("title") or "").strip()
        if not vid or not name or vid in seen:
            continue
        seen.add(vid)
        count = x.get("episodeCount")
        free = x.get("freeEpisodes")
        remark = ""
        if isinstance(count, int) and count > 0:
            remark = "全%d集" % count
            if isinstance(free, int) and 0 <= free < count:
                remark += " · 免費%d集" % free
        producer = str(x.get("producer") or "").strip()
        if producer:
            remark = (remark + " · " + producer) if remark else producer
        tags = []
        for tag in x.get("tags") or []:
            if isinstance(tag, dict) and tag.get("name"):
                tags.append(str(tag["name"]))
        rows.append(_item({
            "vod_id": vid,
            "vod_name": name,
            "vod_pic": str(x.get("posterUrl") or ""),
            "vod_remarks": remark,
            "vod_content": " · ".join(tags),
        }))
    return rows


def _home_rows():
    home = _pick(_fetch("/"), "latest")
    items = list(home.get("featured") or []) + list(home.get("latest") or [])
    return _rows(items)


def _list_result(path, page, total_hint=0):
    box = _pick(_fetch(path), "items")
    rows = _rows(box.get("items"))
    has_more = bool(box.get("hasMore"))
    if total_hint > 0:
        pagecount = max(1, (total_hint + 23) // 24)
        total = total_hint
    else:
        pagecount = page + 1 if has_more else page
        total = (page - 1) * 24 + len(rows) + (24 if has_more else 0)
    if not has_more:
        pagecount = min(pagecount, page) if total_hint <= 0 else pagecount
    if has_more and pagecount <= page:
        pagecount = page + 1
    if len(rows) > 24:
        pagecount = page
    return {"page": page, "pagecount": pagecount, "limit": 24, "total": total, "list": rows}


def _norm_id(raw):
    text = str(raw or "").strip()
    m = re.search(r"title/([A-Za-z0-9]+)", text)
    if m:
        return m.group(1)
    return re.sub(r"[^A-Za-z0-9_-]", "", text.split(":")[0].split("/")[0])


class Spider(_BaseSpider):
    def getName(self):
        return "色色短劇"

    def isVideoFormat(self, url):
        u = str(url or "").lower()
        return any(k in u for k in (".mp4", ".m3u8", "video_mp4", "mime_type=video"))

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
        try:
            rows = _home_rows()
        except Exception:
            rows = []
        return _stamp({"class": class_list, "filters": filters, "list": rows})

    def homeVideoContent(self):
        try:
            rows = _home_rows()
        except Exception:
            rows = []
        return _stamp({"list": rows})

    def categoryContent(self, tid, pg, filter, extend):
        try:
            page = max(1, int(pg))
        except (TypeError, ValueError):
            page = 1
        raw = str(tid or "").strip()
        sub = ""
        if "/" in raw:
            raw, sub = raw.split("/", 1)
        base = LEGACY_TID.get(raw, raw)
        if isinstance(extend, str) and extend:
            try:
                extend = json.loads(extend)
            except Exception:
                extend = {}
        params = {}
        groups = []
        for c in CATEGORY_TREE:
            if c["type_id"] == base:
                if c.get("subcategories"):
                    groups.append(c["subcategories"])
                groups.extend(c.get("groups", []))
                break
        if isinstance(extend, dict):
            for g in groups:
                value = extend.get(g["key"])
                if value:
                    params[g["key"]] = str(value).strip().strip("/").split("/")[-1]
            for key in ("sub", "category", "cate", "selector"):
                value = extend.get(key)
                if value:
                    sub = str(value).strip().strip("/").split("/")[-1]
                    break
        genre = str(params.get("genre") or sub or "").strip()
        studio = str(params.get("studio") or "").strip()
        try:
            if base == "ranking":
                if page > 1:
                    return _stamp({"page": page, "pagecount": 1, "limit": 50, "total": 50, "list": []})
                return _stamp(_list_result("/ranking", 1, 50))
            if base == "genres" and genre in GENRE_COUNTS:
                return _stamp(_list_result("/genre/" + genre + ("" if page == 1 else "?page=" + str(page)), page, GENRE_COUNTS[genre]))
            if base == "studios" and studio in STUDIO_COUNTS:
                return _stamp(_list_result("/studio/" + studio + ("" if page == 1 else "?page=" + str(page)), page, STUDIO_COUNTS[studio]))
            if base == "free":
                return _stamp(_list_result("/browse/free" + ("" if page == 1 else "?page=" + str(page)), page, 972))
            if base == "vip":
                return _stamp(_list_result("/browse/vip" + ("" if page == 1 else "?page=" + str(page)), page, 0))
            return _stamp(_list_result("/browse" + ("" if page == 1 else "?page=" + str(page)), page, 972))
        except Exception:
            return _stamp({"page": page, "pagecount": page, "limit": 24, "total": 0, "list": []})

    def searchContent(self, key, quick=False, pg="1"):
        try:
            page = max(1, int(pg))
        except (TypeError, ValueError):
            page = 1
        word = str(key or "").strip()
        if not word:
            return _stamp({"page": page, "pagecount": 1, "limit": 24, "total": 0, "list": []})
        try:
            from urllib.parse import quote
            box = _pick(_fetch("/search?q=" + quote(word)), "items")
            rows = _rows(box.get("items"))
        except Exception:
            rows = []
        total = len(rows)
        pagecount = max(1, (total + 23) // 24)
        start = (page - 1) * 24
        return _stamp({"page": page, "pagecount": pagecount, "limit": 24, "total": total, "list": rows[start:start + 24]})

    def detailContent(self, ids):
        sid = _norm_id(ids[0] if isinstance(ids, (list, tuple)) and ids else ids)
        series = {}
        try:
            box = _pick(_fetch("/title/" + sid), "series")
            series = box.get("series") or {}
        except Exception:
            series = {}
        episodes = series.get("episodes") or []
        parts = []
        free_count = 0
        for ep in episodes:
            if not isinstance(ep, dict):
                continue
            number = ep.get("number")
            if not isinstance(number, int):
                continue
            access = str(ep.get("access") or "")
            if access == "free":
                free_count += 1
            label = "第%d集" % number
            if access and access != "free":
                label += "(" + access.upper() + ")"
            parts.append(label + "$" + sid + ":" + str(number))
        tags = []
        for tag in series.get("tags") or []:
            if isinstance(tag, dict) and tag.get("name"):
                tags.append(str(tag["name"]))
        remark = ""
        if parts:
            remark = "全%d集" % len(parts)
            if free_count and free_count < len(parts):
                remark += " · 免費%d集" % free_count
            elif free_count == len(parts):
                remark += " · 免費"
        return _stamp({"list": [{
            "vod_id": sid,
            "vod_name": str(series.get("title") or ""),
            "vod_pic": str(series.get("posterUrl") or ""),
            "vod_year": "",
            "vod_area": "",
            "vod_director": str(series.get("producer") or ""),
            "vod_actor": "",
            "vod_content": str(series.get("description") or ""),
            "vod_remarks": _brand_mark(remark),
            "vod_type": " · ".join(tags),
            "vod_play_from": "色色短劇" if parts else "",
            "vod_play_url": "#".join(parts),
        }]})

    def _extract_direct(self, flag, vid):
        text = str(vid or "").strip()
        m = re.search(r"([A-Za-z0-9]{6,})(?:[:/]|/ep/)(\d+)", text)
        if not m:
            m2 = re.search(r"title/([A-Za-z0-9]+)(?:/ep/(\d+))?", text)
            if not m2:
                return "", {}
            sid = m2.group(1)
            number = m2.group(2) or "1"
        else:
            sid = m.group(1)
            number = m.group(2)
        try:
            box = _pick(_fetch("/title/" + sid + "/ep/" + str(number)), "play")
            play = box.get("play") or {}
            url = str(play.get("url") or "").strip()
            if url.startswith(("http://", "https://")):
                return url, {"User-Agent": MEDIA_UA, "Referer": SITE + "/title/" + sid + "/ep/" + str(number)}
        except Exception:
            pass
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
            }
        text = str(id or "").strip()
        m = re.search(r"([A-Za-z0-9]{6,})(?:[:/]|/ep/)(\d+)", text)
        if m:
            page_url = SITE + "/title/" + m.group(1) + "/ep/" + m.group(2)
        else:
            page_url = SITE + "/title/" + _norm_id(text)
        return {
            "parse": 1,
            "jx": 0,
            "playUrl": "",
            "url": page_url,
            "header": {"User-Agent": UA, "Referer": SITE + "/"},
        }

    def proxy(self, param):
        return self.localProxy(param)

    def localProxy(self, param):
        if isinstance(param, str):
            try:
                param = json.loads(param)
            except Exception:
                param = dict(parse_qs(param))
        param = param or {}
        flat = {}
        for k, v in param.items():
            if isinstance(v, (list, tuple)):
                flat[k] = v[0] if v else ""
            else:
                flat[k] = v
        param = flat
        vid = str(param.get("vid") or param.get("id") or param.get("mediaId") or "").strip()
        if not vid:
            for key, value in param.items():
                text = str(value or "").strip()
                if text.isdigit() and len(text) >= 10:
                    vid = text
                    break
        if not vid:
            return [400, "text/plain; charset=utf-8", b"missing vid"]
        return [404, "text/plain; charset=utf-8", b"direct playback, no local proxy needed"]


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
