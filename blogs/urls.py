from django.urls import path

from . import views
from .feeds import LatestEntriesFeed

app_name = "blogs"
urlpatterns = [
    path("", views.home, name="home"),
    path("about/", views.about, name="about"),
    path("archive/", views.archive, name="archive"),
    path("rss/", LatestEntriesFeed(), name="rss"),
    path("tags/<int:pk>/", views.tag_posts, name="tag_posts"),
    path("posts/new/", views.new_post, name="new_post"),
    path("posts/<int:pk>/", views.detail, name="detail"),
    path("posts/<int:pk>/edit/", views.edit_post, name="edit_post"),
    path("posts/<int:pk>/comment/", views.add_comment, name="add_comment"),
    path("posts/<int:pk>/like/", views.toggle_like, name="toggle_like"),
    path("comments/<int:pk>/delete/", views.delete_comment, name="delete_comment"),
]
