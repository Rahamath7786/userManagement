
from ..UtilityFunction.utils import SendSuccess, SendError, BroadcastUpdate
from ..UtilityFunction.userProjectSync import UserProjectSync
from ..UtilityFunction.auditLogs import AuditLogger

from channels.db import database_sync_to_async
from ..models import User, Project, Role, UserProject, RolePermission,LoginHistory
from django.contrib.auth.hashers import make_password

from ..UtilityFunction.utils import SendSuccess, SendError, BroadcastUpdate
from channels.db import database_sync_to_async
from ..models import User, Project, Role, UserProject, RolePermission,UserProject
from django.contrib.auth.hashers import make_password
import re

class UserHandler:

    # CREATE USER
    @staticmethod
    async def CreateUser(consumer, data, action):
        name = data.get("name")
        email = data.get("email")
        password = data.get("password")

        # 1. Basic Existence Check
        # calling log function  to record the logs
        if not name:
            # await AuditLogger.log(
            #     user=consumer.userObj,action="CREATE_USER",module="Users",status="FAILED",reason="User name required ",metadata=data,ipAddress=consumer.clientIp
            # )
            await SendError(consumer, "User name is required",action=action)
            return
        
        # calling log function  to record the logs
        if  not email :
            # await AuditLogger.log(
            #     user=consumer.userObj,action="CREATE_USER",module="Users",status="FAILED",reason="User email required ",metadata=data,ipAddress=consumer.clientIp
            # )
            await SendError(consumer, "User email is required",action=action)
            return
        
        # calling log function  to record the logs
        if not password:
            # await AuditLogger.log(
            #     user=consumer.userObj,action="CREATE_USER",module="Users",status="FAILED",reason="User password required ",metadata=data,ipAddress=consumer.clientIp
            # )
            await SendError(consumer, "user Password is required",action=action)
            return       

        # calling log function  to record the logs
        if await User.objects.filter(email=email).aexists():
            # await AuditLogger.log(
            #     user=consumer.userObj,action="CREATE_USER",module="Users",status="FAILED",reason="Email already exists",metadata={"email": email},ipAddress=consumer.clientIp
            # )
            await SendError(consumer, "Email already exists",action=action)
            return

        # 2. Name Validation: No special characters (Letters, Numbers, Space only)
        if not re.match(r"^[a-zA-Z0-9\s]+$", name):
            await SendError(consumer, "Name cannot contain special characters",action=action)
            return

        # 3. Password Validation: Must contain email (as per request) + Strong complexity
        # This is a custom requirement: password must contain the email itself
        # if email.lower() not in password.lower():
        #     await SendError(consumer, "Password must contain your email address",action=action)
        #     return

        # Standard Strong Password Check (min 8, 1 upper, 1 digit, 1 special)
        if len(password) < 8 or not re.search(r"[A-Z]", password) or not re.search(r"\d", password) or not re.search(r"[!@#$%^&*]", password):
            await SendError(consumer, "Password is not strong enough (Min 8 chars, 1 Uppercase, 1 Number, 1 Special Character)",action=action)
            return

        hashed = await database_sync_to_async(make_password)(password)
        
        user = await User.objects.acreate(
            name=name,
            email=email,
            passwordHash=hashed,
            status="active"
        )
        
        # calling log function  to record the logs
        await AuditLogger.log(
            user=consumer.userObj,  action="CREATE_USER", module="Users",status="SUCCESS",metadata={ "userId": user.userId,"email": user.email},ipAddress=consumer.clientIp
        )

        await SendSuccess(consumer, {
            "message": "User created",
            "userId": user.userId
        }, action)

        await BroadcastUpdate(consumer, "user_events", "user_created", {
            "userId": user.userId,
            "name": user.name,
            "email": user.email,
            "status": user.status
        })

    # LIST USERS
    @staticmethod
    async def ListUsers(consumer, data, action):
        userStatus = data.get("status")
        projectId = data.get("projectId")
        roleId = data.get("roleId")

        queryset = User.objects.all()

        # Filter by user status
        if userStatus:
            queryset = queryset.filter(status=userStatus)

        # Filter via UserProject JOIN
        if projectId or roleId:
            up_queryset = UserProject.objects.all()
            if projectId:
                up_queryset = up_queryset.filter(project__projectId=projectId)
            if roleId:
                up_queryset = up_queryset.filter(role__roleId=roleId)
            queryset = queryset.filter(userproject__in=up_queryset).distinct()

        users_list = []
        async for u in queryset:
            users_list.append({
                "userId": u.userId,
                "name": u.name,
                "email": u.email,
                "createdAt": u.createdAt.isoformat(),
                "lastLogin": u.lastLogin.isoformat() if u.lastLogin else None,
                "failedAttempts": u.failedAttempts,
                "status": u.status,
                # Removed isLocked from list response
            })

        await SendSuccess(consumer, users_list, action)   

    # GET USER
    @staticmethod
    async def GetUser(consumer, data,action):
        userId = data.get("userId")
        if not userId:
            await SendError(consumer, "userId required",action=action)
            return
        try:
            u = await User.objects.aget(userId=userId)
            await SendSuccess(consumer, {
                "userId": u.userId,
                "name": u.name,
                "email": u.email,
                "createdAt": u.createdAt.isoformat(),
                "lastLogin": u.lastLogin.isoformat() if u.lastLogin else None,
                "failedAttempts": u.failedAttempts,
                "status": u.status,
            })
        except User.DoesNotExist:
            await SendError(consumer, "User not found", 404,action=action)

    # UPDATE USER
    @staticmethod
    async def UpdateUser(consumer, data, action):
        userId = data.get("userId")
        if not userId:
            await SendError(consumer, "userId required",action=action)
            return
        try:
            user = await User.objects.aget(userId=userId)
        except User.DoesNotExist:

            # calling log function  to record the logs
            # await AuditLogger.log(
            #     user=consumer.userObj,action="UPDATE_USER",module="Users",status="FAILED",reason="User not found",metadata={"userId": userId},ipAddress=consumer.clientIp
            # )

            await SendError(consumer, "User not found", 404,action=action)
            return
        
        old_data = {
            "name": user.name,
            "status": user.status
        }

        
        if "name" in data: 
            # Validate Name
            if not re.match(r"^[a-zA-Z0-9\s]+$", data["name"]):
                return await SendError(consumer, "Name cannot contain special characters",action=action)
            user.name = data["name"]
            
        if "status" in data: user.status = data["status"]

        # if "status" in data:
        #     if user.status == "deleted":
        #         await UserProject.objects.filter(user=user).aupdate(status="deleted")

        #     elif user.status == "inactive":
        #         await UserProject.objects.filter(
        #             user=user,
        #             status="active"
        #         ).aupdate(status="inactive")
        
        
        # Removed 'isLocked' handling from edit as per request
        
        await database_sync_to_async(user.save)()
        await UserProjectSync.syncUser(user)

        await AuditLogger.log(
            user=consumer.userObj,
            action="UPDATE_USER",
            module="Users",
            status="SUCCESS",
            metadata={
                "userId": user.userId,
                "old": old_data,
                "new": {
                    "name": user.name,
                    "status": user.status
                }
            },
            ipAddress=consumer.clientIp
        )

        await SendSuccess(consumer, {"message": "User updated successfully"}, action)

        await BroadcastUpdate(consumer, "user_events", "user_updated", {
            "userId": user.userId,
            "name": user.name,
            "status": user.status,
        })
   
    # ASSIGN PROJECT TO USER
    @staticmethod
    async def AssignProjectToUser(consumer, data,action):
        userId = data.get("userId")
        projectId = data.get("projectId")
        roleId = data.get("roleId")

        if not userId or not projectId or not roleId:
            await SendError(consumer, "userId, projectId, roleId required",action=action)
            return

        try:
            user = await User.objects.aget(userId=userId)
            project = await Project.objects.aget(projectId=projectId)
            role = await Role.objects.aget(roleId=roleId)

            if user.status == "deleted":
                return await SendError(consumer, "Cannot assign deleted user", action=action)

            if project.status == "deleted":
                return await SendError(consumer, "Cannot assign to deleted project", action=action)
            
            if role.status == "deleted":
                return await SendError(consumer, "Cannot assign to deleted role", action=action)

            # 🚨 INACTIVE RULES
            if user.status == "inactive" or project.status == "inactive":
                status = "inactive"
            else:
                status = "active"


        except Exception:
            await SendError(consumer, "Invalid IDs", 404,action=action)
            return

        if await UserProject.objects.filter(user=user, project=project, role=role).aexists():

            # await AuditLogger.log(
            #     user=consumer.userObj,action="ASSIGN_PROJECT",module="UserProject",status="FAILED",reason="User already assigned to project",metadata=data,ipAddress=consumer.clientIp
            # )

            await SendError(consumer, "User already assigned to this project",action=action)
            return
        
        userProject = await UserProject.objects.acreate(
            user=user,
            project=project,
            role=role,
            status=status
        )

        # ✅ AUDIT SUCCESS
        await AuditLogger.log(
            user=consumer.userObj,
            action="ASSIGN_PROJECT",
            module="UserProject",
            status="SUCCESS",
            metadata={
                "userId": user.userId,
                "projectId": project.projectId,
                "roleId": role.roleId,
                "status": status
            },
            ipAddress=consumer.clientIp
        )



        await SendSuccess(consumer, {
            "message": "Project assigned successfully",
            "id": userProject.id
        },action)

        await BroadcastUpdate(consumer, "user_events", "user_project_assigned", {
            "userId": user.userId,
            "projectId": project.projectId,
            "projectName": project.projectname,
            "roleId": role.roleId,
            "roleName": role.roleName
        })

    # LIST USER PROJECTS
    @staticmethod
    async def ListUserProjects(consumer, data, action):
        userId = data.get("userId")
        projectId = data.get("projectId")
        roleId = data.get("roleId")
        status = data.get("status")

        queryset = UserProject.objects.all()

        # Apply filters dynamically
        if userId:
            queryset = queryset.filter(user__userId=userId)

        if projectId:
            queryset = queryset.filter(project__projectId=projectId)

        if roleId:
            queryset = queryset.filter(role__roleId=roleId)

        if status:
            queryset = queryset.filter(status=status)

        data_list = []

        async for up in queryset.select_related('user', 'project', 'role'):
            data_list.append({
                "id": up.id,
                "userId": up.user.userId,
                "username": up.user.name,
                "projectId": up.project.projectId,
                "projectName": up.project.projectname,
                "roleId": up.role.roleId,
                "roleName": up.role.roleName,
                "status": up.status
            })

        await SendSuccess(consumer, data_list, action)

    # UPDATE USER PROJECT (Assignment)
    @staticmethod
    async def UpdateUserProject(consumer, data, action):
        id = data.get("id")
        if not id:
            return await SendError(consumer, "id required", action=action)

        try:
            up = await UserProject.objects.select_related('user', 'project', 'role').aget(id=id)
        except UserProject.DoesNotExist:
            return await SendError(consumer, "Mapping not found", 404, action=action)

        user = up.user
        project = up.project
        role = up.role

        old_data = {
        "projectId": up.project.projectId,
        "roleId": up.role.roleId,
        "status": up.status
    }

        # -------------------------
        # 🚨 HARD BLOCK
        # -------------------------
        if user.status == "deleted":
            return await SendError(consumer, "Cannot modify mapping with deleted user", action=action)
        if project.status == "deleted":
            return await SendError(consumer, "Cannot modify mapping with deleted project", action=action)
        if role.status == "deleted":
            return await SendError(consumer, "Cannot modify mapping with deleted role", action=action)
        
        # -------------------------
        # HANDLE PROJECT UPDATE
        # -------------------------
        if "projectId" in data:
            try:
                new_project = await Project.objects.aget(projectId=data["projectId"])
            except Project.DoesNotExist:
                return await SendError(consumer, "Project not found", 404, action=action)

            if new_project.status == "deleted":
                return await SendError(consumer, "Cannot assign to deleted project", action=action)

            project = new_project  # temp assign (not saving yet)

        # -------------------------
        # HANDLE ROLE UPDATE
        # -------------------------
        if "roleId" in data:
            try:
                new_role = await Role.objects.aget(roleId=data["roleId"])
            except Role.DoesNotExist:
                return await SendError(consumer, "Role not found", 404, action=action)

            role = new_role  # temp assign

        # -------------------------
        # 🚨 DUPLICATE CHECK (FINAL COMBINATION)
        # -------------------------
        if await UserProject.objects.filter(
            user=user,
            project=project,
            role=role
        ).exclude(id=id).aexists():
            return await SendError(consumer, "Duplicate mapping exists", action=action)

        # -------------------------
        # APPLY CHANGES NOW (SAFE)
        # -------------------------
        up.project = project
        up.role = role

        # -------------------------
        # STATUS HANDLING
        # -------------------------
        if "status" in data:
            new_status = data["status"]

            # 🚨 INACTIVE RULE
            if user.status == "inactive":
                if new_status == "active":
                    return await SendError(consumer, "Cannot set active under inactive user", action=action)
                
            if project.status == "inactive":
                if new_status == "active":
                    return await SendError(consumer, "Cannot set active under inactive project", action=action)
                

            if role.status == "inactive":
                if new_status == "active":
                    return await SendError(consumer, "Cannot set active under inactive role", action=action)
                    

            up.status = new_status
        else:
            # AUTO SYNC (IMPORTANT 🔥)
            if user.status == "inactive" or project.status == "inactive" or role.status=="inactive":
                up.status = "inactive"
            elif user.status == "deleted" or project.status == "deleted" or role.status=="deleted":
                up.status = "deleted"
            else:
                up.status = "active"

        # -------------------------
        # SAVE
        # -------------------------
        await database_sync_to_async(up.save)()

        await AuditLogger.log(
        user=consumer.userObj,
        action="UPDATE_USER_PROJECT",
        module="UserProject",
        status="SUCCESS",
        metadata={
            "id": up.id,
            "old": old_data,
            "new": {
                "projectId": up.project.projectId,
                "roleId": up.role.roleId,
                "status": up.status
            }
        },
        ipAddress=consumer.clientIp
    )

        await SendSuccess(consumer, {"message": "UserProject updated successfully"}, action)

        # -------------------------
        # BROADCAST
        # -------------------------
        await BroadcastUpdate(consumer, "user_events", "user_project_updated", {
            "id": up.id,
            "userId": user.userId,
            "projectId": up.project.projectId,
            "roleId": up.role.roleId,
            "status": up.status
        })

    # user/Users.py (Add this method to the UserHandler class)

    @staticmethod
    async def ListLoginHistory(consumer, data, action):
        # Filter parameters
        userId = data.get("userId")
        status = data.get("status") # Success, Failed
        limit = data.get("limit", 50)

        queryset = LoginHistory.objects.all().select_related('user')
        
        if userId:
            queryset = queryset.filter(user__userId=userId)
        if status:
            queryset = queryset.filter(status=status)

        # Order by latest
        queryset = queryset.order_by('-loginTime')

        historyList = []
        count = 0
        
        async for log in queryset:
            if count >= limit: break
            

            historyList.append({
                "id": log.id,
                "userId": log.user.userId if log.user else None,
                "userName": log.user.name if log.user else "Unknown",
                "email": log.email if log.email else (log.user.email if log.user else None),  # 🔥 ADD
                "loginTime": log.loginTime.isoformat(),
                "ipAddress": log.ipAddress,
                "status": log.status
            })
            count += 1


        await SendSuccess(consumer, historyList, action)





    # @staticmethod
    # async def UpdateUserProject(consumer, data,action):
    #     print("UPDATE USER PROJECT CALLED", data)
    #     id = data.get("id") # ID of the UserProject table
    #     if not id:
    #         return await SendError(consumer, "id required",action=action)
        
    #     try:
    #         # up = await UserProject.objects.aget(id=id)
    #         up = await UserProject.objects.select_related('user', 'project', 'role').aget(id=id)
    #         # print("FOUND MAPPING", up.id)
    #     except UserProject.DoesNotExist:
    #         return await SendError(consumer, "Mapping not found", 404,action=action)

    #     user = up.user

    #     # If updating role
    #     if "roleId" in data:
    #         try:
    #             new_role = await Role.objects.aget(roleId=data["roleId"])
    #         except Role.DoesNotExist:
    #             return await SendError(consumer, "Role not found", 404,action=action)

    #         if await UserProject.objects.filter(
    #             user=user,
    #             project=up.project,
    #             role=new_role
    #         ).exclude(id=id).aexists():
    #             return await SendError(consumer, "Duplicate mapping exists", 400,action=action)

    #         up.role = new_role

    #     # If updating project
    #     if "projectId" in data:
    #         try:
    #             new_project = await Project.objects.aget(projectId=data["projectId"])
    #         except Project.DoesNotExist:
    #             return await SendError(consumer, "Project not found", 404,action=action)
    #         up.project = new_project

    #     # Status update
    #     if "status" in data:
    #         up.status = data["status"]

    #     user = up.user
    #     project = up.project

    #     # 🚨 RULE 1: HARD BLOCK
    #     if user.status == "deleted" or project.status == "deleted":
    #         return await SendError(consumer, "Cannot modify mapping with deleted user/project", action=action)

    #     # 🚨 RULE 2: INACTIVE CONTROL
    #     if user.status == "inactive" or project.status == "inactive":
    #         if "status" in data and data["status"] == "active":
    #             return await SendError(consumer, "Cannot set ACTIVE under INACTIVE user/project", action=action)

    #     await database_sync_to_async(up.save)()
    #     print("SAVED SUCCESS")
    #     await SendSuccess(consumer, {"message": "UserProject updated successfully"},action)
    #     print("SUCCESS SENT")
    #     await BroadcastUpdate(consumer, "user_events", "user_project_updated", {
    #         "id": up.id,
    #         "status": up.status
    #     })




        