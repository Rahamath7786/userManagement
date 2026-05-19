from ..UtilityFunction.utils import SendSuccess, SendError, BroadcastUpdate
from ..UtilityFunction.userProjectSync import UserProjectSync
from ..UtilityFunction.auditLogs import AuditLogger

from channels.db import database_sync_to_async
from ..models import Project, Tenant
import re


class ProjectHandler:

    # =========================
    # CREATE PROJECT
    # =========================
    @staticmethod
    async def CreateProject(consumer, data, action):
        tenantId = data.get("tenantId")
        projectName = data.get("projectName")
        location = data.get("location")
        capacityMw = data.get("capacityMw")
        requested_status = data.get("status", "active")

        # ❌ VALIDATION FAIL
        if not tenantId or not projectName:
            # await AuditLogger.log(
            #     user=consumer.userObj,action="CREATE_PROJECT",module="Projects",status="FAILED",reason="tenantId or projectName missing",metadata=data,ipAddress=consumer.clientIp
            # )
            await SendError(consumer, "tenantId and projectName required", action=action)
            return

        projectName = projectName.strip()

        # ❌ NAME VALIDATION FAIL
        if not re.match(r"^[A-Za-z][A-Za-z0-9\s]*$", projectName):
            # await AuditLogger.log(
            #     user=consumer.userObj,action="CREATE_PROJECT",module="Projects",status="FAILED",reason="Invalid project name format",metadata={"projectName": projectName},ipAddress=consumer.clientIp
            # )
            await SendError(consumer, "Project name must start with a letter and can contain letters, numbers and spaces", action=action)
            return

        # ❌ TENANT NOT FOUND
        try:
            tenant = await Tenant.objects.aget(tenantId=tenantId)
        except Tenant.DoesNotExist:
            # await AuditLogger.log(
            #     user=consumer.userObj,action="CREATE_PROJECT",module="Projects",status="FAILED",reason="Tenant not found",metadata={"tenantId": tenantId},ipAddress=consumer.clientIp
            # )
            await SendError(consumer, "Tenant not found", 404, action=action)
            return

        # ❌ TENANT DELETED
        if tenant.status == "deleted":
            # await AuditLogger.log(
            #     user=consumer.userObj,action="CREATE_PROJECT",module="Projects",status="FAILED",reason="Tenant is deleted",metadata={"tenantId": tenantId},ipAddress=consumer.clientIp
            # )
            await SendError(consumer, "Cannot create project for deleted tenant", action=action)
            return

        # ❌ TENANT INACTIVE RULE
        if tenant.status == "inactive" and requested_status == "active":
            # await AuditLogger.log(
            #     user=consumer.userObj,action="CREATE_PROJECT", module="Projects",status="FAILED",reason="Cannot create ACTIVE project under INACTIVE tenant",metadata={"tenantId": tenantId},ipAddress=consumer.clientIp
            # )
            await SendError(consumer, "Cannot create ACTIVE project under INACTIVE tenant", action=action)
            return

        status = "inactive" if tenant.status == "inactive" else requested_status

        # ❌ DUPLICATE
        if await Project.objects.filter(tenant=tenant, projectname__iexact=projectName).aexists():
            # await AuditLogger.log(
            #     user=consumer.userObj,action="CREATE_PROJECT",module="Projects",status="FAILED",reason="Project already exists",metadata={"tenantId": tenantId, "projectName": projectName},ipAddress=consumer.clientIp
            # )
            await SendError(consumer, "Project already exists for this tenant", action=action)
            return

        # ✅ SUCCESS
        project = await Project.objects.acreate(
            tenant=tenant,
            projectname=projectName,
            location=location,
            capacityMw=capacityMw,
            status=status
        )

        await AuditLogger.log(
            user=consumer.userObj,
            action="CREATE_PROJECT",
            module="Projects",
            status="SUCCESS",
            metadata={
                "projectId": project.projectId,
                "tenantId": tenantId,
                "projectName": project.projectname,
                "status": project.status
            },
            ipAddress=consumer.clientIp
        )

        await SendSuccess(consumer, {
            "message": f"Project created successfully with status '{status}'",
            "projectId": project.projectId
        }, action)

        await BroadcastUpdate(consumer, "project_events", "project_created", {
            "projectId": project.projectId,
            "projectName": project.projectname,
            "tenantId": tenant.tenantId,
            "tenantStatus": tenant.status,
            "status": project.status
        })

    # =========================
    # GET (NO AUDIT LOG)
    # =========================
    @staticmethod
    async def GetProject(consumer, data, action):
        projectId = data.get("projectId")

        if not projectId:
            await SendError(consumer, "projectId required", action=action)
            return

        try:
            p = await Project.objects.select_related('tenant').aget(projectId=projectId)

            await SendSuccess(consumer, {
                "tenantId": p.tenant.tenantId,
                "tenantName": p.tenant.name,
                "projectId": p.projectId,
                "projectName": p.projectname,
                "location": p.location,
                "capacityMw": str(p.capacityMw),
                "status": p.status
            }, action)

        except Project.DoesNotExist:
            await SendError(consumer, "Project not found", 404, action=action)

    # =========================
    # LIST (NO AUDIT LOG)
    # =========================
    @staticmethod
    async def ListProjects(consumer, data, action):
        tenantId = data.get("tenantId")
        status = data.get("status")

        queryset = Project.objects.all()

        if tenantId:
            queryset = queryset.filter(tenant__tenantId=tenantId)
        if status:
            queryset = queryset.filter(status=status)

        project_list = []
        async for p in queryset.select_related('tenant'):
            project_list.append({
                "tenantId": p.tenant.tenantId,
                "tenantName": p.tenant.name,
                "projectId": p.projectId,
                "projectName": p.projectname,
                "location": p.location,
                "capacityMw": str(p.capacityMw),
                "status": p.status
            })

        await SendSuccess(consumer, project_list, action)

    # =========================
    # UPDATE PROJECT
    # =========================
    @staticmethod
    async def UpdateProject(consumer, data, action):
        projectId = data.get("projectId")

        # ❌ VALIDATION FAIL
        if not projectId:
            # await AuditLogger.log(
            #     user=consumer.userObj,
            #     action="UPDATE_PROJECT",
            #     module="Projects",
            #     status="FAILED",
            #     reason="projectId missing",
            #     metadata=data,
            #     ipAddress=consumer.clientIp
            # )
            # await SendError(consumer, "projectId required", action=action)
            return

        # ❌ NOT FOUND
        try:
            project = await Project.objects.select_related("tenant").aget(projectId=projectId)
        except Project.DoesNotExist:
            # await AuditLogger.log(
            #     user=consumer.userObj,
            #     action="UPDATE_PROJECT",
            #     module="Projects",
            #     status="FAILED",
            #     reason="Project not found",
            #     metadata={"projectId": projectId},
            #     ipAddress=consumer.clientIp
            # )
            await SendError(consumer, "Project not found", 404, action=action)
            return

        tenant = project.tenant

        # OLD DATA
        oldData = {
            "projectName": project.projectname,
            "location": project.location,
            "capacityMw": str(project.capacityMw),
            "status": project.status
        }

        # ❌ NAME VALIDATION
        if "projectName" in data:
            new_name = data["projectName"].strip()
            if not re.match(r"^[A-Za-z][A-Za-z0-9\s]*$", new_name):
                # await AuditLogger.log(
                #     user=consumer.userObj,
                #     action="UPDATE_PROJECT",
                #     module="Projects",
                #     status="FAILED",
                #     reason="Invalid project name",
                #     metadata={"projectId": projectId},
                #     ipAddress=consumer.clientIp
                # )
                return await SendError(consumer, "Invalid project name", action=action)

            project.projectname = new_name

        if "location" in data:
            project.location = data["location"]

        if "capacityMw" in data:
            project.capacityMw = data["capacityMw"]

        # ❌ STATUS RULE FAIL
        if "status" in data:
            new_status = data["status"]

            if tenant.status == "deleted":
                # await AuditLogger.log(
                #     user=consumer.userObj,
                #     action="UPDATE_PROJECT",
                #     module="Projects",
                #     status="FAILED",
                #     reason="Tenant is deleted",
                #     metadata={"projectId": projectId},
                #     ipAddress=consumer.clientIp
                # )
                return await SendError(consumer, "Cannot modify project under DELETED tenant", action=action)

            if tenant.status == "inactive" and new_status == "active":
                # await AuditLogger.log(
                #     user=consumer.userObj,
                #     action="UPDATE_PROJECT",
                #     module="Projects",
                #     status="FAILED",
                #     reason="Cannot activate under inactive tenant",
                #     metadata={"projectId": projectId},
                #     ipAddress=consumer.clientIp
                # )
                return await SendError(consumer, "Cannot set project ACTIVE under INACTIVE tenant", action=action)

            project.status = new_status

        # SAVE
        await database_sync_to_async(project.save)()
        await UserProjectSync.syncProject(project)

        # ✅ SUCCESS LOG
        await AuditLogger.log(
            user=consumer.userObj,
            action="UPDATE_PROJECT",
            module="Projects",
            status="SUCCESS",
            metadata={
                "projectId": project.projectId,
                "oldData": oldData,
                "newData": {
                    "projectName": project.projectname,
                    "location": project.location,
                    "capacityMw": str(project.capacityMw),
                    "status": project.status
                }
            },
            ipAddress=consumer.clientIp
        )

        await SendSuccess(consumer, {"message": "Project updated successfully"}, action)

        await BroadcastUpdate(consumer, "project_events", "project_updated", {
            "projectId": project.projectId,
            "projectName": project.projectname,
            "tenantId": tenant.tenantId,
            "tenantName": tenant.name,
            "location": project.location,
            "capacityMw": str(project.capacityMw),
            "status": project.status
        })








