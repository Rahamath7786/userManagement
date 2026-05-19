from django.urls import re_path
from .consumers.MainConsumer import UserManagementConsumer

websocket_urlpatterns = [
    re_path(r'ws/manage/$', UserManagementConsumer.as_asgi()),
]