from rest_framework import serializers
from programmes.models import Programme
from .models import Application


class ApplicationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Application
        fields = [
            'id',
            'programme',
            'full_name',
            'email',
            'phone_number',
            'date_of_birth',
            'statement_of_purpose',
            'passport_photo',
            'cv_transcript',
            'status',
            'date_applied',
            'university',
            'level',
            'course_of_study',
            'cgpa',
        ]
        read_only_fields = ['id', 'date_applied']


def require_real_pdf(upload, label):
    """The model only checks the .pdf extension; also check the file actually starts like a PDF."""
    position = upload.tell() if hasattr(upload, 'tell') else 0
    upload.seek(0)
    header = upload.read(5)
    upload.seek(position)
    if header != b'%PDF-':
        name = getattr(upload, 'name', '') or 'This file'
        raise serializers.ValidationError(
            f'Your {label} ("{name}") isn\'t a real PDF file, even though its name ends in .pdf. '
            f'Please open it and use "Save as PDF" or "Export to PDF", then upload the new file.'
        )
    return upload


class ApplicationCreateSerializer(serializers.ModelSerializer):
    """Public-facing: excludes status so applicants can't set their own status."""

    # No programme, no application (the model stays nullable so old records remain valid)
    programme = serializers.PrimaryKeyRelatedField(
        queryset=Programme.objects.all(),
        error_messages={'required': 'Choose the programme you are applying to.',
                        'null': 'Choose the programme you are applying to.'},
    )

    # The form requires these, so the server does too
    university = serializers.CharField(max_length=255)
    level = serializers.CharField(max_length=50)
    cgpa = serializers.CharField(max_length=255)
    course_of_study = serializers.CharField(max_length=255)

    def validate_programme(self, value):
        if value is not None and value.status != 'open':
            raise serializers.ValidationError('Applications for this programme are not open.')
        return value

    def validate_statement_of_purpose(self, value):
        return require_real_pdf(value, 'statement of purpose')

    def validate_cv_transcript(self, value):
        return require_real_pdf(value, 'CV / transcript')

    class Meta:
        model = Application
        fields = [
            'programme',
            'full_name',
            'email',
            'phone_number',
            'date_of_birth',
            'statement_of_purpose',
            'passport_photo',
            'cv_transcript',
            'university',
            'level',
            'course_of_study',
            'cgpa',
        ]