from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.decorators import action
from rest_framework.permissions import IsAdminUser # শুধুমাত্র সুপারইউজার এটি দেখতে পাবেন

from rest_framework import filters
from rest_framework.generics import ListAPIView

from django.shortcuts import get_object_or_404
from rest_framework import status, viewsets, permissions
from rest_framework_simplejwt.views import TokenObtainPairView
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer
from rest_framework import status
from django.db import transaction
from django.db.models import Avg


from users.models import( 
    User, Teacher, Student,
    TuitionPost, Tuition, Notice
)
from users.serializers import( 
    TeacherSerializer, StudentSerializer, RegisterSerializer,
    TuitionPostSerializer, NewJobPost, NewJobPostSerializer, TuitionSerializer,
    NoticeSerializer, NewJobPostSerializer,TeacherShortlistSerializer,
    OnlineTeacherSerializer, StudentListSerializer
)

from core.response import success_response, error_response

# --- Registration View ---
class RegisterView(APIView):
    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        if serializer.is_valid():
            user = serializer.save()
            return success_response("Registration successful", {"id": user.id, "email": user.email}, status.HTTP_201_CREATED)
        return error_response("Registration failed", serializer.errors)

# --- Teacher CRUD View ---


class TeacherProfileView(APIView):
    def get(self, request, pk=None):
        if pk:
            try:
                # নির্দিষ্ট টিচারের ক্ষেত্রে আমরা শুধু active এবং blocked চেক করছি
                teacher = Teacher.objects.get(pk=pk, active=True, blocked=False)
                serializer = TeacherSerializer(teacher)
                return success_response("Teacher profile fetched", serializer.data)
            except Teacher.DoesNotExist:
                return error_response("Teacher not found", "This teacher is either inactive or doesn't exist.")
        
        # কুয়েরি প্যারামিটার থেকে ফিল্টার ডাটা নেওয়া
        is_online = request.query_params.get('online')
        is_offline = request.query_params.get('offline')

        # বেস কুয়েরিসেট (শুধুমাত্র একটিভ এবং আনব্লকড টিচাররা লিস্টে আসবে)
        teachers = Teacher.objects.filter(active=True, blocked=False)

        # অনলাইন/অফলাইন ফিল্টারিং
        if is_online is not None:
            teachers = teachers.filter(online=(is_online.lower() == 'true'))
        
        if is_offline is not None:
            teachers = teachers.filter(offline=(is_offline.lower() == 'true'))

        serializer = TeacherSerializer(teachers, many=True)
        
        # স্ট্যান্ডার্ড রেসপন্স ডাটা স্টাকচার
        custom_data = {
            "total_active_count": teachers.count(),
            "online_teacher_count": teachers.filter(online=True).count(),
            "offline_teacher_count": teachers.filter(offline=True).count(),
            "teachers": serializer.data
        }

        return success_response("Teachers list fetched with detailed counts", custom_data)

    def put(self, request, pk):
        try:
            teacher = Teacher.objects.get(pk=pk, active=True, blocked=False)
            serializer = TeacherSerializer(teacher, data=request.data, partial=True)
            if serializer.is_valid():
                serializer.save()
                return success_response("Profile updated successfully", serializer.data)
            return error_response("Update failed", serializer.errors)
        except Teacher.DoesNotExist:
            return error_response(
                "Update restricted", 
                "Your profile is not active or has been blocked."
            )

    def delete(self, request, pk):
        try:
            teacher = Teacher.objects.get(pk=pk)
            teacher.user.delete() 
            return success_response("Account deleted successfully", None)
        except Teacher.DoesNotExist:
            return error_response("Teacher not found", "Invalid ID")

# --- Student CRUD View ---

class StudentProfileView(APIView):
    def get(self, request, pk=None):
        if pk:
            try:
                student = Student.objects.get(pk=pk)
                serializer = StudentSerializer(student)
                return success_response("Student profile fetched", serializer.data)
            except Student.DoesNotExist:
                return error_response("Student not found", "Invalid ID")
        
        # ফিল্টারিং লজিক (Query Params থেকে ডাটা নেওয়া)
        is_online = request.query_params.get('online')
        is_offline = request.query_params.get('offline')

        students = Student.objects.all()

        # কন্ডিশনাল ফিল্টারিং
        if is_online is not None:
            # query param 'true' হলে True, নতুবা False হিসেবে ট্রিট করবে
            students = students.filter(online=(is_online.lower() == 'true'))
        
        if is_offline is not None:
            students = students.filter(offline=(is_offline.lower() == 'true'))

        serializer = StudentSerializer(students, many=True)
        
        # রেসপন্স ডাটা ফরম্যাট
        custom_data = {
            "total_count": students.count(),
            "online_count": students.filter(online=True).count(),
            "offline_count": students.filter(offline=True).count(),
            "students": serializer.data
        }

        return success_response("Students list fetched with counts", custom_data)

    def put(self, request, pk):
        try:
            student = Student.objects.get(pk=pk)
            # partial=True রাখা হয়েছে যাতে শুধু পাঠানো ফিল্ডগুলোই আপডেট হয়
            serializer = StudentSerializer(student, data=request.data, partial=True)
            if serializer.is_valid():
                serializer.save()
                return success_response("Profile updated successfully", serializer.data)
            return error_response("Update failed", serializer.errors)
        except Student.DoesNotExist:
            return error_response("Student not found", "Invalid ID")

    def delete(self, request, pk):
        try:
            student = Student.objects.get(pk=pk)
            # স্টুডেন্টের সাথে রিলেটেড ইউজারকেও ডিলিট করে দেওয়া হচ্ছে
            student.user.delete() 
            return success_response("Account deleted successfully", None)
        except Student.DoesNotExist:
            return error_response("Student not found", "Invalid ID")

