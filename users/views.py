from datetime import datetime

from django.http import HttpResponseForbidden, HttpResponseNotAllowed, JsonResponse
from users.models import LogEntries, Roles,User,OTP
from calls.models import Endpoints,Auths,Aors
from django.contrib.auth.models import Group,Permission
from django.shortcuts import get_object_or_404, render,redirect
from django.contrib.auth.decorators import login_required
from django.contrib.auth import logout,login,authenticate
from django.utils import timezone
from django.apps import apps
from holla import settings as this
from django.template.defaulttags import register
from holla import hollachoices as HC
from urllib.parse import quote
from django.db.models import F
from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from holla.utils.email_utils import send_otp_email, send_otp_sms,send_reset_email
from django.contrib import messages
from django.utils.crypto import get_random_string

from django.contrib.contenttypes.models import ContentType
# Create your views here.

@login_required
def roles(request, roleid=None, action=None):
    """
    Role management function
    """
    data = {"message": False, "title": "User Roles"}
    if action in ("create", "edit") and request.method not in ("GET", "POST"):
        return HttpResponseNotAllowed(["GET", "POST"])

    if action in ("create", "edit") and not request.user.is_admin:
        return HttpResponseForbidden("Administrator access is required to manage roles.")

    if action in ("create", "edit"):
        role = get_object_or_404(Roles, pk=roleid) if action == "edit" else Roles()
        if request.method == "POST":
            role_name = request.POST.get("role_name", "").strip()
            role_description = request.POST.get("role_desc", "").strip()
            role.role_name = role_name
            role.role_description = role_description
            duplicate = Roles.objects.filter(role_name__iexact=role_name)
            if role.pk:
                duplicate = duplicate.exclude(pk=role.pk)
            if not role_name:
                data.update({"message": "Role name is required.", "role": role, "is_edit": action == "edit"})
                return render(request, "users/role_form.html", data, status=400)
            if len(role_name) > 100 or len(role_description) > 200:
                data.update({"message": "Role name must be 100 characters or fewer and description 200 characters or fewer.", "role": role, "is_edit": action == "edit"})
                return render(request, "users/role_form.html", data, status=400)
            if duplicate.exists():
                data.update({"message": "A role with this name already exists.", "role": role, "is_edit": action == "edit"})
                return render(request, "users/role_form.html", data, status=400)
            role.role_name = role_name
            role.role_description = role_description
            role.save()
            return redirect("roles")
        data["role"] = role
        data["is_edit"] = action == "edit"
        return render(request, "users/role_form.html", data)

    if request.method != "GET":
        return HttpResponseNotAllowed(["GET"])

    data["roles"] = Roles.objects.all().order_by("id")
    if roleid is not None:
        data["role"] = get_object_or_404(Roles, pk=roleid)
        data["users"] = User.objects.filter(role_id=roleid, is_active=True).order_by("username")
        return render(request, "users/role_detail.html", data)
    return render(request, "users/roles.html", data)

@register.filter
def get_item(dictionary, key):
    """
    Function to return a dictionary item based on a set key parameter
    """
    if isinstance(dictionary,dict):
        return dictionary.get(key)
    else:
        return key