# from ..UtilityFunction.utils import SendSuccess, SendError, BroadcastUpdate
# from ..UtilityFunction.userProjectSync import UserProjectSync
# from ..UtilityFunction.auditLogs import AuditLogger

# from channels.db import database_sync_to_async
# from ..models import Project, Tenant,UserProject
# import re

# class ProjectHandler:

#     import re  # add at top

#     @staticmethod
#     async def CreateProject(consumer, data, action):
#         tenantId = data.get("tenantId")
#         projectName = data.get("projectName")
#         location = data.get("location")
#         capacityMw = data.get("capacityMw")
#         requested_status = data.get("status", "active")

#         if not tenantId or not projectName:
#             await SendError(consumer, "tenantId and projectName required", action=action)
#             return

#         projectName = projectName.strip()

#         # ✅ NAME VALIDATION
#         if not re.match(r"^[A-Za-z][A-Za-z0-9\s]*$", projectName):
#             await SendError(consumer, "Project name must start with a letter and can contain letters, numbers and spaces", action=action)
#             return

#         try:
#             tenant = await Tenant.objects.aget(tenantId=tenantId)
#         except Tenant.DoesNotExist:
#             await SendError(consumer, "Tenant not found", 404, action=action)
#             return

#         # ❌ BLOCK DELETED TENANT
#         if tenant.status == "deleted":
#             await SendError(consumer, "Cannot create project for deleted tenant", action=action)
#             return

