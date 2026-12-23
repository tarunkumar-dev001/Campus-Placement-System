from datetime import timedelta

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from core.models import (
    Application,
    ApplicationStatusEvent,
    Company,
    Interview,
    Job,
    Placement,
    StudentProfile,
    User,
)


DEMO_STUDENTS = (
    ("Aarav", "Sharma", "Computer Science", "B.Tech", "2026", "8.70", "python, django, sql, machine learning, pandas, git"),
    ("Mira", "Rao", "Information Technology", "B.Tech", "2026", "9.10", "javascript, react, html, css, node.js, sql"),
    ("Kabir", "Mehta", "Electronics", "B.E.", "2025", "8.30", "python, embedded systems, c++, linux, iot"),
    ("Ananya", "Iyer", "Computer Science", "B.Tech", "2026", "8.90", "java, spring boot, sql, rest apis, git"),
    ("Rohan", "Patel", "Data Science", "B.Sc.", "2025", "8.50", "python, machine learning, pandas, statistics"),
    ("Diya", "Nair", "Information Technology", "B.Tech", "2026", "9.20", "react, typescript, accessibility, css, git"),
    ("Ishaan", "Verma", "Computer Science", "B.Tech", "2025", "8.10", "python, django, postgresql, docker"),
    ("Sara", "Khan", "Business Analytics", "BBA", "2026", "8.80", "sql, excel, power bi, communication"),
    ("Dev", "Kulkarni", "Mechanical Engineering", "B.E.", "2025", "7.90", "python, cad, analytics, project management"),
    ("Nisha", "Reddy", "Computer Science", "B.Tech", "2026", "9.00", "java, javascript, react, testing, sql"),
)

DEMO_COMPANIES = (
    ("Northstar Analytics", "A product-led team building practical data tools.", "Bengaluru, India"),
    ("BlueOak Digital", "A collaborative studio creating accessible digital products.", "Pune, India"),
    ("Vertex Systems", "Engineering reliable cloud and platform software.", "Hyderabad, India"),
    ("BrightPath Consulting", "Helping teams make confident, data-informed decisions.", "Mumbai, India"),
    ("Greenfield Labs", "Building useful technology for a more sustainable future.", "Remote, India"),
)

JOB_TEMPLATES = (
    ("Graduate Software Engineer", "Build, test, and improve customer-facing software with an experienced product team.", "python, java, git, problem solving", "Fresher", "6-9 LPA"),
    ("Junior Data Analyst", "Turn operational and product data into clear insights, dashboards, and recommendations.", "python, sql, pandas, analytics", "Fresher", "7-10 LPA"),
    ("Frontend Developer", "Create responsive, accessible interfaces and collaborate closely with design and backend teams.", "javascript, react, html, css", "0-1 years", "7-11 LPA"),
    ("Associate QA Engineer", "Help deliver dependable releases through thoughtful test planning and automation.", "testing, python, selenium, api testing", "Fresher", "5-8 LPA"),
)

APPLICATION_STATUSES = (
    "applied",
    "interview_scheduled",
    "selected",
    "applied",
    "rejected",
    "selected",
    "shortlisted",
    "applied",
    "interview_scheduled",
    "selected",
)

PUBLIC_DEMO_USERNAMES = frozenset({
    "demo.admin",
    *(f"student.demo{suffix}" for suffix in ("", *range(2, 11))),
    *(f"recruiter.demo{suffix}" for suffix in ("", *range(2, 6))),
})


