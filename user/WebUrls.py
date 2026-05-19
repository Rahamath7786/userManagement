from django.urls import path
from . import WebViews

urlpatterns = [
    # Login & Logout
    path('', WebViews.login_view, name='login'), # Root URL (/) lo login page vastund
    path("logout/", WebViews.logoutView, name="logout"),


    # Dashboard Pages (These match the names used in base.html sidebar)
    path('users/', WebViews.users_page, name='users'),
    path('tenants/', WebViews.tenants_page, name='tenants'),
    path('roles/', WebViews.roles_page, name='roles'),
    path('projects/', WebViews.projects_page, name='projects'),
    
    # Logs & Access
    path('audit-logs/', WebViews.audit_page, name='audit_logs'),
    path('login-history/', WebViews.login_history_page, name='login_history'),
    path('permissions/', WebViews.permissions_page, name='permissions'),
    path('UserRolePermissions/', WebViews.UserRolePermissions, name='UserRolePermissions'),
]