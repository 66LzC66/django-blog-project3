"""生产环境配置：DEBUG=False，密钥与域名从环境变量读取，默认开启 HTTPS 安全项。

使用前必须设置：
    DJANGO_SECRET_KEY    必填，随机 50 位以上字符串
    DJANGO_ALLOWED_HOSTS 必填，逗号分隔，例如 "example.com,127.0.0.1"
可选：
    DJANGO_HTTPS=0            本地用 HTTP 冒烟测试时关闭 HTTPS 重定向/安全 Cookie（默认 1）
    DJANGO_CSRF_TRUSTED_ORIGINS=https://example.com
    DJANGO_SERVE_MEDIA=1      没有 Nginx 等前置服务器时让 Django 提供 /media/（默认 0）
"""

import os

from .base import *  # noqa: F401,F403

DEBUG = False

SECRET_KEY = os.environ["DJANGO_SECRET_KEY"]  # 缺失直接报错，避免误用开发密钥

ALLOWED_HOSTS = [
    h.strip()
    for h in os.environ.get("DJANGO_ALLOWED_HOSTS", "").split(",")
    if h.strip()
]
if not ALLOWED_HOSTS:
    raise RuntimeError("生产环境必须设置环境变量 DJANGO_ALLOWED_HOSTS（逗号分隔）")

# 是否启用 HTTPS 相关安全项：默认开启；本地 HTTP 冒烟测试可设 DJANGO_HTTPS=0
HTTPS = os.environ.get("DJANGO_HTTPS", "1") == "1"

SECURE_SSL_REDIRECT = HTTPS
SESSION_COOKIE_SECURE = HTTPS
CSRF_COOKIE_SECURE = HTTPS
SECURE_HSTS_SECONDS = 31536000 if HTTPS else 0
SECURE_HSTS_INCLUDE_SUBDOMAINS = HTTPS
SECURE_HSTS_PRELOAD = HTTPS

# 部署在 Nginx / 反向代理后，由代理传入 X-Forwarded-Proto 时识别 HTTPS
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_REFERRER_POLICY = "same-origin"
X_FRAME_OPTIONS = "DENY"

CSRF_TRUSTED_ORIGINS = [
    h.strip()
    for h in os.environ.get("DJANGO_CSRF_TRUSTED_ORIGINS", "").split(",")
    if h.strip()
]

# 静态文件：collectstatic 后由 WhiteNoise 直接提供
STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {
        "BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage",
    },
}

# 没有 Nginx 等前置服务器时，可设 DJANGO_SERVE_MEDIA=1 让 Django 提供 /media/
SERVE_MEDIA = os.environ.get("DJANGO_SERVE_MEDIA", "0") == "1"

# 生产日志输出到控制台（由 gunicorn / systemd 等收集）
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "handlers": {"console": {"class": "logging.StreamHandler"}},
    "root": {"handlers": ["console"], "level": "INFO"},
}
