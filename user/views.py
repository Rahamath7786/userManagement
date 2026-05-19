
from django.shortcuts import render

# Create your views here.


import json
from django.http import JsonResponse
from django.views import View
from django.contrib.auth.hashers import make_password
from .models import User, Tenant,Role,UserRole,Permission,RolePermission,Project, UserProject


from django.shortcuts import render, redirect
from django.contrib.auth.hashers import check_password
from django.utils import timezone
from .models import User
from django.db import transaction





# user/views.py
from django.shortcuts import render, redirect
from django.contrib.auth.hashers import check_password
from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer
from django.utils import timezone
from .models import User, LoginHistory
from django.conf import settings
import logging

logger = logging.getLogger(__name__)

from django.shortcuts import render, redirect
from django.contrib.auth.hashers import check_password
from django.utils import timezone
from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer

from .models import User, LoginHistory


def loginPost(request):
    if request.method != "POST":
        return redirect("login")

    email = request.POST.get("email")
    password = request.POST.get("password")
    clientIp = get_client_ip(request)

    if not email or not password:
        return render(request, "login.html", {"error": "All fields required"})

    try:
        user = User.objects.get(email=email)

        # -------------------------
        # SUCCESS LOGIN
        # -------------------------
        if check_password(password, user.passwordHash):

            if user.status != "active":
                save_login_history(user, email, clientIp, "Failed")
                return render(request, "login.html", {"error": "User not active"})

            if user.isLocked:
                save_login_history(user, email, clientIp, "Failed")
                return render(request, "login.html", {"error": "User locked"})

            # reset user state
            user.failedAttempts = 0
            user.lastLogin = timezone.now()
            user.save()

            request.session["userId"] = user.userId
            request.session["email"] = user.email
            request.session["isAuthenticated"] = True
            request.session.save()

            save_login_history(user, user.name, clientIp, "Success")

            broadcast_login_history(user, clientIp, "Success")

            return redirect("users")

        # -------------------------
        # FAILED PASSWORD
        # -------------------------
        user.failedAttempts += 1
        if user.failedAttempts >= 5:
            user.isLocked = True
        user.save()

        save_login_history(user, user.name, clientIp, "Failed")
        broadcast_login_history(user, clientIp, "Failed")

        return render(request, "login.html", {"error": "Invalid credentials"})

    except User.DoesNotExist:
        save_login_history(None, email, clientIp, "Failed")
        broadcast_login_history(None, clientIp, "Failed")

        return render(request, "login.html", {"error": "Invalid credentials"})

def save_login_history(user, email, ip, status):
    LoginHistory.objects.create(
        user=user,
        email=email,
        ipAddress=ip,
        status=status
    )

def get_client_ip(request):
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded_for:
        ip = x_forwarded_for.split(',')[0]
    else:
        ip = request.META.get('REMOTE_ADDR')
    return ip

def broadcast_login_history(user, ipAddress, status):
    channel_layer = get_channel_layer()

    async_to_sync(channel_layer.group_send)(
        "user_events",
        {
            "type": "broadcast_message",
            "message": {
                "event": "login_history_update",
                "data": {
                    "userId": user.userId if user else None,
                    "userName": user.name if user else "Unknown",
                    "email": user.email if user else None,   # 🔥 ADD THIS
                    "loginTime": str(timezone.now()),
                    "ipAddress": ipAddress,
                    "status": status
                }
            }
        }
    )





# def save_login_history(user, username, ip, status):
#     LoginHistory.objects.create(
#         user=user,
#         ipAddress=ip,
#         status=status
#     )

# from django.shortcuts import render, redirect
# from django.contrib.auth import login
# from django.contrib.auth.hashers import check_password
# from django.contrib.auth.models import AnonymousUser
# from django.contrib.sessions.models import Session
# from django.http import HttpResponse
# from .models import User

# def loginPost(request):
#     if request.method != "POST":
#         return redirect("login")

#     email = request.POST.get("email")
#     password = request.POST.get("password")

