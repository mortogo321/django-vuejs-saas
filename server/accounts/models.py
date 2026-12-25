from django.contrib.auth.models import AbstractUser


class User(AbstractUser):
    """The user of Django, without changes yet. Moving to an own model later is hard."""
