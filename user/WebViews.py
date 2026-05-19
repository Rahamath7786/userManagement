from django.shortcuts import render, redirect


from django.shortcuts import redirect

def sessionRequired(viewFunc):
    def wrapper(request, *args, **kwargs):
        if not request.session.get("isAuthenticated"):
            return redirect("login")
        return viewFunc(request, *args, **kwargs)
    return wrapper

# ────────────────────── LOGIN VIEW ──────────────────────
def login_view(request):
    # Already login aithe, direct ga users page ki pampu
    if 'userId' in request.session:
        return redirect('users')
    return render(request, 'login.html')

def logoutView(request):
    request.session.flush()
    return redirect("login")

def users_page(request):
    if 'userId' not in request.session: return redirect('login')
    return render(request, 'users.html')

def tenants_page(request):
    if 'userId' not in request.session: return redirect('login')
    return render(request, 'tenants.html')

def roles_page(request):
    if 'userId' not in request.session: return redirect('login')
    return render(request, 'roles.html')

def projects_page(request):
    if 'userId' not in request.session: return redirect('login')
    return render(request, 'projects.html')

def audit_page(request):
    if 'userId' not in request.session: return redirect('login')
    return render(request, 'audit_logs.html')

def login_history_page(request):
    if 'userId' not in request.session: return redirect('login')
    return render(request, 'login_history.html')

def permissions_page(request):
    if 'userId' not in request.session: return redirect('login')
    return render(request, 'permissions.html')

def UserRolePermissions(request):
    if 'userId' not in request.session: return redirect('login')
    return render(request, 'UserRolePermissions.html')




