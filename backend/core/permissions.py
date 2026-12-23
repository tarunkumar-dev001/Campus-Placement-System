from rest_framework.permissions import BasePermission


class HasRole(BasePermission):
    role = None

    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
            and request.user.role == self.role
        )


class IsStudent(HasRole):
    role = 'student'


class IsRecruiter(HasRole):
    role = 'recruiter'
