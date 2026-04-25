import os
import uuid
import base64
import oss2
from dotenv import load_dotenv
load_dotenv()
from io import BytesIO


def upload_base64_to_oss(base64_str: str) -> str:
    """
    将 Base64 图片上传到阿里云 OSS
    """
    # 1.处理Base64格式(去除 data:image/png;base64, 前缀)
 #   if "," in base64_str:
  #      header, base64_str = base64_str.split(",")

    img_data = base64.b64decode(base64_str)

    auth = oss2.Auth(os.getenv("OSS_ACCESS_KEY_ID"), os.getenv("OSS_ACCESS_KEY_SECRET"))
    bucket = oss2.Bucket(auth, os.getenv("OSS_ENDPOINT"), os.getenv("OSS_BUCKET"))

    file_name = f"animation_pic/{uuid.uuid4()}.png"

    bucket.put_object(file_name, img_data)

    # 格式：https://bucket-name.endpoint/file-path
    url = f"https://{os.getenv('OSS_BUCKET')}.{os.getenv('OSS_ENDPOINT')}/{file_name}"

    print(url)
    return url

upload_base64_to_oss(base64_str="1234")