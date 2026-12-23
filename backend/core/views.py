from rest_framework import filters, generics, permissions, status
from rest_framework.exceptions import PermissionDenied
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.parsers import MultiPartParser, FormParser
from rest_framework.throttling import ScopedRateThrottle
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404
from django.db import transaction
from django.db.models import Case, Count, IntegerField, Q, When
from django.contrib.auth import get_user_model
from django.conf import settings
from .models import (
    Application,
    Company,
    Job,
    Placement,
    StudentProfile,
)
from .serializers import (
    RegisterStudentSerializer,
    RegisterRecruiterSerializer,
    UserSerializer,
    ApplicationCreateSerializer,
    ApplicationStatusSerializer,
    StudentProfileSerializer,
    JobSerializer,
    ApplicationSerializer,
    CompanySerializer,
)
from .permissions import IsRecruiter, IsStudent
from .services import notify_user, record_application_status

User = get_user_model()


class RegisterStudentView(generics.CreateAPIView):
    queryset = User.objects.all()
    permission_classes = (permissions.AllowAny,)
    throttle_classes = (ScopedRateThrottle,)
    throttle_scope = 'registration'
    serializer_class = RegisterStudentSerializer

    def create(self, request, *args, **kwargs):
        if settings.PUBLIC_DEMO_MODE:
            return Response(
                {"detail": "Account registration is disabled in this public demo."},
                status=status.HTTP_403_FORBIDDEN,
            )
        return super().create(request, *args, **kwargs)


class RegisterRecruiterView(generics.CreateAPIView):
    queryset = User.objects.all()
    permission_classes = (permissions.AllowAny,)
    throttle_classes = (ScopedRateThrottle,)
    throttle_scope = 'registration'
    serializer_class = RegisterRecruiterSerializer

    def create(self, request, *args, **kwargs):
        if settings.PUBLIC_DEMO_MODE:
            return Response(
                {"detail": "Account registration is disabled in this public demo."},
                status=status.HTTP_403_FORBIDDEN,
            )
        return super().create(request, *args, **kwargs)

class UserProfileView(generics.RetrieveAPIView):
    permission_classes = (permissions.IsAuthenticated,)
    serializer_class = UserSerializer

    def get_object(self):
        return self.request.user


class StudentProfileDetailView(generics.RetrieveUpdateAPIView):
    permission_classes = (IsStudent,)
    serializer_class = StudentProfileSerializer
    parser_classes = (MultiPartParser, FormParser)

    def get_object(self):
        return self.request.user.student_profile

    def update(self, request, *args, **kwargs):
        if settings.PUBLIC_DEMO_MODE and 'resume' in request.FILES:
            return Response(
                {"detail": "Resume uploads are disabled in this public demo."},
                status=status.HTTP_403_FORBIDDEN,
            )
        return super().update(request, *args, **kwargs)

    def perform_update(self, serializer):
        instance = serializer.save()
        if 'resume' in self.request.FILES and instance.resume:
            from ml_engine.resume_parser import parse_resume

            with instance.resume.open('rb') as resume_file:
                parsed_data = parse_resume(resume_file)
            skills_list = parsed_data.get('skills', [])
            if skills_list:
                instance.skills = ", ".join(skills_list)
                instance.save(update_fields=['skills'])


class StudentResumeView(APIView):
    permission_classes = (permissions.IsAuthenticated,)

    def get(self, request, profile_id):
        profile = get_object_or_404(StudentProfile, pk=profile_id)
        if request.user.is_staff:
            permitted = True
        elif request.user.role == 'student':
            permitted = profile.user_id == request.user.id
        elif request.user.role == 'recruiter':
            permitted = Application.objects.filter(
                student=profile,
                job__company__user=request.user,
            ).exists()
        else:
            permitted = False

        if not permitted:
            raise PermissionDenied("You do not have permission to view this resume.")
        if not profile.resume:
            raise Http404("No resume has been uploaded.")
        try:
            resume_file = profile.resume.open('rb')
        except FileNotFoundError as error:
            raise Http404("The stored resume file could not be found.") from error
        return FileResponse(
            resume_file,
            content_type='application/pdf',
            filename=f"resume-{profile.pk}.pdf",
        )


class AvailableJobsListView(generics.ListAPIView):
    permission_classes = (IsStudent,)
    serializer_class = JobSerializer
    queryset = Job.objects.filter(is_active=True)
    filter_backends = (filters.SearchFilter, filters.OrderingFilter)
    search_fields = (
        'title', 'company__name', 'description',
        'required_skills', 'location',
    )
    ordering_fields = ('posted_on', 'title')
    ordering = ('-posted_on',)

class ApplyJobView(generics.CreateAPIView):
    permission_classes = (IsStudent,)
    serializer_class = ApplicationCreateSerializer

    def perform_create(self, serializer):
        with transaction.atomic():
            application = serializer.save(student=self.request.user.student_profile)
            record_application_status(
                application,
                previous_status='',
                changed_by=self.request.user,
                note='Application submitted',
            )
            notify_user(
                application.job.company.user,
                'New application received',
                f"{application.student.first_name} {application.student.last_name} applied for {application.job.title}.",
                f"/recruiter/jobs/{application.job_id}/applications",
            )

