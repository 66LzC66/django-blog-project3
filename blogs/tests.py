"""验收清单对应的自动化测试（指导文档 6.1 / 6.2 / 6.3）。

运行方式：python manage.py test
"""
from datetime import timedelta

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from .models import BlogPost


class BlogPostViewsTests(TestCase):
    """覆盖：公开可读、登录要求、新增/编辑表单、所有权判断、排序、404。"""

    def setUp(self):
        self.mina = User.objects.create_user(username="mina", password="mina2026pw")
        self.kai = User.objects.create_user(username="kai", password="kai2026pw")
        self.post1 = BlogPost.objects.create(
            title="黄昏的校园漫步",
            text="傍晚六点，下课铃响过之后。",
            owner=self.mina,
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
        self.client.login(username="mina", password="mina2026pw")
        response = self.client.get(reverse("blogs:new_post"))
        self.assertEqual(response.status_code, 200)
        form = response.context["form"]
        self.assertFalse(form.is_bound)          # 未提交 → 初始为空
        self.assertIsNone(form.instance.pk)

    def test_new_post_creates_record_with_owner(self):
        self.client.login(username="mina", password="mina2026pw")
        before = BlogPost.objects.count()
        response = self.client.post(
            reverse("blogs:new_post"),
            {"title": "新的一篇", "text": "这是正文。"},
        )
        self.assertEqual(response.status_code, 302)          # 保存成功 → 302
        self.assertEqual(BlogPost.objects.count(), before + 1)
        post = BlogPost.objects.get(title="新的一篇")
        self.assertEqual(post.owner, self.mina)              # owner = 当前登录用户
        self.assertEqual(response.url, reverse("blogs:detail", args=[post.pk]))

    def test_new_post_blank_title_rejected_no_save(self):
        self.client.login(username="mina", password="mina2026pw")
        before = BlogPost.objects.count()
        response = self.client.post(reverse("blogs:new_post"), {"title": "", "text": "x"})
        self.assertEqual(response.status_code, 200)          # 重显表单，不保存
        self.assertEqual(BlogPost.objects.count(), before)
        self.assertEqual(response.context["form"].errors["title"], ["This field is required."])

    # ---- 6.2 编辑表单 ----
    def test_edit_form_loads_original_values(self):
        self.client.login(username="mina", password="mina2026pw")
        response = self.client.get(reverse("blogs:edit_post", args=[self.post1.pk]))
        self.assertEqual(response.status_code, 200)
        form = response.context["form"]
        self.assertEqual(form.instance.pk, self.post1.pk)    # 同一条记录
        self.assertEqual(form.initial["title"], self.post1.title)

    def test_edit_updates_same_record(self):
        self.client.login(username="mina", password="mina2026pw")
        before = BlogPost.objects.count()
        response = self.client.post(
            reverse("blogs:edit_post", args=[self.post1.pk]),
            {"title": "黄昏的校园漫步（修改版）", "text": "改了之后的正文。"},
        )
        self.assertEqual(response.status_code, 302)          # 302 → 详情页
        self.assertEqual(BlogPost.objects.count(), before)   # 总数不变
        self.post1.refresh_from_db()
        self.assertEqual(self.post1.title, "黄昏的校园漫步（修改版）")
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
        self.assertEqual(self.post1.title, "黄昏的校园漫步")  # 原标题不变

    def test_owner_can_edit_own_post(self):
        self.client.login(username="mina", password="mina2026pw")
        response = self.client.get(reverse("blogs:edit_post", args=[self.post1.pk]))
        self.assertEqual(response.status_code, 200)
