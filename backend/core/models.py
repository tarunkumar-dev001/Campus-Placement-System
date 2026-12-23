from django.db import models
from django.contrib.auth.models import AbstractUser, UserManager
from django.core.validators import MaxValueValidator, MinValueValidator


class CampusUserManager(UserManager):
    def create_superuser(self, username, email=None, password=None, **extra_fields):
        extra_fields.setdefault('role', 'admin')
        return super().create_superuser(username, email, password, **extra_fields)

class User(AbstractUser):
    ROLE_CHOICES = (
        ('student', 'Student'),
        ('recruiter', 'Recruiter'),
        ('admin', 'Admin'),
    )
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='student')
    objects = CampusUserManager()

    def __str__(self):
        return f"{self.username} ({self.role})"

class StudentProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='student_profile')
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100)
    degree = models.CharField(max_length=100, blank=True, default='')
    major = models.CharField(max_length=100)
    graduation_year = models.IntegerField(null=True, blank=True)
    gpa = models.DecimalField(max_digits=4, decimal_places=2, null=True, blank=True)
    resume = models.FileField(upload_to='resumes/', null=True, blank=True)
    skills = models.TextField(blank=True, help_text="Comma-separated skills extracted from resume")
    experience = models.TextField(blank=True)

    def __str__(self):
        return f"{self.first_name} {self.last_name} ({self.major})"

class Company(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='company_profile')
    name = models.CharField(max_length=255)
    description = models.TextField(blank=True, default='')
    website = models.URLField(blank=True, null=True)
    location = models.CharField(max_length=255, blank=True, default='')

    def __str__(self):
        return self.name

class Job(models.Model):
    company = models.ForeignKey(Company, on_delete=models.CASCADE, related_name='jobs')
    title = models.CharField(max_length=255)
    description = models.TextField()
    required_skills = models.TextField(help_text="Comma-separated required skills")
    experience_needed = models.CharField(max_length=100, default="Fresher")
    salary_package = models.CharField(max_length=100, blank=True, null=True)
    location = models.CharField(max_length=255)
    posted_on = models.DateTimeField(auto_now_add=True)
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return f"{self.title} at {self.company.name}"

class Application(models.Model):
    STATUS_CHOICES = (
        ('applied', 'Applied'),
        ('shortlisted', 'Shortlisted'),
        ('interview_scheduled', 'Interview Scheduled'),
        ('selected', 'Selected'),
        ('rejected', 'Rejected'),
    )
    student = models.ForeignKey(StudentProfile, on_delete=models.CASCADE, related_name='applications')
    job = models.ForeignKey(Job, on_delete=models.CASCADE, related_name='applications')
    status = models.CharField(max_length=50, choices=STATUS_CHOICES, default='applied')
    applied_on = models.DateTimeField(auto_now_add=True)
    cover_letter = models.TextField(blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=('student', 'job'),
                name='unique_student_job_application',
            ),
        ]

    def __str__(self):
        return f"{self.student.user.username} - {self.job.title}"


class ApplicationStatusEvent(models.Model):
    application = models.ForeignKey(
        Application,
        on_delete=models.CASCADE,
        related_name='status_events',
    )
    previous_status = models.CharField(max_length=50, blank=True)
    new_status = models.CharField(max_length=50, choices=Application.STATUS_CHOICES)
    changed_by = models.ForeignKey(
        User,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='application_status_events',
    )
    note = models.CharField(max_length=500, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ('created_at', 'id')

    def __str__(self):
        return f"{self.application_id}: {self.previous_status} -> {self.new_status}"


class Interview(models.Model):
    STATUS_CHOICES = (
        ('scheduled', 'Scheduled'),
        ('completed', 'Completed'),
        ('cancelled', 'Cancelled'),
    )
    application = models.ForeignKey(
        Application,
        on_delete=models.CASCADE,
        related_name='interviews',
    )
    scheduled_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        related_name='scheduled_interviews',
    )
    scheduled_at = models.DateTimeField()
    duration_minutes = models.PositiveSmallIntegerField(
        default=30,
        validators=(MinValueValidator(15), MaxValueValidator(240)),
    )
    location = models.CharField(max_length=255, blank=True)
    meeting_url = models.URLField(blank=True)
    notes = models.TextField(blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='scheduled')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ('scheduled_at', 'id')

    def __str__(self):
        return f"{self.application_id} interview at {self.scheduled_at}"


class Notification(models.Model):
    recipient = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='notifications',
    )
    title = models.CharField(max_length=160)
    message = models.CharField(max_length=500)
    link = models.CharField(max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    read_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ('-created_at', '-id')
        indexes = (
            models.Index(fields=('recipient', 'read_at', 'created_at')),
        )

    def __str__(self):
        return f"{self.recipient.username}: {self.title}"


class Placement(models.Model):
    student = models.OneToOneField(StudentProfile, on_delete=models.CASCADE, related_name='placement')
    job = models.ForeignKey(Job, on_delete=models.CASCADE)
    package_offered = models.CharField(max_length=100)
    placed_on = models.DateField(auto_now_add=True)

    def __str__(self):
        return f"{self.student.user.username} placed at {self.job.company.name}"
