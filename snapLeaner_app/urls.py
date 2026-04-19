from django.urls import path
from . import views

urlpatterns = [
    path("", views.landing, name="landing"),
    path("register/", views.register, name="register"),
    path("login/", views.login_view, name="login"),
    path("logout/", views.logout_view, name="logout"),
    path("forgot-password/", views.forgot_password, name="forgot_password"),
    path("chat/", views.index, name="home"),
    path("upload/", views.upload_and_query, name="upload_and_query"),
    path("chats/", views.get_chats, name="get_chats"),
    path("save-chat/", views.save_chat, name="save_chat"),
    path("delete-chat/", views.delete_chat, name="delete_chat"),
    path("admin_login/", views.admin_login, name="admin_login"),
    path("admin_home/", views.admin_home, name="admin_home"),
    path("admin_users/", views.admin_users, name="user_list"),
    path("admin_logout/", views.admin_logout, name="admin_logout"),
]
