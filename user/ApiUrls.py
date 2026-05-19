from django.urls import path
from .views import CreateTenantView,CreateUserView,CreateRoleView,AssignRoleToUserView,CreatePermissionView,AssignPermissionToUserView,CreateProjectView,AssignProjectToUserView
from .views import UpdateProjectView,UpdateTenantView,UpdateUserView,UpdateUserProjectView,UpdateRolePermissionView,UpdateRoleView,UpdatePermissionView
from .views import TenantView,PermissionView,ProjectView,RoleView,UserView,UserProjectView,RolePermissionView
from .views import loginPost
urlpatterns = [


    path("loginApi/", loginPost, name="loginApi"),
    


    # post
    path('createtenant/', CreateTenantView.as_view()),
    path('createproject/', CreateProjectView.as_view()),
    path('createrole/', CreateRoleView.as_view()),
    path('createpermission/', CreatePermissionView.as_view()),
    path('createuser/', CreateUserView.as_view()),
     # ASSIGN(post)
    path('assignproject/', AssignProjectToUserView.as_view()),
    path('assignpermission/', AssignPermissionToUserView.as_view()),
    path('assignrole/', AssignRoleToUserView.as_view()),

    # get 
    path('tenant/', TenantView.as_view()),  # GET list + single
    path('project/', ProjectView.as_view()),  # GET list + single
    path('role/', RoleView.as_view()),  # GET list + single
    path('permission/', PermissionView.as_view()),  # GET list + single
    path('user/', UserView.as_view()),  # GET list + single
    path('userprojects/', UserProjectView.as_view()),  # GET list + single
    path('rolepermissions/', RolePermissionView.as_view()),  # GET list + single
    
    # update
    path('updatetenant/', UpdateTenantView.as_view()),
    path('Updateuser/', UpdateUserView.as_view()),
    path('Updateproject/', UpdateProjectView.as_view()),
    path('updateuserproject/', UpdateUserProjectView.as_view()),
    path('updaterolepermission/', UpdateRolePermissionView.as_view()),
    path('updaterole/', UpdateRoleView.as_view()),
    path('updatepermission/', UpdatePermissionView.as_view()),


    
    # path('assignusertenant/', AssignUserTenantView.as_view()),


]