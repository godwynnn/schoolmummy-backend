import datetime
import secrets
import string
from django.db import IntegrityError, models
from django.contrib.auth.models import AbstractUser, PermissionsMixin,BaseUserManager
# Create your models here.
from django.utils.translation import gettext_lazy as _
from pytz import utc
from apps.utils.files import upload_user_avatar
from apps.utils.uuid_generator import generate_custom_id


GENDER_CHOICES = (
    ("male", "male"),
    ("female", "female"),

)

STATUSES = (
    ("student", "Student"),
    ("instructor", "Instructor"),
    ("teacher", "Teacher"),
    ("admin", "Admin"),
    ("director", "Director"),
    ("admin", "Admin"),
    ("head_teacher", "Head teacher"),
    ("owner", "Owner"),
)




class MyUserManager(BaseUserManager):
    def create_user(self, email, username='',first_name='ME',last_name='You', password=None):
        """
        Creates and saves a User with the given email, date of
        birth and password.
        """
        if not email:
            raise ValueError("Users must have an email address")

        user = self.model(
            email=self.normalize_email(email),username=username,first_name=first_name,last_name=last_name,
            # date_of_birth=date_of_birth,
        )
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self,email,password):
        user = self.create_user(email=email,password=password)
        user.is_admin = True
        user.is_staff = True
        user.is_superuser = True
        user.is_active = True
        user.save(using=self._db)
        return user

def generate_public_id():
    """Generate a random alphanumeric ID of specified length."""
    characters = string.digits
    return ''.join(secrets.choice(characters) for _ in range(10))


class User(AbstractUser, PermissionsMixin):
    id = models.CharField(
        primary_key=True,
        max_length=50,
        default=generate_custom_id,
        editable=False,
    )
    public_id =  models.CharField(
        max_length=50,
        default= '',
        blank=True,
    )
    avatar = models.ImageField(upload_to=upload_user_avatar, blank=True, null=True)
    # address = models.TextField(max_length=500,blank=True,default='')
    first_name = models.CharField(max_length=200,default='',blank=False,)    
    last_name = models.CharField(max_length=200,default='',blank=False)
    phone_number = models.CharField(max_length=200,default='',blank=True)
    email = models.EmailField(default='',unique=True)
    password = models.CharField(_("password"), max_length=128,blank=True)
    username = models.CharField(max_length=200,default='',blank=True)
    gender = models.CharField(max_length=200,default='',blank=True)
    date_of_birth = models.DateField(default=None,null=True)
    date_time_added = models.DateTimeField(auto_now=True,null=True,)
    free_trial_end_date = models.DateField(default=None,null=True,)
    signup_source = models.CharField(default = '', blank=True, max_length=20)
    hear_about_us = models.CharField(default = '', blank=True, max_length=20)
    is_active = models.BooleanField(_("active"),
        default=False,
        help_text=_(
            "Designates whether this user should be treated as active. "
            "Unselect this instead of deleting accounts."
        ),)
    is_deleted = models.BooleanField(default=False)
    has_taken_onboard_next_step = models.BooleanField(default=False)
    onboard_step_taken = models.CharField(max_length=200,default='',blank=False)
    has_selected_plan = models.BooleanField(default=False)
    plan_selected = models.CharField(max_length=200,default='',blank=False)
    emails_received = models.JSONField(default=list)

    objects = MyUserManager()
    
    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = []
    
    def __str__(self):
        return self.email
    

    def save(self, *args, **kwargs):
        if self.public_id:
            return super().save(*args, **kwargs)

        for _ in range(5):
            self.public_id = generate_public_id()
            try:
                return super().save(*args, **kwargs)
            except IntegrityError:
                self.public_id = None

        raise RuntimeError("Failed to generate unique public_id")
        

class DeletedUser(models.Model):
    id = models.CharField(
        primary_key=True,
        max_length=50,
        default=generate_custom_id,
        editable=False,
    )
    
    first_name = models.CharField(max_length=200,default='',blank=False,)    
    last_name = models.CharField(max_length=200,default='',blank=False)
    phone_number = models.CharField(max_length=200,default='',blank=True)
    email = models.EmailField(default='',blank=True)
    gender = models.CharField(max_length=200,default='',blank=True)
    date_of_birth = models.DateField(default=None,null=True)
    profile_type = models.CharField(default='',max_length=200,blank=True)
    date_time_added = models.DateTimeField(auto_now=True,null= True, )
    def __str__(self):
        return self.email
    

class VerificationCode(models.Model):
    id = models.CharField(
        primary_key=True,
        max_length=50,
        default=generate_custom_id,
        editable=False,
    )
    
    user=models.ForeignKey(User,on_delete=models.CASCADE,default='')
    code = models.TextField(default='',max_length=5000)


class PasswordResetCode(models.Model):
    id = models.CharField(
        primary_key=True,
        max_length=50,
        default=generate_custom_id,
        editable=False,
    )
    
    user=models.ForeignKey(User,on_delete=models.CASCADE,default='')
    code = models.TextField(default='',max_length=5000)



