from django.db import models


# =========================
# 1. TENANTS
# =========================
class Tenant(models.Model):
    tenantId = models.AutoField(primary_key=True)
    name = models.CharField(max_length=255)
    status = models.CharField(max_length=20, default="active")

    class Meta:
        db_table = "tenants"

    def __str__(self):
        return self.name


# =========================
# 2. USERS
# =========================
class User(models.Model):
    userId = models.AutoField(primary_key=True)
    name = models.CharField(max_length=255)
    email = models.EmailField(unique=True)
    passwordHash = models.TextField()
    status = models.CharField(max_length=20, default="active")
    createdAt = models.DateTimeField(auto_now_add=True)
    failedAttempts = models.IntegerField(default=0)
    isLocked = models.BooleanField(default=False)
    lastLogin = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "users"

    def __str__(self):
        return self.email





# =========================
# 4. ROLES
# =========================
class Role(models.Model):
    roleId = models.AutoField(primary_key=True)
    # tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE)
    roleName = models.CharField(max_length=100)
    status = models.CharField(max_length=20, default="active")

    class Meta:
        db_table = "roles"

    def __str__(self):
        return self.roleName



class Module(models.Model):
    module_id = models.AutoField(primary_key=True)
    name = models.CharField(max_length=100, unique=True)
    status = models.CharField(max_length=20, default="active")

    class Meta:
        db_table = "modules"

    def __str__(self):
        return self.name
    

class Right(models.Model):
    right_id = models.AutoField(primary_key=True)
    name = models.CharField(max_length=50, unique=True)  # create, view, update, delete
    status = models.CharField(max_length=20, default="active")

    class Meta:
        db_table = "rights"

    def __str__(self):
        return self.name



# =========================
# 5. PERMISSIONS
# =========================
class Permission(models.Model):
    permissionId = models.AutoField(primary_key=True)
    name = models.CharField(max_length=100)
    # module = models.CharField(max_length=100)
    module = models.ForeignKey(Module, on_delete=models.CASCADE)
    # right = models.ForeignKey(Right, on_delete=models.CASCADE)
    # right = models.ForeignKey(Right, on_delete=models.CASCADE, null=True)
    status = models.CharField(max_length=20, default="active")

    class Meta:
        db_table = "permissions" 
        # unique_together = ("module", "right")  # 🔥 IMPORTANT

    def __str__(self):
        return self.name


# =========================
# 6. USER ROLES
# =========================
class UserRole(models.Model):
    userRoleId = models.AutoField(primary_key=True)
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    role = models.ForeignKey(Role, on_delete=models.CASCADE)
    status = models.CharField(max_length=20, default="active")

    class Meta:
        db_table = "user_roles"
        unique_together = ("user", "role")

    def __str__(self):
        return f"{self.user} - {self.role}"





# =========================
# 8. PROJECTS
# =========================
class Project(models.Model):
    projectId = models.AutoField(primary_key=True)
    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE)
    projectname = models.CharField(max_length=255)
    location = models.CharField(max_length=255,null=True, blank=True)
    capacityMw = models.DecimalField(max_digits=10, decimal_places=2,null=True, blank=True)
    status = models.CharField(max_length=20, default="active")

    class Meta:
        db_table = "projects"
        unique_together = ("tenant", "projectname")

    def __str__(self):
        return self.projectname

# =========================
# 7. ROLE PERMISSIONS
# =========================

# class RolePermission(models.Model):
#     id = models.AutoField(primary_key=True)
#     user = models.ForeignKey(User, on_delete=models.CASCADE)
#     role = models.ForeignKey(Role, on_delete=models.CASCADE)
#     permission = models.ForeignKey(Permission, on_delete=models.CASCADE)
#     project = models.ForeignKey(Project, on_delete=models.CASCADE)
#     status = models.CharField(max_length=20, default="active")

#     class Meta:
#         db_table = "user_permissions"
#         # unique_together = ("user", "permission","project")
#         unique_together = ("user", "permission", "role", "project")

#     def __str__(self):
#         return f"{self.user} - {self.permission}"


class RolePermission(models.Model):
    id = models.AutoField(primary_key=True)
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    role = models.ForeignKey(Role, on_delete=models.CASCADE)
    permission = models.ForeignKey(Permission, on_delete=models.CASCADE)
    status = models.CharField(max_length=20, default="active")

    class Meta:
        db_table = "user_permissions"
        # unique_together = ("user", "permission", "role")
        unique_together = ('user', 'role', 'permission')  # 🔥 ADD T

    def __str__(self):
        return f"{self.user} - {self.permission} - {self.role}"



# =========================
# 9. USER PROJECTS
# =========================
class UserProject(models.Model):
    id = models.AutoField(primary_key=True)
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    project = models.ForeignKey(Project, on_delete=models.CASCADE)
    role = models.ForeignKey(Role, on_delete=models.CASCADE)
    status = models.CharField(max_length=20, default="active")

    class Meta:
        db_table = "user_projects"
        # unique_together = ("user", "project")
        unique_together = ("user", "project", "role")  # 🔥 UPDATED

    # def __str__(self):
    #     return f"{self.user} - {self.project}"
    def __str__(self):
        return f"{self.user} - {self.project} - {self.role}"


# =========================
# 10. AUDIT LOGS
# =========================

class AuditLog(models.Model):
    logId = models.AutoField(primary_key=True)

    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)

    action = models.CharField(max_length=255)   # create_user, update_project
    module = models.CharField(max_length=100)   # Users, Projects, Roles

    # status = models.CharField(max_length=20)    # SUCCESS / FAILED
    status = models.CharField(max_length=20, default="SUCCESS")
    reason = models.TextField(null=True, blank=True)  # why failed

    metadata = models.JSONField(null=True, blank=True)  
    # store extra data (ids, names, etc)

    ipAddress = models.CharField(max_length=50)

    timestamp = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "audit_logs"

    def __str__(self):
        return f"{self.user} - {self.action} - {self.status}"

# class AuditLog(models.Model):
#     logId = models.AutoField(primary_key=True)
#     user = models.ForeignKey(User, on_delete=models.CASCADE)
#     action = models.CharField(max_length=255)
#     module = models.CharField(max_length=100)
#     timestamp = models.DateTimeField(auto_now_add=True)
#     ipAddress = models.CharField(max_length=50)

#     class Meta:
#         db_table = "audit_logs"

#     def __str__(self):
#         return f"{self.user} - {self.action}"


# =========================
# 11. LOGIN HISTORY
# =========================
class LoginHistory(models.Model):
    id = models.AutoField(primary_key=True)
    # user = models.ForeignKey(User, on_delete=models.CASCADE)
    email = models.EmailField(null=True, blank=True) 
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    loginTime = models.DateTimeField(auto_now_add=True)
    ipAddress = models.CharField(max_length=50)
    status = models.CharField(max_length=20, default="active")

    class Meta:
        db_table = "login_history"

    def __str__(self):
        return f"{self.user} - {self.status}"
    



class Status(models.Model):
    statusId = models.AutoField(primary_key=True)
    name = models.CharField(max_length=20)  # active, inactive, deleted

    class Meta:
        db_table = "status"

    def __str__(self):
        return self.name




