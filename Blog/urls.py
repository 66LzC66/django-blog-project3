from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import path, include

from blogs import views as blog_views

urlpatterns = [
    path('admin/', admin.site.urls),
    # 注册页必须放在自带的 accounts/ 之前，否则会被 django.contrib.auth.urls 抢先匹配
    path('accounts/register/', blog_views.register, name='register'),
    path('accounts/', include('django.contrib.auth.urls')),   # 自带登录/退出
    path('', include('blogs.urls')),
]

# 开发环境下让上传的图片（MEDIA）可以被访问
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

# 生产环境没有 Nginx 等静态服务器时，可设置 DJANGO_SERVE_MEDIA=1 让 Django 提供 /media/（默认关闭）
elif getattr(settings, 'SERVE_MEDIA', False):
    from django.urls import re_path
    from django.views.static import serve

    urlpatterns += [
        re_path(r'^media/(?P<path>.*)$', serve, {'document_root': settings.MEDIA_ROOT}),
    ]