#         # ❌ TENANT INACTIVE RULE
#         if tenant.status == "inactive":
#             if requested_status == "active":
#                 await SendError(consumer, "Cannot create ACTIVE project under INACTIVE tenant", action=action)
#                 return
#             status = "inactive"
#             message = "Project created successfully with status 'inactive'"
#         else:
#             status = requested_status
#             message = f"Project created successfully with status '{status}'"



#         # ✅ DUPLICATE CHECK
#         if await Project.objects.filter(tenant=tenant, projectname__iexact=projectName).aexists():
#             await SendError(consumer, "Project already exists for this tenant", action=action)
#             return

#         project = await Project.objects.acreate(
#             tenant=tenant,
#             projectname=projectName,
#             location=location,
#             capacityMw=capacityMw,
#             status=status
#         )

#         await SendSuccess(consumer, {
#             "message": message,
#             "projectId": project.projectId
#         }, action)

#         await BroadcastUpdate(consumer, "project_events", "project_created", {
#             "projectId": project.projectId,
#             "projectName": project.projectname,
#             "tenantId": tenant.tenantId,
#             "tenantStatus": tenant.status,
#             "status": project.status
#         })

#     @staticmethod
#     async def GetProject(consumer, data,action):
#         projectId = data.get("projectId")
        
#         if not projectId:
#             await SendError(consumer, "projectId required",action=action)
#             return

