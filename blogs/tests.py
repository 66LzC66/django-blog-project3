"""验收清单对应的自动化测试（指导文档 6.1 / 6.2 / 6.3）。

运行方式：python manage.py test
"""
from datetime import timedelta
import base64
import os
import shutil
import tempfile

from django.conf import settings
from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import IntegrityError
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from .models import BlogPost, Comment, Like, Tag


class BlogPostViewsTests(TestCase):
    """覆盖：公开可读、登录要求、新增/编辑表单、所有权判断、排序、404。"""

    def setUp(self):
        self.lzc = User.objects.create_user(username="lzc", password="lzc2026pw")
        self.kai = User.objects.create_user(username="kai", password="kai2026pw")
        self.post1 = BlogPost.objects.create(
            title="我的第一篇博客",
            text="欢迎来到我的个人博客，这是我写下的第一篇文章。",
            owner=self.lzc,
        )
        self.post2 = BlogPost.objects.create(
            title="图书馆的下午",
            text="下午没课，我在图书馆靠窗的位置坐了一下午。",
            owner=self.kai,
        )
        # 强制错开时间，保证排序确定
        BlogPost.objects.filter(pk=self.post2.pk).update(date_added=self.post1.date_added)
        BlogPost.objects.filter(pk=self.post1.pk).update(
            date_added=self.post2.date_added + timedelta(minutes=10)
        )

    # ---- 6.1 游客公开可读 ----
    def test_home_visible_anonymously(self):
        response = self.client.get(reverse("blogs:home"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.post1.title)
        self.assertContains(response, self.post2.title)

    def test_home_sorted_newest_first(self):
        response = self.client.get(reverse("blogs:home"))
        posts = list(response.context["posts"])
        dates = [p.date_added for p in posts]
        self.assertEqual(dates, sorted(dates, reverse=True))

    def test_detail_visible_anonymously(self):
        response = self.client.get(reverse("blogs:detail", args=[self.post1.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.post1.text)

    def test_missing_post_404(self):
        response = self.client.get(reverse("blogs:detail", args=[999]))
        self.assertEqual(response.status_code, 404)

    # ---- 6.1 游客受限：新增/编辑要求登录 ----
    def test_new_post_requires_login(self):
        response = self.client.get(reverse("blogs:new_post"))
        self.assertEqual(response.status_code, 302)
        self.assertIn("/accounts/login/", response.url)

    def test_edit_post_requires_login(self):
        response = self.client.get(reverse("blogs:edit_post", args=[self.post1.pk]))
        self.assertEqual(response.status_code, 302)
        self.assertIn("/accounts/login/", response.url)

    # ---- 6.2 新增表单 ----
    def test_new_post_form_initially_empty(self):
        self.client.login(username="lzc", password="lzc2026pw")
        response = self.client.get(reverse("blogs:new_post"))
        self.assertEqual(response.status_code, 200)
        form = response.context["form"]
        self.assertFalse(form.is_bound)          # 未提交 → 初始为空
        self.assertIsNone(form.instance.pk)

    def test_new_post_creates_record_with_owner(self):
        self.client.login(username="lzc", password="lzc2026pw")
        before = BlogPost.objects.count()
        response = self.client.post(
            reverse("blogs:new_post"),
            {"title": "新的一篇", "text": "这是正文。"},
        )
        self.assertEqual(response.status_code, 302)          # 保存成功 → 302
        self.assertEqual(BlogPost.objects.count(), before + 1)
        post = BlogPost.objects.get(title="新的一篇")
        self.assertEqual(post.owner, self.lzc)              # owner = 当前登录用户
        self.assertEqual(response.url, reverse("blogs:detail", args=[post.pk]))

    def test_new_post_blank_title_rejected_no_save(self):
        self.client.login(username="lzc", password="lzc2026pw")
        before = BlogPost.objects.count()
        response = self.client.post(reverse("blogs:new_post"), {"title": "", "text": "x"})
        self.assertEqual(response.status_code, 200)          # 重显表单，不保存
        self.assertEqual(BlogPost.objects.count(), before)
        self.assertEqual(response.context["form"].errors["title"], ["这个字段是必填项。"])

    # ---- 6.2 编辑表单 ----
    def test_edit_form_loads_original_values(self):
        self.client.login(username="lzc", password="lzc2026pw")
        response = self.client.get(reverse("blogs:edit_post", args=[self.post1.pk]))
        self.assertEqual(response.status_code, 200)
        form = response.context["form"]
        self.assertEqual(form.instance.pk, self.post1.pk)    # 同一条记录
        self.assertEqual(form.initial["title"], self.post1.title)

    def test_edit_updates_same_record(self):
        self.client.login(username="lzc", password="lzc2026pw")
        before = BlogPost.objects.count()
        response = self.client.post(
            reverse("blogs:edit_post", args=[self.post1.pk]),
            {"title": "我的第一篇博客（修改版）", "text": "改了之后的正文。"},
        )
        self.assertEqual(response.status_code, 302)          # 302 → 详情页
        self.assertEqual(BlogPost.objects.count(), before)   # 总数不变
        self.post1.refresh_from_db()
        self.assertEqual(self.post1.title, "我的第一篇博客（修改版）")
        self.assertEqual(self.post1.text, "改了之后的正文。")

    # ---- 6.1 权限：仅作者能改 ----
    def test_non_owner_cannot_open_edit(self):
        self.client.login(username="kai", password="kai2026pw")
        response = self.client.get(reverse("blogs:edit_post", args=[self.post1.pk]))
        self.assertEqual(response.status_code, 403)

    def test_non_owner_cannot_post_edit(self):
        self.client.login(username="kai", password="kai2026pw")
        response = self.client.post(
            reverse("blogs:edit_post", args=[self.post1.pk]),
            {"title": "被 Kai 篡改", "text": "x"},
        )
        self.assertEqual(response.status_code, 403)          # 处理表单之前拒绝
        self.post1.refresh_from_db()
        self.assertEqual(self.post1.title, "我的第一篇博客")  # 原标题不变

    def test_owner_can_edit_own_post(self):
        self.client.login(username="lzc", password="lzc2026pw")
        response = self.client.get(reverse("blogs:edit_post", args=[self.post1.pk]))
        self.assertEqual(response.status_code, 200)


class BonusFeaturesTests(TestCase):
    """加分功能 1–17 的自动化测试（18 为文档，不写测试）。"""

    TINY_PNG = base64.b64decode(
        "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg=="
    )

    def setUp(self):
        self.lzc = User.objects.create_user(username="lzc", password="lzc2026pw")
        self.kai = User.objects.create_user(username="kai", password="kai2026pw")
        self.post1 = BlogPost.objects.create(
            title="我的第一篇博客",
            text="欢迎来到我的个人博客，这是我写下的第一篇文章。",
            owner=self.lzc,
        )
        self.post2 = BlogPost.objects.create(
            title="图书馆的下午",
            text="下午没课，我在图书馆靠窗的位置坐了一下午。",
            owner=self.kai,
        )

    # ---- 1 标签 ----
    def test_tag_filter_page(self):
        tag = Tag.objects.create(name="随笔")
        self.post1.tags.add(tag)
        response = self.client.get(reverse("blogs:tag_posts", args=[tag.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.post1.title)
        self.assertNotContains(response, self.post2.title)

    def test_detail_shows_tags(self):
        tag = Tag.objects.create(name="随笔")
        self.post1.tags.add(tag)
        response = self.client.get(reverse("blogs:detail", args=[self.post1.pk]))
        self.assertContains(response, "#随笔")

    def test_new_post_saves_tags(self):
        tag = Tag.objects.create(name="测试标签")
        self.client.login(username="lzc", password="lzc2026pw")
        response = self.client.post(
            reverse("blogs:new_post"),
            {"title": "带标签的文章", "text": "正文", "tags": [tag.pk]},
        )
        self.assertEqual(response.status_code, 302)
        post = BlogPost.objects.get(title="带标签的文章")
        self.assertEqual(list(post.tags.all()), [tag])

    # ---- 2 分页 ----
    def test_home_paginates_ten_per_page(self):
        for i in range(12):
            BlogPost.objects.create(title=f"分页测试{i}", text="内容", owner=self.lzc)
        response = self.client.get(reverse("blogs:home"))
        self.assertEqual(len(response.context["posts"]), 10)
        self.assertEqual(response.context["page_obj"].paginator.num_pages, 2)
        self.assertContains(response, "下一页")
        page2 = self.client.get(reverse("blogs:home"), {"page": 2})
        self.assertEqual(len(page2.context["posts"]), 4)   # 2 + 12 = 14 篇，第 2 页 4 篇

    # ---- 3 关于我 ----
    def test_about_page_public(self):
        response = self.client.get(reverse("blogs:about"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "关于我")

    # ---- 4 摘要 ----
    def test_home_shows_excerpt_not_full_text(self):
        long_text = "摘" * 200
        BlogPost.objects.create(title="很长的一篇", text=long_text, owner=self.lzc)
        response = self.client.get(reverse("blogs:home"))
        self.assertContains(response, "摘" * 50)
        self.assertNotContains(response, long_text)

    # ---- 5 置顶 ----
    def test_pinned_post_shown_first(self):
        BlogPost.objects.filter(pk=self.post2.pk).update(is_pinned=True)
        response = self.client.get(reverse("blogs:home"))
        posts = list(response.context["posts"])
        self.assertEqual(posts[0].pk, self.post2.pk)
        self.assertContains(response, "置顶")

    # ---- 6 首页统计 ----
    def test_home_shows_post_count(self):
        response = self.client.get(reverse("blogs:home"))
        self.assertContains(response, "共 2 篇文章")

    # ---- 7 空状态 ----
    def test_empty_state_message(self):
        BlogPost.objects.all().delete()
        response = self.client.get(reverse("blogs:home"))
        self.assertContains(response, "还没有文章。")

    # ---- 8 友好日期 + 时区 ----
    def test_home_shows_friendly_date(self):
        self.assertEqual(settings.TIME_ZONE, "Asia/Shanghai")
        local = timezone.localtime(self.post1.date_added)
        response = self.client.get(reverse("blogs:home"))
        self.assertContains(response, local.strftime("%Y-%m-%d %H:%M"))

    # ---- 9 注册 ----
    def test_register_creates_user_and_logs_in(self):
        response = self.client.post(
            reverse("register"),
            {"username": "newuser", "password1": "ComplexPass2026!", "password2": "ComplexPass2026!"},
        )
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, reverse("blogs:home"))
        user = User.objects.get(username="newuser")
        self.assertEqual(self.client.session.get("_auth_user_id"), str(user.pk))

    # ---- 10 评论 ----
    def test_comment_create_and_guest_can_read(self):
        self.client.login(username="kai", password="kai2026pw")
        response = self.client.post(
            reverse("blogs:add_comment", args=[self.post1.pk]), {"text": "写得好！"}
        )
        self.assertEqual(response.status_code, 302)
        comment = Comment.objects.get()
        self.assertEqual(comment.owner, self.kai)
        self.assertEqual(comment.post, self.post1)
        self.client.logout()
        detail = self.client.get(reverse("blogs:detail", args=[self.post1.pk]))
        self.assertContains(detail, "写得好！")

    def test_comment_requires_login(self):
        response = self.client.post(
            reverse("blogs:add_comment", args=[self.post1.pk]), {"text": "游客评论"}
        )
        self.assertEqual(response.status_code, 302)
        self.assertIn("/accounts/login/", response.url)
        self.assertEqual(Comment.objects.count(), 0)

    def test_only_comment_author_can_delete(self):
        comment = Comment.objects.create(post=self.post1, owner=self.kai, text="评论")
        self.client.login(username="lzc", password="lzc2026pw")          # 非作者
        response = self.client.post(reverse("blogs:delete_comment", args=[comment.pk]))
        self.assertEqual(response.status_code, 403)
        self.assertTrue(Comment.objects.filter(pk=comment.pk).exists())
        self.client.login(username="kai", password="kai2026pw")          # 作者本人
        response = self.client.post(reverse("blogs:delete_comment", args=[comment.pk]))
        self.assertEqual(response.status_code, 302)
        self.assertFalse(Comment.objects.filter(pk=comment.pk).exists())

    # ---- 11 点赞 ----
    def test_like_toggle(self):
        self.client.login(username="kai", password="kai2026pw")
        response = self.client.post(reverse("blogs:toggle_like", args=[self.post1.pk]))
        self.assertEqual(response.status_code, 302)
        self.assertEqual(Like.objects.count(), 1)
        detail = self.client.get(reverse("blogs:detail", args=[self.post1.pk]))
        self.assertEqual(detail.context["like_count"], 1)
        self.assertTrue(detail.context["liked"])
        self.assertContains(detail, "已点赞")
        # 再点一次 → 取消点赞
        self.client.post(reverse("blogs:toggle_like", args=[self.post1.pk]))
        self.assertEqual(Like.objects.count(), 0)

    def test_like_requires_login(self):
        response = self.client.post(reverse("blogs:toggle_like", args=[self.post1.pk]))
        self.assertEqual(response.status_code, 302)
        self.assertIn("/accounts/login/", response.url)
        self.assertEqual(Like.objects.count(), 0)

    def test_like_unique_constraint(self):
        Like.objects.create(user=self.kai, post=self.post1)
        with self.assertRaises(IntegrityError):
            Like.objects.create(user=self.kai, post=self.post1)

    # ---- 12 搜索 ----
    def test_search_matches_title_and_keeps_keyword(self):
        response = self.client.get(reverse("blogs:home"), {"q": "图书馆"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["q"], "图书馆")
        self.assertContains(response, self.post2.title)
        self.assertNotContains(response, self.post1.title)
        self.assertContains(response, 'value="图书馆"')

    def test_search_matches_text(self):
        response = self.client.get(reverse("blogs:home"), {"q": "靠窗"})
        self.assertContains(response, self.post2.title)
        self.assertNotContains(response, self.post1.title)

    # ---- 13 Markdown ----
    def test_markdown_rendered_to_html(self):
        self.post1.text = "## 小标题\n\n**加粗文字**"
        self.post1.save()
        response = self.client.get(reverse("blogs:detail", args=[self.post1.pk]))
        self.assertContains(response, "<h2>小标题</h2>", html=False)
        self.assertContains(response, "<strong>加粗文字</strong>", html=False)

    # ---- 14 图片上传 ----
    def test_new_post_with_image(self):
        self.client.login(username="lzc", password="lzc2026pw")
        image = SimpleUploadedFile("test.png", self.TINY_PNG, content_type="image/png")
        tmp_dir = tempfile.mkdtemp()
        try:
            with override_settings(MEDIA_ROOT=tmp_dir):
                response = self.client.post(
                    reverse("blogs:new_post"),
                    {"title": "带图文章", "text": "正文", "image": image},
                )
                self.assertEqual(response.status_code, 302)
                post = BlogPost.objects.get(title="带图文章")
                self.assertTrue(post.image)
                detail = self.client.get(reverse("blogs:detail", args=[post.pk]))
                self.assertContains(detail, post.image.url)
                self.assertTrue(os.path.exists(post.image.path))
        finally:
            shutil.rmtree(tmp_dir, ignore_errors=True)

    # ---- 15 阅读量 ----
    def test_view_count_increments(self):
        self.client.get(reverse("blogs:detail", args=[self.post1.pk]))
        self.client.get(reverse("blogs:detail", args=[self.post1.pk]))
        self.post1.refresh_from_db()
        self.assertEqual(self.post1.view_count, 2)
        response = self.client.get(reverse("blogs:detail", args=[self.post1.pk]))
        self.assertContains(response, "阅读 3")

    # ---- 16 归档 ----
    def test_archive_groups_by_year_month(self):
        response = self.client.get(reverse("blogs:archive"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "文章归档")
        local = timezone.localtime(self.post1.date_added)
        self.assertContains(response, f"{local.year}年{local.month}月")

    # ---- 17 RSS ----
    def test_rss_feed_returns_latest_entries(self):
        response = self.client.get(reverse("blogs:rss"))
        self.assertEqual(response.status_code, 200)
        self.assertIn("application/rss+xml", response["Content-Type"])
        self.assertContains(response, self.post1.title)

    def test_rss_limits_to_twenty_items(self):
        for i in range(25):
            BlogPost.objects.create(title=f"订阅测试{i}", text="内容", owner=self.lzc)
        response = self.client.get(reverse("blogs:rss"))
        self.assertEqual(response.content.decode("utf-8").count("<item>"), 20)

    # ---- 补充：自定义标签 ----
    def test_new_post_creates_custom_tags(self):
        self.client.login(username="lzc", password="lzc2026pw")
        response = self.client.post(
            reverse("blogs:new_post"),
            {"title": "自定义标签文章", "text": "正文", "new_tags": "旅行，摄影、Django 学习笔记"},
        )
        self.assertEqual(response.status_code, 302)
        post = BlogPost.objects.get(title="自定义标签文章")
        self.assertEqual(
            set(post.tags.values_list("name", flat=True)),
            {"旅行", "摄影", "Django", "学习笔记"},
        )

    def test_edit_post_adds_custom_tag(self):
        self.client.login(username="lzc", password="lzc2026pw")
        response = self.client.post(
            reverse("blogs:edit_post", args=[self.post1.pk]),
            {"title": self.post1.title, "text": self.post1.text, "new_tags": "新标签"},
        )
        self.assertEqual(response.status_code, 302)
        self.assertIn("新标签", list(self.post1.tags.values_list("name", flat=True)))

    def test_custom_tag_too_long_rejected(self):
        self.client.login(username="lzc", password="lzc2026pw")
        response = self.client.post(
            reverse("blogs:new_post"),
            {"title": "超长标签文章", "text": "正文", "new_tags": "x" * 51},
        )
        self.assertEqual(response.status_code, 200)
        self.assertFalse(BlogPost.objects.filter(title="超长标签文章").exists())

    # ---- 补充：首页缩略图 ----
    def test_home_shows_image_thumbnail(self):
        self.post2.image = "posts/images/welcome.png"
        self.post2.save()
        response = self.client.get(reverse("blogs:home"))
        self.assertContains(response, "post-thumb")
        self.assertContains(response, "/media/posts/images/welcome.png")

    # ---- 补充：状态变更视图仅接受 POST ----
    def test_add_comment_get_not_allowed(self):
        self.client.login(username="kai", password="kai2026pw")
        response = self.client.get(reverse("blogs:add_comment", args=[self.post1.pk]))
        self.assertEqual(response.status_code, 405)

    def test_delete_comment_get_not_allowed(self):
        comment = Comment.objects.create(post=self.post1, owner=self.kai, text="评论")
        self.client.login(username="kai", password="kai2026pw")
        response = self.client.get(reverse("blogs:delete_comment", args=[comment.pk]))
        self.assertEqual(response.status_code, 405)
        self.assertTrue(Comment.objects.filter(pk=comment.pk).exists())

    def test_toggle_like_get_not_allowed(self):
        self.client.login(username="kai", password="kai2026pw")
        response = self.client.get(reverse("blogs:toggle_like", args=[self.post1.pk]))
        self.assertEqual(response.status_code, 405)
        self.assertEqual(Like.objects.count(), 0)

    # ---- 补充：Markdown 消毒 ----
    def test_markdown_strips_script_tags(self):
        self.post1.text = "正文<script>alert('xss')</script>**安全**"
        self.post1.save()
        response = self.client.get(reverse("blogs:detail", args=[self.post1.pk]))
        self.assertNotContains(response, "<script>")
        self.assertContains(response, "<strong>安全</strong>", html=False)
