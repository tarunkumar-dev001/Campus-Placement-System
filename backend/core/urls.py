from django.urls import path
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView
from rest_framework.throttling import ScopedRateThrottle
from .views import (
    RegisterStudentView, RegisterRecruiterView, UserProfileView,
    StudentProfileDetailView, AvailableJobsListView, ApplyJobView, StudentApplicationsListView,
    CompanyProfileDetailView, RecruiterJobListView, RecruiterJobDetailView, JobApplicationsListView, UpdateApplicationStatusView,
    StudentRecommendedJobsView, RecruiterJobRecommendationsView, StudentResumeView
)
from .admin_views import (
    AdminDashboardView,
    AdminEligiblePlacementListView,
    AdminJobListView,
    AdminJobStatusView,
    AdminPlacementDetailView,
    AdminPlacementExportView,
    AdminPlacementListCreateView,
    AdminUserListView,
    AdminUserStatusView,
)
from .workflow_views import (
    ApplicationInterviewsView,
    ApplicationStatusHistoryView,
    InterviewStatusView,
    NotificationListView,
    NotificationReadAllView,
    NotificationReadView,
)


class ThrottledTokenObtainPairView(TokenObtainPairView):
    throttle_classes = (ScopedRateThrottle,)
    throttle_scope = 'login'


class ThrottledTokenRefreshView(TokenRefreshView):
    throttle_classes = (ScopedRateThrottle,)
    throttle_scope = 'login'


urlpatterns = [
    path('auth/register/student/', RegisterStudentView.as_view(), name='register_student'),
    path('auth/register/recruiter/', RegisterRecruiterView.as_view(), name='register_recruiter'),
    path('auth/login/', ThrottledTokenObtainPairView.as_view(), name='token_obtain_pair'),
    path('auth/refresh/', ThrottledTokenRefreshView.as_view(), name='token_refresh'),
    path('auth/profile/', UserProfileView.as_view(), name='user_profile'),

    path('student/profile/', StudentProfileDetailView.as_view(), name='student_profile'),
    path('student/profiles/<int:profile_id>/resume/', StudentResumeView.as_view(), name='student_resume'),
    path('student/jobs/', AvailableJobsListView.as_view(), name='available_jobs'),
    path('student/jobs/recommended/', StudentRecommendedJobsView.as_view(), name='student_recommended_jobs'),
    path('student/jobs/apply/', ApplyJobView.as_view(), name='apply_job'),
    path('student/applications/', StudentApplicationsListView.as_view(), name='student_applications'),
    path('applications/<int:application_id>/history/', ApplicationStatusHistoryView.as_view(), name='application_status_history'),
    path('applications/<int:application_id>/interviews/', ApplicationInterviewsView.as_view(), name='application_interviews'),

    path('recruiter/profile/', CompanyProfileDetailView.as_view(), name='company_profile'),
    path('recruiter/jobs/', RecruiterJobListView.as_view(), name='recruiter_jobs'),
    path('recruiter/jobs/<int:pk>/', RecruiterJobDetailView.as_view(), name='recruiter_job_detail'),
    path('recruiter/jobs/<int:job_id>/recommendations/', RecruiterJobRecommendationsView.as_view(), name='job_recommendations_recruiter'),
    path('recruiter/jobs/<int:job_id>/applications/', JobApplicationsListView.as_view(), name='job_applications'),
    path('recruiter/applications/<int:pk>/status/', UpdateApplicationStatusView.as_view(), name='update_application_status'),
    path('recruiter/interviews/<int:pk>/status/', InterviewStatusView.as_view(), name='update_interview_status'),

    path('admin/dashboard/', AdminDashboardView.as_view(), name='admin_dashboard'),
    path('admin/users/', AdminUserListView.as_view(), name='admin_users'),
    path('admin/users/<int:pk>/status/', AdminUserStatusView.as_view(), name='admin_user_status'),
    path('admin/jobs/', AdminJobListView.as_view(), name='admin_jobs'),
    path('admin/jobs/<int:pk>/status/', AdminJobStatusView.as_view(), name='admin_job_status'),
    path('admin/placements/', AdminPlacementListCreateView.as_view(), name='admin_placements'),
    path('admin/placements/eligible/', AdminEligiblePlacementListView.as_view(), name='admin_eligible_placements'),
    path('admin/placements/export/', AdminPlacementExportView.as_view(), name='admin_placements_export'),
    path('admin/placements/<int:pk>/', AdminPlacementDetailView.as_view(), name='admin_placement_detail'),
    path('notifications/', NotificationListView.as_view(), name='notifications'),
    path('notifications/read-all/', NotificationReadAllView.as_view(), name='notifications_read_all'),
    path('notifications/<int:notification_id>/read/', NotificationReadView.as_view(), name='notification_read'),
]