class Security(models.Model):
    id = models.CharField(
        primary_key=True,
        max_length=50,
        default=generate_custom_id,
        editable=False,
    )
    user = models.OneToOneField(User,on_delete=models.CASCADE,null=True,blank=True,default=None)

    secret_question = models.CharField(max_length=225,blank=True,default='')
    secret_answer = models.CharField(max_length=225,blank=True,default='')
    previous_email = models.CharField(max_length=225,blank=True,default='')
    last_token = models.CharField(max_length=225,blank=True,default='')
    profile_updated = models.BooleanField(default=False,blank=True)
    suspension_count = models.IntegerField(default=0,blank=True)
    briefly_suspended = models.BooleanField(default=False,blank=True)
    time_suspended = models.DateTimeField(null=True, blank=True)
    time_suspended_timestamp = models.IntegerField(default=0,blank=True)
    locked = models.BooleanField(default=False)
    phone_number = models.CharField(max_length=45, blank=True, default ='')
    email_confirmed = models.BooleanField(default=False)
    two_factor_auth_enabled = models.BooleanField(default=False)
    email_change_request = models.BooleanField(default=False)
    pending_email = models.EmailField(default='',blank=True)
    login_attempt_count = models.IntegerField(default=0)
    class Meta:
        db_table = 'security'


    def save(self,*args, **kwargs):

        if self.suspension_count>2:
            self.briefly_suspended = True
            self.time_suspended =  datetime.datetime.now(utc)
            self.time_suspended_timestamp = datetime.datetime.now(utc).timestamp()
        secret_question=''
        for char in self.secret_question:
            if char ==  '?':
                continue
            else:
                secret_question = secret_question +char
        self.secret_question = secret_question+'?'
        super(Security,self).save()

class Picture(models.Model):
    id = models.CharField(
        primary_key=True,
        max_length=50,
        default=generate_custom_id,
        editable=False,
    )
    
    user=models.OneToOneField(User,on_delete=models.CASCADE)
    image=models.ImageField(null=True,blank=True)

    def __str__(self):
        return f"{self.user.first_name}: PROFILE"

    class Meta:
        db_table='pictures'



class Profile(models.Model):
    id = models.CharField(
        primary_key=True,
        max_length=50,
        default=generate_custom_id,
        editable=False,
    )
    
    user = models.OneToOneField(User,on_delete=models.CASCADE,null=True,blank=True,default=None)
    avatar = models.ImageField(upload_to=upload_user_avatar, blank=True, null=True)
    address = models.TextField(max_length=500,blank=True,default='')
    gender = models.CharField(choices=GENDER_CHOICES,
                              max_length=10, blank=True, null=True)
    phone_number = models.CharField(
        max_length=45, unique=True, blank=True, null=True) 
    is_partner = models.BooleanField(default=False)
    is_student = models.BooleanField(default=False)
    is_teacher = models.BooleanField(default=False)
    is_director = models.BooleanField(default=False)
    is_admin = models.BooleanField(default=False)
    is_director = models.BooleanField(default=False)
    is_head_teacher= models.BooleanField(default=False)
    status = models.CharField(max_length=50,default='',blank=True,choices=STATUSES)
    is_school = models.BooleanField(default=False)
    is_deleted = models.BooleanField(default=False)

    def __str__(self):
        return str(self.user.email)


    def get_full_name(self):
        return f"{self.user.first_name} {self.user.last_name}"
    
    def get_status(self):
        status = []
        if self.is_admin:
            status.append('admin')
        if self.is_student:
            status.append('student')
        if self.is_director:
            status.append('director')
        if self.is_ceo:
            status.append('owner')
        if self.is_teacher:
            status.append('teacher')
        if self.is_head_teacher:
            status.append('head_teacher')
        return status
    
    def get_campus(self):
        return self.campus
    

    def save(self,*args,**kwargs):
        if self.status == 'teacher':
            self.is_teacher =True
            self.is_admin = False
            self.is_director = False
            self.is_head_teacher = False
            self.is_owner = False
        if self.status == 'director':
            self.is_teacher = True
            self.is_director = True
            self.is_head_teacher = True
            self.is_owner = False
            self.is_admin = False
        if self.status == 'head_teacher':
            self.is_teacher = True
            self.is_director = False
            self.is_head_teacher = True
        if self.status == 'admin':
            self.is_admin = True
            self.is_director = False
            self.is_head_teacher = False
            self.is_teacher = False
        if self.status == 'owner':
            self.is_teacher = True
            self.is_director = True
            self.is_head_teacher = True
            self.is_owner = True
            self.is_admin = True
        if self.status == 'student':
            self.is_teacher = False
            self.is_director = False
            self.is_head_teacher = False
            self.is_owner = False
            self.is_admin = False
            self.is_student = True  
        super(Profile,self).save(*args,**kwargs)



    # def delete(self):
    #     self.is_deleted = True
    #     super(Profile,self).save()



class Address(models.Model):
    id = models.CharField(
        primary_key=True,
        max_length=50,
        default=generate_custom_id,
        editable=False,
    )
    user=models.OneToOneField(User,on_delete=models.CASCADE,null=True,blank=True,related_name='user_address')

    country=models.CharField(max_length=500,null=True,blank=True)
    state=models.CharField(max_length=500,null=True,blank=True)
    city=models.CharField(max_length=500,null=True,blank=True)
    postal_code=models.CharField(max_length=500,null=True,blank=True)
    description=models.CharField(max_length=1000,null=True,blank=True)
    created_at = models.DateTimeField(auto_now_add=True)