class Command(BaseCommand):
    help = "Create or refresh the local demo accounts, jobs, applications, and placements."

    def add_arguments(self, parser):
        parser.add_argument(
            "--public-demo",
            action="store_true",
            help="Seed the isolated public demo accounts and non-superuser demo admin.",
        )

    @transaction.atomic
    def handle(self, *args, **options):
        if settings.PUBLIC_DEMO_MODE != options["public_demo"]:
            raise CommandError(
                "Use --public-demo only when PUBLIC_DEMO_MODE is enabled; "
                "public demo instances require this flag."
            )
        if options["public_demo"]:
            unexpected_usernames = list(
                User.objects.exclude(username__in=PUBLIC_DEMO_USERNAMES)
                .order_by("username")
                .values_list("username", flat=True)
            )
            if unexpected_usernames:
                raise CommandError(
                    "Public demo seeding stopped because the database contains "
                    "non-demo accounts: " + ", ".join(unexpected_usernames)
                )

        student_password = "StudentDemo!2026"
        recruiter_password = "RecruiterDemo!2026"
        students = []

        for index, (first_name, last_name, major, degree, graduation_year, gpa, skills) in enumerate(
            DEMO_STUDENTS,
            start=1,
        ):
            username = "student.demo" if index == 1 else f"student.demo{index}"
            user, _ = User.objects.get_or_create(
                username=username,
                defaults={
                    "email": f"{username}@example.test",
                    "role": "student",
                },
            )
            if user.role != "student":
                raise CommandError(
                    f"'{username}' exists with a different role; demo data was not changed."
                )
            user.email = f"{username}@example.test"
            user.set_password(student_password)
            user.save()
            profile, _ = StudentProfile.objects.update_or_create(
                user=user,
                defaults={
                    "first_name": first_name,
                    "last_name": last_name,
                    "major": major,
                    "degree": degree,
                    "graduation_year": int(graduation_year),
                    "gpa": gpa,
                    "skills": skills,
                },
            )
            students.append(profile)

        companies = []
        for index, (name, description, location) in enumerate(DEMO_COMPANIES, start=1):
            username = "recruiter.demo" if index == 1 else f"recruiter.demo{index}"
            recruiter, _ = User.objects.get_or_create(
                username=username,
                defaults={
                    "email": f"{username}@example.test",
                    "role": "recruiter",
                },
            )
            if recruiter.role != "recruiter":
                raise CommandError(
                    f"'{username}' exists with a different role; demo data was not changed."
                )
            recruiter.email = f"{username}@example.test"
            recruiter.set_password(recruiter_password)
            recruiter.save()
            company, _ = Company.objects.update_or_create(
                user=recruiter,
                defaults={
                    "name": name,
                    "description": description,
                    "website": "https://example.com",
                    "location": location,
                },
            )
            companies.append(company)

        jobs = []
        for company in companies:
            for title, description, skills, experience, salary in JOB_TEMPLATES:
                defaults = {
                    "description": description,
                    "required_skills": skills,
                    "experience_needed": experience,
                    "salary_package": salary,
                    "location": company.location,
                    "is_active": True,
                }
                job, created = Job.objects.get_or_create(
                    company=company,
                    title=title,
                    defaults=defaults,
                )
                if not created:
                    refreshed_fields = {
                        field: value
                        for field, value in defaults.items()
                        if field != "is_active"
                    }
                    for field, value in refreshed_fields.items():
                        setattr(job, field, value)
                    job.save(update_fields=tuple(refreshed_fields))
                jobs.append(job)

        seeded_applications = []
        for index, student in enumerate(students):
            for offset in (0, 7):
                job_index = (index + offset) % len(jobs)
                status = (
                    APPLICATION_STATUSES[index]
                    if offset == 0
                    else ("shortlisted" if index in (2, 6) else "applied")
                )
                application, _ = Application.objects.get_or_create(
                    student=student,
                    job=jobs[job_index],
                    defaults={
                        "status": status,
                        "cover_letter": (
                            f"I am interested in the {jobs[job_index].title} role "
                            "and would welcome the opportunity to contribute."
                        ),
                    },
                )
                seeded_applications.append(application)
                ApplicationStatusEvent.objects.get_or_create(
                    application=application,
                    new_status=application.status,
                    previous_status="",
                    defaults={
                        "changed_by": student.user,
                        "note": "Demo application history",
                    },
                )
                if application.status == "interview_scheduled":
                    Interview.objects.get_or_create(
                        application=application,
                        defaults={
                            "scheduled_by": application.job.company.user,
                            "scheduled_at": timezone.now() + timedelta(days=7 + index),
                            "duration_minutes": 30,
                            "location": "Online",
                            "meeting_url": "https://example.com/interview",
                            "notes": "Demo interview - join a few minutes early.",
                        },
                    )

        selected_application, _ = Application.objects.get_or_create(
            student=students[0],
            job=jobs[13],
            defaults={
                "status": "selected",
                "cover_letter": "I am excited to contribute to this team.",
            },
        )
        seeded_applications.append(selected_application)
        ApplicationStatusEvent.objects.get_or_create(
            application=selected_application,
            new_status=selected_application.status,
            previous_status="",
            defaults={
                "changed_by": students[0].user,
                "note": "Demo application history",
            },
        )

        for index, package in ((2, "9 LPA"), (5, "11 LPA"), (9, "10 LPA")):
            student = students[index]
            if Application.objects.filter(
                student=student,
                status="selected",
            ).exists():
                Placement.objects.get_or_create(
                    student=student,
                    defaults={
                        "job": Application.objects.filter(
                            student=student,
                            status="selected",
                        ).select_related("job").first().job,
                        "package_offered": package,
                    },
                )

        if options["public_demo"]:
            administrator, _ = User.objects.get_or_create(
                username="demo.admin",
                defaults={
                    "email": "demo.admin@example.test",
                    "role": "admin",
                    "is_staff": True,
                    "is_superuser": False,
                },
            )
            if administrator.role != "admin" or administrator.is_superuser:
                raise CommandError(
                    "'demo.admin' must be a non-superuser admin account; "
                    "public demo data was not changed."
                )
            administrator.email = "demo.admin@example.test"
            administrator.is_staff = True
            administrator.is_active = True
            administrator.set_password("AdminDemo!2026")
            administrator.save()

        self.stdout.write(self.style.SUCCESS(
            f"Demo data is ready: {len(students)} students, "
            f"{len(companies)} recruiters, {len(jobs)} jobs, "
            f"{len(seeded_applications)} applications."
        ))
        self.stdout.write("Students: student.demo, student.demo2 through student.demo10 / StudentDemo!2026")
        self.stdout.write("Recruiters: recruiter.demo through recruiter.demo5 / RecruiterDemo!2026")
        if options["public_demo"]:
            self.stdout.write("Public demo admin: demo.admin / AdminDemo!2026 (non-superuser)")
        else:
            self.stdout.write("Local administrator accounts are not modified.")