class StudentApplicationsListView(generics.ListAPIView):
    permission_classes = (IsStudent,)
    serializer_class = ApplicationSerializer

    def get_queryset(self):
        queryset = Application.objects.filter(
            student=self.request.user.student_profile,
        ).select_related('job', 'job__company', 'student').order_by('-applied_on')
        application_status = self.request.query_params.get('status')
        if application_status in dict(Application.STATUS_CHOICES):
            queryset = queryset.filter(status=application_status)
        search = self.request.query_params.get('search', '').strip()
        if search:
            queryset = queryset.filter(
                Q(job__title__icontains=search)
                | Q(job__company__name__icontains=search)
            )
        return queryset

class CompanyProfileDetailView(generics.RetrieveUpdateAPIView):
    permission_classes = (IsRecruiter,)
    serializer_class = CompanySerializer

    def get_object(self):
        return self.request.user.company_profile

class RecruiterJobListView(generics.ListCreateAPIView):
    permission_classes = (IsRecruiter,)
    serializer_class = JobSerializer

    def get_queryset(self):
        queryset = Job.objects.filter(company=self.request.user.company_profile).annotate(
            application_count=Count('applications', distinct=True),
            new_application_count=Count(
                'applications',
                filter=Q(applications__status='applied'),
                distinct=True,
            ),
        ).order_by('-posted_on')
        search = self.request.query_params.get('search', '').strip()
        if search:
            queryset = queryset.filter(
                Q(title__icontains=search)
                | Q(description__icontains=search)
                | Q(required_skills__icontains=search)
            )
        active = self.request.query_params.get('active', '').strip().lower()
        if active in {'true', 'false'}:
            queryset = queryset.filter(is_active=(active == 'true'))
        return queryset

    def perform_create(self, serializer):
        serializer.save(company=self.request.user.company_profile)

class RecruiterJobDetailView(generics.RetrieveUpdateDestroyAPIView):
    permission_classes = (IsRecruiter,)
    serializer_class = JobSerializer

    def get_queryset(self):
        return Job.objects.filter(company=self.request.user.company_profile)

class JobApplicationsListView(generics.ListAPIView):
    permission_classes = (IsRecruiter,)
    serializer_class = ApplicationSerializer

    def get_queryset(self):
        job_id = self.kwargs['job_id']
        queryset = Application.objects.filter(
            job_id=job_id,
            job__company=self.request.user.company_profile,
        ).select_related('student__user', 'job__company').order_by('-applied_on')
        application_status = self.request.query_params.get('status')
        if application_status in dict(Application.STATUS_CHOICES):
            queryset = queryset.filter(status=application_status)
        search = self.request.query_params.get('search', '').strip()
        if search:
            queryset = queryset.filter(
                Q(student__first_name__icontains=search)
                | Q(student__last_name__icontains=search)
                | Q(student__user__username__icontains=search)
                | Q(student__major__icontains=search)
            )
        return queryset

class UpdateApplicationStatusView(generics.UpdateAPIView):
    permission_classes = (IsRecruiter,)
    serializer_class = ApplicationStatusSerializer

    def get_queryset(self):
        return Application.objects.filter(job__company=self.request.user.company_profile)

    def perform_update(self, serializer):
        application = serializer.instance
        previous_status = application.status
        note = serializer.validated_data.get('note', '')
        with transaction.atomic():
            application = serializer.save()
            if previous_status != application.status:
                record_application_status(
                    application,
                    previous_status=previous_status,
                    changed_by=self.request.user,
                    note=note,
                )
                notify_user(
                    application.student.user,
                    'Application status updated',
                    f"Your application for {application.job.title} is now {application.get_status_display().lower()}.",
                    '/student/applications',
                )

class StudentRecommendedJobsView(APIView):
    permission_classes = (IsStudent,)

    def get(self, request, *args, **kwargs):
        from ml_engine.recommender import get_job_recommendations_for_student
        student_id = request.user.student_profile.id
        recommendations = get_job_recommendations_for_student(student_id)
        job_ids = [r['job_id'] for r in recommendations]
        rank = Case(
            *[When(id=job_id, then=index) for index, job_id in enumerate(job_ids)],
            output_field=IntegerField(),
        )
        jobs = Job.objects.filter(id__in=job_ids).order_by(rank)
        serializer = JobSerializer(jobs, many=True)
        return Response(serializer.data)

class RecruiterJobRecommendationsView(APIView):
    permission_classes = (IsRecruiter,)

    def get(self, request, job_id, *args, **kwargs):
        from ml_engine.recommender import get_student_recommendations_for_job
        try:
            job = Job.objects.get(id=job_id, company=request.user.company_profile)
        except Job.DoesNotExist:
            return Response({"error": "Job not found"}, status=status.HTTP_404_NOT_FOUND)

        recommendations = get_student_recommendations_for_job(job.id)
        student_ids = [r['student_id'] for r in recommendations]
        rank = Case(
            *[When(id=student_id, then=index) for index, student_id in enumerate(student_ids)],
            output_field=IntegerField(),
        )
        students = StudentProfile.objects.filter(id__in=student_ids).order_by(rank)
        serializer = StudentProfileSerializer(students, many=True)
        return Response(serializer.data)