# কাস্টম সিরিয়ালাইজার যাতে রেসপন্সে ইউজারের রোলও পাঠানো যায়
class MyTokenObtainPairSerializer(TokenObtainPairSerializer):
    def validate(self, attrs):
        data = super().validate(attrs)
        # টোকেনের সাথে ইউজারের তথ্য যোগ করা
        data['user'] = {
            'email': self.user.email,
            'role': self.user.role,
            'id': self.user.id
        }
        return data
    

class LoginView(TokenObtainPairView):
    serializer_class = MyTokenObtainPairSerializer

    def post(self, request, *args, **kwargs):
        email = request.data.get("email")
        password = request.data.get("password")

        # ১. প্রথমেই চেক করি এই ইমেইলে কোনো ইউজার আছে কি না
        try:
            user = User.objects.get(email=email)
        except User.DoesNotExist:
            return error_response("Login failed", "No active account found with the given credentials", status_code=401)

        # ২. পাসওয়ার্ড চেক করি
        if not user.check_password(password):
            return error_response("Login failed", "No active account found with the given credentials", status_code=401)

        # ৩. যদি টিচার হয়, তবে সে এক্টিভ কি না চেক করি
        if user.role == 'teacher':
    
            if user.teacher_profile.blocked:
                return error_response("Login failed", "Your account has been blocked by the administrator.", status_code=403)

        # ৪. যদি স্টুডেন্ট হয়, তবে সে ব্লকড কি না চেক করি
        if user.role == 'student':
            if user.student_profile.blocked:
                return error_response("Login failed", "Your account has been blocked by the administrator.", status_code=403)

        # ৫. সব ঠিক থাকলে টোকেন জেনারেট করি
        serializer = self.get_serializer(data=request.data)
        try:
            serializer.is_valid(raise_exception=True)
            return success_response("Login successful", serializer.validated_data)
        except Exception as e:
            return error_response("Login failed", str(e), status_code=401)
    

#----------------------------------------Unvalidated Teacher-----------------------

class UnvalidatedTeacherListView(APIView):
    # permission_classes = [permissions.IsAdminUser]

    def get(self, request):
        try:
            teachers = Teacher.objects.filter(is_validated=False, blocked=False)

            serializer = TeacherSerializer(teachers, many=True)

            return success_response(
                "Unvalidated teachers fetched successfully",
                {
                    "count": teachers.count(),
                    "teachers": serializer.data
                }
            )
        except Exception as e:
            return error_response("Error", str(e))
    

class TeacherApproveView(APIView):
    # permission_classes = [IsAdminUser] # শুধুমাত্র সুপারইউজার এটি করতে পারবেন

    def post(self, request, pk):
        try:
            teacher = Teacher.objects.get(pk=pk)
            if teacher.is_validated :
                return success_response("Teacher is already approved", None)
            
            # টিচারকে অ্যাক্টিভ করা
            teacher.is_validated  = True
            teacher.save()
            
            return success_response(f"Teacher {teacher.first_name} has been approved successfully", {
                "id": teacher.id,
                "email": teacher.user.email,
                "is_validated": teacher.is_validated 
            })
        except Teacher.DoesNotExist:
            return error_response("Teacher not found", "Invalid ID", status_code=404)
        

#-------------Tuition Post Views--------------------------------

class TuitionPostCreateView(APIView):
    def post(self, request):
        # লগইন করা ইউজার যদি স্টুডেন্ট হয় তবেই পোস্ট করতে পারবে
        if request.user.role != 'student':
            return error_response("Access Denied", "Only students can create tuition posts", status_code=403)
            
        serializer = TuitionPostSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save(student=request.user.student_profile)
            return success_response("Tuition post created and pending for approval", serializer.data)
        return error_response("Post failed", serializer.errors)
    

class ApplyTuitionView(APIView):
    def post(self, request, post_id):
        # শুধুমাত্র একটিভ টিচাররা অ্যাপ্লাই করতে পারবে
        if request.user.role != 'teacher' or not request.user.teacher_profile.active:
            return error_response("Restricted", "Only active teachers can apply", status_code=403)
            
        try:
            post = TuitionPost.objects.get(id=post_id, status='approved')
            teacher = request.user.teacher_profile
            
            if teacher in post.candidates.all():
                return error_response("Duplicate", "You have already applied to this post")
                
            post.candidates.add(teacher)
            return success_response("Application submitted successfully", None)
            
        except TuitionPost.DoesNotExist:
            return error_response("Not Found", "Post not found or not approved yet", status_code=404)
        

#-----------Admin Approve api------------------ 

