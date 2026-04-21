from django.urls import path, include
from rest_framework_simplejwt.views import TokenRefreshView



from users.views import( 
    RegisterView, TeacherProfileView, StudentProfileView,
    LoginView, UnvalidatedTeacherListView,TeacherApproveView,
    TuitionPostCreateView, ApplyTuitionView, AdminApproveTuitionView,
    PendingTuitionListView, RemoveCandidateView, AdminJobPostView, JobApplyView, GetAdminJobPostView,
    TuitionListView, TuitionDetailUpdateView, FinalizeTuitionView, TuitionRecordCreateByAdminView,
    AdminPendingTuitionListView, ApproveTuitionStatusView, AdminPendingCommissionListView, CompleteCommissionPaymentView,
    ApprovedTuitionListView, NoticeViewSet, TeacherAppliedJobsListView, TeacherShortlistedListView,
    TeacherRunningTuitionCountView, TeacherCancelledTuitionCountView, TeacherReviewListView, ShortlistManagerViewSet,
    TeacherShortlistUpdateAPIView, ActivateTeacherAPIView, OnlineTeacherListView, OnlineStudentListView,
    OfflineTeacherListView, OfflineStudentListView, TeacherSearchListView
)

from rest_framework.routers import DefaultRouter

router = DefaultRouter()
router.register(r'notices', NoticeViewSet, basename='notice')
router.register(r'manage-shortlist', ShortlistManagerViewSet, basename='manage-shortlist')


urlpatterns = [
    path('register/', RegisterView.as_view(), name='register'),
    path('login/', LoginView.as_view(), name='login'),
    path('token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),

    # প্রোফাইল ইউআরএলগুলো আগের মতোই থাকবে...
    path('get_all_teachers/', TeacherProfileView.as_view()),

    path('teachers/<int:pk>/', TeacherProfileView.as_view()),

    path('get_all_students/', StudentProfileView.as_view()),

    path('students/<int:pk>/', StudentProfileView.as_view()),

    path('unvalidated-teachers/', UnvalidatedTeacherListView.as_view(), name='inactive-teachers'),

    path('teacher_approve/<int:pk>/', TeacherApproveView.as_view(), name='approve-teacher'),

    path('create-post-for-teachers/', TuitionPostCreateView.as_view()),

    path('tuition/admin/approve/<int:pk>/', AdminApproveTuitionView.as_view()),

    path('tuition/apply/<int:post_id>/', ApplyTuitionView.as_view()),

    path('tuition/pending-posts/', PendingTuitionListView.as_view(), name='pending-tuition-list'),

    path('get_approved_tuition_posts/', ApprovedTuitionListView.as_view(), name='approved-tuition-posts'),

    path('tuition/remove-candidate/<int:post_id>/<int:teacher_id>/', RemoveCandidateView.as_view(), name='remove-candidate'),

    path('admin_create_tuition_post/', AdminJobPostView.as_view(), name='admin-job-list'),

    path('get-admin-job-post/', GetAdminJobPostView.as_view(), name='get-all-job post'),

    path('teacher-apply-admin-job-post/<int:pk>/', JobApplyView.as_view(), name='job-apply'),

    # লিস্ট দেখার জন্য
    path('tuition-records/', TuitionListView.as_view(), name='tuition-list'),

    # আপডেট করার জন্য (Rating/Report/Commission)
    path('update_tuition_records/<int:pk>/', TuitionDetailUpdateView.as_view(), name='tuition-update'),

    # নতুন টিউশন কনফার্ম করার জন্য
    path('tuition/finalize/<int:post_id>/<int:teacher_id>/', FinalizeTuitionView.as_view(), name='finalize-tuition'),

    path('tuition/finalize-admin/<int:student_id>/<int:teacher_id>/', TuitionRecordCreateByAdminView.as_view(), name='finalize-tuition-pk'),

    path('tuition/pending-records/', AdminPendingTuitionListView.as_view(), name='admin-pending-tuitions'),

    path('update-tuition-status/<int:pk>/', ApproveTuitionStatusView.as_view(), name='approve-tuition'),
    # বকেয়া কমিশন ট্র্যাক করার এপিআই

    path('tuition/unpaid-commissions/', AdminPendingCommissionListView.as_view(), name='unpaid-commissions'),
    
    path('tuition/pay-commission/<int:pk>/', CompleteCommissionPaymentView.as_view(), name='pay-commission'),

    path('', include(router.urls)), #[post,get,put,patch]


    path('teacher/my-applied-jobs/', TeacherAppliedJobsListView.as_view(), name='teacher-applied-jobs'),

    path('teachers/shortlist/<int:pk>/', TeacherShortlistUpdateAPIView.as_view(), name='teacher-shortlist'),

    path('teacher/my-shortlisted/', TeacherShortlistedListView.as_view(), name='teacher-shortlisted'),

    path('teacher/running-tuition-count/', TeacherRunningTuitionCountView.as_view(), name='teacher-running-count'),

    path('teacher/cancelled-tuition-count/', TeacherCancelledTuitionCountView.as_view(), name='teacher-cancelled-count'),

    path('teacher/my-reviews/', TeacherReviewListView.as_view(), name='teacher-reviews'),

    path("teacher/<int:pk>/activate/", ActivateTeacherAPIView.as_view()),

    path('teachers/online/', OnlineTeacherListView.as_view(), name='online-teachers-list'),

    path('teachers/offline/', OfflineTeacherListView.as_view(), name='offline-teachers'),

    path('students/online/', OnlineStudentListView.as_view(), name='online-students-list'),

    path('students/offline/', OfflineStudentListView.as_view(), name='offline-students'),

    path('teachers/search/', TeacherSearchListView.as_view(), name='teacher-search'),



    
]