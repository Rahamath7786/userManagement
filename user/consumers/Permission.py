
from ..UtilityFunction.utils import SendSuccess, SendError, BroadcastUpdate
from ..UtilityFunction.auditLogs import AuditLogger

from channels.db import database_sync_to_async
from ..models import Permission, User, Role, Project, UserProject, RolePermission,Module
import re

class PermissionHandler:
    
    # CREATE
    @staticmethod
    async def CreatePermission(consumer, data, action):
        rawName = data.get("name")
        module_id = data.get("moduleId")   # 🔥 FIX: use moduleId

        if not rawName or not module_id:
            await SendError(consumer, "name and moduleId required",action=action)
            return

        try:
            module = await Module.objects.aget(module_id=module_id)
        except Module.DoesNotExist:
            await SendError(consumer, "Module not found",action=action)
            return
        
        
        name=rawName.strip().lower()
        name=re.sub(r'\s+',' ',name) # remove  extra spaces

        if not re.match(r'^[a-z ]+$',name):
            await SendError(consumer, "Only alphabets and spaces allowed", action=action)
            return


        exists = await Permission.objects.filter(
            name=name,
            module=module
        ).aexists()

        if exists:
            await SendError(consumer, "Permission already exists",action=action)
            return

        perm = await Permission.objects.acreate(
            name=name,
            module=module
        )

        # after perm creation

        await AuditLogger.log(
            user=consumer.userObj,
            action="CREATE_PERMISSION",
            module="Permissions",
            status="SUCCESS",
            metadata={
                "permissionId": perm.permissionId,
                "name": perm.name,
                "moduleId": module.module_id
            },
            ipAddress=consumer.clientIp
        )

        await SendSuccess(consumer, {
            "message": "Permission created",
            "permissionId": perm.permissionId
        }, action)

        await BroadcastUpdate(consumer, "permission_events", "permission_created", {
            "permissionId": perm.permissionId,
            "name": perm.name,
            "moduleId": module.module_id
        })

    # LIST PERMISSIONS
    @staticmethod
    async def ListPermissions(consumer, data, action):
        queryset = Permission.objects.select_related("module").all()

        perm_list = []

        async for perm in queryset:
            perm_list.append({
                "permissionId": perm.permissionId,
                "name": perm.name,
                "moduleId": perm.module.module_id,   # 🔥 FIX
                "moduleName": perm.module.name,      # optional but useful
                "status": perm.status
            })

        await SendSuccess(consumer, perm_list, action)

    # GET PERMISSION
    @staticmethod
    async def GetPermission(consumer, data,action):
        permissionId = data.get("permissionId")
        if not permissionId:
            return await SendError(consumer, "permissionId required",action=action)
        try:
            perm = await Permission.objects.aget(permissionId=permissionId)
            await SendSuccess(consumer, {
                "permissionId": perm.permissionId,
                "name": perm.name,
                "moduleId": perm.module.module_id,
                "moduleName": perm.module.name,
                "status": perm.status
            },action)
        except Permission.DoesNotExist:
            await SendError(consumer, "Permission not found", 404,action=action)

    # UPDATE PERMISSION ENTITY
    @staticmethod
    async def UpdatePermission(consumer, data, action):
        permissionId = data.get("permissionId")
        if not permissionId:
            return await SendError(consumer, "permissionId required",action=action)

        try:
            perm = await Permission.objects.aget(permissionId=permissionId)
        except Permission.DoesNotExist:
            return await SendError(consumer, "Permission not found", 404,action=action)
        

        old_data = {
        "name": perm.name,
        "moduleId": perm.module.module_id,
        "status": perm.status
    }

        if "name" in data:
            raw_name = data["name"]

            name = raw_name.strip().lower()
            name = re.sub(r'\s+', ' ', name)

            if not re.match(r'^[a-z ]+$', name):
                return await SendError(consumer, "Only alphabets and spaces allowed", action=action)
            perm.name = name

        if "moduleId" in data:
            try:
                module = await Module.objects.aget(module_id=data["moduleId"])
                perm.module = module
            except Module.DoesNotExist:
                return await SendError(consumer, "Module not found",action=action)
            
        # ✅ DUPLICATE CHECK (IMPORTANT)
        if await Permission.objects.filter(
            name=perm.name,
            module=perm.module
        ).exclude(permissionId=permissionId).aexists():
            return await SendError(consumer, "Permission already exists", action=action)

        if "status" in data:
            perm.status = data["status"]

        await database_sync_to_async(perm.save)()

        # ✅ SUCCESS LOG
        await AuditLogger.log(
            user=consumer.userObj,
            action="UPDATE_PERMISSION",
            module="Permissions",
            status="SUCCESS",
            metadata={
                "permissionId": perm.permissionId,
                "old": old_data,
                "new": {
                    "name": perm.name,
                    "moduleId": perm.module.module_id,
                    "status": perm.status
                }
            },
            ipAddress=consumer.clientIp
        )

        await SendSuccess(consumer, {"message": "Permission updated"}, action)

        await BroadcastUpdate(consumer, "permission_events", "permission_updated", {
            "permissionId": perm.permissionId,
            "name": perm.name,
            "status": perm.status
        })




   # ASSIGN PERMISSION TO USER
    @staticmethod
    async def AssignPermissionToUser(consumer, data, action):
        userId = data.get("userId")
        roleId = data.get("roleId")
        permissionId = data.get("permissionId")

        if not all([userId, roleId, permissionId]):
            return await SendError(consumer, "userId, roleId, permissionId required",action=action)

        try:
            user = await User.objects.aget(userId=userId)
            role = await Role.objects.aget(roleId=roleId)
            permission = await Permission.objects.aget(permissionId=permissionId)
        except Exception:
            return await SendError(consumer, "Invalid IDs", 404,action=action)

        # ❌ Duplicate check
        exists = await RolePermission.objects.filter(
            user=user, role=role, permission=permission
        ).aexists()

        if exists:
            return await SendError(consumer, "Permission already assigned",action=action)

        rp = await RolePermission.objects.acreate(
            user=user,
            role=role,
            permission=permission,
            status="active"
        )
        await AuditLogger.log(
            user=consumer.userObj,
            action="ASSIGN_PERMISSION",
            module="RolePermission",
            status="SUCCESS",
            metadata={
                "userId": user.userId,
                "roleId": role.roleId,
                "permissionId": permission.permissionId
            },
            ipAddress=consumer.clientIp
        )

        await SendSuccess(consumer, {"message": "Permission assigned", "id": rp.id}, action)

        await BroadcastUpdate(consumer, "permission_events", "permission_assigned", {
            "id": rp.id,
            "userId": user.userId,
            "permissionId": permission.permissionId
        })
    
    @staticmethod
    async def BulkAssignPermissionToUser(consumer, data, action):
        userId = data.get("userId")
        roleId = data.get("roleId")
        permissions = data.get("permissions", [])

        if not userId or not roleId or not permissions:
            return await SendError(consumer, "userId, roleId, permissions required", action=action)

        try:
            user = await User.objects.aget(userId=userId)
            role = await Role.objects.aget(roleId=roleId)
        except:
            return await SendError(consumer, "Invalid user or role", action=action)

        permission_ids = [p.get("permissionId") for p in permissions]

        permission_objs = {
            p.permissionId: p
            async for p in Permission.objects.filter(permissionId__in=permission_ids)
        }

        results = []

        for p in permissions:
            pid = p.get("permissionId")
            status = p.get("status", "active")

            permission = permission_objs.get(pid)
            if not permission:
                continue

            obj, created = await database_sync_to_async(RolePermission.objects.get_or_create)(
                user=user,
                role=role,
                permission=permission,
                defaults={"status": status}
            )

            if not created:
                if obj.status != status:
                    obj.status = status
                    await database_sync_to_async(obj.save)()

            results.append({
                "permissionId": pid,
                "status": status
            })


        # ✅ SUCCESS LOG (ADD HERE)
        await AuditLogger.log(
            user=consumer.userObj,
            action="BULK_ASSIGN_PERMISSION",
            module="RolePermission",
            status="SUCCESS",
            metadata={
                "userId": user.userId,
                "roleId": role.roleId,
                "totalPermissions": len(results),
                "permissions": results   # 🔥 IMPORTANT: actual assigned permissions
            },
            ipAddress=consumer.clientIp
        )
        await SendSuccess(consumer, {
            "message": "Bulk permissions updated",
            "results": results
        }, action)

        await BroadcastUpdate(consumer, "permission_events", "permission_bulk_updated", {
            "userId": userId,
            "roleId": roleId
        })

    @staticmethod
    async def GetRolePermission(consumer, data, action):
        id = data.get("id")

        if not id:
            return await SendError(consumer, "id required",action=action)

        try:
            rp = await RolePermission.objects.select_related(
                "user", "role", "permission"
            ).aget(id=id)

            await SendSuccess(consumer, {
                "id": rp.id,
                "userId": rp.user.userId,
                "username": rp.user.name,
                "roleId": rp.role.roleId,
                "roleName": rp.role.roleName,
                # "projectId": rp.project.projectId,
                # "projectName": rp.project.projectname,
                "permissionId": rp.permission.permissionId,
                "permissionName": rp.permission.name,
                "status": rp.status
            }, action)

        except RolePermission.DoesNotExist:
            await SendError(consumer, "Not found", 404,action=action)

    # LIST ROLE PERMISSIONS (Viewing who has what)
    @staticmethod
    async def ListRolePermissions(consumer, data, action):
        userId = data.get("userId")
        roleId = data.get("roleId")
        # projectId = data.get("projectId")
        permissionId = data.get("permissionId")
        status = data.get("status")  # optional

        queryset = RolePermission.objects.all()

        # Apply filters dynamically
        if userId:
            queryset = queryset.filter(user__userId=userId)

        if roleId:
            queryset = queryset.filter(role__roleId=roleId)

        # if projectId:
        #     queryset = queryset.filter(project__projectId=projectId)

        if permissionId:
            queryset = queryset.filter(permission__permissionId=permissionId)

        if status:
            queryset = queryset.filter(status=status)

        data_list = []

        async for rp in queryset.select_related('user', 'role', 'permission'):
            data_list.append({
                "id": rp.id,
                "userId": rp.user.userId,
                "username": rp.user.name,
                "roleId": rp.role.roleId,
                "roleName": rp.role.roleName,
                # "projectId": rp.project.projectId,
                # "projectName": rp.project.projectname,
                "permissionId": rp.permission.permissionId,
                "permissionName": rp.permission.name,
                "status": rp.status
            })

        await SendSuccess(consumer, data_list, action)

    @staticmethod
    async def UpdateRolePermission(consumer, data, action):
        userId = data.get("userId")
        roleId = data.get("roleId")
        permissions = data.get("permissions", [])

        if not userId or not roleId:
            return await SendError(consumer, "userId and roleId required", action=action)

        try:
            user = await User.objects.aget(userId=userId)
            role = await Role.objects.aget(roleId=roleId)
        except:
            return await SendError(consumer, "Invalid user or role", action=action)

        # ✅ STEP 1: FETCH ALL PERMISSIONS IN ONE QUERY
        permission_ids = [p.get("permissionId") for p in permissions]
        permission_objs = {
            p.permissionId: p
            async for p in Permission.objects.filter(permissionId__in=permission_ids)
        }

        # ✅ STEP 2: FETCH EXISTING IN ONE GO
        existing_qs = RolePermission.objects.filter(user=user, role=role)
        existing_map = {}

        async for rp in existing_qs.select_related("permission"):
            existing_map[rp.permission.permissionId] = rp


        # ✅ CAPTURE OLD PERMISSIONS 🔥 (ADD HERE)
        old_permissions = [
            {
                "permissionId": pid,
                "status": rp.status
            }
            for pid, rp in existing_map.items()
        ]


        # ✅ STEP 3: PROCESS INPUT
        incoming_ids = set()

        for p in permissions:
            pid = p.get("permissionId")
            status = p.get("status", "active")
            incoming_ids.add(pid)

            permission = permission_objs.get(pid)
            if not permission:
                continue

            if pid in existing_map:
                rp = existing_map[pid]
                if rp.status != status:
                    rp.status = status
                    await database_sync_to_async(rp.save)()
            else:
                await RolePermission.objects.acreate(
                    user=user,
                    role=role,
                    permission=permission,
                    status=status
                )

        # ✅ STEP 4: DEACTIVATE REMOVED
        for pid, rp in existing_map.items():
            if pid not in incoming_ids:
                if rp.status != "inactive":
                    rp.status = "inactive"
                    await database_sync_to_async(rp.save)()

        # ✅ CAPTURE NEW PERMISSIONS 🔥 (ADD HERE)
        new_permissions = []
        async for rp in RolePermission.objects.filter(user=user, role=role).select_related("permission"):
            new_permissions.append({
                "permissionId": rp.permission.permissionId,
                "status": rp.status
            })


                # ✅ SUCCESS LOG 🔥 (ADD HERE)
        await AuditLogger.log(
            user=consumer.userObj,
            action="UPDATE_ROLE_PERMISSION",
            module="RolePermission",
            status="SUCCESS",
            metadata={
                "userId": user.userId,
                "roleId": role.roleId,
                "oldPermissions": old_permissions,
                "newPermissions": new_permissions
            },
            ipAddress=consumer.clientIp
        )

        await SendSuccess(consumer, {
            "message": "Permissions updated correctly"
        }, action)

        await BroadcastUpdate(consumer, "permission_events", "permission_bulk_updated", {
            "userId": userId,
            "roleId": roleId
        })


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


    # @staticmethod
    # async def UpdateRolePermission(consumer, data, action):
    #     userId = data.get("userId")
    #     roleId = data.get("roleId")
    #     permissions = data.get("permissions", [])

    #     if not userId or not roleId:
    #         return await SendError(consumer, "userId and roleId required", action=action)

    #     try:
    #         user = await User.objects.aget(userId=userId)
    #         role = await Role.objects.aget(roleId=roleId)
    #     except:
    #         return await SendError(consumer, "Invalid user or role", action=action)

    #     # ✅ STEP 1: FETCH ALL PERMISSIONS IN ONE QUERY
    #     permission_ids = [p.get("permissionId") for p in permissions]
    #     permission_objs = {
    #         p.permissionId: p
    #         async for p in Permission.objects.filter(permissionId__in=permission_ids)
    #     }

    #     # ✅ STEP 2: FETCH EXISTING IN ONE GO
    #     existing_qs = RolePermission.objects.filter(user=user, role=role)
    #     existing_map = {}

    #     async for rp in existing_qs.select_related("permission"):
    #         existing_map[rp.permission.permissionId] = rp

    #     # ✅ CAPTURE OLD PERMISSIONS 🔥 (ADD HERE)
    #     old_permissions = [
    #         {
    #             "permissionId": pid,
    #             "status": rp.status
    #         }
    #         for pid, rp in existing_map.items()
    #     ]

    #     # ✅ STEP 3: PROCESS INPUT
    #     incoming_ids = set()

    #     for p in permissions:
    #         pid = p.get("permissionId")
    #         status = p.get("status", "active")
    #         incoming_ids.add(pid)

    #         permission = permission_objs.get(pid)
    #         if not permission:
    #             continue

    #         if pid in existing_map:
    #             rp = existing_map[pid]
    #             if rp.status != status:
    #                 rp.status = status
    #                 await database_sync_to_async(rp.save)()
    #         else:
    #             await RolePermission.objects.acreate(
    #                 user=user,
    #                 role=role,
    #                 permission=permission,
    #                 status=status
    #             )

    #     # ✅ STEP 4: DEACTIVATE REMOVED
    #     for pid, rp in existing_map.items():
    #         if pid not in incoming_ids:
    #             if rp.status != "inactive":
    #                 rp.status = "inactive"
    #                 await database_sync_to_async(rp.save)()

    #     # ✅ CAPTURE NEW PERMISSIONS 🔥 (ADD HERE)
    #     new_permissions = []
    #     async for rp in RolePermission.objects.filter(user=user, role=role).select_related("permission"):
    #         new_permissions.append({
    #             "permissionId": rp.permission.permissionId,
    #             "status": rp.status
    #         })

    #     # ✅ SUCCESS LOG 🔥 (ADD HERE)
    #     await AuditLogger.log(
    #         user=consumer.userObj,
    #         action="UPDATE_ROLE_PERMISSION",
    #         module="RolePermission",
    #         status="SUCCESS",
    #         metadata={
    #             "userId": user.userId,
    #             "roleId": role.roleId,
    #             "oldPermissions": old_permissions,
    #             "newPermissions": new_permissions
    #         },
    #         ipAddress=consumer.clientIp
    #     )

    #     await SendSuccess(consumer, {
    #         "message": "Permissions updated correctly"
    #     }, action)

    #     await BroadcastUpdate(consumer, "permission_events", "permission_bulk_updated", {
    #         "userId": userId,
    #         "roleId": roleId
    #     })




