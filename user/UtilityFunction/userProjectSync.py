from ..models import UserProject, Project, User

class UserProjectSync:

    @staticmethod
    async def syncUser(user):
        # 1. If user is DELETED, all mappings become DELETED
        if user.status == "deleted":
            await UserProject.objects.filter(user=user).exclude(status="deleted").aupdate(status="deleted")

        # 2. If user is INACTIVE, all active mappings become INACTIVE
        elif user.status == "inactive":
            await UserProject.objects.filter(
                user=user,
                status="active"
            ).aupdate(status="inactive")

        # 3. If user is ACTIVE, mappings remain as they are (Project status governs if Project is inactive)
        elif user.status == "active":
            pass


    @staticmethod
    async def syncRole(role):
        # 1. If role is DELETED → all mappings DELETED
        if role.status == "deleted":
            await UserProject.objects.filter(role=role).exclude(status="deleted").aupdate(status="deleted")

        # 2. If role is INACTIVE → active mappings → inactive
        elif role.status == "inactive":
            await UserProject.objects.filter(
                role=role,
                status="active"
            ).aupdate(status="inactive")

        # 3. If ACTIVE → do nothing
        elif role.status == "active":
            pass


    @staticmethod
    async def syncProject(project):
        # 1. If project is DELETED, all mappings become DELETED
        if project.status == "deleted":
            await UserProject.objects.filter(project=project).exclude(status="deleted").aupdate(status="deleted")

        # 2. If project is INACTIVE, all active mappings become INACTIVE
        elif project.status == "inactive":
            await UserProject.objects.filter(
                project=project,
                status="active"
            ).aupdate(status="inactive")

        # 3. If project is ACTIVE, mappings remain as they are (User status governs if User is inactive)
        elif project.status == "active":
            pass


    # 🔥 TENANT LEVEL SYNC (For completeness, though main focus is Project/User sync)
    @staticmethod
    async def syncTenant(tenant):
        projects = Project.objects.filter(tenant=tenant).values_list("projectId", flat=True)

        if tenant.status == "deleted":
            await UserProject.objects.filter(
                project_id__in=projects
            ).exclude(status="deleted").aupdate(status="deleted")

        elif tenant.status == "inactive":
            await UserProject.objects.filter(
                project_id__in=projects,
                status="active"
            ).aupdate(status="inactive")

        elif tenant.status == "active":
            pass