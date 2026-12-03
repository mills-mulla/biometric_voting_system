from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect
from django.contrib import messages
from django.utils.decorators import method_decorator
from core.services import write_audit
from core.models import AuditLog
from .models import User, Role


def get_client_ip(request):
    xff = request.META.get('HTTP_X_FORWARDED_FOR')
    return xff.split(',')[0].strip() if xff else request.META.get('REMOTE_ADDR')


def require_role(*roles):
    """Decorator: redirect non-matching roles to their dashboard."""
    def decorator(view_func):
        def wrapper(request, *args, **kwargs):
            if not request.user.is_authenticated:
                return redirect('accounts:login')
            if request.user.role not in roles:
                messages.error(request, 'You do not have permission to access that page.')
                return redirect('accounts:dashboard')
            return view_func(request, *args, **kwargs)
        return wrapper
    return decorator


def login_view(request):
    if request.user.is_authenticated:
        return redirect('accounts:dashboard')

    if request.method == 'POST':
        email = request.POST.get('email', '').strip().lower()
        password = request.POST.get('password', '')
        user = authenticate(request, username=email, password=password)
        ip = get_client_ip(request)

        if user:
            login(request, user)
            write_audit(AuditLog.EventType.LOGIN_SUCCESS, actor=user,
                        actor_role=user.role, ip_address=ip)
            return redirect('accounts:dashboard')
        else:
            write_audit(AuditLog.EventType.LOGIN_FAILED,
                        payload={'email': email}, ip_address=ip)
            messages.error(request, 'Invalid email or password.')

    return render(request, 'accounts/login.html')


def logout_view(request):
    if request.user.is_authenticated:
        write_audit(AuditLog.EventType.ADMIN_ACTION, actor=request.user,
                    payload={'action': 'logout'}, ip_address=get_client_ip(request))
        logout(request)
    return redirect('accounts:login')


def register_view(request):
    """Self-registration for voters only."""
    if request.user.is_authenticated:
        return redirect('accounts:dashboard')

    if request.method == 'POST':
        email = request.POST.get('email', '').strip().lower()
        full_name = request.POST.get('full_name', '').strip()
        national_id = request.POST.get('national_id', '').strip()
        password = request.POST.get('password', '')
        confirm = request.POST.get('confirm_password', '')

        errors = []
        if not email or not full_name or not national_id or not password:
            errors.append('All fields are required.')
        if password != confirm:
            errors.append('Passwords do not match.')
        if len(password) < 8:
            errors.append('Password must be at least 8 characters.')
        if not national_id.isdigit() or len(national_id) < 6:
            errors.append('National ID must be at least 6 digits.')
        if User.objects.filter(email=email).exists():
            errors.append('An account with this email already exists.')
        if User.objects.filter(national_id=national_id).exists():
            errors.append('An account with this National ID already exists.')

        if errors:
            for e in errors:
                messages.error(request, e)
        else:
            user = User.objects.create_user(
                email=email, password=password,
                full_name=full_name, national_id=national_id,
                role=Role.VOTER,
            )
            write_audit(AuditLog.EventType.VOTER_REGISTERED, actor=user,
                        target=user, target_type='User',
                        ip_address=get_client_ip(request))
            messages.success(request, 'Account created. You can now log in.')
            return redirect('accounts:login')

    return render(request, 'accounts/register.html')


@login_required(login_url='accounts:login')
def dashboard_view(request):
    role = request.user.role
    if role == Role.VOTER:
        return redirect('voting:home')
    if role in (Role.ELECTION_ADMIN, Role.SUPER_ADMIN):
        return redirect('elections:dashboard')
    if role == Role.ELECTION_OFFICER:
        return redirect('voters:approval_queue')
    if role == Role.OBSERVER:
        return redirect('audit:public')
    return render(request, 'accounts/dashboard.html')
