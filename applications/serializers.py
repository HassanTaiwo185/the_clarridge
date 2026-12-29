from rest_framework import serializers
from .geo import zone_for
from programmes.models import Programme
from .models import Application


class ApplicationSerializer(serializers.ModelSerializer):
    geopolitical_zone = serializers.ReadOnlyField()

    class Meta:
        model = Application
        fields = [
            'id',
            'geopolitical_zone',
            'programme',
            'track',
            'country',
            'state',
            'academic_status',
            'cgpa_scale',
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

    def validate_programme(self, value):
        if value is not None and value.status != 'open':
            raise serializers.ValidationError('Applications for this programme are not open.')
        return value

    def validate(self, attrs):
        # Only checked when a scale is sent, so an older copy of the website can still submit
        scale = attrs.get('cgpa_scale')
        if scale:
            try:
                cgpa = float(attrs.get('cgpa', '').strip())
            except ValueError:
                raise serializers.ValidationError({'cgpa': 'Enter your CGPA as a number, e.g. 4.25.'})
            if not 0 <= cgpa <= float(scale):
                raise serializers.ValidationError({'cgpa': f'CGPA must be between 0 and {scale}.'})
            attrs['cgpa'] = f'{cgpa:.2f}'
        if attrs.get('country') == 'Nigeria' and attrs.get('state') and not zone_for('Nigeria', attrs['state']):
            raise serializers.ValidationError({'state': 'Choose a state from the list.'})
        return attrs

    def validate_statement_of_purpose(self, value):
        return require_real_pdf(value, 'statement of purpose')

    def validate_cv_transcript(self, value):
        return require_real_pdf(value, 'CV / transcript')

    class Meta:
        model = Application
        fields = [
            'programme',
            'track',
            'country',
            'state',
            'academic_status',
            'cgpa_scale',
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