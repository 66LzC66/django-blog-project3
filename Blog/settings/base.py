"""
Django settings for Blog project —— 公共基础配置。

本文件被 Blog.settings.dev（开发）与 Blog.settings.prod（生产）共同导入。
SECRET_KEY / DEBUG / ALLOWED_HOSTS 等与环境相关的配置不在这里，
请分别到 dev.py、prod.py 中查看和修改。
"""

from pathlib import Path

# Build paths inside the project like this: BASE_DIR / 'subdir'.
# base.py 位于 Blog/settings/ 下，比原 settings.py 多一层目录，因此多取一层 parent
BASE_DIR = Path(__file__).resolve().parent.parent.parent


# 环境相关配置（SECRET_KEY / DEBUG / ALLOWED_HOSTS 等）见 dev.py、prod.py


# Application definition

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    # 我的应用
    'blogs',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'whitenoise.middleware.WhiteNoiseMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'Blog.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

WSGI_APPLICATION = 'Blog.wsgi.application'


# Database
# https://docs.djangoproject.com/en/5.2/ref/settings/#databases

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': BASE_DIR / 'db.sqlite3',
    }
}


# Password validation
# https://docs.djangoproject.com/en/5.2/ref/settings/#auth-password-validators

AUTH_PASSWORD_VALIDATORS = [
    {
        'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator',
    },
]


# Internationalization
# https://docs.djangoproject.com/en/5.2/topics/i18n/

LANGUAGE_CODE = 'zh-hans'

TIME_ZONE = 'Asia/Shanghai'

USE_I18N = True

USE_TZ = True


# Static files (CSS, JavaScript, Images)
# https://docs.djangoproject.com/en/5.2/howto/static-files/

STATIC_URL = 'static/'

# collectstatic 收集目录（生产环境由 WhiteNoise 提供）
STATIC_ROOT = BASE_DIR / 'staticfiles'

# 演示数据 fixture 目录（python manage.py loaddata demo 可从此处加载）
FIXTURE_DIRS = [BASE_DIR / 'fixtures']

# Default primary key field type
# https://docs.djangoproject.com/en/5.2/ref/settings/#default-auto-field

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

# 登录/退出后的跳转
LOGIN_REDIRECT_URL = 'blogs:home'
LOGOUT_REDIRECT_URL = 'blogs:home'

# 图片上传（加分功能 14）：用户上传的配图存放在项目根目录的 media/ 下
MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / 'media'
