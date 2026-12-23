from django.db import transaction
from django.http import Http404
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import generics, permissions
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Application, ApplicationStatusEvent, Interview, Notification
from .permissions import IsRecruiter, IsStudent
from .serializers import (
    ApplicationStatusEventSerializer,
    InterviewSerializer,
    InterviewStatusSerializer,
    NotificationSerializer,
)
from .services import notify_user, record_application_status


class ApplicationStatusHistoryView(generics.ListAPIView):
    permission_classes = (IsStudent | IsRecruiter,)
    serializer_class = ApplicationStatusEventSerializer

    def get_queryset(self):
        application = get_object_or_404(
            Application.objects.select_related('student__user', 'job__company__user'),
            pk=self.kwargs['application_id'],
        )
        if self.request.user.role == 'student':
            permitted = application.student.user_id == self.request.user.id
        elif self.request.user.role == 'recruiter':
            permitted = application.job.company.user_id == self.request.user.id
        else:
            permitted = False
        if not permitted:
            raise Http404
        return application.status_events.select_related('changed_by')


class ApplicationInterviewsView(generics.ListCreateAPIView):
    permission_classes = (IsStudent | IsRecruiter,)
    serializer_class = InterviewSerializer

    def get_application(self):
        filters = {'pk': self.kwargs['application_id']}
        if self.request.user.role == 'student':
            filters['student__user'] = self.request.user
        elif self.request.user.role == 'recruiter':
            filters['job__company__user'] = self.request.user
        else:
            raise Http404
        return get_object_or_404(
            Application.objects.select_related(
                'student__user',
                'job__company__user',
            ),
            **filters,
        )

    def get_queryset(self):
        return Interview.objects.filter(
            application=self.get_application(),
        ).select_related('scheduled_by')

    def perform_create(self, serializer):
        application = self.get_application()
        if application.status not in {
            'applied',
            'shortlisted',
            'interview_scheduled',
        }:
            raise ValidationError(
                'Interviews can only be scheduled for active applicants.'
            )
        with transaction.atomic():
            interview = serializer.save(
                application=application,
                scheduled_by=self.request.user,
            )
            previous_status = application.status
            if previous_status != 'interview_scheduled':
                application.status = 'interview_scheduled'
                application.save(update_fields=['status'])
                record_application_status(
                    application,
                    previous_status=previous_status,
                    changed_by=self.request.user,
                    note='Interview scheduled',
                )
            scheduled_time = timezone.localtime(interview.scheduled_at).strftime(
                '%b %d, %Y %H:%M %Z'
            )
            notify_user(
                application.student.user,
                'Interview scheduled',
                f"An interview for {application.job.title} is scheduled for {scheduled_time}.",
                '/student/applications',
            )

    def get_permissions(self):
        permission_classes = (
            (IsRecruiter,)
            if self.request.method == 'POST'
            else (IsStudent | IsRecruiter,)
        )
        return [permission() for permission in permission_classes]


class InterviewStatusView(generics.UpdateAPIView):
    permission_classes = (IsRecruiter,)
    serializer_class = InterviewStatusSerializer

    def get_queryset(self):
        return Interview.objects.filter(
            application__job__company__user=self.request.user,
        )

    def perform_update(self, serializer):
        interview = serializer.instance
        previous_status = interview.status
        with transaction.atomic():
            interview = serializer.save()
            if previous_status != interview.status:
                notify_user(
                    interview.application.student.user,
                    'Interview details updated',
                    f"The interview for {interview.application.job.title} is now marked {interview.get_status_display().lower()}.",
                    '/student/applications',
                )


class NotificationListView(generics.ListAPIView):
    permission_classes = (permissions.IsAuthenticated,)
    serializer_class = NotificationSerializer

    def get_queryset(self):
        queryset = Notification.objects.filter(recipient=self.request.user)
        if self.request.query_params.get('unread') == 'true':
            queryset = queryset.filter(read_at__isnull=True)
        return queryset


class NotificationReadView(APIView):
    permission_classes = (permissions.IsAuthenticated,)

    def patch(self, request, notification_id):
        notification = get_object_or_404(
            Notification,
            pk=notification_id,
            recipient=request.user,
        )
        if notification.read_at is None:
            notification.read_at = timezone.now()
            notification.save(update_fields=['read_at'])
        return Response(NotificationSerializer(notification).data)


class NotificationReadAllView(APIView):
    permission_classes = (permissions.IsAuthenticated,)

    def post(self, request):
        Notification.objects.filter(
            recipient=request.user,
            read_at__isnull=True,
        ).update(read_at=timezone.now())
        return Response({'detail': 'Unread notifications marked as read.'})