#     if not email or not password:
#         return render(request, "login.html", {"error": "All fields required"})

#     try:
#         user = User.objects.get(email=email)
#     except User.DoesNotExist:
#         return render(request, "login.html", {"error": "Invalid credentials"})

#     # ✅ Check password
#     if not check_password(password, user.passwordHash):
#         return render(request, "login.html", {"error": "Invalid credentials"})

#     # ✅ Check status
#     if user.status != "active":
#         return render(request, "login.html", {"error": "User inactive"})

#     # ✅ CREATE SESSION MANUALLY
#     request.session["userId"] = user.userId
#     request.session["email"] = user.email
#     request.session["isAuthenticated"] = True
    
#     request.session.save()   # ✅ IMPORTANT

#     request.session.set_expiry(3600)  # 1 hour

#     # Update login info
#     from django.utils import timezone
#     user.lastLogin = timezone.now()
#     user.failedAttempts = 0
#     user.save()

#     return redirect("users")











# creation(post)

class CreateTenantView(View):

    def post(self, request):
        try:
            data = json.loads(request.body)

            name = data.get("name")

            if not name:
                return JsonResponse({"error": "name required"}, status=400)

            if Tenant.objects.filter(name=name).exists():
                return JsonResponse({"error": "Tenant already exists"}, status=400)

            tenant = Tenant.objects.create(name=name)

            return JsonResponse({
                "message": "Tenant created successfully",
                "tenantId": tenant.tenantId
            })

        except Exception as e:
            return JsonResponse({"error": str(e)}, status=500)



from django.views import View
from django.http import JsonResponse
import json

from .models import Project, Tenant


class CreateProjectView(View):

    def post(self, request):
        try:
            data = json.loads(request.body)

            tenantId = data.get("tenantId")
            projectName = data.get("projectName")
            location = data.get("location")
            capacityMw = data.get("capacityMw")

            # ✅ Validation
            if not tenantId or not projectName:
                return JsonResponse({
                    "error": "tenantId and projectName required"
                }, status=400)

            # ✅ Normalize input
            projectName = projectName.strip()

            # Optional normalization for location
            if location:
                location = location.strip()

            # ✅ Check tenant exists
            try:
                tenant = Tenant.objects.get(tenantId=tenantId)
            except Tenant.DoesNotExist:
                return JsonResponse({
                    "error": "Tenant not found"
                }, status=404)

            # ✅ Duplicate check (case-insensitive)
            if Project.objects.filter(
                tenant=tenant,
                projectname__iexact=projectName
            ).exists():
                return JsonResponse({
                    "error": "Project already exists for this tenant"
                }, status=400)

            # ✅ Create project
            project = Project.objects.create(
                tenant=tenant,
                projectname=projectName,
                location=location,
                capacityMw=capacityMw
            )

            return JsonResponse({
                "message": "Project created successfully",
                "projectId": project.projectId
            }, status=201)

        except json.JSONDecodeError:
            return JsonResponse({
                "error": "Invalid JSON"
            }, status=400)

        except Exception as e:
            return JsonResponse({
                "error": str(e)
            }, status=500)

class CreateRoleView(View):

    def post(self, request):
        try:
            data = json.loads(request.body)

            # tenantId = data.get("tenantId")
            roleName = data.get("roleName")

            # ✅ Validation
            if not roleName:
                return JsonResponse({"error": " roleName required"}, status=400)

            # ✅ Check tenant exists
            # try:
            #     tenant = Tenant.objects.get(tenantId=tenantId)
            # except Tenant.DoesNotExist:
            #     return JsonResponse({"error": "Tenant not found"}, status=404)

            # ✅ Prevent duplicate role in same tenant
            if Role.objects.filter(roleName__iexact=roleName.strip()).exists():
                return JsonResponse({"error": "Role already exists"}, status=400)

            # ✅ Create role
            role = Role.objects.create(
                # tenant=tenant,
                roleName=roleName
            )

            return JsonResponse({
                "message": "Role created successfully",
                "roleId": role.roleId
            })

        except Exception as e:
            return JsonResponse({"error": str(e)}, status=500)