class AdminApproveTuitionView(APIView):
    # permission_classes = [IsAdminUser]

    def post(self, request, pk):
        try:
            post = TuitionPost.objects.get(pk=pk)
            post.status = 'approved'
            post.save()
            return success_response(f"Post {pk} has been approved", None)
        except TuitionPost.DoesNotExist:
            return error_response("Not Found", "Invalid Post ID", status_code=404)
        

#---------------Pending Post---------------------------

class PendingTuitionListView(APIView):
    """
    অ্যাডমিন প্যানেলের জন্য সব পেন্ডিং টিউশন পোস্ট এবং তাদের মোট সংখ্যা দেখার এপিআই।
    """
    # permission_classes = [IsAdminUser] 

    def get(self, request):
        try:
            # শুধুমাত্র pending স্ট্যাটাস ফিল্টার করা
            pending_posts = TuitionPost.objects.filter(status='pending').order_by('-created_at')
            
            total_pending = pending_posts.count()
            serializer = TuitionPostSerializer(pending_posts, many=True)

            # কাউন্টসহ ডাটা অবজেক্ট তৈরি
            custom_data = {
                "total_pending_count": total_pending,
                "pending_posts": serializer.data
            }

            if total_pending > 0:
                return success_response("Pending tuition posts fetched successfully", custom_data)
            
            return success_response("No pending tuition posts found", custom_data)

        except Exception as e:
            return error_response("Error", str(e))



#------------------------Approved Tuition List----------------------------------

class ApprovedTuitionListView(APIView):
    """
    সব অ্যাপ্রুভড (Approved) টিউশন পোস্ট এবং তাদের মোট সংখ্যা দেখার এপিআই।
    """
    # permission_classes = [IsAdminUser] 

    def get(self, request):
        try:
            # শুধুমাত্র approved স্ট্যাটাস ফিল্টার করা
            approved_posts = TuitionPost.objects.filter(status='approved').order_by('-created_at')
            
            total_approved = approved_posts.count()
            serializer = TuitionPostSerializer(approved_posts, many=True)

            # স্ট্যান্ডার্ড ডাটা ফরম্যাট
            custom_data = {
                "total_approved_count": total_approved,
                "approved_posts": serializer.data
            }

            if total_approved > 0:
                return success_response("Approved tuition posts fetched successfully", custom_data)
            
            return success_response("No approved tuition posts found", custom_data)

        except Exception as e:
            return error_response("Error", str(e))
    

#------------------------Remove Candidate from tuition post------------------

class RemoveCandidateView(APIView):
    # permission_classes = [IsAdminUser] # শুধুমাত্র অ্যাডমিন এটি করতে পারবেন

    def post(self, request, post_id, teacher_id):
        try:
            # ১. প্রথমে টিউশন পোস্টটি খুঁজে বের করা
            tuition_post = TuitionPost.objects.get(id=post_id)
            
            # ২. ওই টিচারকে খুঁজে বের করা যাকে রিমুভ করতে হবে
            teacher_to_remove = Teacher.objects.get(id=teacher_id)
            
            # ৩. ক্যান্ডিডেট লিস্টে টিচারটি আছে কি না চেক করা
            if teacher_to_remove in tuition_post.candidates.all():
                tuition_post.candidates.remove(teacher_to_remove) # রিমুভ লজিক
                return success_response(
                    f"Teacher {teacher_to_remove.first_name} removed from candidates.", 
                    None
                )
            else:
                return error_response("Not Found", "Teacher is not in the candidate list for this post.")

        except TuitionPost.DoesNotExist:
            return error_response("Not Found", "Tuition post not found.")
        except Teacher.DoesNotExist:
            return error_response("Not Found", "Teacher not found.")
        

#-------------------------Job Apply views---------------------------------


# অ্যাডমিন এই ভিউ ব্যবহার করে জব তৈরি করবেন এবং সব লিস্ট দেখবেন
class AdminJobPostView(APIView):
    # permission_classes = [IsAdminUser]

    def post(self, request):
        serializer = NewJobPostSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save(admin=request.user)
            return success_response("Job post created successfully", serializer.data, status.HTTP_201_CREATED)
        return error_response("Failed to create job", serializer.errors)

    def get(self, request):
        jobs = NewJobPost.objects.all().order_by('-created_at')
        serializer = NewJobPostSerializer(jobs, many=True)
        return success_response("Job posts fetched successfully", serializer.data)
    
#------------------get admin job post-----------------


class GetAdminJobPostView(APIView):
    """
    অ্যাডমিনদের দ্বারা পোস্ট করা সব জব এবং তাদের মোট সংখ্যা দেখার এপিআই।
    """
    # permission_classes = [IsAuthenticated]

    def get(self, request):
        try:
            # ডাটাবেস থেকে সব জব পোস্ট নিয়ে আসা (লেটেস্টগুলো আগে দেখাবে)
            jobs = NewJobPost.objects.all().order_by('-created_at')
            
            total_jobs = jobs.count()
            serializer = NewJobPostSerializer(jobs, many=True)

            # কাউন্টসহ ডাটা অবজেক্ট তৈরি
            custom_data = {
                "total_job_count": total_jobs,
                "jobs": serializer.data
            }

            return success_response("All job posts fetched successfully", custom_data)

        except Exception as e:
            return error_response("Error", str(e))


