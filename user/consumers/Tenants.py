from ..UtilityFunction.utils import SendSuccess, SendError, BroadcastUpdate
from ..UtilityFunction.userProjectSync import UserProjectSync
from channels.db import database_sync_to_async
from ..models import Tenant, Project
from ..UtilityFunction.auditLogs import AuditLogger


class TenantHandler:

    # =========================
    # CREATE TENANT
    # =========================
    @staticmethod
    async def CreateTenant(consumer, data, action):
        name = data.get("name")

        # ❌ VALIDATION FAIL
        if not name:
            await AuditLogger.log(
                user=consumer.userObj,
                action="CREATE_TENANT",
                module="Tenants",
                status="FAILED",
                reason="Tenant name missing",
                metadata=data,
                ipAddress=consumer.clientIp
            )

            await SendError(consumer, "name required", action=action)
            return

        # ❌ DUPLICATE FAIL
        if await Tenant.objects.filter(name__iexact=name).aexists():
            await AuditLogger.log(
                user=consumer.userObj,
                action="CREATE_TENANT",
                module="Tenants",
                status="FAILED",
                reason="Tenant already exists",
                metadata={"name": name},
                ipAddress=consumer.clientIp
            )

            await SendError(consumer, "Tenant already exists", action=action)
            return

        # ✅ SUCCESS
        tenant = await Tenant.objects.acreate(name=name)

        await AuditLogger.log(
            user=consumer.userObj,
            action="CREATE_TENANT",
            module="Tenants",
            status="SUCCESS",
            metadata={
                "tenantId": tenant.tenantId,
                "name": tenant.name
            },
            ipAddress=consumer.clientIp
        )

        await SendSuccess(consumer, {
            "message": "Tenant created successfully",
            "tenantId": tenant.tenantId
        }, action)

        await BroadcastUpdate(consumer, "tenant_events", "tenant_created", {
            "tenantId": tenant.tenantId,
            "name": tenant.name
        })

    # =========================
    # GET TENANT (NO AUDIT LOG)
    # =========================
    @staticmethod
    async def GetTenant(consumer, data, action):
        tenantId = data.get("tenantId")

        if not tenantId:
            await SendError(consumer, "tenantId required", action=action)
            return

        try:
            tenant = await Tenant.objects.aget(tenantId=tenantId)

            await SendSuccess(consumer, {
                "tenantId": tenant.tenantId,
                "name": tenant.name
            }, action)

        except Tenant.DoesNotExist:
            await SendError(consumer, "Tenant not found", 404, action=action)

    # =========================
    # LIST TENANTS (NO AUDIT LOG)
    # =========================
    @staticmethod
    async def ListTenants(consumer, data, action):
        status = data.get("tenantStatus")

        queryset = Tenant.objects.all()
        if status:
            queryset = queryset.filter(status=status)

        tenant_list = []
        async for tenant in queryset:
            tenant_list.append({
                "tenantId": tenant.tenantId,
                "name": tenant.name,
                "status": tenant.status
            })

        await SendSuccess(consumer, tenant_list, action)

    # =========================
    # UPDATE TENANT
    # =========================
    @staticmethod
    async def UpdateTenant(consumer, data, action):
        tenantId = data.get("tenantId")
        name = data.get("name")
        status = data.get("status")

        # ❌ VALIDATION FAIL
        if not tenantId:
            await AuditLogger.log(
                user=consumer.userObj,
                action="UPDATE_TENANT",
                module="Tenants",
                status="FAILED",
                reason="tenantId missing",
                metadata=data,
                ipAddress=consumer.clientIp
            )

            await SendError(consumer, "tenantId required", action=action)
            return

        try:
            tenant = await Tenant.objects.aget(tenantId=tenantId)

        except Tenant.DoesNotExist:
            await AuditLogger.log(
                user=consumer.userObj,
                action="UPDATE_TENANT",
                module="Tenants",
                status="FAILED",
                reason="Tenant not found",
                metadata={"tenantId": tenantId},
                ipAddress=consumer.clientIp
            )

            await SendError(consumer, "Tenant not found", 404, action=action)
            return

        # Store old values for logging
        oldData = {
            "name": tenant.name,
            "status": tenant.status
        }

        # APPLY CHANGES
        if name:
            tenant.name = name

        if status:
            tenant.status = status

        await database_sync_to_async(tenant.save)()

        # CASCADE LOGIC
        if tenant.status == "inactive":
            await Project.objects.filter(
                tenant=tenant,
                status="active"
            ).aupdate(status="inactive")

        elif tenant.status == "deleted":
            await Project.objects.filter(
                tenant=tenant
            ).exclude(status="deleted").aupdate(status="deleted")

        await UserProjectSync.syncTenant(tenant)

        # ✅ SUCCESS LOG
        await AuditLogger.log(
            user=consumer.userObj,
            action="UPDATE_TENANT",
            module="Tenants",
            status="SUCCESS",
            metadata={
                "tenantId": tenant.tenantId,
                "oldData": oldData,
                "newData": {
                    "name": tenant.name,
                    "status": tenant.status
                }
            },
            ipAddress=consumer.clientIp
        )

        await SendSuccess(consumer, {"message": "Tenant updated successfully"}, action)

        # BROADCAST
        await BroadcastUpdate(consumer, "tenant_events", "tenant_updated", {
            "tenantId": tenant.tenantId,
            "name": tenant.name,
            "status": tenant.status
        })

        await BroadcastUpdate(consumer, "project_events", "projects_bulk_updated", {
            "tenantId": tenant.tenantId,
            "status": tenant.status
        })












