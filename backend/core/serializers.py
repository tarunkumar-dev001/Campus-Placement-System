import pymupdf

from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import transaction
from rest_framework import serializers
from rest_framework.reverse import reverse
from .models import (
    Application,
    ApplicationStatusEvent,
    Company,
    Interview,
    Job,
    Notification,
    Placement,
    StudentProfile,
)

User = get_user_model()


class PrivateResumeField(serializers.FileField):
    def to_representation(self, value):
        if not value:
            return None
        request = self.context.get('request')
        return reverse(
            'student_resume',
            kwargs={'profile_id': value.instance.pk},
            request=request,
        )


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ('id', 'username', 'email', 'role')

class RegisterStudentSerializer(serializers.Serializer):
    username = serializers.CharField(required=True)
    email = serializers.EmailField(required=False, default='')
    password = serializers.CharField(write_only=True, required=True)
    first_name = serializers.CharField(required=True)
    last_name = serializers.CharField(required=True)
    major = serializers.CharField(required=True)

    def validate_username(self, value):
        if User.objects.filter(username=value).exists():
            raise serializers.ValidationError("This username is already taken.")
        return value

    def validate_password(self, value):
        try:
            validate_password(value)
        except DjangoValidationError as error:
            raise serializers.ValidationError(error.messages) from error
        return value

    @transaction.atomic
    def create(self, validated_data):
        user = User.objects.create_user(
            username=validated_data['username'],
            email=validated_data.get('email', ''),
            password=validated_data['password'],
            role='student'
        )
        StudentProfile.objects.create(
            user=user,
            first_name=validated_data['first_name'],
            last_name=validated_data['last_name'],
            major=validated_data['major']
        )
        return user

    def to_representation(self, instance):
        return {
            'id': instance.id,
            'username': instance.username,
            'email': instance.email,
            'role': instance.role,
        }

class RegisterRecruiterSerializer(serializers.Serializer):
    username = serializers.CharField(required=True)
    email = serializers.EmailField(required=False, default='')
    password = serializers.CharField(write_only=True, required=True)
    company_name = serializers.CharField(required=True)

    def validate_username(self, value):
        if User.objects.filter(username=value).exists():
            raise serializers.ValidationError("This username is already taken.")
        return value

    def validate_password(self, value):
        try:
            validate_password(value)
        except DjangoValidationError as error:
            raise serializers.ValidationError(error.messages) from error
        return value

    @transaction.atomic
    def create(self, validated_data):
        user = User.objects.create_user(
            username=validated_data['username'],
            email=validated_data.get('email', ''),
            password=validated_data['password'],
            role='recruiter'
        )
        Company.objects.create(
            user=user,
            name=validated_data['company_name']
        )
        return user

    def to_representation(self, instance):
        return {
            'id': instance.id,
            'username': instance.username,
            'email': instance.email,
            'role': instance.role,
        }

class StudentProfileSerializer(serializers.ModelSerializer):
    resume = PrivateResumeField(required=False, allow_null=True)

    class Meta:
        model = StudentProfile
        fields = (
            'id', 'user', 'first_name', 'last_name', 'degree', 'major',
            'graduation_year', 'gpa', 'resume', 'skills', 'experience',
        )
        read_only_fields = ('id', 'user', 'skills')

    def validate_resume(self, value):
        if value.size > 5 * 1024 * 1024:
            raise serializers.ValidationError("Resume must be 5 MB or smaller.")
        if not value.name.lower().endswith('.pdf'):
            raise serializers.ValidationError("Resume must be a PDF file.")
        if not value.read(5).startswith(b'%PDF-'):
            raise serializers.ValidationError("The uploaded file is not a valid PDF.")
        value.seek(0)
        try:
            with pymupdf.open(stream=value.read(), filetype="pdf"):
                pass
        except pymupdf.FileDataError as error:
            raise serializers.ValidationError(
                "The uploaded PDF could not be opened."
            ) from error
        finally:
            value.seek(0)
        return value

class CompanySerializer(serializers.ModelSerializer):
    class Meta:
        model = Company
        fields = ('id', 'user', 'name', 'description', 'website', 'location')
        read_only_fields = ('id', 'user')

class JobSerializer(serializers.ModelSerializer):
    company_name = serializers.CharField(source='company.name', read_only=True)
    application_count = serializers.IntegerField(read_only=True)
    new_application_count = serializers.IntegerField(read_only=True)

    class Meta:
        model = Job
        fields = (
            'id', 'company', 'company_name', 'title', 'description',
            'required_skills', 'experience_needed', 'salary_package',
            'location', 'posted_on', 'is_active', 'application_count',
            'new_application_count',
        )
        read_only_fields = (
            'id', 'company', 'posted_on', 'application_count',
            'new_application_count',
        )

class ApplicationCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Application
        fields = ('id', 'job', 'cover_letter', 'status', 'applied_on')
        read_only_fields = ('id', 'status', 'applied_on')

    def validate_job(self, value):
        if not value.is_active:
            raise serializers.ValidationError("This job is no longer accepting applications.")
        return value

    def validate(self, attrs):
        student = self.context['request'].user.student_profile
        if Application.objects.filter(student=student, job=attrs['job']).exists():
            raise serializers.ValidationError({"job": "You have already applied to this job."})
        return attrs

class ApplicationStatusSerializer(serializers.ModelSerializer):
    note = serializers.CharField(required=False, write_only=True, allow_blank=True, max_length=500)

    class Meta:
        model = Application
        fields = ('id', 'status', 'note')
        read_only_fields = ('id',)

    def update(self, instance, validated_data):
        validated_data.pop('note', None)
        return super().update(instance, validated_data)


