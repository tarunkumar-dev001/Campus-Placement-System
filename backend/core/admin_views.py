import csv

from django.contrib.auth import get_user_model
from django.db import transaction
from django.db.models import Count, Q
from django.http import HttpResponse
from rest_framework import generics, permissions
from rest_framework.pagination import PageNumberPagination
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Application, Company, Job, Notification, Placement, StudentProfile
from .serializers import (
    AdminEligiblePlacementSerializer,
    AdminJobSerializer,
    AdminPlacementSerializer,
    AdminUserSerializer,
    AdminUserStatusSerializer,
)
from .services import notify_user

User = get_user_model()


class AdminPagePagination(PageNumberPagination):
    page_size = 10
    page_size_query_param = 'page_size'
    max_page_size = 50


class AdminDashboardView(APIView):
    permission_classes = (permissions.IsAdminUser,)

    def get(self, request):
        application_counts = dict(
            Application.objects.values('status')
            .annotate(total=Count('id'))
            .values_list('status', 'total')
        )
        total_students = StudentProfile.objects.count()
        total_placements = Placement.objects.count()
        return Response({
            'total_students': total_students,
            'total_companies': Company.objects.count(),
            'total_jobs': Job.objects.count(),
            'active_jobs': Job.objects.filter(is_active=True).count(),
            'total_applications': Application.objects.count(),
            'applications_to_review': application_counts.get('applied', 0),
            'total_placements': total_placements,
            'placement_rate': round(
                (total_placements / total_students) * 100,
                1,
            ) if total_students else 0,
            'application_statuses': {
                status: application_counts.get(status, 0)
                for status, _ in Application.STATUS_CHOICES
            },
        })


class AdminUserListView(generics.ListAPIView):
    permission_classes = (permissions.IsAdminUser,)
    serializer_class = AdminUserSerializer
    pagination_class = AdminPagePagination

    def get_queryset(self):
        queryset = User.objects.select_related(
            'student_profile',
            'company_profile',
        ).order_by('-date_joined')
        search = self.request.query_params.get('search', '').strip()
        role = self.request.query_params.get('role', '').strip()
        active = self.request.query_params.get('active', '').strip().lower()
        if search:
            queryset = queryset.filter(
                Q(username__icontains=search)
                | Q(email__icontains=search)
                | Q(first_name__icontains=search)
                | Q(last_name__icontains=search)
                | Q(student_profile__first_name__icontains=search)
                | Q(student_profile__last_name__icontains=search)
                | Q(company_profile__name__icontains=search)
            ).distinct()
        if role in {'student', 'recruiter', 'admin'}:
            queryset = queryset.filter(role=role)
        if active in {'true', 'false'}:
            queryset = queryset.filter(is_active=(active == 'true'))
        return queryset


class AdminUserStatusView(generics.UpdateAPIView):
    permission_classes = (permissions.IsAdminUser,)
    serializer_class = AdminUserStatusSerializer
    queryset = User.objects.all()


class AdminJobListView(generics.ListAPIView):
    permission_classes = (permissions.IsAdminUser,)
    serializer_class = AdminJobSerializer
    pagination_class = AdminPagePagination

    def get_queryset(self):
        queryset = Job.objects.select_related('company').annotate(
            application_count=Count('applications', distinct=True),
        ).order_by('-posted_on')
        search = self.request.query_params.get('search', '').strip()
        active = self.request.query_params.get('active', '').strip().lower()
        if search:
            queryset = queryset.filter(
                Q(title__icontains=search)
                | Q(company__name__icontains=search)
                | Q(location__icontains=search)
            )
        if active in {'true', 'false'}:
            queryset = queryset.filter(is_active=(active == 'true'))
        return queryset


class AdminJobStatusView(generics.UpdateAPIView):
    permission_classes = (permissions.IsAdminUser,)
    serializer_class = AdminJobSerializer
    queryset = Job.objects.select_related('company').annotate(
        application_count=Count('applications', distinct=True),
    )


class AdminPlacementListCreateView(generics.ListCreateAPIView):
    permission_classes = (permissions.IsAdminUser,)
    serializer_class = AdminPlacementSerializer
    pagination_class = AdminPagePagination

    def get_queryset(self):
        queryset = Placement.objects.select_related(
            'student__user',
            'job__company',
        ).order_by('-placed_on')
        search = self.request.query_params.get('search', '').strip()
        if search:
            queryset = queryset.filter(
                Q(student__first_name__icontains=search)
                | Q(student__last_name__icontains=search)
                | Q(student__user__username__icontains=search)
                | Q(job__title__icontains=search)
                | Q(job__company__name__icontains=search)
            )
        return queryset

    def perform_create(self, serializer):
        with transaction.atomic():
            placement = serializer.save()
            notify_user(
                placement.student.user,
                'Placement recorded',
                f"Your placement with {placement.job.company.name} has been recorded.",
                '/student/applications',
            )


class AdminEligiblePlacementListView(generics.ListAPIView):
    permission_classes = (permissions.IsAdminUser,)
    serializer_class = AdminEligiblePlacementSerializer
    pagination_class = AdminPagePagination

    def get_queryset(self):
        placed_students = Placement.objects.values_list('student_id', flat=True)
        return Application.objects.filter(
            status='selected',
        ).exclude(
            student_id__in=placed_students,
        ).select_related(
            'student__user',
            'job__company',
        ).order_by('student__first_name', 'student__last_name')


class AdminPlacementDetailView(generics.RetrieveUpdateAPIView):
    permission_classes = (permissions.IsAdminUser,)
    serializer_class = AdminPlacementSerializer
    queryset = Placement.objects.select_related(
        'student__user',
        'job__company',
    )


class AdminPlacementExportView(APIView):
    permission_classes = (permissions.IsAdminUser,)

    def get(self, request):
        response = HttpResponse(content_type='text/csv; charset=utf-8')
        response['Content-Disposition'] = 'attachment; filename="placement-outcomes.csv"'
        writer = csv.writer(response)
        writer.writerow(('Student', 'Username', 'Company', 'Role', 'Package', 'Placed on'))
        placements = Placement.objects.select_related(
            'student__user',
            'job__company',
        ).order_by('-placed_on')
        for placement in placements.iterator():
            values = (
                f"{placement.student.first_name} {placement.student.last_name}".strip(),
                placement.student.user.username,
                placement.job.company.name,
                placement.job.title,
                placement.package_offered,
                placement.placed_on.isoformat(),
            )
            writer.writerow(tuple(_spreadsheet_safe(value) for value in values))
        return response


def _spreadsheet_safe(value):
    value = str(value)
    if value.lstrip(' \t\r\n').startswith(('=', '+', '-', '@')):
        return "'" + value
    return value