# from ..UtilityFunction.utils import SendSuccess, SendError, BroadcastUpdate
# from ..UtilityFunction.userProjectSync import UserProjectSync
# from channels.db import database_sync_to_async
# from ..models import Tenant,Project,UserProject
# from ..UtilityFunction.auditLogs import AuditLogger
# class TenantHandler:
    
#     @staticmethod
#     async def CreateTenant(consumer, data,action):
#         name = data.get("name")

#         if not name:
#             # calling the log function to store logs
#             await AuditLogger.log(user=consumer.userObj, action="CREATE_TENANT", module="Tenants", status="FAILED", reason="Tenant name missing", metadata=data, ipAddress=consumer.clientIp)

#             await SendError(consumer, "name required",action=action)
#             return

#         if await Tenant.objects.filter(name__iexact=name).aexists():
#             # calling the log function to store logs
#             await AuditLogger.log(user=consumer.userObj, action="CREATE_TENANT", module="Tenants", status="FAILED", reason="Tenant already exists", metadata={"name": name}, ipAddress=consumer.clientIp)
            
#             await SendError(consumer, "Tenant already exists",action=action)
#             return

#         tenant = await Tenant.objects.acreate(name=name)


#         # calling the log function to store logs
#         await AuditLogger.log(
#             user=consumer.userObj,
#             action="CREATE_TENANT",
#             module="Tenants",
#             status="SUCCESS",
#             metadata={
#                 "tenantId": tenant.tenantId,
#                 "name": tenant.name
#             },
#             ipAddress=consumer.clientIp
#         )
        
#         await SendSuccess(consumer, {
#             "message": "Tenant created successfully",
#             "tenantId": tenant.tenantId
#         },action)

#         # Broadcast
#         await BroadcastUpdate(consumer, "tenant_events", "tenant_created", {
#             "tenantId": tenant.tenantId,
#             "name": tenant.name
#         })

#     @staticmethod
#     async def GetTenant(consumer, data,action):
#         tenantId = data.get("tenantId")
        
#         if not tenantId:
#             await SendError(consumer, "tenantId required")
#             return

#         try:
#             tenant = await Tenant.objects.aget(tenantId=tenantId)
#             await SendSuccess(consumer, {
#                 "tenantId": tenant.tenantId,
#                 "name": tenant.name
#             })
#         except Tenant.DoesNotExist:
#             await SendError(consumer, "Tenant not found", 404,action=action)

#     @staticmethod
#     async def ListTenants(consumer, data,action):
#         status = data.get("tenantStatus")
        
#         queryset = Tenant.objects.all()
#         if status:
#             queryset = queryset.filter(status=status)

#         tenant_list = []
#         async for tenant in queryset:
#             tenant_list.append({
#                 "tenantId": tenant.tenantId,
#                 "name": tenant.name,
#                 "status":tenant.status
#             })
            
#         await SendSuccess(consumer, tenant_list,action)

#     @staticmethod
#     async def UpdateTenant(consumer, data, action):
#         tenantId = data.get("tenantId")
#         name = data.get("name")
#         status = data.get("status")

#         if not tenantId:
#             await AuditLogger.log(user=consumer.userObj, action="UPDATE_TENANT", module="Tenants", status="FAILED", reason="Tenant Id Missing", metadata=data, ipAddress=consumer.clientIp)

#             await SendError(consumer, "tenantId required", action=action)
#             return

#         try:
#             tenant = await Tenant.objects.aget(tenantId=tenantId)
#         except Tenant.DoesNotExist:
#             await SendError(consumer, "Tenant not found", 404, action=action)
#             return

#         if name:
#             tenant.name = name

#         if status:
#             tenant.status = status

#         await database_sync_to_async(tenant.save)()

#         if tenant.status == "inactive":
#             await Project.objects.filter(
#                 tenant=tenant,
#                 status="active"
#             ).aupdate(status="inactive")

#         elif tenant.status == "deleted":
#             await Project.objects.filter(
#                 tenant=tenant
#             ).exclude(status="deleted").aupdate(status="deleted")

#         # 🔥 THEN SYNC USERPROJECT
#         await UserProjectSync.syncTenant(tenant)        

#         await SendSuccess(consumer, {"message": "Tenant updated successfully"}, action)

#         # 🔥 BROADCAST BOTH
#         await BroadcastUpdate(consumer, "tenant_events", "tenant_updated", {
#             "tenantId": tenant.tenantId,
#             "name": tenant.name,
#             "status": tenant.status
#         })

#         await BroadcastUpdate(consumer, "project_events", "projects_bulk_updated", {
#             "tenantId": tenant.tenantId,
#             "status": tenant.status
#         })





