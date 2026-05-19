import json
from channels.generic.websocket import AsyncWebsocketConsumer
from . import Tenants, Project, Roles, Permission, Modules
from . import Users    # ✅ import your handler module
from user.models import User        # ✅ import model separately
class UserManagementConsumer(AsyncWebsocketConsumer):

    def getClientIp(self):
        headers = dict(self.scope.get("headers", []))
        x_forwarded_for = headers.get(b"x-forwarded-for")

        if x_forwarded_for:
            return x_forwarded_for.decode().split(",")[0]

        client = self.scope.get("client")
        return client[0] if client else None

    async def connect(self):



        session = self.scope["session"]

        userId = session.get("userId")

        if not userId:
            await self.close()
            return

        # ✅ VERIFY USER EXISTS
        exists = await User.objects.filter(userId=userId, status="active").aexists()

        if not exists:
            await self.close()
            return

        self.userId = userId
        self.userObj = await User.objects.aget(userId=userId)
        self.clientIp = self.getClientIp()

        await self.accept()
        
        # Subscribe to groups
        await self.channel_layer.group_add("tenant_events", self.channel_name)
        await self.channel_layer.group_add("project_events", self.channel_name)
        await self.channel_layer.group_add("user_events", self.channel_name)
        await self.channel_layer.group_add("role_events", self.channel_name)
        await self.channel_layer.group_add("permission_events", self.channel_name)

        await self.send(text_data=json.dumps({
            "status": "connected",
            "message": "Real-time connection established."
        }))

    async def disconnect(self, close_code):
        await self.channel_layer.group_discard("tenant_events", self.channel_name)
        await self.channel_layer.group_discard("project_events", self.channel_name)
        await self.channel_layer.group_discard("user_events", self.channel_name)
        await self.channel_layer.group_discard("role_events", self.channel_name)
        await self.channel_layer.group_discard("permission_events", self.channel_name)

    async def broadcast_message(self, event):
        # Forward broadcast events to the client
        message = event['message']
        await self.send(text_data=json.dumps(message))

    async def receive(self, text_data):
        try:
            payload = json.loads(text_data)
            action = payload.get('action')
            data = payload.get('data', {})
        except json.JSONDecodeError:
            await self.send(text_data=json.dumps({"status": "error", "error": "Invalid JSON"}))
            return

        # --- PASS ACTION TO HANDLERS ---
        # This allows SendSuccess to identify which request the response belongs to.
        
        if action == "createTenant":
            await Tenants.TenantHandler.CreateTenant(self, data,action)
        elif action == "getTenant":
            await Tenants.TenantHandler.GetTenant(self, data,action)
        elif action == "listTenants":
            await Tenants.TenantHandler.ListTenants(self, data, action) # Pass action here
        elif action == "updateTenant":
            await Tenants.TenantHandler.UpdateTenant(self, data,action)

        # --- PROJECT ACTIONS ---
        elif action == "createProject":
            await Project.ProjectHandler.CreateProject(self, data,action)
        elif action == "getProject":
            await Project.ProjectHandler.GetProject(self, data,action)
        elif action == "listProjects":
            await Project.ProjectHandler.ListProjects(self, data, action) # Pass action here
        elif action == "updateProject":
            await Project.ProjectHandler.UpdateProject(self, data,action)

        # --- USER ACTIONS ---
        elif action == "createUser":
            await Users.UserHandler.CreateUser(self, data,action)
        elif action == "getUser":
            await Users.UserHandler.GetUser(self, data)
        elif action == "listUsers":
            await Users.UserHandler.ListUsers(self, data, action) # Pass action here
        elif action == "updateUser":
            await Users.UserHandler.UpdateUser(self, data,action)
        elif action == "assignProjectToUser":
            await Users.UserHandler.AssignProjectToUser(self, data,action)
        elif action == "listUserProjects":
            await Users.UserHandler.ListUserProjects(self, data, action)
        elif action == "updateUserProject":
            await Users.UserHandler.UpdateUserProject(self, data,action)
        elif action == "listLoginHistory":
            await Users.UserHandler.ListLoginHistory(self, data, action)

        # --- ROLE ACTIONS ---
        elif action == "createRole":
            await Roles.RoleHandler.CreateRole(self, data,action)
        elif action == "getRole":
            await Roles.RoleHandler.GetRole(self, data,action)
        elif action == "listRoles":
            await Roles.RoleHandler.ListRoles(self, data, action) # Pass action here
        elif action == "updateRole":
            await Roles.RoleHandler.UpdateRole(self, data,action)
        elif action == "assignRoleToUser":
            await Roles.RoleHandler.AssignRoleToUser(self, data,action)
        elif action == "updateUserRoleAssignment":
            await Roles.RoleHandler.UpdateUserRoleAssignment(self, data,action)
        elif action == "GetUserRoles":
            await Roles.RoleHandler.GetUserRoles(self, data,action)

        # --- PERMISSION ACTIONS ---
        elif action == "createPermission":
            await Permission.PermissionHandler.CreatePermission(self, data,action)
        elif action == "getPermission":
            await Permission.PermissionHandler.GetPermission(self, data,action)
        elif action == "listPermissions":
            await Permission.PermissionHandler.ListPermissions(self, data, action) # Pass action here
        elif action == "updatePermission":
            await Permission.PermissionHandler.UpdatePermission(self, data,action)
        elif action == "assignPermissionToUser":
            await Permission.PermissionHandler.AssignPermissionToUser(self, data,action) 

        elif action == "bulkAssignPermissionToUser":
            await Permission.PermissionHandler.BulkAssignPermissionToUser(self, data, action)
        elif action == "GetRolePermission":
            await Permission.PermissionHandler.GetRolePermission(self, data,action)
        elif action == "listRolePermissions":
            await Permission.PermissionHandler.ListRolePermissions(self, data, action)
        elif action == "UpdateRolePermission":
            await Permission.PermissionHandler.UpdateRolePermission(self, data, action)


        # module
        elif action == "listModules":
            await Modules.ModuleHandler.ListModules(self, data,action)
        elif action == "getModules":
            await Modules.ModuleHandler.GetModule(self, data,action)

        else:
            await self.send(text_data=json.dumps({"status": "error", "error": f"Unknown action: {action}"}))






