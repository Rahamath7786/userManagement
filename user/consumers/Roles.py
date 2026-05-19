


from ..UtilityFunction.utils import SendSuccess, SendError, BroadcastUpdate
from ..UtilityFunction.userProjectSync import UserProjectSync
from ..UtilityFunction.auditLogs import AuditLogger

from channels.db import database_sync_to_async
from ..models import Role, User, UserRole, UserProject,RolePermission

class RoleHandler:
    
    # CREATE
    @staticmethod
    async def CreateRole(consumer, data,action):
        roleName = data.get("roleName")
        if not roleName:
            await SendError(consumer, "roleName required",action=action)
            return
        
        if await Role.objects.filter(roleName__iexact=roleName.strip()).aexists():
            await SendError(consumer, "Role already exists",action=action)
            return

        role = await Role.objects.acreate(roleName=roleName)
                
                
        # ✅ SUCCESS LOG
        await AuditLogger.log(
            user=consumer.userObj,
            action="CREATE_ROLE",
            module="Roles",
            status="SUCCESS",
            metadata={
                "roleId": role.roleId,
                "roleName": role.roleName
            },
            ipAddress=consumer.clientIp
        )

        await SendSuccess(consumer, {"message": "Role created", "roleId": role.roleId},action)

        # Broadcast
        await BroadcastUpdate(consumer, "role_events", "role_created", {
            "roleId": role.roleId,
            "roleName": role.roleName,
            "status": role.status
        })

    # LIST (Get All Roles)
    @staticmethod
    async def ListRoles(consumer, data,action):
        status = data.get("roleStatus")
        queryset = Role.objects.all()
        if status:
            queryset = queryset.filter(status=status)
            
        role_list = []
        async for role in queryset:
            role_list.append({
                "roleId": role.roleId,
                "roleName": role.roleName,
                "status": role.status
            })
        await SendSuccess(consumer, role_list,action)

    # GET (Single Role)
    @staticmethod
    async def GetRole(consumer, data,action):
        roleId = data.get("roleId")
        if not roleId:
            return await SendError(consumer, "roleId required",action=action)
        
        try:
            role = await Role.objects.aget(roleId=roleId)
            await SendSuccess(consumer, {
                "roleId": role.roleId,
                "roleName": role.roleName,
                "status": role.status
            },action)
        except Role.DoesNotExist:
            await SendError(consumer, "Role not found", 404,action=action)



    @staticmethod
    async def GetUserRoles(consumer, data, action):

        userId = data.get("userId")

        if not userId:
            return await SendError(
                consumer,
                "userId required",
                400,
                action=action
            )

        queryset = (
            RolePermission.objects
            .select_related("role", "user")
            .filter(user__userId=userId)
        )

        added_roles = set()
        results = []

        async for rp in queryset:

            # avoid duplicates
            if rp.role.roleId in added_roles:
                continue

            added_roles.add(rp.role.roleId)

            results.append({
                "roleId": rp.role.roleId,
                "roleName": rp.role.roleName,
                "status": rp.role.status
            })

        if not results:
            return await SendError(
                consumer,
                "No roles found for this user",
                404,
                action=action
            )

        await SendSuccess(consumer, results, action)




    # UPDATE ROLE ENTITY
    @staticmethod
    async def UpdateRole(consumer, data,action):
        roleId = data.get("roleId")
        if not roleId: return await SendError(consumer, "roleId required",action=action)
        
        try:
            role = await Role.objects.aget(roleId=roleId)
        except Role.DoesNotExist: 
            return await SendError(consumer, "Role not found", 404,action=action)
        
        old_data = {
            "roleName": role.roleName,
            "status": role.status
        }
        
        if "roleName" in data: role.roleName = data["roleName"]
        if "status" in data: role.status = data["status"]
        
        await database_sync_to_async(role.save)()
        await UserProjectSync.syncRole(role)

        # ✅ SUCCESS LOG
        await AuditLogger.log(
            user=consumer.userObj,
            action="UPDATE_ROLE",
            module="Roles",
            status="SUCCESS",
            metadata={
                "roleId": role.roleId,
                "old": old_data,
                "new": {
                    "roleName": role.roleName,
                    "status": role.status
                }
            },
            ipAddress=consumer.clientIp
        )

        await SendSuccess(consumer, {"message": "Role updated"},action)

        # Broadcast
        await BroadcastUpdate(consumer, "role_events", "role_updated", {
            "roleId": role.roleId,
            "roleName": role.roleName,
            "status": role.status
        })

    # ASSIGN ROLE TO USER
    @staticmethod
    async def AssignRoleToUser(consumer, data):
        userId = data.get("userId")
        roleId = data.get("roleId")
        if not userId or not roleId:
            await SendError(consumer, "userId and roleId required")
            return
        
        try:
            user = await User.objects.aget(userId=userId)
            role = await Role.objects.aget(roleId=roleId)
        except Exception:
            await SendError(consumer, "Invalid IDs", 404)
            return

        if not await UserProject.objects.filter(user=user, role=role).aexists():
            await SendError(consumer, "User must be assigned to project with this role first")
            return

        if await UserRole.objects.filter(user=user, role=role).aexists():
            await SendError(consumer, "User already has this role")
            return

        ur = await UserRole.objects.acreate(user=user, role=role)
        await SendSuccess(consumer, {"message": "Role assigned", "userRoleId": ur.userRoleId})
        
        # Broadcast
        await BroadcastUpdate(consumer, "role_events", "role_assigned", {
            "userId": user.userId,
            "roleId": role.roleId,
            "roleName": role.roleName
        })

    # UPDATE ROLE ASSIGNMENT (Change status of assignment)
    @staticmethod
    async def UpdateUserRoleAssignment(consumer, data):
        userRoleId = data.get("userRoleId") # This is the ID of the mapping table
        if not userRoleId:
            return await SendError(consumer, "userRoleId required")

        try:
            ur = await UserRole.objects.aget(userRoleId=userRoleId)
        except UserRole.DoesNotExist:
            return await SendError(consumer, "Assignment not found", 404)

        if "status" in data:
            ur.status = data["status"]
        
        await database_sync_to_async(ur.save)()
        await SendSuccess(consumer, {"message": "Role assignment updated"})

        # Broadcast
        await BroadcastUpdate(consumer, "role_events", "role_assignment_updated", {
            "userRoleId": ur.userRoleId,
            "status": ur.status
        })