class CreatePermissionView(View):

    def post(self, request):
        try:
            data = json.loads(request.body)

            name = data.get("name")
            module = data.get("module")

            # ✅ Validation
            if not name or not module:
                return JsonResponse({"error": "name and module required"}, status=400)

            # ✅ Prevent duplicate
            if Permission.objects.filter(name=name, module=module).exists():
                return JsonResponse({"error": "Permission already exists"}, status=400)

            # ✅ Create permission
            permission = Permission.objects.create(
                name=name,
                module=module
            )

            return JsonResponse({
                "message": "Permission created successfully",
                "permissionId": permission.permissionId
            })

        except Exception as e:
            return JsonResponse({"error": str(e)}, status=500)

class CreateUserView(View):

    def post(self, request):
        try:
            data = json.loads(request.body)

            name = data.get("name")
            email = data.get("email")
            password = data.get("password")

            if not name or not email or not password:
                return JsonResponse({"error": "Missing fields"}, status=400)

            if User.objects.filter(email=email).exists():
                return JsonResponse({"error": "Email already exists"}, status=400)

            user = User.objects.create(
                name=name,
                email=email,
                passwordHash=make_password(password),
                status="active"
            )

            return JsonResponse({
                "message": "User created",
                "userId": user.userId
            })

        except Exception as e:
            return JsonResponse({"error": str(e)}, status=500)

class AssignProjectToUserView(View):

    def post(self, request):
        try:
            data = json.loads(request.body)

            userId = data.get("userId")
            projectId = data.get("projectId")
            roleId = data.get("roleId")

            # ✅ Validation
            if not userId or not projectId or not roleId:
                return JsonResponse({
                    "error": "userId, projectId, roleId required"
                }, status=400)

            # ✅ Get user
            try:
                user = User.objects.get(userId=userId)
            except User.DoesNotExist:
                return JsonResponse({"error": "User not found"}, status=404)

            # ✅ Get project
            try:
                project = Project.objects.get(projectId=projectId)
            except Project.DoesNotExist:
                return JsonResponse({"error": "Project not found"}, status=404)

            # ✅ Get role
            try:
                role = Role.objects.get(roleId=roleId)
            except Role.DoesNotExist:
                return JsonResponse({"error": "Role not found"}, status=404)

            # 🔥 VALIDATION 1: user belongs to tenant
            # if not UserTenant.objects.filter(user=user, tenant=project.tenant).exists():
            #     return JsonResponse({
            #         "error": "User not in this tenant"
            #     }, status=400)

            # 🔥 VALIDATION 2: role belongs to same tenant
            # if role.tenant != project.tenant:
            #     return JsonResponse({
            #         "error": "Role and project tenant mismatch"
            #     }, status=400)

            # 🔥 Prevent duplicate
            if UserProject.objects.filter(
                user=user,
                project=project,
                role=role
            ).exists():
                return JsonResponse({
                    "error": "User already assigned to this project"
                }, status=400)

            # ✅ Assign
            userProject = UserProject.objects.create(
                user=user,
                project=project,
                role=role
            )

            return JsonResponse({
                "message": "Project assigned successfully",
                "id": userProject.id
            })

        except Exception as e:
            return JsonResponse({"error": str(e)}, status=500)

