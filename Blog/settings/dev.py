"""开发环境配置：python manage.py runserver / test 默认使用本文件。"""

import os

from .base import *  # noqa: F401,F403

DEBUG = os.environ.get("DJANGO_DEBUG", "1") == "1"

# 本地开发用原来的默认密钥；设置了环境变量则优先使用环境变量
SECRET_KEY = os.environ.get(
    "DJANGO_SECRET_KEY",
    "django-insecure-5+cnvh$)$e%-4mbmznmjp9#=isx20p5hne@x=3g=8-be*op(qp",
)

ALLOWED_HOSTS = [
    h.strip()
    for h in os.environ.get(
        "DJANGO_ALLOWED_HOSTS", "127.0.0.1,localhost,[::1]"
    ).split(",")
    if h.strip()
]
