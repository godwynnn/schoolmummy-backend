from rest_framework.decorators import api_view, permission_classes
from rest_framework_simplejwt.tokens import RefreshToken
from random import random
import threading
from django.http import JsonResponse
from rest_framework.views import APIView, status
from rest_framework.response import Response
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView
from apps.administrator.models import Administrator
from apps.student.models import Student
from apps.utils.email_sender import resend_sendmail
from .serializers import *
from rest_framework import status
from django.contrib.auth import login, logout, authenticate
from rest_framework.permissions import IsAuthenticated, AllowAny
from django.views.decorators.csrf import ensure_csrf_cookie
from django.core.exceptions import ObjectDoesNotExist
from django.contrib.auth.hashers import check_password, make_password
from apps.authentication.models import DeletedUser, PasswordResetCode, User, VerificationCode
import secrets
import string
from django.utils.decorators import method_decorator
from social_django.utils import psa
from google.oauth2 import id_token 
from google.auth.transport import requests as google_requests
from django.conf import settings

def getUserData(request):
    user = request.user
    try:
        serialized_user = UserSerializer(user, many=False).data
    except Exception:
        serialized_user = False
    return serialized_user


def verify_google_id_token(token):
    try:
        idinfo = id_token.verify_oauth2_token(
            token,
            google_requests.Request(),
            settings.SOCIAL_AUTH_GOOGLE_OAUTH2_KEY,
        )
        return idinfo
    except Exception as e:
        print(e)
        return None
    