class AssignPermissionToUserView(View):

    def post(self, request):
        try:
            data = json.loads(request.body)

            userId = data.get("userId")
            roleId = data.get("roleId")
            permissionId = data.get("permissionId")
            projectId = data.get("projectId")
            status = data.get("status", "active")

            if not userId or not roleId or not permissionId or not projectId:
                return JsonResponse({
                    "error": "userId, roleId, permissionId, projectId required"
                }, status=400)

            # ✅ Fetch objects
            try:
                user = User.objects.get(userId=userId)
                role = Role.objects.get(roleId=roleId)
                permission = Permission.objects.get(permissionId=permissionId)
                project = Project.objects.get(projectId=projectId)
            except Exception:
                return JsonResponse({"error": "Invalid IDs"}, status=404)

            # 🔥 VALIDATION: user must have this role in this project
            if not UserProject.objects.filter(
                user=user,
                project=project,
                role=role
            ).exists():
                return JsonResponse({
                    "error": "User not assigned with this role in this project"
                }, status=400)

            # ✅ Check existing
            existing = RolePermission.objects.filter(
                user=user,
                role=role,
                permission=permission,
                project=project
            ).first()

            if existing:
                existing.status = status
                existing.save()

                return JsonResponse({
                    "message": "Permission updated"
                })

            # ✅ Create
            rp = RolePermission.objects.create(
                user=user,
                role=role,
                permission=permission,
                project=project,
                status=status
            )

            return JsonResponse({
                "message": "Permission assigned",
                "id": rp.id
            })

        except Exception as e:
            return JsonResponse({"error": str(e)}, status=500)

class AssignRoleToUserView(View):

    def post(self, request):
        try:
            data = json.loads(request.body)

            userId = data.get("userId")
            roleId = data.get("roleId")

            # ✅ Validation
            if not userId or not roleId:
                return JsonResponse({"error": "userId and roleId required"}, status=400)

            # ✅ Get user
            try:
                user = User.objects.get(userId=userId)
            except User.DoesNotExist:
                return JsonResponse({"error": "User not found"}, status=404)

            # ✅ Get role
            try:
                role = Role.objects.get(roleId=roleId)
            except Role.DoesNotExist:
                return JsonResponse({"error": "Role not found"}, status=404)

            # 🔥 CRITICAL VALIDATION
            # Check user belongs to role's tenant
            # if not UserTenant.objects.filter(user=user, tenant=role.tenant).exists():
            #     return JsonResponse({
            #         "error": "User does not belong to this tenant"
            #     }, status=400)

            if not UserProject.objects.filter(
                user=user,
                role=role
            ).exists():
                return JsonResponse({
                    "error": "User must be assigned to project with this role first"
                }, status=400)
            
            # ✅ Prevent duplicate assignment
            if UserRole.objects.filter(user=user, role=role).exists():
                return JsonResponse({
                    "error": "User already has this role"
                }, status=400)

            # ✅ Assign role
            userRole = UserRole.objects.create(
                user=user,
                role=role
            )

            return JsonResponse({
                "message": "Role assigned to user successfully",
                "userRoleId": userRole.userRoleId
            })

        except Exception as e:
            return JsonResponse({"error": str(e)}, status=500)


# viewing(get)
class TenantView(View):

    def get(self, request):
        try:
            tenantId = request.GET.get("tenantId")
            status=request.GET.get("tenantStatus")
            

            if tenantId:
                # 🔹 Single
                try:
                    tenant = Tenant.objects.get(tenantId=tenantId)
                except Tenant.DoesNotExist:
                    return JsonResponse({"error": "Tenant not found"}, status=404)

                data = {
                    "tenantId": tenant.tenantId,
                    "name": tenant.name
                }

                return JsonResponse(data)

            else:
                # 🔹 List
                tenants = Tenant.objects.all()
                if status:
                    tenants = tenants.filter(status=status)

                data = []
                for t in tenants:
                    data.append({
                        "tenantId": t.tenantId,
                        "name": t.name
                    })

                return JsonResponse(data, safe=False)

        except Exception as e:
            return JsonResponse({"error": str(e)}, status=500)

