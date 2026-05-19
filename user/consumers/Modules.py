from ..UtilityFunction.utils import SendSuccess, SendError, BroadcastUpdate
from ..UtilityFunction.auditLogs import AuditLogger

from channels.db import database_sync_to_async
from django.db import transaction
from ..models import Permission, User, Role, RolePermission, Module, Right

class ModuleHandler:

    @staticmethod
    async def ListModules(consumer, data, action):
        modules = Module.objects.all()

        result = []

        async for m in modules:
            result.append({
                "moduleId": m.module_id,
                "name": m.name,
                "status": m.status
            })

        await SendSuccess(consumer, result, action)


    @staticmethod
    async def GetModule(consumer, data, action):
        moduleId = data.get("moduleId")

        if not moduleId:
            return await SendError(consumer, "moduleId required", action)

        try:
            m = await Module.objects.aget(module_id=moduleId)

            await SendSuccess(consumer, {
                "moduleId": m.module_id,
                "name": m.name,
                "status": m.status
            }, action)

        except Module.DoesNotExist:
            await SendError(consumer, "Module not found", 404, action)