# টিচাররা এই ভিউ ব্যবহার করে অ্যাপ্লাই করবেন
class JobApplyView(APIView):
    def post(self, request, pk):
        # রোল চেক: শুধুমাত্র এক্টিভ টিচার অ্যাপ্লাই করতে পারবে
        if request.user.role != 'teacher' or not request.user.teacher_profile.active:
            return error_response("Restricted", "Only active teachers can apply.", status_code=403)

        try:
            job = NewJobPost.objects.get(pk=pk, is_active=True)
            teacher = request.user.teacher_profile

            if teacher in job.candidates.all():
                return error_response("Already Applied", "You have already applied for this job.")

            job.candidates.add(teacher)
            return success_response("Applied successfully to the job post", None)
            
        except NewJobPost.DoesNotExist:
            return error_response("Not Found", "Job post not found or inactive.", status_code=404)   


# ১. টিউশন লিস্ট দেখা (Role Based)
class TuitionListView(APIView):
    """
    ইউজার রোল অনুযায়ী টিউটোরিয়াল রেকর্ড এবং তাদের মোট সংখ্যা দেখার এপিআই।
    """
    def get(self, request):
        try:
            user = request.user
            
            # ইউজার রোল অনুযায়ী ডাটা ফিল্টার
            if user.role == 'teacher':
                tuitions = Tuition.objects.filter(teacher=user.teacher_profile)
                message = "Your teaching records fetched"
            elif user.role == 'student':
                tuitions = Tuition.objects.filter(student=user.student_profile)
                message = "Your tuition records fetched"
            else:
                # অ্যাডমিন সব টিউটোরিয়াল দেখবে
                tuitions = Tuition.objects.all()
                message = "All tuition records fetched for Admin"

            # সর্বশেষ রেকর্ডগুলো আগে দেখানোর জন্য (Optional but recommended)
            tuitions = tuitions.order_by('-created_at')
            
            total_count = tuitions.count()
            serializer = TuitionSerializer(tuitions, many=True)

            # স্ট্যান্ডার্ড ডাটা ফরম্যাট
            custom_data = {
                "total_tuition_count": total_count,
                "tuitions": serializer.data
            }

            return success_response(message, custom_data)

        except Exception as e:
            return error_response("Error", str(e))
        


# ২. রিপোর্ট, ফিডব্যাক বা কমিশন আপডেট করা
class TuitionDetailUpdateView(APIView):
    def put(self, request, pk):
        try:
            tuition = Tuition.objects.get(pk=pk)
            serializer = TuitionSerializer(tuition, data=request.data, partial=True)
            if serializer.is_valid():
                serializer.save()
                return success_response("Tuition updated successfully", serializer.data)
            return error_response("Update failed", serializer.errors)
        except Tuition.DoesNotExist:
            return error_response("Not found", "Tuition record not found", status_code=404)

# ৩. সিলেকশন ফাইনাল করা এবং অটোমেটিক টিউশন রেকর্ড তৈরি করা
class FinalizeTuitionView(APIView):
    def post(self, request, post_id, teacher_id):
        try:
            with transaction.atomic():
                post = TuitionPost.objects.get(id=post_id)
                teacher = Teacher.objects.get(id=teacher_id)

                if teacher not in post.candidates.all():
                    return error_response("Error", "Teacher is not a candidate for this post.")

                # অটোমেটিক রেকর্ড তৈরি
                new_tuition = Tuition.objects.create(
                    teacher=teacher,
                    student=post.student,
                    class_status='selected',
                    commission='pending'
                )

                # অরিজিনাল পোস্ট ক্লোজ করা
                post.status = 'approved' 
                post.save()

                serializer = TuitionSerializer(new_tuition)
                return success_response("Tuition finalized and record created", serializer.data)
        except Exception as e:
            return error_response("Error", str(e))


#---------------------------Create Admin tuition records------------------------

class TuitionRecordCreateByAdminView(APIView):
    # logic: POST request via URL parameters
    def post(self, request, student_id, teacher_id):
        try:
            # ডাটাবেস থেকে স্টুডেন্ট এবং টিচার খুঁজে বের করা
            try:
                student_obj = Student.objects.get(pk=student_id)
                teacher_obj = Teacher.objects.get(pk=teacher_id)
            except (Student.DoesNotExist, Teacher.DoesNotExist):
                return error_response("Not Found", "Student or Teacher ID is invalid.", status_code=404)

            # টিউশন রেকর্ড তৈরি (অটোমেটিক ক্লাস স্ট্যাটাস সিলেক্টেড)
            tuition_record = Tuition.objects.create(
                teacher=teacher_obj,
                student=student_obj,
                class_status='selected',
                commission='pending'
            )

            serializer = TuitionSerializer(tuition_record)
            return success_response(
                f"Tuition finalized for Student ID {student_id} and Teacher ID {teacher_id}", 
                serializer.data, 
                status.HTTP_201_CREATED
            )

        except Exception as e:
            return error_response("Server Error", str(e))
        