@login_required
def users(request,userid=False,action=False):
    """
    User management view/function
    """
    data = {'title':"User List",'message':False,"status":"success"}
    data['can_manage_users'] = bool(request.user.is_admin)

    # Account administration routes must not be writable by every signed-in user.
    if action in ('edit', 'resetpassword', 'disable', 'enable') or (request.method == 'POST' and not action):
        if not request.user.is_admin:
            return HttpResponseForbidden('Administrator access is required to manage user accounts.')
    messages = {'passwordreset':"Could not reset password, try again","edit":"User edit failed,try agaian","changepassword":"Password change failed,try again"}
    
    from main.models import Locations
    data['provinces'] = list(Locations.objects.values('provinces').distinct())
            
    # check if user submitted details
    if request.method == 'POST':
        try:
            if action == 'resetpassword':
                try:
                    usr =  User.objects.get(pk=userid)
                    usr.set_password(usr.username)
                    usr.save()
                    code = 200
                    data["message"] = "Password reset successful."
                except Exception as e:
                    code = 500
                    data["message"] = "Could not reset password, try again"
                
                response = JsonResponse(data)
                response.status_code = code
                return response

            if action == 'disable' or action == 'enable':
                try:
                    status = True if action == 'enable' else False
                    usr =  User.objects.get(pk=userid)
                    if action == 'disable' and usr.is_admin and User.objects.filter(is_active=True, is_admin=True).count() <= 1:
                        return JsonResponse({"status": "error", "message": "Keep at least one active administrator account."}, status=400)
                    usr.is_active = status
                    usr.save()
                    code = 200
                    data["message"] = "User %sd successfully." % action
                except Exception as e:
                    code = 500
                    data["message"] = "Could not %s user, try again" % action
                
                response = JsonResponse(data)
                response.status_code = code
                return response
            

            if action == 'changepassword':
                usr = request.user
                usr.set_password(request.POST.get("passwd"))
                usr.save()
                
                return JsonResponse({"status":True,"message":"Password reset successfully"})
            
            if action and action == 'edit':
                usr =  User.objects.get(pk=userid)
            else:
                usr = User()
                usr.username = str(request.POST.get("username")).lower()
                usr.set_password(usr.username)
                usr.offdays = []

            firstname = request.POST.get("firstname", "").strip()
            lastname = request.POST.get("lastname", "").strip()
            email = request.POST.get("email", "").strip()
            province = request.POST.get("province", "").strip()
            role_id = request.POST.get('role')
            endpoint_id = request.POST.get('endpoint')
            if not all((firstname, lastname, email, province, role_id, endpoint_id)):
                return JsonResponse({"status": "error", "message": "First name, last name, email, province, role, and extension are required."}, status=400)
            if action != 'edit' and not request.POST.get('username', '').strip():
                return JsonResponse({"status": "error", "message": "Username is required."}, status=400)
            if action != 'edit' and User.objects.filter(username__iexact=request.POST.get('username', '').strip()).exists():
                return JsonResponse({"status": "error", "message": "This username is already in use."}, status=400)
            try:
                validate_email(email)
                role = Roles.objects.get(pk=role_id)
                ep = Endpoints.objects.get(pk=endpoint_id)
            except ValidationError:
                return JsonResponse({"status": "error", "message": "Enter a valid email address."}, status=400)
            except (Roles.DoesNotExist, Endpoints.DoesNotExist, ValueError):
                return JsonResponse({"status": "error", "message": "Select a valid role and extension."}, status=400)
            if User.objects.filter(email__iexact=email).exclude(pk=usr.pk if usr.pk else None).exists():
                return JsonResponse({"status": "error", "message": "An account with this email already exists."}, status=400)

            usr.firstname = firstname
            usr.lastname = lastname
            usr.email = email
            usr.province = province
            usr.address  = "N/A" # request.POST.get("address")
            # usr.date_of_birth = datetime.now()
            # usr.location  = Locations.objects.get(request.POST.get("location"))
            usr.role = role
            # usr.phone = request.POST.get("phone")
            usr.avatar = request.POST.get("fl_avatar")
            usr.can_login = True
            new_is_admin = role.role_name.strip().casefold() == 'administrator'
            if usr.pk and usr.is_active and usr.is_admin and not new_is_admin and User.objects.filter(is_active=True, is_admin=True).count() <= 1:
                return JsonResponse({"status": "error", "message": "Keep at least one active administrator account."}, status=400)
            usr.is_admin = new_is_admin

            usr.endpoint = ep
            usr.save()
            # set endpoint context depending on role
            role_contexts = {
                'administrator': 'helplineadmin',
                'agent': 'helplineagents',
                'supervisor': 'helplinesupervisor',
                'second supervisor': 'helplinesupervisor',
            }
            endpoint_context = role_contexts.get(usr.role.role_name.strip().casefold())
            if endpoint_context:
                ep.context = endpoint_context
                ep.save(update_fields=['context'])

            data["message"] = "User created successfully"
            code = 201

        except Exception as e:
            data["message"] = "User creation failed %s " % e.args[0]
            data["status"] = "error"
            # if action:
            #     data["message"] = messages[action]
            code = 500
        
        
        # if action and action == 'edit':
        response = JsonResponse(data)
        response.status_code = code
        return response
        
    else:
        
        if action == "edit": 
            used_endpoints =  list(User.objects.filter(is_active=True).values('endpoint__id'))
            used_endpoints = [x.get('endpoint__id') for x in used_endpoints]
            
            data['endpoints'] = Endpoints.objects.exclude(id__in=used_endpoints).exclude(context='helplineincoming').exclude(context='helplineadmin').exclude(context='helplinesupervisor').values('id')
            
            data["roles"] = Roles.objects.all().order_by('-id')
            data["user"] = get_object_or_404(User,pk=userid)
            return render(request,'users/edit.html' ,data)
        
        if action == "transfer":
            try: #
                data["users"] = list(User.objects.filter(endpoint__ep_status='AVAILABLE').values('id','username','endpoint__id').order_by('-id'))
            except Exception as e:
                print("Error getting agents: %s " % e.args[0])
            return JsonResponse(data,safe=False)
        
    template = 'users/users.html'

    data["roles"] = Roles.objects.all().order_by('-id')
    if(userid and not action):
        data["users"] = User.objects.get(pk=userid) #.annotate(lastactivity=LogEntries.objects.filter(log_user_id=F('id')).last())
        data["user"] = data["users"]
        template = 'main/profile.html'
        data["title"] = 'User Profile'
    else:
        data["users"] = User.objects.all().order_by('-id')
        data['logged'] = User.objects.filter(id__in=HC.get_all_logged_in_users()) #.annotate(lastactivity=LogEntries.objects.filter(log_user_id=F('id')).last())
        used_endpoints =  list(User.objects.filter(is_active=True).values('endpoint__id'))
        used_endpoints = [x.get('endpoint__id') for x in used_endpoints]
        data['endpoints'] = Endpoints.objects.exclude(id__in=used_endpoints).exclude(context='helplineincoming').values('id')
    return render(request,template ,data)