class ProjectView(View):

    def get(self, request):
        try:
            projectId = request.GET.get("projectId")
            tenantId = request.GET.get("tenantId")   # ✅ 
            status=request.GET.get("tenantStatus")

            if projectId:
                p = Project.objects.get(projectId=projectId)

                return JsonResponse({
                    "tenantId": p.tenant.tenantId,
                    "tenantName": p.tenant.name,
                    "projectId": p.projectId,
                    "projectName": p.projectname,
                    "location": p.location,
                    "capacityMw": str(p.capacityMw),
                    "status": p.status
                })

            queryset = Project.objects.all()

            if tenantId:
                queryset = queryset.filter(tenant__tenantId=tenantId)  # ✅ FILTER
            if status:
                queryset = queryset.filter(status=status)

            data = []
            for p in queryset:
                data.append({
                    "tenantId": p.tenant.tenantId,
                    "tenantName": p.tenant.name, 
                    "projectId": p.projectId,
                    "projectName": p.projectname,
                    "location": p.location,
                    "capacityMw": str(p.capacityMw),
                    "status": p.status
                })

            return JsonResponse(data, safe=False)

        except Exception as e:
            return JsonResponse({"error": str(e)}, status=500)



# return JsonResponse({"error": str(e)}, status=500)

class RoleView(View):

    def get(self, request):
        try:
            roleId = request.GET.get("roleId")
            status = request.GET.get("rolestatus")
            # tenantId = request.GET.get("tenantId")   # ✅ NEW

            if roleId:
                r = Role.objects.get(roleId=roleId)

                return JsonResponse({
                    # "tenantId": r.tenant.tenantId,
                    # "tenantName": r.tenant.name,
                    "roleId": r.roleId,
                    "roleName": r.roleName,
                    "status": r.status
                })

            queryset = Role.objects.all()
            if status:
                queryset = queryset.filter(status=status)

            # if tenantId:
            #     queryset = queryset.filter(tenant__tenantId=tenantId)   # ✅ FILTER

            data = []
            for r in queryset:
                data.append({
                    # "tenantId": r.tenant.tenantId,
                    # "tenantName": r.tenant.name,
                    "roleId": r.roleId,
                    "roleName": r.roleName,
                    
                    "status": r.status
                })

            return JsonResponse(data, safe=False)

        except Exception as e:
            return JsonResponse({"error": str(e)}, status=500)

class PermissionView(View):

    def get(self, request):
        try:
            permissionId = request.GET.get("permissionId")

            if permissionId:
                try:
                    p = Permission.objects.get(permissionId=permissionId)
                except Permission.DoesNotExist:
                    return JsonResponse({"error": "Permission not found"}, status=404)

                data = {
                    "permissionId": p.permissionId,
                    "name": p.name,
                    "module": p.module,
                    "status": p.status
                }

                return JsonResponse(data)

            else:
                permissions = Permission.objects.all()

                data = []
                for p in permissions:
                    data.append({
                        "permissionId": p.permissionId,
                        "name": p.name,
                        "module": p.module,
                        "status": p.status
                    })

                return JsonResponse(data, safe=False)

        except Exception as e:
            return JsonResponse({"error": str(e)}, status=500)

class UserView(View):

    def get(self, request):
        try:
            userId = request.GET.get("userId")

            if userId:
                try:
                    u = User.objects.get(userId=userId)
                except User.DoesNotExist:
                    return JsonResponse({"error": "User not found"}, status=404)

                data = {
                    "userId": u.userId,
                    "name": u.name,
                    "email": u.email,
                    "status": u.status,
                    "isLocked": u.isLocked
                }

                return JsonResponse(data)

            else:
                users = User.objects.all()

                data = []
                for u in users:
                    data.append({
                        "userId": u.userId,
                        "name": u.name,
                        "email": u.email,
                        "status": u.status,
                        "isLocked": u.isLocked
                    })

                return JsonResponse(data, safe=False)

        except Exception as e:
            return JsonResponse({"error": str(e)}, status=500)

class UserProjectView(View):

    def get(self, request):
        try:
            userId = request.GET.get("userId")

            queryset = UserProject.objects.all()

            if userId:
                queryset = queryset.filter(user__userId=userId)

            data = []
            for up in queryset:
                data.append({
                    "id": up.id,
                    "userId": up.user.userId,
                    "username": up.user.name,
                    "projectId": up.project.projectId,
                    "projectName":up.project.projectname,
                    "roleId": up.role.roleId,
                    "roleName": up.role.roleName,
                    "status": up.status
                })

            return JsonResponse(data, safe=False)

        except Exception as e:
            return JsonResponse({"error": str(e)}, status=500)