#------------------------- get pending Class status-----------------------------------


class AdminPendingTuitionListView(APIView):
    """
    অ্যাডমিন প্যানেলের জন্য সব পেন্ডিং টিউটোরিয়াল রেকর্ড এবং তাদের মোট সংখ্যা দেখার এপিআই।
    """
    # permission_classes = [IsAdminUser] 

    def get(self, request):
        try:
            # class_status 'pending' অনুযায়ী ফিল্টার করা হচ্ছে
            pending_tuitions = Tuition.objects.filter(class_status='pending').order_by('-created_at')
            
            total_pending_count = pending_tuitions.count()
            serializer = TuitionSerializer(pending_tuitions, many=True)

            # কাউন্টসহ স্ট্যান্ডার্ড ডাটা অবজেক্ট তৈরি
            custom_data = {
                "total_pending_count": total_pending_count,
                "pending_tuitions": serializer.data
            }

            if total_pending_count > 0:
                return success_response("Pending tuition records fetched successfully", custom_data)
            
            return success_response("No pending tuition records found", custom_data)

        except Exception as e:
            return error_response("Error", str(e))
    
#------------------------------Class status change-----------------------------------

class ApproveTuitionStatusView(APIView):
    # logic: Change status from pending to selected
    def post(self, request, pk):
        try:
            # নির্দিষ্ট টিউশন রেকর্ডটি খুঁজে বের করা
            tuition = Tuition.objects.get(pk=pk)

            # স্ট্যাটাস চেক করা: শুধুমাত্র পেন্ডিং থাকলেই চেঞ্জ হবে
            if tuition.class_status == 'pending':
                tuition.class_status = 'selected'
                tuition.save()
                
                serializer = TuitionSerializer(tuition)
                return success_response(
                    f"Tuition ID {pk} has been successfully selected.", 
                    serializer.data
                )
            else:
                return error_response(
                    "Action Denied", 
                    f"This tuition is already {tuition.class_status}."
                )

        except Tuition.DoesNotExist:
            return error_response("Not Found", "Tuition record not found.", status_code=404)
        except Exception as e:
            return error_response("Server Error", str(e))
        

#----------------------------Unpaid commissions----------------------------


class AdminPendingCommissionListView(APIView):
    """
    অ্যাডমিন এই এপিআই ব্যবহার করে সেই সব টিউশন দেখবেন যেগুলোর:
    class_status = 'selected' এবং commission = 'pending'
    """
    def get(self, request):
        try:
            # class_status এবং commission দুটির উপর ভিত্তি করে ফিল্টার
            records = Tuition.objects.filter(
                class_status='selected', 
                commission='pending'
            ).order_by('-created_at')
            
            total_pending_commission = records.count()
            serializer = TuitionSerializer(records, many=True)

            # কাউন্টসহ স্ট্যান্ডার্ড ডাটা অবজেক্ট
            custom_data = {
                "total_pending_commission_count": total_pending_commission,
                "records": serializer.data
            }

            if total_pending_commission > 0:
                return success_response("Selected tuitions with pending commission fetched.", custom_data)
            
            return success_response("No matching records found.", custom_data)

        except Exception as e:
            return error_response("Error", str(e))
    

#---------------------Paid Commission--------------------------------------
class CompleteCommissionPaymentView(APIView):
    """
    অ্যাডমিন এই এপিআই ব্যবহার করে কমিশন পেমেন্ট কনফার্ম করবেন।
    commission: pending -> paid
    """
    def post(self, request, pk):
        try:
            tuition = Tuition.objects.get(pk=pk)

            # লজিক: চেক করা যে পেমেন্টটি আগে থেকেই paid কি না
            if tuition.commission == 'pending':
                tuition.commission = 'paid'
                tuition.save()
                
                serializer = TuitionSerializer(tuition)
                return success_response(
                    f"Commission for Tuition ID {pk} has been marked as paid.", 
                    serializer.data
                )
            
            return error_response(
                "Already Paid", 
                "This commission has already been cleared."
            )

        except Tuition.DoesNotExist:
            return error_response("Not Found", "Tuition record not found.", status_code=404)
        except Exception as e:
            return error_response("Server Error", str(e))
        

#-----------------------Notice Model------------------------------

class NoticeViewSet(viewsets.ModelViewSet):
    queryset = Notice.objects.all().order_by('-created_at')
    serializer_class = NoticeSerializer

    # ১. লিস্ট দেখা (GET all)
    def list(self, request, *args, **kwargs):
        queryset = self.get_queryset().filter(is_active=True)
        serializer = self.get_serializer(queryset, many=True)
        return success_response("All notices fetched", serializer.data)

    # ২. নোটিশ তৈরি (POST)
    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        if serializer.is_valid():
            serializer.save(created_by=request.user)
            return success_response("Notice created successfully", serializer.data, status_code=status.HTTP_201_CREATED)
        return error_response("Creation failed", serializer.errors)

    # ৩. একটি নির্দিষ্ট নোটিশ দেখা (GET single)
    def retrieve(self, request, *args, **kwargs):
        instance = self.get_object()
        serializer = self.get_serializer(instance)
        return success_response("Notice detail fetched", serializer.data)

    # ৪. নোটিশ আপডেট (PUT/PATCH)
    def update(self, request, *args, **kwargs):
        partial = kwargs.pop('partial', False)
        instance = self.get_object()
        serializer = self.get_serializer(instance, data=request.data, partial=partial)
        if serializer.is_valid():
            serializer.save()
            return success_response("Notice updated successfully", serializer.data)
        return error_response("Update failed", serializer.errors)

    # ৫. নোটিশ ডিলিট (DELETE)
    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        instance.delete()
        return success_response("Notice deleted successfully", None, status_code=status.HTTP_204_NO_CONTENT)
    



 # আপনার এক্সিসটিং সিরিয়ালাইজার

