from ..models import AuditLog
from django.utils import timezone
from channels.db import database_sync_to_async


class AuditLogger:

    @staticmethod
    async def log(
        user=None,
        action="",
        module="",
        status="SUCCESS",
        reason=None,
        metadata=None,
        ipAddress=None
    ):
        """
        Generic reusable audit logger
        """

        await AuditLog.objects.acreate(
            user=user,
            action=action,
            module=module,
            status=status,
            reason=reason,
            metadata=metadata,
            ipAddress=ipAddress
        )

        