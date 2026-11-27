from django import forms
from core.utils import validate_timezone_name
from .models import Arc

class ArcForm(forms.ModelForm):
    class Meta:
        model = Arc
        fields = ['name', 'objective', 'start_date', 'end_date', 'status', 'is_primary', 'timezone']
        widgets = {
            'start_date': forms.DateInput(attrs={'type': 'date'}),
            'end_date': forms.DateInput(attrs={'type': 'date'}),
            'objective': forms.Textarea(attrs={'rows': 4}),
        }

    def clean_timezone(self):
        tz = (self.cleaned_data.get('timezone') or '').strip()
        if tz and not validate_timezone_name(tz):
            raise forms.ValidationError('Please enter a valid IANA timezone name (e.g., UTC or Asia/Kolkata).')
        return tz or 'UTC'

    def clean(self):
        cleaned_data = super().clean()
        start_date = cleaned_data.get('start_date')
        end_date = cleaned_data.get('end_date')

        if start_date and end_date and start_date > end_date:
            self.add_error('start_date', 'Start date cannot be after end date.')
            self.add_error('end_date', 'End date cannot be before start date.')
            
        return cleaned_data