#-----------------------Total applied--------------------------------------

class TeacherAppliedJobsListView(APIView):
    """
    লগইন করা টিচার যে সব জব পোস্টে অ্যাপ্লাই করেছেন তার লিস্ট এবং টোটাল কাউন্ট।
    """
    def get(self, request):
        try:
            # লগইন করা ইউজারের টিচার প্রোফাইল বের করা
            teacher_profile = request.user.teacher_profile
            
            # ওই টিচার যে সব পোস্টে ক্যান্ডিডেট হিসেবে আছেন
            applied_jobs = NewJobPost.objects.filter(candidates=teacher_profile).order_by('-created_at')
            
            total_count = applied_jobs.count()
            serializer = NewJobPostSerializer(applied_jobs, many=True)

            # আমরা রেসপন্সে ডাটার সাথে টোটাল কাউন্টও পাঠিয়ে দিচ্ছি
            custom_data = {
                "total_applied": total_count,
                "jobs": serializer.data
            }

            return success_response("Applied jobs fetched successfully", custom_data)

        except Exception as e:
            return error_response("Error", str(e))
        
#-------------------- Make a short list--------------------------


class TeacherShortlistUpdateAPIView(APIView):
    def patch(self, request, pk):
        # নির্দিষ্ট টিচারকে খুঁজে বের করা
        teacher = get_object_or_404(Teacher, pk=pk)
        
        # ডাটা আপডেট করা (is_shorted: True)
        serializer = TeacherShortlistSerializer(teacher, data={'is_shorted': True}, partial=True)
        
        if serializer.is_valid():
            serializer.save()
            return Response({
                "message": f"{teacher.first_name} has been shortlisted successfully.",
                "data": serializer.data
            }, status=status.HTTP_200_OK)
        
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    
    
#--------------------Teachers Short Listed -------------------


class TeacherShortlistedListView(APIView):
    """
    লগইন করা টিচারের প্রোফাইলে যদি is_shorted = True থাকে,
    তবে তিনি যে সকল একটিভ জবে অ্যাপ্লাই করেছেন তার লিস্ট দেখাবে।
    """
    def get(self, request):
        try:
            # ১. লগইন করা ইউজারের টিচার প্রোফাইল গেট করা
            teacher_profile = request.user.teacher_profile
            
            # ২. চেক করা টিচার আদৌ শর্টলিস্টেড কি না
            if not teacher_profile.is_shorted:
                return success_response("You are not shortlisted for any jobs yet.", {
                    "total_shortlisted": 0,
                    "shortlisted_jobs": []
                })

            # ৩. টিচার শর্টলিস্টেড হলে তার অ্যাপ্লাই করা একটিভ জবগুলো ফিল্টার করা
            # 'candidates' ফিল্ডে টিচার আছেন এবং জবটি 'is_active'
            shortlisted_jobs = NewJobPost.objects.filter(
                candidates=teacher_profile, 
                is_active=True
            ).distinct()

            serializer = NewJobPostSerializer(shortlisted_jobs, many=True)
            
            custom_data = {
                "total_shortlisted": shortlisted_jobs.count(),
                "shortlisted_jobs": serializer.data
            }

            return success_response("Shortlisted jobs fetched successfully", custom_data)

        except Exception as e:
            # প্রোফাইল না থাকলে বা অন্য কোনো এরর হলে
            return error_response("Error", str(e))
        

#------------------------Total running tuitions----------------------------------------------


class TeacherRunningTuitionCountView(APIView):
    """
    লগইন করা টিচারের বর্তমানে কয়টি টিউশন চালু (Running) আছে তার সংখ্যা।
    """
    def get(self, request):
        try:
            teacher_profile = request.user.teacher_profile
            
            # আপনার মডেলে যদি স্ট্যাটাস 'started' বা অন্য কিছু থাকে সেটি এখানে দিন
            # আমি এখানে 'selected' এর পরের ধাপ হিসেবে 'started' ধরে নিচ্ছি
            running_count = Tuition.objects.filter(
                teacher=teacher_profile, 
                class_status='selected' # আপনার প্রোজেক্ট অনুযায়ী স্ট্যাটাসটি মিলিয়ে নিন
            ).count()
            
            data = {
                "total_running": running_count
            }

            return success_response("Running tuition count fetched", data)

        except Exception as e:
            return error_response("Error", str(e))
        

#---------------------------Total Cancelled Tuition ----------------------------------------