class CustomTokenObtainPairView(TokenObtainPairView):
    def post(self, request, *args, **kwargs):
        try:
            
            email = str(request.data.get("email", "")).lower().strip()
            password = str(request.data.get("password", "")).strip()
        
            if not email or not password:
                return Response(
                    {"status": "error", "error": "Email and password required"},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            try:
                user = User.objects.get(is_deleted=False, email=email)
            except ObjectDoesNotExist:
                try:
                    user = User.objects.get(is_deleted=False, username=email)
                except ObjectDoesNotExist:
                    try:
                        user = User.objects.get(is_deleted=False, public_id=email)
                    except ObjectDoesNotExist:
                        return Response(
                            {"status": "error", "error": "Invalid credentials"},
                            status=status.HTTP_400_BAD_REQUEST,
                        )
            if not user.check_password(password):
                return Response(
                    {"status": "error", "error": "Invalid credentials"},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            request.data['email'] = user.email
            if not user.is_active:
                return Response(
                    {
                        "status": "success",
                        "in_active": True,
                        "user": UserSerializer(user).data,
                    },
                    status=status.HTTP_200_OK,
                )

            # Let SimpleJWT generate tokens
            # request.data["email"] = user.email
            jwt_response = super().post(request, *args, **kwargs)

            tokens = jwt_response.data
            access_token = tokens["access"]
            refresh_token = tokens["refresh"]
            # Authenticate ONCE for session usage (React app)
            authenticated_user = authenticate(
                request,
                email=user.email,
                password=password,
            )

            if authenticated_user:
                login(
                    request,
                    authenticated_user,
                    backend="django.contrib.auth.backends.ModelBackend",
                )

            print("WE got here 2")
            res = Response(
                {
                    "status": "success",
                    "user": UserSerializer(user).data,
                    "tokens": {
                        "access_token": access_token,
                        "refresh_token": refresh_token,
                    },
                },
                status=status.HTTP_200_OK,
            )

            # HTTP-only cookies for web
            res.set_cookie(
                key="access_token",
                value=str(access_token),
                httponly=True,
                secure=True,
                samesite="None",
                path="/",
            )

            res.set_cookie(
                key="refresh_token",
                value=str(refresh_token),
                httponly=True,
                secure=True,
                samesite="None",
                path="/",
            )

            return res

        except Exception as e:
            return Response(
                {"status": "error", "error": str(e)},
                status=status.HTTP_409_CONFLICT,
            )


class CustomTokenRefreshView(TokenRefreshView):
    def post(self, request, *args, **kwargs):
        try:
            refresh_token = request.COOKIES.get("refresh_token")

            if not refresh_token:
                return Response(
                    {
                        "status": "error",
                        "refreshed": False,
                        "error": "Refresh token missing",
                    },
                    status=status.HTTP_401_UNAUTHORIZED,
                )

            # Inject refresh token for SimpleJWT
            request.data["refresh"] = refresh_token

            response = super().post(request, *args, **kwargs)

            access_token = response.data.get("access")

            if not access_token:
                return Response(
                    {
                        "status": "error",
                        "refreshed": False,
                        "error": "Token refresh failed",
                    },
                    status=status.HTTP_401_UNAUTHORIZED,
                )

            res = Response(
                {
                    "status": "success",
                    "refreshed": True,
                },
                status=status.HTTP_200_OK,
            )

            res.set_cookie(
                key="access_token",
                value=str(access_token),
                httponly=True,
                secure=True,
                samesite="None",
                path="/",
            )

            return res

        except Exception as e:
            return Response(
                {
                    "status": "error",
                    "refreshed": False,
                    "error": str(e),
                },
                status=status.HTTP_400_BAD_REQUEST,
            )


@method_decorator(ensure_csrf_cookie, 'get')
class SetCSRFCookie(APIView):
    permission_classes = ([IsAuthenticated])

    def get(self, request):
        request.user.save()
        return JsonResponse({
            "csrftoken": request.META.get("CSRF_COOKIE", "")
        })


class Logout(APIView):
    permission_classes = ([IsAuthenticated])

    def post(self, request):

        try:

            res = Response()
            res.data = {'status': 'success'}
            logout(request)
            # res.delete_cookie('access_token', path='/', samesite='None')
            # res.delete_cookie('refresh_token', path='/', samesite='None')

            return res

        except Exception as e:
            print(e)
            return Response({'success': False})


BUSINESS_NAME = "SchoolMummy"


def generate_verification_code(user):
    code = ''.join(secrets.choice(string.digits) for x in range(6))
    existing_codes = VerificationCode.objects.filter(user=user)
    existing_codes.delete()
    VerificationCode.objects.create(user=user, code=make_password(code))
    return code


def generate_password_reset_code(user):
    code = ''.join(secrets.choice(string.digits) for x in range(6))
    existing_codes = PasswordResetCode.objects.filter(user=user)
    existing_codes.delete()
    PasswordResetCode.objects.create(user=user, code=make_password(code))
    return code


def setup_security(user):
    security = Security.objects.create(user=user)
    return True


def getuser(request,):
    try:
        user = User.objects.get(pk=request.user.pk)
    except Exception:
        user = False
    return user


class RequestVericationCodeView(APIView):

    queryset = Security.objects.all()
    serializer_class = SecuritySerializer
    permission_classes = ()

    def post(self, request):
        email = request.data['email']
        try:
            user = User.objects.get(email=email)
            send_verification_email(user)
            data = {'status': 'success'}
            return Response(data, status=status.HTTP_202_ACCEPTED)
        except ObjectDoesNotExist:
            return Response({'status': 'error', 'error': 'User not found'}, status=status.HTTP_404_NOT_FOUND)


class CheckUsername(APIView):

    queryset = User.objects.all()
    serializer_class = UserSerializer

    def post(self, request):
        username = str(request.data['username']).lower()
        try:
            user = User.objects.get(username=username)
            return Response({'status': 'success', 'exist': True}, status=status.HTTP_202_ACCEPTED)
        except ObjectDoesNotExist:
            return Response({'status': 'success', 'exist': False}, status=status.HTTP_202_ACCEPTED)


class ChangeUsername(APIView):

    queryset = User.objects.all()
    serializer_class = UserSerializer

    def post(self, request):
        username = str(request.data['username']).lower()
        try:
            user = User.objects.get(username=username.lower())
            return Response({'status': 'error', 'error': 'Username already taken'}, status=status.HTTP_400_BAD_REQUEST)
        except ObjectDoesNotExist:
            request.user.username = username
            request.user.save()
            return Response({'status': 'success', 'user': getUserData(request)}, status=status.HTTP_202_ACCEPTED)


class SetPassword(APIView):

    permission_classes = ([IsAuthenticated])

    def post(self, request):
        verification_code = request.data['code']
        # '154914'
        try:
            user = request.user
            try:
                verification = VerificationCode.objects.get(user=user)
                if check_password(verification_code, verification.code):
                    user.set_password(request.data['password'])
                    user.save()
                    verification.delete()
                    return Response({'status': 'success'}, status=status.HTTP_200_OK)
                else:
                    data = {'error': 'Invalid verification code',
                            'status': 'error'}
                return Response(data, status=status.HTTP_404_NOT_FOUND)

            except ObjectDoesNotExist:
                return Response({'status': 'error', 'error': 'Invalid code'}, status=status.HTTP_404_NOT_FOUND)

        except ObjectDoesNotExist:
            return Response({'status': 'error', 'error': 'User not found'}, status=status.HTTP_404_NOT_FOUND)


class ChangePassword(APIView):

    queryset = Security.objects.all()
    serializer_class = SecuritySerializer
    authentication_classes = ()
    permission_classes = ()

    def post(self, request):
        verification_code = request.data['code']
        email = request.data['email']
        # '154914'
        try:
            user = User.objects.get(email=email)
            try:
                verification = VerificationCode.objects.get(user=user)
                if check_password(verification_code, verification.code):
                    user.set_password(request.data['password'])
                    user.save()
                    verification.delete()
                    return Response({'status': 'success'}, status=status.HTTP_202_ACCEPTED)
                else:
                    data = {'error': 'Invalid verification code',
                            'status': 'error'}
                return Response(data, status=status.HTTP_202_ACCEPTED)

            except ObjectDoesNotExist:
                return Response({'status': 'error', 'error': 'Invalid code'}, status=status.HTTP_400_BAD_REQUEST)

        except ObjectDoesNotExist:
            return Response({'status': 'error', 'error': 'User not found'}, status=status.HTTP_404_NOT_FOUND)


class SetEmail(APIView):

    queryset = Security.objects.all()
    serializer_class = SecuritySerializer
    permission_classes = ([IsAuthenticated])

    def post(self, request):
        verification_code = request.data['code']
        email = request.data['email']
        user = request.user
        try:
            user = User.objects.get(email=email)
            return Response({'status': 'error', 'error': 'Email already taken'}, status=status.HTTP_400_BAD_REQUEST)

        except ObjectDoesNotExist:
            pass

        try:
            verification = VerificationCode.objects.get(user=user)
            if check_password(verification_code, verification.code):
                user.email = email
                user.username = email
                user.save()
                verification.delete()
                return Response({'user': getUserData(request), 'status': 'success'}, status=status.HTTP_202_ACCEPTED)
            else:
                data = {'error': 'Invalid verification code', 'status': 'error'}
            return Response(data, status=status.HTTP_202_ACCEPTED)

        except ObjectDoesNotExist:
            return Response({'status': 'error', 'error': 'Bad request'}, status=status.HTTP_404_NOT_FOUND)


# class ChangePassword(APIView):
#     permission_classes = ([IsAuthenticated])
#     queryset = Security.objects.all()
#     serializer_class = SecuritySerializer


#     def post(self, request):
#         try:
#             user = request.user
#             user.set_password(request.data['password'].strip())
#             user.save()
#             response = {}
#             response['status'] = 'success'
#             return Response(response,status=status.HTTP_202_ACCEPTED)
#         except Exception as e:
#             return Response({'status':'error','error':str(e)},status=status.HTTP_400_BAD_REQUEST)


class VerifyCode(APIView):

    queryset = Security.objects.all()
    serializer_class = SecuritySerializer
    permission_classes = ()

    def post(self, request):
        verification_code = str(request.data['code']).strip()
        email = request.data['email']
        # '154914'
        try:
            user = User.objects.get(email=email)
            try:
                codes = VerificationCode.objects.filter(user=user)
                if codes.count() > 1:
                    codes.delete()
                    return Response({'error': 'Security check failed. Request for new code', 'status': 'error'}, status=status.HTTP_404_NOT_FOUND)
                elif codes.count() == 1:
                    if check_password(verification_code, codes[0].code):
                        return Response({'status': 'success'}, status=status.HTTP_200_OK)
                    else:
                        return Response({'error': 'Invalid verification code', 'status': 'error'}, status=status.HTTP_404_NOT_FOUND)
                else:
                    return Response({'error': 'Invalid verification code', 'status': 'error'}, status=status.HTTP_404_NOT_FOUND)
            except ObjectDoesNotExist:
                return Response({'status': 'error', 'error': 'Invalid code'}, status=status.HTTP_404_NOT_FOUND)
        except ObjectDoesNotExist:
            return Response({'status': 'error', 'error': 'User not found'}, status=status.HTTP_404_NOT_FOUND)


class CheckEmail(APIView):
    permission_classes = ()
    serializer_class = UserSerializer

    def post(self, request, *args, **kwargs):
        alldata = dict(request.POST)
        datas = {}
        for data in alldata:
            data = str(data).lower()
            datas[data] = str(alldata[data][0]).lower()
        try:
            try:
                user = User.objects.get(**datas)
                return Response({
                    'user_exist': True,
                })
            except ObjectDoesNotExist:
                return Response({
                    'user_exist': False,
                })

        except Exception:
            return Response({
                'status': 'Failed',
                'data': request.data
            })


class LoginView(APIView):
    permission_classes = (AllowAny,)
    authentication_classes = ()
    serializer_class = UserSerializer

    def post(self, request,):
        email = str(request.data["email"]).lower().strip()
        password = str(request.data["password"]).strip()
        try:
            user = User.objects.get(email=email)
        except ObjectDoesNotExist:
            return Response({'status': 'error', 'error': 'Your account does not exist'}, status=status.HTTP_404_NOT_FOUND)
        if check_password(password, user.password):
            response = {}
            serialized_user = UserSerializer(user)
            response['data'] = serialized_user.data
            profile = Profile.objects.get_or_create(user=user)[0]
            response['data'].update(ProfileSerializer(profile).data)
            response['status'] = 'success'
            return Response(response, status=status.HTTP_202_ACCEPTED)
        else:
            return Response({'status': 'error', 'error': 'Invalid credentials'}, status=status.HTTP_404_NOT_FOUND)


def send_verification_email(user: User):
    try:
        VerificationCode.objects.get(user=user).delete()
        code = VerificationCode.objects.create(user=user)
    except ObjectDoesNotExist:
        code = VerificationCode.objects.create(user=user)
    code_digits = str(round(9999999 * random()))[0:4]
    code.code = make_password(code_digits)
    code.save()
    print(code_digits)
    message = """<p>Hi there!,<br> <br>
    <b>Use """ + code_digits + """ as your activation code</b></p>"""
    subject = 'SchoolMummy   - Account creation'
    threading.Thread(target=resend_sendmail, args=(
        subject, [user.email], message,)).start()
    return True


class ResendVerificationCode(APIView):
    authentication_classes = ()
    permission_classes = ()

    def post(self, request):
        email = str(request.data['email']).lower()
        try:
            user = User.objects.get(email=email)
            send_verification_email(user)
        except ObjectDoesNotExist:
            return Response({'error': 'User not found', 'status': 'error'}, status=status.HTTP_404_NOT_FOUND)
        return Response({'status': 'success'}, status=status.HTTP_200_OK)


class VerifyEmail(APIView):

    queryset = VerificationCode.objects.all()
    serializer_class = VerificationSerializer
    authentication_classes = ()
    permission_classes = ()

    def post(self, request):
        verification_code = str(request.data['code']).strip()
        email = request.data['email']

        try:
            user = User.objects.get(email=email)
            try:
                code = VerificationCode.objects.get(user=user)
                if check_password(verification_code, code.code):
                    data = {'status': 'success'}
                    user.is_active = True
                    user.save()
                    code.delete()
                    data['data'] = UserSerializer(user, many=False).data
                    profile = Profile.objects.get_or_create(user=user)[0]
                    data['data'].update(ProfileSerializer(profile).data)
                    data['status'] = 'success'
                else:
                    data = {'status': 'error', 'error': 'invalid code'}
                return Response({**data}, status=status.HTTP_200_OK)

            except ObjectDoesNotExist:
                return Response({'status': 'error', 'error': 'Invalid code'}, status=status.HTTP_404_NOT_FOUND)

        except ObjectDoesNotExist:
            return Response({'status': 'error', 'error': 'user does not exist', }, status=status.HTTP_404_NOT_FOUND)


class AllUserView(APIView):

    queryset = User.objects.all()
    serializer_class = UserSerializer
    permission_classes = ()
    # permission_classes = ([IsAuthenticated])

    def get(self, request):

        user = User.objects.all()
        user = UserSerializer(user, many=True)
        if len(user.data) > 0:
            return Response(user.data, status=status.HTTP_200_OK)

        return Response({'no_user': True}, status=status.HTTP_400_BAD_REQUEST)


class Home(APIView):

    serializer_class = UserSerializer
    permission_classes = ()
    # permission_classes = ([IsAuthenticated])

    def get(self, request):

        return Response({'API root': True}, status=status.HTTP_202_ACCEPTED)


class DeleteUserView(APIView):

    queryset = User.objects.all()
    serializer_class = UserSerializer
    permission_classes = (AllowAny,)

    def post(self, request):
        try:
            user_email = str(request.data['email'])
            user = User.objects.get(email=user_email)
            securities = Security.objects.filter(user=user)
            for security in securities:
                security.delete()
            profiles = Profile.objects.filter(user=user)
            for profile in profiles:
                profile.delete()
            user.delete()
            return Response({'deleted': True}, status=status.HTTP_200_OK)

        except ObjectDoesNotExist:
            return Response({'error': 'User does not exist'}, status=status.HTTP_400_BAD_REQUEST)
        except Exception as e:
            return Response({'error': e}, status=status.HTTP_400_BAD_REQUEST)


class DeleteAllUsersView(APIView):

    queryset = User.objects.all()
    serializer_class = UserSerializer
    permission_classes = (AllowAny,)

    def post(self, request):
        try:
            users = User.objects.all()
            for user in users:
                securities = Security.objects.filter(user=user)
                for security in securities:
                    security.delete()
                profiles = Profile.objects.filter(user=user)
                for profile in profiles:
                    profile.delete()
                user.delete()
            return Response({'deleted': True}, status=status.HTTP_200_OK)

        except ObjectDoesNotExist:
            return Response({'error': 'User does not exist'}, status=status.HTTP_400_BAD_REQUEST)
        except Exception as e:
            return Response({'error': e}, status=status.HTTP_400_BAD_REQUEST)


class UserView(APIView):

    queryset = User.objects.all()
    serializer_class = UserSerializer
    permission_classes = ([IsAuthenticated])

    def get(self, request):
        return Response({'data': getUserData(request), 'status': 'success'}, status=status.HTTP_200_OK)

    def delete(self, request):
        user = request.user
        profile = Profile.objects.get(user=user)
        profile_type = ''
        if profile.is_teacher:
            profile_type = 'teacher'
        elif profile.is_student:
            profile_type = 'student'
        elif profile.is_admin:
            profile_type = 'admin'

        deleted_user = DeletedUser.objects.create(first_name=user.first_name, last_name=user.last_name, phone_number=user.phone_number,
                                                  profile_type=profile_type, email=user.email, date_of_birth=user.date_of_birth)
        # user.is_active = False
        # user.is_deleted = True
        user.delete()
        return Response({"status": "success"}, status=status.HTTP_200_OK)


class UpdateProfileView(APIView):

    queryset = User.objects.all()
    serializer_class = UserSerializer
    permission_classes = ([IsAuthenticated])

    def post(self, request):

        first_name = str(request.data['first_name'])
        last_name = str(request.data['last_name'])
        user = request.user
        user.first_name = first_name
        user.last_name = last_name
        user.save()
        serialized_user = UserSerializer(user).data
        data = {'status': 'success', 'user': serialized_user}
        return Response(data, status=status.HTTP_200_OK)


class SetProfileView(APIView):

    queryset = User.objects.all()
    serializer_class = UserSerializer
    permission_classes = ([IsAuthenticated])

    def post(self, request):

        profile_type = str(request.data['profile_type'])
        user = request.user
        try:
            user_profile = Profile.objects.get_or_create(user=user)[0]
        except Exception:
            return Response({'status': 'error', 'eror': 'User not found'}, status=status.HTTP_400_BAD_REQUEST)

        if profile_type == 'admin':
            user_profile.is_admin = True
            user_profile.is_teacher = False
            user_profile.is_student = False
            print(user)
            Administrator.objects.get_or_create(user=user)
        elif profile_type == 'teacher':
            user_profile.is_teacher = True
            user_profile.is_admin = False
            user_profile.is_student = False
        elif profile_type == 'student':
            user_profile.is_admin = False
            user_profile.is_teacher = False
            user_profile.is_student = True
            Student.objects.get_or_create(user=user)
        response = {}
        user_profile.save()
        serialized_user = UserSerializer(user, many=False).data
        response['data'] = serialized_user
        response['data'].update(ProfileSerializer(
            user_profile, many=False).data)
        response['status'] = 'success'
        return Response(response, status=status.HTTP_200_OK)


class EditUserView(APIView):
    permission_classes = ([IsAuthenticated])
    queryset = User.objects.all()
    serializer_class = UserSerializer

    def put(self, request):
        try:
            first_name = str(request.data['first_name'])
            last_name = str(request.data['last_name'])
            user = request.user
            user.first_name = first_name
            user.last_name = last_name
            user.phone_number =  str(request.data['phone_number'])
            user.save()
            return Response({'user': getUserData(request), 'status': 'success'}, status=status.HTTP_202_ACCEPTED)
        except Exception as e:
            return Response({'status': 'error', 'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)


class UpdateOnboardStepTaken(APIView):
    permission_classes = ([IsAuthenticated])
    queryset = User.objects.all()
    serializer_class = UserSerializer

    def put(self, request):
        try:
            step_taken = str(request.data['step_taken'])
            user = request.user
            user.onboard_step_taken = step_taken
            user.has_taken_onboard_next_step = True
            user.save()
            return Response({'user': getUserData(request), 'status': 'success'}, status=status.HTTP_202_ACCEPTED)
        except Exception as e:
            return Response({'status': 'error', 'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)


class UploadAvatarView(APIView):
    permission_classes = ([IsAuthenticated])
    queryset = User.objects.all()
    serializer_class = ProfileSerializer

    def put(self, request):
        try:

            request.user.avatar = request.FILES['avatar']
            request.user.save()
            return Response({'user': getUserData(request), 'status': 'success'}, status=status.HTTP_202_ACCEPTED)
        except Exception as e:
            return Response({'status': 'error', 'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)


class Signup(APIView):

    queryset = User.objects.all()
    serializer_class = UserSerializer
    permission_classes = (AllowAny,)
    authentication_classes = ()

    def post(self, request):
        try:
            user = User.objects.get(
                email=str(request.data['email']).lower().strip(), is_deleted=False)
            return Response({'status': 'error', 'error': 'User with email already exist'}, status=status.HTTP_400_BAD_REQUEST)
        except ObjectDoesNotExist:
            pass
        serializer = UserSerializer(data=request.data)
        if serializer.is_valid():
            user = serializer.save()
            while True:
                username = f'{user.first_name+user.last_name}{round(random()*9999)}'.lower(
                )
                try:
                    user = User.objects.get(username=username)
                except ObjectDoesNotExist:
                    user.username = username
                    user.save()
                    break
            user.email = str(user.email).lower().strip()
            user.save()
            serialized_data = UserSerializer(user)
            send_verification_email(user)
            data = {'status': 'success', 'data': serialized_data.data}
            return Response(data, status=status.HTTP_202_ACCEPTED)
        else:
            print(serializer.errors)
            return Response({'status': 'error', 'error': str(serializer.error_messages)}, status=status.HTTP_400_BAD_REQUEST)


class DeleteAccount(APIView):
    permission_classes = ([IsAuthenticated])

    def post(self, request):
        user = request.user
        user.delete()
        return Response({"status": "success"}, status=status.HTTP_200_OK)


def get_tokens_for_user(user):
    refresh = RefreshToken.for_user(user)

    return {
        'refresh': str(refresh),
        'access': str(refresh.access_token),
    }


@api_view(["POST"])
@permission_classes([AllowAny])
@psa()
def VerifySocialLogin(request, backend):
    access_token = request.data.get("access_token")
    id_token = request.data.get("id_token")

    if access_token:
        token = access_token
        social_user = request.backend.do_auth(token)

        if not social_user:
            return Response(
                {"status": "failed", "error": "Invalid social token"},
                status=status.HTTP_400_BAD_REQUEST,
            )
        
        # THIS is the Django user
        user = User.objects.get(email=social_user.email)


    elif id_token:
        print(id_token)
        idinfo = verify_google_id_token(id_token)
        if not idinfo:
            return Response(
                {"status": "failed", "error": "Invalid ID token"},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        # print(idinfo)
        email = idinfo.get("email")
        first_name = idinfo.get("given_name", "")
        last_name = idinfo.get("family_name", "")

        user, _ = User.objects.get_or_create(
            email=email,
            defaults={
                "signup_source":'google',
                "username": str(email).split('@')[0],
                "first_name": first_name,
                "last_name":last_name
            },
        )
        print(user)

    else:
        return Response(
            {"status": "failed", "error": "No token provided"},
            status=status.HTTP_400_BAD_REQUEST,
        )

    try:
        # Explicitly activate
        if not user.is_active:
            user.is_active = True
            user.save(update_fields=["is_active"])
    
        # ✅ SESSION AUTH (NO authenticate())
        login(
            request,
            user,
            backend="django.contrib.auth.backends.ModelBackend",
        )

        # ✅ JWT TOKENS
        tokens = get_tokens_for_user(user)

        response = Response(
            {
                "status": "success",
                "tokens": {
                    "access_token": str(tokens["access"]),
                    "refresh_token": str(tokens["refresh"]),
                },
                "user": UserSerializer(user).data,
            },
            status=status.HTTP_200_OK,
        )

        # Optional: cookie-based JWT
        response.set_cookie(
            "access_token",
            str(tokens["access"]),
            httponly=True,
            secure=True,
            samesite="None",
            path="/",
        )

        response.set_cookie(
            "refresh_token",
            str(tokens["refresh"]),
            httponly=True,
            secure=True,
            samesite="None",
            path="/",
        )

        return response
    
    except Exception as e:
        return Response(
            {"status": "failed", "error": str(e)},
            status=status.HTTP_400_BAD_REQUEST,
        )
