from typing import Any

import requests
import urllib.parse

result=requests.get("https://api.trace.moe/search?anilistInfo&url={}"
  .format(urllib.parse.quote_plus("https://images.plurk.com/32B15UXxymfSMwKGTObY5e.jpg"))
).json()

url="https://langchaindemo.oss-cn-beijing.aliyuncs.com/32B15UXxymfSMwKGTObY5e.jpg"

print(result)

def tracemoe_search(image_path: str) -> None | str | dict[str, str | Any]:
    """
    当用户提供一张动漫截图的 URL 时使用此工具。
    它能通过图像识别技术找出动漫的名称、具体集数以及预览视频。
    参数 image_path 必须是图片的公网 URL 地址。
    """
    # 1. 编码 URL
    encoded_url = urllib.parse.quote_plus(image_path)
    api_url = f"https://api.trace.moe/search?anilistInfo&url={encoded_url}"
    try:
        response = requests.get(api_url, timeout=10)
        response.raise_for_status()
        data = response.json()
        best_match=data["result"][0]

        anilist = best_match.get("anilist", {})
        title_cn = anilist.get("title", {}).get("chinese", "未知")
        title_na = anilist.get("title", {}).get("native", "未知")
        episodes=anilist.get("episodes", {})
        similarity = best_match.get("similarity", 0)


        at_seconds = int(best_match.get("at", 0))
        minutes = at_seconds // 60
        seconds = at_seconds % 60

        if similarity < 0.85:
            return "识别结果相似度较低，可能不是原片截图或该番剧不在库中。"

        return {
            "anime_name": title_cn or title_na,
            "episode": episodes,
            "at_time": f"{minutes:02d}:{seconds:02d}",
            "similarity": f"{similarity:.2%}",
            "anilist_id": anilist.get("id")
        }

    except Exception as e:
        print(e)

print(tracemoe_search(url))