class RolePermissionView(View):

    def get(self, request):
        try:
            userId = request.GET.get("userId")

            queryset = RolePermission.objects.all()

            if userId:
                queryset = queryset.filter(user__userId=userId)

            data = []
            for rp in queryset:
                data.append({
                    "id": rp.id,
                    "userId": rp.user.userId,
                    "roleId": rp.role.roleId,
                    "projectId": rp.project.projectId,
                    "permissionId": rp.permission.permissionId,
                    "status": rp.status
                })

            return JsonResponse(data, safe=False)

        except Exception as e:
            return JsonResponse({"error": str(e)}, status=500)

# update(patch)

class UpdateTenantView(View):

    def patch(self, request):
        try:
            data = json.loads(request.body)

            tenantId = data.get("tenantId")
            name = data.get("name")

            if not tenantId:
                return JsonResponse({"error": "tenantId required"}, status=400)

            try:
                tenant = Tenant.objects.get(tenantId=tenantId)
            except Tenant.DoesNotExist:
                return JsonResponse({"error": "Tenant not found"}, status=404)

            if name:
                tenant.name = name

            tenant.save()

            return JsonResponse({
                "message": "Tenant updated successfully"
            })

        except Exception as e:
            return JsonResponse({"error": str(e)}, status=500)

class UpdateProjectView(View):

    def patch(self, request):
        try:
            data = json.loads(request.body)

            projectId = data.get("projectId")

            if not projectId:
                return JsonResponse({"error": "projectId required"}, status=400)

            try:
                project = Project.objects.get(projectId=projectId)
            except Project.DoesNotExist:
                return JsonResponse({"error": "Project not found"}, status=404)

            # Optional updates
            if "projectName" in data:
                project.projectname = data["projectName"]

            if "location" in data:
                project.location = data["location"]

            if "capacityMw" in data:
                project.capacityMw = data["capacityMw"]

            if "status" in data:
                project.status = data["status"]

            project.save()

            return JsonResponse({
                "message": "Project updated successfully"
            })

        except Exception as e:
            return JsonResponse({"error": str(e)}, status=500)

class UpdateRoleView(View):

    def patch(self, request):
        try:
            data = json.loads(request.body)

            roleId = data.get("roleId")

            if not roleId:
                return JsonResponse({"error": "roleId required"}, status=400)

            role = Role.objects.get(roleId=roleId)

            if "roleName" in data:
                role.roleName = data["roleName"]

            if "status" in data:
                role.status = data["status"]

            role.save()

            return JsonResponse({"message": "Role updated"})

        except Exception as e:
            return JsonResponse({"error": str(e)}, status=500)

class UpdatePermissionView(View):

    def patch(self, request):
        try:
            data = json.loads(request.body)

            permissionId = data.get("permissionId")

            if not permissionId:
                return JsonResponse({"error": "permissionId required"}, status=400)

            permission = Permission.objects.get(permissionId=permissionId)

            if "name" in data:
                permission.name = data["name"]

            if "module" in data:
                permission.module = data["module"]

            if "status" in data:
                permission.status = data["status"]

            permission.save()

            return JsonResponse({"message": "Permission updated"})

        except Exception as e:
            return JsonResponse({"error": str(e)}, status=500)

class UpdateUserView(View):

    def patch(self, request):
        try:
            data = json.loads(request.body)

            userId = data.get("userId")

            if not userId:
                return JsonResponse({"error": "userId required"}, status=400)

            try:
                user = User.objects.get(userId=userId)
            except User.DoesNotExist:
                return JsonResponse({"error": "User not found"}, status=404)

            if "name" in data:
                user.name = data["name"]

            if "status" in data:
                user.status = data["status"]

            if "isLocked" in data:
                user.isLocked = data["isLocked"]

            user.save()

            return JsonResponse({
                "message": "User updated successfully"
            })

        except Exception as e:
            return JsonResponse({"error": str(e)}, status=500)

