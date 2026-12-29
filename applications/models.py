from django.core.exceptions import ValidationError
from django.core.validators import FileExtensionValidator
from django.db import models
from cloudinary_storage.storage import RawMediaCloudinaryStorage

from .geo import zone_for



def validate_file_size(value):
    max_size_mb = 5
    if value.size > max_size_mb * 1024 * 1024:
        raise ValidationError(f"File size must not exceed {max_size_mb}MB.")


class Application(models.Model):
    class Status(models.TextChoices):
        PENDING = 'pending', 'Pending'
        SHORTLISTED = 'shortlisted', 'Shortlisted'
        APPROVED = 'approved', 'Approved'

    class Track(models.TextChoices):
        FINANCE = 'finance', 'Finance'
        TECHNOLOGY = 'technology', 'Technology'
        LAW = 'law', 'Law'

    class AcademicStatus(models.TextChoices):
        UNDERGRADUATE = 'undergraduate', 'Undergraduate'
        GRADUATE = 'graduate', 'Graduate'

    class CgpaScale(models.TextChoices):
        FIVE = '5.0', '5.0'
        FOUR = '4.0', '4.0'

    # Reporting fields (blank on applications received before they were added)
    programme = models.ForeignKey(
        'programmes.Programme', null=True, blank=True,
        on_delete=models.PROTECT,  # a programme with applications can't be deleted: keeps history
        related_name='applications',
    )
    track = models.CharField(max_length=20, choices=Track.choices, blank=True)
    country = models.CharField(max_length=100, blank=True)
    state = models.CharField(max_length=100, blank=True)
    academic_status = models.CharField(max_length=20, choices=AcademicStatus.choices, blank=True)
    cgpa_scale = models.CharField(max_length=3, choices=CgpaScale.choices, blank=True)

    # Personal Information
    full_name = models.CharField(max_length=255)
    email = models.EmailField()
    phone_number = models.CharField(max_length=20)
    date_of_birth = models.DateField()

    statement_of_purpose = models.FileField(
    upload_to='applications/statement_of_purpose',
    storage=RawMediaCloudinaryStorage(),
    max_length=500,
    validators=[
        FileExtensionValidator(allowed_extensions=['pdf']),
        validate_file_size,
    ],
)

    passport_photo = models.ImageField(
    upload_to='applications/passport_photos/',
    max_length=500,
    validators=[
        FileExtensionValidator(allowed_extensions=['jpg', 'jpeg', 'png']),
        validate_file_size,
    ],
)

    cv_transcript = models.FileField(
    upload_to='applications/cv_transcripts/',
    storage=RawMediaCloudinaryStorage(),
    max_length=500,
    validators=[
        FileExtensionValidator(allowed_extensions=['pdf']),
        validate_file_size,
    ],
)

    status = models.CharField(
        max_length=15,
        choices=Status.choices,
        default=Status.PENDING,
    )

    university = models.CharField(max_length=255, blank=True)
    level = models.CharField(max_length=50, blank=True, help_text="e.g. 300 Level, Year 3")
    cgpa = models.CharField(max_length=255, blank=True)
    course_of_study = models.CharField(max_length=255, blank=True)

    

    date_applied = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-date_applied']

    @property
    def geopolitical_zone(self):
        return zone_for(self.country, self.state)

    def __str__(self):
        return f"{self.full_name} ({self.status})"