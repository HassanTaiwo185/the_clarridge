from rest_framework import serializers
from .models import Application


class ApplicationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Application
        fields = [
            'id',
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


def require_real_pdf(upload):
    """The model only checks the .pdf extension; also check the file actually starts like a PDF."""
    position = upload.tell() if hasattr(upload, 'tell') else 0
    upload.seek(0)
    header = upload.read(5)
    upload.seek(position)
    if header != b'%PDF-':
        raise serializers.ValidationError('This file is not a valid PDF.')
    return upload


class ApplicationCreateSerializer(serializers.ModelSerializer):
    """Public-facing: excludes status so applicants can't set their own status."""

    def validate_statement_of_purpose(self, value):
        return require_real_pdf(value)

    def validate_cv_transcript(self, value):
        return require_real_pdf(value)

    class Meta:
        model = Application
        fields = [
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