def user_logout(request):
    logout(request)
    return redirect('/login/')
    
def password_reset(request):
    if request.user.is_authenticated:
        return redirect('home')

    if request.method == 'POST':
        reset_username = request.POST.get('reset_username')
        
        try:
            user = User.objects.get(username=reset_username)
            
            if user and user.email:
                passw = get_random_string(6)
                user.set_password(passw)
                user.save()

                send_reset_email(user,passw)

                messages.success(request, f'A password has been sent to the registered email ({user.email}).')
                return redirect('login')
            else:
                messages.error(request, 'No email registered for this user. Contact admin.')
        except User.DoesNotExist:
            messages.error(request, 'No user found with that username.')
    
    return render(request, 'registration/reset_password.html')

def user_login(request):
    if request.user.is_authenticated:
        return redirect('home')

    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        
        user = authenticate(request, username=username, password=password)
        
        if user is not None:
            request.session['otp_user_id'] = user.id
            
            # Ask user how they want to receive the OTP
            return redirect('otp')
            # return render(request, 'registration/otp_view.html', {'user': user})
        else:
            messages.error(request, 'Invalid username or password.')
    
    return render(request, 'registration/login.html')

def otp(request):
    data = {'sent':False}
    
    user_id = request.session.get('otp_user_id')
    if not user_id:
        return redirect('userlogin')
    
    user = User.objects.get(id=user_id)

    if request.method == 'POST':
        if request.POST.get('chOTP_send',False):
            # prepare and send OTP
            method = request.POST.get('chMethod')
            if method == 'email':
                send_otp_email(user)
                messages.success(request, f'OTP sent to your email ({user.email}).')
                # return redirect('verify_otp')
                # data['sent'] = True
            elif method == 'sms':
                # Check if user has a phone number (assuming a Profile model exists)
                if hasattr(user, 'profile') and user.profile.phone_number:
                    send_otp_sms(user)
                    messages.success(request, f'OTP sent to your phone.')
                    return redirect('verify_otp')
                else:
                    messages.error(request, 'No phone number registered for SMS.')

            data['sent'] = True
            pass
        elif  request.POST.get('verify_otp',False):
            # verify OTP and redirect 
            entered_code = request.POST.get('verify_otp')
            try:
                otp_obj = OTP.objects.filter(user=user, is_used=False).latest('created_at')
            except OTP.DoesNotExist:
                messages.error(request, 'No active OTP found. Please request a new one.')
                # return render(request, 'verify_otp.html')
            
            # Check if the OTP is valid and matches the input
            if otp_obj.is_valid() and otp_obj.code == entered_code:
                # Success! Log the user in and clear the session
                otp_obj.mark_as_used()
                login(request, user)
                del request.session['otp_user_id']  # Clean up
                messages.success(request, 'Logged in successfully!')
                return redirect('home')
            else:
                messages.error(request, 'Invalid or expired OTP code.')
    return render(request,'registration/otp_view.html',data)
    
def loguser(request):
    """
    Function return details of the logged in user, for SIP session
    """
    data = {
        'exten':False,
        'pax':False
    }
    if(request.user.endpoint):
        auth = Auths.objects.get(id=request.user.endpoint.id)
        data = {
            'exten':request.user.endpoint.id,
            'pax':auth.password
        }
    
    return JsonResponse(data)
