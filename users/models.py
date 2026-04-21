from django.db import models
from django.contrib.auth import get_user_model
from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.core.validators import MinValueValidator, MaxValueValidator

# --- Custom UserManager (এটি ছাড়া সুপারইউজার বানানো যাবে না) ---
class UserManager(BaseUserManager):
    def create_user(self, email, password=None, **extra_fields):
        if not email:
            raise ValueError('The Email field must be set')
        email = self.normalize_email(email)
        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        # সুপারইউজারের জন্য একটি ডিফল্ট রোল দরকার হতে পারে
        extra_fields.setdefault('role', 'teacher') 
        return self.create_user(email, password, **extra_fields)

# --- Custom User Model ---------------------
class User(AbstractUser):
    username = None
    email = models.EmailField(unique=True)
    
    ROLE_CHOICES = (
        ('admin','Admin'),
        ('teacher', 'Teacher'),
        ('student', 'Student'),
    )
    role = models.CharField(max_length=10, choices=ROLE_CHOICES)
    
    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['role']

    objects = UserManager() # এটি অবশ্যই থাকতে হবে

    def __str__(self):
        return self.email

# --- Teacher Model ---------------

class Teacher(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='teacher_profile')
    first_name = models.CharField(max_length=50)
    last_name = models.CharField(max_length=50)
    phone_number = models.CharField(max_length=15)
    blood_group = models.CharField(max_length=5, blank=True, null=True)
    
    # ঠিকানা সংক্রান্ত আপডেট
    present_address = models.TextField(blank=True, null=True)
    permanent_address = models.TextField(blank=True, null=True)
    # address = models.TextField() # এটি আগে থেকেই ছিল
    
    # প্রফেশনাল এবং স্যালারি তথ্য
    professional_bio = models.TextField(blank=True, null=True)
    expected_monthly_salary = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    age = models.CharField(max_length=20, blank=True, null=True)
    gender = models.CharField(max_length=20,blank=True, null= True)
    
    # টিচিং মোড (Online/Offline)
    online = models.BooleanField(default=False)
    offline = models.BooleanField(default=True)
    
    # স্ট্যাটাস এবং ভেরিফিকেশন
    active = models.BooleanField(default=False) 
    blocked = models.BooleanField(default=False)
    is_validated = models.BooleanField(default=False) # (আপনার রিকোয়ারমেন্ট অনুযায়ী)
    is_shorted = models.BooleanField(default=False)
    
    # ইমেজ এবং ফাইল
    image = models.ImageField(upload_to='teachers/images/', blank=True, null=True)
    nid_image = models.ImageField(upload_to='teachers/nid/', blank=True, null=True)
    cv = models.FileField(upload_to='teachers/cv/', blank=True, null=True)
    
    students = models.ManyToManyField('Student', related_name='assigned_teachers', blank=True)

    def __str__(self):
        return f"Teacher: {self.first_name} ({self.user.email})"

# --- Student Model --------------------------------------------------

class Student(models.Model):
    DIVISION_CHOICES = (
        ('science', 'Science'),
        ('arts', 'Arts'),
        ('commerce', 'Commerce'),
    )

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='student_profile')
    first_name = models.CharField(max_length=50)
    last_name = models.CharField(max_length=50)
    student_phone_number = models.CharField(max_length=15)
    student_class = models.CharField(max_length=20)
    division = models.CharField(max_length=15, choices=DIVISION_CHOICES , blank=True, null=True)
    blood_group = models.CharField(max_length=5, blank=True, null=True)
    father_name = models.CharField(max_length=100, blank=True, null=True)
    father_phone_number = models.CharField(max_length=15)
    address = models.TextField()
    
    # টিচিং প্রেফারেন্স (নতুন আপডেট)
    online = models.BooleanField(default=False)
    offline = models.BooleanField(default=True)
    
    # স্ট্যাটাস
    active = models.BooleanField(default=True) 
    blocked = models.BooleanField(default=False)
    
    # ইমেজ
    student_img = models.ImageField(upload_to='students/images/', blank=True, null=True)

    def __str__(self):
        return f"Student: {self.first_name} ({self.user.email})"

#----------Tuition Post model students ------------------------------
class TuitionPost(models.Model):
    STATUS_CHOICES = (
        ('pending', 'Pending'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
    )

    # এক জন স্টুডেন্ট অনেকগুলো পোস্ট করতে পারে (One-to-Many)
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name='tuition_posts')
    
    description = models.TextField()
    
    # অ্যাডমিন অ্যাপ্রুভাল স্ট্যাটাস
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='pending')
    
    # ক্যান্ডিডেট লিস্ট: যারা এই টিউশনে অ্যাপ্লাই করেছে 
    # (ManyToMany ব্যবহার করা ভালো যাতে অনেক টিচার অ্যাপ্লাই করতে পারেন)
    candidates = models.ManyToManyField(Teacher, related_name='applied_tuitions', blank=True)
    shortlisted_candidates = models.ManyToManyField(Teacher, related_name='shortlisted_student_tuitions', blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Post by {self.student.first_name} - {self.status}"
    
#-------------------New tuition Post admin ----------------------- -
class NewJobPost(models.Model):
    # শুধুমাত্র অ্যাডমিন বা স্টাফ মেম্বাররা এই পোস্ট তৈরি করবেন
    admin = models.ForeignKey(User, on_delete=models.CASCADE, limit_choices_to={'is_staff': True})
    description = models.TextField()
    shortlisted_candidates = models.ManyToManyField(Teacher, related_name='shortlisted_new_jobs', blank=True)
    
    # অনেক টিচার অ্যাপ্লাই করতে পারবেন
    candidates = models.ManyToManyField(
        Teacher, 
        related_name='applied_jobs', 
        blank=True
    )
    
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Job Post {self.id} - {self.description[:20]}..."
    
#----------------Tuition record  Model--------------------------------

class Tuition(models.Model):
    STATUS_CHOICES = (
        ('pending', 'Pending'),
        ('selected', 'Selected'),
        ('cancelled', 'Cancelled'),
    )

    COMMISSION_CHOICES = (
        ('pending', 'Pending'),
        ('paid', 'Paid'),
    )

    teacher = models.ForeignKey(Teacher, on_delete=models.CASCADE, related_name='my_tuitions')
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name='enrolled_tuitions')
    
    class_status = models.CharField(max_length=15, choices=STATUS_CHOICES, default='pending')
    commission = models.CharField(max_length=15, choices=COMMISSION_CHOICES, default='pending')
    
    report = models.TextField(blank=True, null=True)
    feedback = models.TextField(blank=True, null=True)
    
    rating = models.PositiveIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(5)], 
        blank=True, 
        null=True
    )
    
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.teacher.first_name} -> {self.student.first_name} | {self.commission}"

#----------------------------------Notice Board----------------------------------------------

User = get_user_model()
class Notice(models.Model):
    title = models.CharField(max_length=255)
    content = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='notices')
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return self.title