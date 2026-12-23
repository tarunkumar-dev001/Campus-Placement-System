import io
import os
import tempfile
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.core.management.base import CommandError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.utils import timezone
from rest_framework.test import APIClient
import pymupdf

from ml_engine.resume_parser import parse_resume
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


class PlacementApiTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.student_user = User.objects.create_user(
            username="student-test",
            password="TestPassword!2026",
            role="student",
        )
        self.student = StudentProfile.objects.create(
            user=self.student_user,
            first_name="Sam",
            last_name="Student",
            major="Computer Science",
        )
        self.recruiter_user = User.objects.create_user(
            username="recruiter-test",
            password="TestPassword!2026",
            role="recruiter",
        )
        self.company = Company.objects.create(user=self.recruiter_user, name="Test Company")
        self.job = Job.objects.create(
            company=self.company,
            title="Junior Developer",
            description="Build useful software.",
            required_skills="python, django",
            location="Remote",
        )

    def test_role_permissions_reject_recruiter_from_student_profile(self):
        self.client.force_authenticate(self.recruiter_user)

        response = self.client.get("/api/student/profile/")

        self.assertEqual(response.status_code, 403)

    def test_student_cannot_reassign_profile_owner(self):
        other_user = User.objects.create_user(
            username="other-student",
            password="TestPassword!2026",
            role="student",
        )
        self.client.force_authenticate(self.student_user)

        response = self.client.patch(
            "/api/student/profile/",
            {"user": other_user.pk, "major": "Software Engineering"},
        )

        self.assertEqual(response.status_code, 200)
        self.student.refresh_from_db()
        self.assertEqual(self.student.user_id, self.student_user.pk)
        self.assertEqual(self.student.major, "Software Engineering")

    def test_student_cannot_apply_twice_and_status_is_server_controlled(self):
        self.client.force_authenticate(self.student_user)
        payload = {"job": self.job.pk, "status": "selected"}

        first_response = self.client.post("/api/student/jobs/apply/", payload)
        second_response = self.client.post("/api/student/jobs/apply/", payload)

        self.assertEqual(first_response.status_code, 201)
        self.assertEqual(first_response.data["status"], "applied")
        self.assertEqual(second_response.status_code, 400)
        self.assertEqual(Application.objects.count(), 1)

    def test_only_job_owner_can_change_application_status(self):
        application = Application.objects.create(student=self.student, job=self.job)
        another_recruiter = User.objects.create_user(
            username="another-recruiter",
            password="TestPassword!2026",
            role="recruiter",
        )
        Company.objects.create(user=another_recruiter, name="Another Company")
        self.client.force_authenticate(another_recruiter)

        response = self.client.patch(
            f"/api/recruiter/applications/{application.pk}/status/",
            {"status": "shortlisted"},
        )

        self.assertEqual(response.status_code, 404)
        application.refresh_from_db()
        self.assertEqual(application.status, "applied")

    def test_job_owner_can_change_application_status(self):
        application = Application.objects.create(student=self.student, job=self.job)
        self.client.force_authenticate(self.recruiter_user)

        response = self.client.patch(
            f"/api/recruiter/applications/{application.pk}/status/",
            {"status": "shortlisted"},
        )

        self.assertEqual(response.status_code, 200)
        application.refresh_from_db()
        self.assertEqual(application.status, "shortlisted")

    def test_recruiter_job_list_includes_application_summary_counts(self):
        Application.objects.create(student=self.student, job=self.job)
        another_student_user = User.objects.create_user(
            username="another-student",
            password="TestPassword!2026",
            role="student",
        )
        another_student = StudentProfile.objects.create(
            user=another_student_user,
            first_name="Another",
            last_name="Student",
            major="Information Technology",
        )
        Application.objects.create(
            student=another_student,
            job=self.job,
            status="shortlisted",
        )
        self.client.force_authenticate(self.recruiter_user)

        response = self.client.get("/api/recruiter/jobs/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["count"], 1)
        self.assertEqual(response.data["results"][0]["application_count"], 2)
        self.assertEqual(response.data["results"][0]["new_application_count"], 1)

    def test_demo_seed_command_is_repeatable(self):
        call_command("seed_demo_data", stdout=None)
        initial_user_count = User.objects.count()
        initial_application_count = Application.objects.count()
        demo_job = Job.objects.get(
            company__user__username="recruiter.demo",
            title="Junior Data Analyst",
        )
        demo_job.is_active = False
        demo_job.save(update_fields=["is_active"])

        call_command("seed_demo_data", stdout=None)

        self.assertEqual(User.objects.count(), initial_user_count)
        self.assertEqual(Application.objects.count(), initial_application_count)
        demo_job.refresh_from_db()
        self.assertFalse(demo_job.is_active)
        self.assertTrue(User.objects.get(username="student.demo").check_password("StudentDemo!2026"))
        self.assertEqual(Job.objects.filter(company__user__username="recruiter.demo").count(), 4)
        self.assertEqual(StudentProfile.objects.filter(user__username__startswith="student.demo").count(), 10)
        self.assertEqual(User.objects.filter(username__startswith="recruiter.demo").count(), 5)

    def test_public_demo_disables_account_registration(self):
        with override_settings(PUBLIC_DEMO_MODE=True):
            student_response = self.client.post(
                "/api/auth/register/student/",
                {},
                format="json",
            )
            recruiter_response = self.client.post(
                "/api/auth/register/recruiter/",
                {},
                format="json",
            )

        self.assertEqual(student_response.status_code, 403)
        self.assertEqual(recruiter_response.status_code, 403)
        self.assertEqual(User.objects.count(), 2)

    def test_public_demo_seed_creates_staff_non_superuser_admin(self):
        self.student_user.delete()
        self.recruiter_user.delete()
        with override_settings(PUBLIC_DEMO_MODE=True):
            call_command("seed_demo_data", public_demo=True, stdout=None)

        administrator = User.objects.get(username="demo.admin")
        self.assertTrue(administrator.is_staff)
        self.assertFalse(administrator.is_superuser)
        self.assertTrue(administrator.check_password("AdminDemo!2026"))

        self.client.force_authenticate(administrator)
        response = self.client.get("/api/admin/dashboard/")
        self.assertEqual(response.status_code, 200)

    def test_public_demo_seed_refuses_existing_non_demo_accounts(self):
        with override_settings(PUBLIC_DEMO_MODE=True):
            with self.assertRaisesMessage(
                CommandError,
                "non-demo accounts: recruiter-test, student-test",
            ):
                call_command("seed_demo_data", public_demo=True, stdout=None)

        self.assertFalse(User.objects.filter(username="student.demo").exists())

    def test_public_seed_requires_explicit_public_demo_flag(self):
        with override_settings(PUBLIC_DEMO_MODE=True):
            with self.assertRaises(CommandError):
                call_command("seed_demo_data", stdout=None)

        self.assertFalse(User.objects.filter(username="student.demo").exists())

    def test_public_demo_reset_refuses_to_run_outside_public_mode(self):
        with self.assertRaises(CommandError):
            call_command(
                "reset_public_demo",
                confirm="RESET_PUBLIC_DEMO",
                stdout=None,
            )

        self.assertEqual(User.objects.count(), 2)

    def test_public_demo_reset_refuses_sqlite_database(self):
        with override_settings(PUBLIC_DEMO_MODE=True, DEBUG=False):
            with self.assertRaisesMessage(
                CommandError,
                "The public demo reset requires its PostgreSQL database.",
            ):
                call_command(
                    "reset_public_demo",
                    confirm="RESET_PUBLIC_DEMO",
                    stdout=None,
                )

        self.assertEqual(User.objects.count(), 2)

    def test_resume_parser_accepts_storage_file_stream(self):
        pdf_document = pymupdf.open()
        page = pdf_document.new_page()
        page.insert_text((72, 72), "Python Django SQL")
        resume_stream = io.BytesIO(pdf_document.tobytes())
        pdf_document.close()

        parsed_resume = parse_resume(resume_stream)

        self.assertEqual(set(parsed_resume["skills"]), {"python", "django", "sql"})

    def test_public_demo_rejects_resume_uploads(self):
        self.client.force_authenticate(self.student_user)
        with override_settings(PUBLIC_DEMO_MODE=True):
            response = self.client.patch(
                "/api/student/profile/",
                {
                    "resume": SimpleUploadedFile(
                        "resume.pdf",
                        b"%PDF-1.4 test content",
                        content_type="application/pdf",
                    ),
                },
                format="multipart",
            )

        self.assertEqual(response.status_code, 403)
        self.assertFalse(self.student.resume)

    def test_new_superusers_receive_admin_role(self):
        administrator = User.objects.create_superuser(
            username="new-admin",
            password="AdminPassword!2026",
        )

        self.assertEqual(administrator.role, "admin")

    def test_resume_download_is_private_and_validates_pdf_content(self):
        other_user = User.objects.create_user(
            username="other-student",
            password="TestPassword!2026",
            role="student",
        )
        other_profile = StudentProfile.objects.create(
            user=other_user,
            first_name="Other",
            last_name="Student",
            major="Information Technology",
        )

        with tempfile.TemporaryDirectory() as media_root:
            with override_settings(MEDIA_ROOT=media_root):
                other_profile.resume.name = "resumes/private.pdf"
                other_profile.save(update_fields=["resume"])
                os.makedirs(os.path.dirname(other_profile.resume.path), exist_ok=True)
                with open(other_profile.resume.path, "wb") as resume_file:
                    resume_file.write(b"%PDF-1.4 private test resume")

                self.client.force_authenticate(self.student_user)
                response = self.client.get(
                    f"/api/student/profiles/{other_profile.pk}/resume/"
                )
                self.assertEqual(response.status_code, 403)

                self.client.force_authenticate(other_user)
                response = self.client.get(
                    f"/api/student/profiles/{other_profile.pk}/resume/"
                )
                self.assertEqual(response.status_code, 200)
                self.assertEqual(b"".join(response.streaming_content), b"%PDF-1.4 private test resume")

                self.client.force_authenticate(self.student_user)
                response = self.client.patch(
                    "/api/student/profile/",
                    {
                        "resume": SimpleUploadedFile(
                            "not-a-real-pdf.pdf",
                            b"not a PDF",
                            content_type="application/pdf",
                        )
                    },
                    format="multipart",
                )
                self.assertEqual(response.status_code, 400)
                response = self.client.patch(
                    "/api/student/profile/",
                    {
                        "resume": SimpleUploadedFile(
                            "corrupt.pdf",
                            b"%PDF-1.4 invalid content",
                            content_type="application/pdf",
                        )
                    },
                    format="multipart",
                )
                self.assertEqual(response.status_code, 400)

    def test_recommendations_render_private_resume_links_without_exposing_files(self):
        self.student.skills = "python, django"
        self.student.resume.name = "resumes/candidate.pdf"
        self.student.save(update_fields=["skills", "resume"])
        self.client.force_authenticate(self.recruiter_user)

        response = self.client.get(
            f"/api/recruiter/jobs/{self.job.pk}/recommendations/"
        )

        self.assertEqual(response.status_code, 200)
        candidate = next(item for item in response.data if item["id"] == self.student.pk)
        self.assertTrue(candidate["resume"].endswith(
            f"/api/student/profiles/{self.student.pk}/resume/"
        ))
        resume_response = self.client.get(candidate["resume"])
        self.assertEqual(resume_response.status_code, 403)

    def test_application_creation_records_history_and_notifies_recruiter(self):
        self.client.force_authenticate(self.student_user)

        response = self.client.post(
            "/api/student/jobs/apply/",
            {"job": self.job.pk},
        )

        self.assertEqual(response.status_code, 201)
        application = Application.objects.get(pk=response.data["id"])
        self.assertEqual(
            application.status_events.get().new_status,
            "applied",
        )
        self.assertTrue(
            Notification.objects.filter(
                recipient=self.recruiter_user,
                title="New application received",
            ).exists()
        )

    def test_status_change_records_note_and_notifies_student(self):
        application = Application.objects.create(student=self.student, job=self.job)
        self.client.force_authenticate(self.recruiter_user)

        response = self.client.patch(
            f"/api/recruiter/applications/{application.pk}/status/",
            {"status": "shortlisted", "note": "Strong portfolio"},
        )

        self.assertEqual(response.status_code, 200)
        event = application.status_events.get()
        self.assertEqual(event.new_status, "shortlisted")
        self.assertEqual(event.note, "Strong portfolio")
        self.assertTrue(
            Notification.objects.filter(
                recipient=self.student_user,
                title="Application status updated",
            ).exists()
        )

    def test_student_cannot_read_or_mark_another_users_notification(self):
        notification = Notification.objects.create(
            recipient=self.recruiter_user,
            title="Private",
            message="This belongs to the recruiter.",
        )
        self.client.force_authenticate(self.student_user)

        list_response = self.client.get("/api/notifications/")
        detail_response = self.client.patch(
            f"/api/notifications/{notification.pk}/read/",
        )

        self.assertEqual(list_response.data["count"], 0)
        self.assertEqual(detail_response.status_code, 404)
        notification.refresh_from_db()
        self.assertIsNone(notification.read_at)

    def test_recruiter_can_schedule_interview_and_student_can_view_it(self):
        application = Application.objects.create(student=self.student, job=self.job)
        self.client.force_authenticate(self.recruiter_user)

        response = self.client.post(
            f"/api/applications/{application.pk}/interviews/",
            {
                "scheduled_at": (timezone.now() + timedelta(days=2)).isoformat(),
                "duration_minutes": 45,
                "location": "Online",
                "meeting_url": "https://example.test/meeting",
            },
        )

        self.assertEqual(response.status_code, 201)
        application.refresh_from_db()
        self.assertEqual(application.status, "interview_scheduled")
        self.assertTrue(application.status_events.filter(new_status="interview_scheduled").exists())
        interview = Interview.objects.get(application=application)
        self.assertEqual(interview.duration_minutes, 45)
        notification = Notification.objects.get(
            recipient=self.student_user,
            title="Interview scheduled",
        )
        self.assertIn("UTC", notification.message)

        self.client.force_authenticate(self.student_user)
        list_response = self.client.get(
            f"/api/applications/{application.pk}/interviews/",
        )
        self.assertEqual(list_response.data["count"], 1)

    def test_interview_schedule_rejects_past_times_and_other_recruiter_access(self):
        application = Application.objects.create(student=self.student, job=self.job)
        self.client.force_authenticate(self.recruiter_user)
        past_response = self.client.post(
            f"/api/applications/{application.pk}/interviews/",
            {
                "scheduled_at": (timezone.now() - timedelta(hours=1)).isoformat(),
                "duration_minutes": 30,
            },
        )
        self.assertEqual(past_response.status_code, 400)
        self.assertEqual(Interview.objects.count(), 0)

        other_recruiter = User.objects.create_user(
            username="other-recruiter",
            password="TestPassword!2026",
            role="recruiter",
        )
        Company.objects.create(user=other_recruiter, name="Other Company")
        self.client.force_authenticate(other_recruiter)
        response = self.client.get(
            f"/api/applications/{application.pk}/interviews/",
        )
        self.assertEqual(response.status_code, 404)

    def test_admin_dashboard_and_eligible_placements_are_consistent(self):
        administrator = User.objects.create_superuser(
            username="placement-admin-test",
            password="AdminPassword!2026",
        )
        Application.objects.create(
            student=self.student,
            job=self.job,
            status="selected",
        )
        self.client.force_authenticate(administrator)

        dashboard_response = self.client.get("/api/admin/dashboard/")
        eligible_response = self.client.get("/api/admin/placements/eligible/")

        self.assertEqual(dashboard_response.data["total_students"], 1)
        self.assertEqual(dashboard_response.data["total_placements"], 0)
        self.assertEqual(dashboard_response.data["application_statuses"]["selected"], 1)
        self.assertEqual(eligible_response.data["count"], 1)
        self.assertEqual(eligible_response.data["results"][0]["student"], self.student.pk)

    def test_admin_can_moderate_users_and_jobs_without_deleting_them(self):
        administrator = User.objects.create_superuser(
            username="placement-admin-test",
            password="AdminPassword!2026",
        )
        self.client.force_authenticate(administrator)

        user_response = self.client.patch(
            f"/api/admin/users/{self.student_user.pk}/status/",
            {"is_active": False},
        )
        job_response = self.client.patch(
            f"/api/admin/jobs/{self.job.pk}/status/",
            {"is_active": False},
        )

        self.assertEqual(user_response.status_code, 200)
        self.assertEqual(job_response.status_code, 200)
        self.student_user.refresh_from_db()
        self.job.refresh_from_db()
        self.assertFalse(self.student_user.is_active)
        self.assertFalse(self.job.is_active)
        self.assertTrue(Job.objects.filter(pk=self.job.pk).exists())

    def test_admin_cannot_suspend_superuser_or_self(self):
        administrator = User.objects.create_superuser(
            username="placement-admin-test",
            password="AdminPassword!2026",
        )
        self.client.force_authenticate(administrator)

        response = self.client.patch(
            f"/api/admin/users/{administrator.pk}/status/",
            {"is_active": False},
        )

        self.assertEqual(response.status_code, 400)
        administrator.refresh_from_db()
        self.assertTrue(administrator.is_active)

    def test_admin_placement_requires_selected_application_and_exports_safe_csv(self):
        administrator = User.objects.create_superuser(
            username="placement-admin-test",
            password="AdminPassword!2026",
        )
        application = Application.objects.create(
            student=self.student,
            job=self.job,
            status="applied",
        )
        self.client.force_authenticate(administrator)

        invalid_response = self.client.post(
            "/api/admin/placements/",
            {
                "student": self.student.pk,
                "job": self.job.pk,
                "package_offered": "9 LPA",
            },
        )
        application.status = "selected"
        application.save(update_fields=["status"])
        valid_response = self.client.post(
            "/api/admin/placements/",
            {
                "student": self.student.pk,
                "job": self.job.pk,
                "package_offered": "=1+1",
            },
        )
        export_response = self.client.get("/api/admin/placements/export/")

        self.assertEqual(invalid_response.status_code, 400)
        self.assertEqual(valid_response.status_code, 201)
        self.assertEqual(Placement.objects.count(), 1)
        self.assertIn(b"'=1+1", export_response.content)
