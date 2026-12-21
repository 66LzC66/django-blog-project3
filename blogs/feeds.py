"""RSS 订阅：输出最新 20 篇文章。"""
from django.contrib.syndication.views import Feed
from django.urls import reverse

from .models import BlogPost


class LatestEntriesFeed(Feed):
    title = "lzc 的个人博客"
    description = "lzc 的个人博客：最新 20 篇文章"

    def link(self):
        return reverse("blogs:home")

    def items(self):
        return BlogPost.objects.order_by("-date_added", "-pk")[:20]

    def item_title(self, item):
        return item.title

    def item_description(self, item):
        # 只给一段摘要，避免把整篇正文塞进订阅内容
        return item.text[:200]

    def item_link(self, item):
        return reverse("blogs:detail", args=[item.pk])

    def item_author_name(self, item):
        return item.owner.username

    def item_pubdate(self, item):
        return item.date_added
