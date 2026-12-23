from .models import ApplicationStatusEvent, Notification


def record_application_status(application, previous_status, changed_by, note=''):
    return ApplicationStatusEvent.objects.create(
        application=application,
        previous_status=previous_status,
        new_status=application.status,
        changed_by=changed_by,
        note=note,
    )


def notify_user(recipient, title, message, link=''):
    return Notification.objects.create(
        recipient=recipient,
        title=title,
        message=message,
        link=link,
    )