class TeacherCancelledTuitionCountView(APIView):
    """
    লগইন করা টিচারের যে সব টিউশন স্ট্যাটাস 'cancelled' হিসেবে আছে তার সংখ্যা।
    """
    def get(self, request):
        try:
            # লগইন করা ইউজারের টিচার প্রোফাইল নিশ্চিত করা
            teacher_profile = request.user.teacher_profile
            
            # সরাসরি 'cancelled' স্ট্যাটাস দিয়ে ফিল্টার
            cancelled_count = Tuition.objects.filter(
                teacher=teacher_profile, 
                class_status='cancelled'
            ).count()
            
            data = {
                "total_cancelled": cancelled_count
            }

            return success_response("Total cancelled tuition count fetched", data)

        except Exception as e:
            # প্রোফাইল না থাকলে বা অন্য এরর হলে
            return error_response("Error", str(e))
        

#----------------------- Teacher reviews api---------------------------



class TeacherReviewListView(APIView):
    """
    লগইন করা টিচারের সব রিভিউ এবং এভারেজ রেটিং দেখার এপিআই।
    """
    def get(self, request):
        try:
            teacher_profile = request.user.teacher_profile
            
            # শুধুমাত্র সেই রেকর্ডগুলো নিব যেগুলোতে rating দেওয়া হয়েছে (null নয়)
            reviews = Tuition.objects.filter(
                teacher=teacher_profile, 
                rating__isnull=False
            ).order_by('-created_at')
            
            # এভারেজ রেটিং ক্যালকুলেট করা
            average_rating = reviews.aggregate(Avg('rating'))['rating__avg'] or 0
            
            serializer = TuitionSerializer(reviews, many=True)

            data = {
                "average_rating": round(average_rating, 1),
                "total_reviews": reviews.count(),
                "reviews": serializer.data
            }

            return success_response("Teacher reviews fetched successfully", data)

        except Exception as e:
            return error_response("Error", str(e))


#---------------------Create a short list-----------------------------


class ShortlistManagerViewSet(viewsets.ViewSet):
    """
    শর্টলিস্ট ম্যানেজমেন্ট (Post Type ছাড়া)। 
    সিস্টেম অটোমেটিক আইডি অনুযায়ী জব পোস্ট খুঁজে নিবে।
    """

    def get_post(self, post_id):
        # প্রথমে Admin Job পোস্টে খোঁজা হবে
        post = NewJobPost.objects.filter(id=post_id).first()
        if post:
            return post
        
        # না পেলে Student Tuition পোস্টে খোঁজা হবে
        post = TuitionPost.objects.filter(id=post_id).first()
        if post:
            return post
        
        return None

    # ১. নির্দিষ্ট জবের শর্টলিস্টেড টিচারদের দেখা (READ)
    def list(self, request):
        post_id = request.query_params.get('post_id')
        post = self.get_post(post_id)

        if not post:
            return error_response("Error", "No job post found with this ID")

        shortlisted = post.shortlisted_candidates.all()
        serializer = TeacherSerializer(shortlisted, many=True)
        
        data = {
            "count": shortlisted.count(),
            "teachers": serializer.data
        }
        return success_response("Shortlisted teachers fetched", data)

    # ২. শর্টলিস্টে টিচার যোগ করা (CREATE)
    def create(self, request):
        post_id = request.data.get('post_id')
        teacher_id = request.data.get('teacher_id')

        try:
            teacher = Teacher.objects.get(id=teacher_id)
            post = self.get_post(post_id)

            if not post:
                return error_response("Error", "Job post not found")

            post.shortlisted_candidates.add(teacher)
            return success_response("Teacher added to shortlist", None, status_code=status.HTTP_201_CREATED)
        except Teacher.DoesNotExist:
            return error_response("Error", "Teacher not found")
        except Exception as e:
            return error_response("Failed to add", str(e))

    # ৩. শর্টলিস্ট থেকে টিচার রিমুভ করা (DELETE)
    @action(detail=False, methods=['delete'])
    def remove_teacher(self, request):
        post_id = request.data.get('post_id')
        teacher_id = request.data.get('teacher_id')

        try:
            post = self.get_post(post_id)
            teacher = Teacher.objects.get(id=teacher_id)

            if not post:
                return error_response("Error", "Job post not found")
            
            post.shortlisted_candidates.remove(teacher)
            return success_response("Teacher removed from shortlist", None)
        except Exception as e:
            return error_response("Failed to remove", str(e))
        


#----------------------Is validate change api------------------------------

class ActivateTeacherAPIView(APIView):

    def post(self, request, pk):
        teacher = get_object_or_404(Teacher, pk=pk)

        teacher.is_activated = True
        teacher.save()

        return Response(
            {
                "message": "Teacher activated successfully",
                "id": teacher.id,
                "is_activated": teacher.is_activated
            },
            status=status.HTTP_200_OK
        )



#--------------Online teacher views------------------------