#         try:
#             p = await Project.objects.select_related('tenant').aget(projectId=projectId)
#             await SendSuccess(consumer, {
#                 "tenantId": p.tenant.tenantId,
#                 "tenantName": p.tenant.name,
#                 "projectId": p.projectId,
#                 "projectName": p.projectname,
#                 "location": p.location,
#                 "capacityMw": str(p.capacityMw),
#                 "status": p.status
#             })
#         except Project.DoesNotExist:
#             await SendError(consumer, "Project not found", 404,action=action)

#     @staticmethod
#     async def ListProjects(consumer, data,action):
#         tenantId = data.get("tenantId")
#         status = data.get("status")

#         queryset = Project.objects.all()
        
#         if tenantId:
#             queryset = queryset.filter(tenant__tenantId=tenantId)
#         if status:
#             queryset = queryset.filter(status=status)

#         project_list = []
#         async for p in queryset.select_related('tenant'):
#             project_list.append({
#                 "tenantId": p.tenant.tenantId,
#                 "tenantName": p.tenant.name,
#                 "projectId": p.projectId,
#                 "projectName": p.projectname,
#                 "location": p.location,
#                 "capacityMw": str(p.capacityMw),
#                 "status": p.status
#             })
            
#         await SendSuccess(consumer, project_list,action)

#     @staticmethod
#     async def UpdateProject(consumer, data, action):
#         projectId = data.get("projectId")

#         if not projectId:
#             await SendError(consumer, "projectId required", action=action)
#             return

#         try:
#             project = await Project.objects.select_related("tenant").aget(projectId=projectId)
#         except Project.DoesNotExist:
#             await SendError(consumer, "Project not found", 404, action=action)
#             return

#         tenant = project.tenant

#         # -------------------------
#         # FIELD UPDATES (SAFE)
#         # -------------------------
#         if "projectName" in data:
            
#             new_name = data["projectName"].strip()

#             if not re.match(r"^[A-Za-z][A-Za-z0-9\s]*$", new_name):
#                 return await SendError(consumer, "Invalid project name", action=action)

#             project.projectname = new_name

           

#         if "location" in data:
#             project.location = data["location"]

#         if "capacityMw" in data:
#             project.capacityMw = data["capacityMw"]

#         # -------------------------
#         # STATUS VALIDATION (MAIN LOGIC)
#         # -------------------------
#         if "status" in data:
#             new_status = data["status"]
#             current_status = project.status
#             tenant_status = tenant.status

#             # 🚨 RULE 1: Tenant DELETED → BLOCK EVERYTHING
#             if tenant_status == "deleted":
#                 await SendError(consumer, "Cannot modify project under DELETED tenant", action=action)
#                 return

#             # 🚨 RULE 2: Tenant INACTIVE
#             if tenant_status == "inactive":

#                 # ❌ Cannot activate project
#                 if new_status == "active":
#                     await SendError(consumer, "Cannot set project ACTIVE under INACTIVE tenant", action=action)
#                     return

#                 # ❌ Deleted project → cannot recover to active
#                 if current_status == "deleted" and new_status == "active":
#                     await SendError(consumer, "Cannot recover DELETED project to ACTIVE under INACTIVE tenant", action=action)
#                     return

#                 # ✅ Allowed:
#                 # inactive → inactive
#                 # active → inactive
#                 # anything → deleted
#                 # deleted → inactive

#                 project.status = new_status

#             # 🚨 RULE 3: Tenant ACTIVE (FULL CONTROL)
#             elif tenant_status == "active":
#                 project.status = new_status


        
#         # -------------------------
#         # SAVE
#         # -------------------------
#         await database_sync_to_async(project.save)()
#         await UserProjectSync.syncProject(project)

#         await SendSuccess(consumer, {"message": "Project updated successfully"}, action)

#         # -------------------------
#         # BROADCAST
#         # -------------------------
#         await BroadcastUpdate(consumer, "project_events", "project_updated", {
#             "projectId": project.projectId,
#             "projectName": project.projectname,
#             "tenantId": project.tenant.tenantId,
#             "tenantName": project.tenant.name,
#             "location": project.location,
#             "capacityMw": str(project.capacityMw),
#             "status": project.status
#         })



