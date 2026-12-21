from django.contrib import admin

from .models import BlogPost, Comment, Like, Tag


@admin.register(BlogPost)
class BlogPostAdmin(admin.ModelAdmin):
    """文章后台：可直接在列表看到置顶、阅读量，并筛选标签。"""

    list_display = ("title", "owner", "is_pinned", "view_count", "date_added")
    list_filter = ("is_pinned", "tags")
    search_fields = ("title", "text")
    filter_horizontal = ("tags",)


@admin.register(Tag)
class TagAdmin(admin.ModelAdmin):
    list_display = ("name",)


@admin.register(Comment)
class CommentAdmin(admin.ModelAdmin):
    list_display = ("owner", "post", "date_added")


@admin.register(Like)
class LikeAdmin(admin.ModelAdmin):
    list_display = ("user", "post")