class UpdateRolePermissionView(View):

    def patch(self, request):
        try:
            data = json.loads(request.body)

            id = data.get("id")

            if not id:
                return JsonResponse({"error": "id required"}, status=400)

            try:
                rp = RolePermission.objects.get(id=id)
            except RolePermission.DoesNotExist:
                return JsonResponse({"error": "Mapping not found"}, status=404)

            user = rp.user

            # 🔥 Update role
            if "roleId" in data:
                try:
                    role = Role.objects.get(roleId=data["roleId"])
                except Role.DoesNotExist:
                    return JsonResponse({"error": "Role not found"}, status=404)

                rp.role = role

            # 🔥 Update project
            if "projectId" in data:
                try:
                    project = Project.objects.get(projectId=data["projectId"])
                except Project.DoesNotExist:
                    return JsonResponse({"error": "Project not found"}, status=404)

                rp.project = project

            # 🔥 Update permission
            if "permissionId" in data:
                try:
                    permission = Permission.objects.get(permissionId=data["permissionId"])
                except Permission.DoesNotExist:
                    return JsonResponse({"error": "Permission not found"}, status=404)

                rp.permission = permission

            # 🔥 VALIDATION: user must have this role+project
            if not UserProject.objects.filter(
                user=user,
                project=rp.project,
                role=rp.role
            ).exists():
                return JsonResponse({
                    "error": "Invalid mapping: user-role-project mismatch"
                }, status=400)

            # 🔥 Prevent duplicate
            if RolePermission.objects.filter(
                user=user,
                role=rp.role,
                permission=rp.permission,
                project=rp.project
            ).exclude(id=id).exists():
                return JsonResponse({
                    "error": "Duplicate permission mapping"
                }, status=400)

            # 🔥 Status update
            if "status" in data:
                rp.status = data["status"]

            rp.save()

            return JsonResponse({
                "message": "RolePermission updated successfully"
            })

        except Exception as e:
            return JsonResponse({"error": str(e)}, status=500)

class UpdateUserProjectView(View):

    def patch(self, request):
        try:
            data = json.loads(request.body)

            id = data.get("id")

            if not id:
                return JsonResponse({"error": "id required"}, status=400)

            try:
                up = UserProject.objects.get(id=id)
            except UserProject.DoesNotExist:
                return JsonResponse({"error": "Mapping not found"}, status=404)

            user = up.user

            # 🔥 If updating role
            if "roleId" in data:
                try:
                    new_role = Role.objects.get(roleId=data["roleId"])
                except Role.DoesNotExist:
                    return JsonResponse({"error": "Role not found"}, status=404)

                # 🔥 VALIDATION: role & project tenant must match
                # if new_role.tenant != up.project.tenant:
                #     return JsonResponse({
                #         "error": "Role and project tenant mismatch"
                #     }, status=400)

                # 🔥 Prevent duplicate
                if UserProject.objects.filter(
                    user=user,
                    project=up.project,
                    role=new_role
                ).exclude(id=id).exists():
                    return JsonResponse({
                        "error": "Duplicate mapping exists"
                    }, status=400)

                up.role = new_role

            # 🔥 If updating project
            if "projectId" in data:
                try:
                    new_project = Project.objects.get(projectId=data["projectId"])
                except Project.DoesNotExist:
                    return JsonResponse({"error": "Project not found"}, status=404)

                # 🔥 VALIDATION: tenant match
                # if up.role.tenant != new_project.tenant:
                #     return JsonResponse({
                #         "error": "Role and project tenant mismatch"
                #     }, status=400)

                up.project = new_project

            # 🔥 Status update
            if "status" in data:
                up.status = data["status"]

            up.save()

            return JsonResponse({
                "message": "UserProject updated successfully"
            })

        except Exception as e:
            return JsonResponse({"error": str(e)}, status=500)