class ApplicationStatusEventSerializer(serializers.ModelSerializer):
    changed_by_username = serializers.CharField(
        source='changed_by.username',
        read_only=True,
        allow_null=True,
    )

    class Meta:
        model = ApplicationStatusEvent
        fields = (
            'id', 'previous_status', 'new_status', 'changed_by_username',
            'note', 'created_at',
        )


class InterviewSerializer(serializers.ModelSerializer):
    scheduled_by_username = serializers.CharField(
        source='scheduled_by.username',
        read_only=True,
        allow_null=True,
    )

    class Meta:
        model = Interview
        fields = (
            'id', 'scheduled_at', 'duration_minutes', 'location',
            'meeting_url', 'notes', 'status', 'scheduled_by',
            'scheduled_by_username', 'created_at',
        )
        read_only_fields = ('id', 'status', 'scheduled_by', 'created_at')

    def validate_scheduled_at(self, value):
        from django.utils import timezone

        if value <= timezone.now():
            raise serializers.ValidationError("Interview time must be in the future.")
        return value


class ApplicationSerializer(serializers.ModelSerializer):
    job_details = JobSerializer(source='job', read_only=True)
    student_details = StudentProfileSerializer(source='student', read_only=True)
    status_history = ApplicationStatusEventSerializer(
        source='status_events',
        many=True,
        read_only=True,
    )
    interviews = InterviewSerializer(many=True, read_only=True)

    class Meta:
        model = Application
        fields = '__all__'
        read_only_fields = ('student', 'applied_on')


class InterviewStatusSerializer(serializers.ModelSerializer):
    class Meta:
        model = Interview
        fields = ('id', 'status')
        read_only_fields = ('id',)


class NotificationSerializer(serializers.ModelSerializer):
    is_read = serializers.SerializerMethodField()

    class Meta:
        model = Notification
        fields = ('id', 'title', 'message', 'link', 'created_at', 'read_at', 'is_read')

    def get_is_read(self, instance):
        return instance.read_at is not None


class AdminUserSerializer(serializers.ModelSerializer):
    display_name = serializers.SerializerMethodField()
    organization = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = (
            'id', 'username', 'email', 'role', 'is_active', 'is_superuser',
            'display_name', 'organization', 'date_joined',
        )
        read_only_fields = fields

    def get_display_name(self, instance):
        if instance.role == 'student' and hasattr(instance, 'student_profile'):
            profile = instance.student_profile
            return f"{profile.first_name} {profile.last_name}".strip()
        if instance.role == 'recruiter' and hasattr(instance, 'company_profile'):
            return instance.company_profile.name
        return instance.get_full_name() or instance.username

    def get_organization(self, instance):
        if instance.role == 'student' and hasattr(instance, 'student_profile'):
            return instance.student_profile.major
        if instance.role == 'recruiter' and hasattr(instance, 'company_profile'):
            return instance.company_profile.name
        return ''


class AdminUserStatusSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ('id', 'is_active')
        read_only_fields = ('id',)

    def validate_is_active(self, value):
        request = self.context.get('request')
        if not value and self.instance.is_superuser:
            raise serializers.ValidationError("Superuser accounts cannot be suspended here.")
        if not value and request and self.instance.pk == request.user.pk:
            raise serializers.ValidationError("You cannot suspend your own account.")
        return value


class AdminJobSerializer(serializers.ModelSerializer):
    company_name = serializers.CharField(source='company.name', read_only=True)
    application_count = serializers.IntegerField(read_only=True)

    class Meta:
        model = Job
        fields = (
            'id', 'company_name', 'title', 'location', 'posted_on',
            'is_active', 'application_count',
        )
        read_only_fields = ('id', 'company_name', 'title', 'location', 'posted_on', 'application_count')


class AdminPlacementSerializer(serializers.ModelSerializer):
    student_name = serializers.SerializerMethodField()
    student_username = serializers.CharField(source='student.user.username', read_only=True)
    job_title = serializers.CharField(source='job.title', read_only=True)
    company_name = serializers.CharField(source='job.company.name', read_only=True)

    class Meta:
        model = Placement
        fields = (
            'id', 'student', 'student_name', 'student_username', 'job',
            'job_title', 'company_name', 'package_offered', 'placed_on',
        )
        read_only_fields = (
            'id', 'student_name', 'student_username', 'job_title',
            'company_name', 'placed_on',
        )

    def get_student_name(self, instance):
        return f"{instance.student.first_name} {instance.student.last_name}".strip()

    def validate(self, attrs):
        student = attrs.get('student', getattr(self.instance, 'student', None))
        job = attrs.get('job', getattr(self.instance, 'job', None))
        if student and Placement.objects.filter(student=student).exclude(
            pk=getattr(self.instance, 'pk', None),
        ).exists():
            raise serializers.ValidationError(
                "This student already has a placement record."
            )
        if student and job and not Application.objects.filter(
            student=student,
            job=job,
            status='selected',
        ).exists():
            raise serializers.ValidationError(
                "Only a selected applicant can be recorded as placed."
            )
        return attrs


class AdminEligiblePlacementSerializer(serializers.ModelSerializer):
    student_name = serializers.SerializerMethodField()
    student_username = serializers.CharField(source='student.user.username', read_only=True)
    job_title = serializers.CharField(source='job.title', read_only=True)
    company_name = serializers.CharField(source='job.company.name', read_only=True)

    class Meta:
        model = Application
        fields = (
            'id', 'student', 'student_name', 'student_username',
            'job', 'job_title', 'company_name',
        )

    def get_student_name(self, instance):
        return f"{instance.student.first_name} {instance.student.last_name}".strip()
