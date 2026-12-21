from django.conf import settings
from django.db import models


class Tag(models.Model):
    """文章标签：一个标签可以挂在多篇文章上，一篇文章也可以有多个标签。"""

    name = models.CharField("名称", max_length=50, unique=True)

    def __str__(self):
        return self.name


class BlogPost(models.Model):
    """一篇博文。"""

    title = models.CharField("标题", max_length=160)
    text = models.TextField("正文（支持 Markdown）")
    date_added = models.DateTimeField("发布时间", auto_now_add=True)
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, verbose_name="作者")
    # 加分功能 1：标签（多对多）
    tags = models.ManyToManyField(Tag, blank=True, related_name="posts", verbose_name="标签")
    # 加分功能 5：置顶
    is_pinned = models.BooleanField("置顶", default=False)
    # 加分功能 14：配图（需要 Pillow）
    image = models.ImageField("配图", upload_to="posts/images/", blank=True, null=True)
    # 加分功能 15：阅读量
    view_count = models.PositiveIntegerField("阅读量", default=0)

    class Meta:
        # 排序规则：置顶优先，其次按发布时间倒序，最后按主键倒序保证稳定
        ordering = ["-is_pinned", "-date_added", "-pk"]

    def __str__(self):
        return self.title


class Comment(models.Model):
    """文章评论：登录用户可发，游客可读，仅评论作者可删。"""

    post = models.ForeignKey(BlogPost, on_delete=models.CASCADE, related_name="comments", verbose_name="文章")
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, verbose_name="评论者")
    text = models.TextField("评论内容")
    date_added = models.DateTimeField("评论时间", auto_now_add=True)

    class Meta:
        ordering = ["date_added", "pk"]

    def __str__(self):
        return f"{self.owner} 对《{self.post}》的评论"


class Like(models.Model):
    """点赞记录：同一用户对同一篇文章只能点一次（联合唯一约束）。"""

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, verbose_name="用户")
    post = models.ForeignKey(BlogPost, on_delete=models.CASCADE, related_name="likes", verbose_name="文章")

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["user", "post"], name="unique_like_per_user_post"),
        ]

    def __str__(self):
        return f"{self.user} 赞了《{self.post}》"