class OnlineTeacherListView(APIView):
    """
    GET API: অনলাইন টিচারদের তালিকা পাওয়ার জন্য।
    এটি যে কেউ (Anonymous User) এক্সেস করতে পারবে।
    """
    # permission_classes = [permissions.AllowAny]

    def get(self, request):
        try:
            # শুধু অনলাইন এবং একটিভ টিচারদের লিস্ট নেওয়া হচ্ছে
            teachers = Teacher.objects.filter(online=True, active=True, blocked=False).order_by('-id')
            
            serializer = OnlineTeacherSerializer(teachers, many=True)
            
            return Response({
                "status": "success",
                "total_teachers": teachers.count(),
                "data": serializer.data
            }, status=status.HTTP_200_OK)
            
        except Exception as e:
            return Response({
                "status": "error",
                "message": str(e)
            }, status=status.HTTP_400_BAD_REQUEST)
        

#---------------------Online Students views------------------------------

class OnlineStudentListView(APIView):
    """
    GET API: যে সকল স্টুডেন্ট অনলাইনে পড়তে চায় তাদের লিস্ট।
    """
    # permission_classes = [permissions.IsAuthenticated] # সাধারণত টিচার বা অ্যাডমিন এটি দেখতে পারেন

    def get(self, request):
        try:
            # ধরে নিচ্ছি আপনার স্টুডেন্ট মডেলে 'online_interested' বা 'online' ফিল্ড আছে
            # এবং স্টুডেন্ট প্রোফাইলটি একটিভ
            students = Student.objects.filter(online=True, active=True, blocked=False).order_by('-id')
            
            serializer = StudentListSerializer(students, many=True)
            
            return Response({
                "status": "success",
                "total_online_students": students.count(),
                "data": serializer.data
            }, status=status.HTTP_200_OK)
            
        except Exception as e:
            return Response({
                "status": "error",
                "message": str(e)
            }, status=status.HTTP_400_BAD_REQUEST)
        

#--------------------All offline Teachers-----------------------------

class OfflineTeacherListView(APIView):
    """
    শুধুমাত্র অফলাইন টিচারদের তালিকা এবং মোট সংখ্যা দেখার এপিআই।
    """
    def get(self, request):
        try:
            # ডাটাবেস থেকে অফলাইন, একটিভ এবং আনব্লকড টিচার ফিল্টার করা
            offline_teachers = Teacher.objects.filter(
                offline=True, 
                blocked=False
            ).order_by('-id')
            
            total_count = offline_teachers.count()
            serializer = TeacherSerializer(offline_teachers, many=True)
            
            # স্ট্যান্ডার্ড রেসপন্স ডাটা
            data = {
                "total_offline_teachers": total_count,
                "teachers": serializer.data
            }
            
            return success_response("Offline teachers list fetched successfully", data)
            
        except Exception as e:
            return error_response("Error fetching offline teachers", str(e))
        
#--------------------------offline Students--------------------------------

class OfflineStudentListView(APIView):
    """
    শুধুমাত্র অফলাইন স্টুডেন্টদের তালিকা এবং মোট সংখ্যা দেখার এপিআই।
    """
    def get(self, request):
        try:
            # ডাটাবেস থেকে অফলাইন এবং একটিভ স্টুডেন্ট ফিল্টার করা
            offline_students = Student.objects.filter(
                offline=True, 
                blocked=False
            ).order_by('-id')
            
            total_count = offline_students.count()
            serializer = StudentSerializer(offline_students, many=True)
            
            # স্ট্যান্ডার্ড রেসপন্স ডাটা
            data = {
                "total_offline_students": total_count,
                "students": serializer.data
            }
            
            return success_response("Offline students list fetched successfully", data)
            
        except Exception as e:
            return error_response("Error fetching offline students", str(e))
        

#---------------------------Teachers Search and fieltering---------------------------------


class TeacherSearchListView(ListAPIView):
    """
    টিচারদের নাম, আইডি, ফোন, ইমেইল (User Model থেকে) এবং লোকেশন দিয়ে সার্চ করার এপিআই।
    """
    queryset = Teacher.objects.filter(active=True, blocked=False)
    serializer_class = TeacherSerializer
    filter_backends = [filters.SearchFilter]
    
    # আপনার মডেলের ফিল্ড নেম অনুযায়ী নিখুঁত সার্চ ফিল্ডস
    search_fields = [
        '=id',                # আইডি হুবহু মিলতে হবে
        'first_name',         # নামের আংশিক মিল
        'last_name',      
        '=phone_number',      # ফোন নম্বর হুবহু মিল (নিরাপত্তার জন্য)
        'user__email',        # যেহেতু ইমেইলটি OneToOne user ফিল্ডের ভেতরে
        'present_address',    # বর্তমান ঠিকানা
        'permanent_address',  # স্থায়ী ঠিকানা
    ]

    def list(self, request, *args, **kwargs):
        try:
            # ফিল্টার করা কুয়েরিসেট জেনারেট করা
            queryset = self.filter_queryset(self.get_queryset())
            total_found = queryset.count()
            
            # ডাটা সিরিয়ালাইজ করা
            serializer = self.get_serializer(queryset, many=True)
            
            data = {
                "total_found": total_found,
                "teachers": serializer.data
            }
            
            return success_response(f"{total_found} teachers matched your search.", data)
            
        except Exception as e:
            # এরর মেসেজটি ডিবাগিং এর জন্য ক্লিয়ার রাখা হয়েছে
            return error_response("Search failed", str(e))