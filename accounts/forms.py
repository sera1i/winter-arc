from django import forms
from django.contrib.auth.forms import UserCreationForm
from core.utils import validate_timezone_name
from .models import CustomUser, Profile

class CustomUserCreationForm(UserCreationForm):
    display_name = forms.CharField(
        max_length=255,
        required=False,
        label="Display Name",
        widget=forms.TextInput(attrs={
            'placeholder': 'e.g. Knight of the North',
            'autocomplete': 'nickname'
        }),
        help_text="Optional public moniker shown on your dashboard and rankings."
    )

    class Meta(UserCreationForm.Meta):
        model = CustomUser
        fields = ('username', 'display_name', 'email')

    def save(self, commit=True):
        user = super().save(commit=commit)
        display_name = self.cleaned_data.get('display_name', '').strip()
        if commit:
            profile, _ = Profile.objects.get_or_create(user=user)
            if display_name:
                profile.display_name = display_name
                profile.save(update_fields=['display_name'])
        return user

class ProfileUpdateForm(forms.ModelForm):
    MAX_AVATAR_BYTES = 5 * 1024 * 1024

    class Meta:
        model = Profile
        fields = ['display_name', 'avatar', 'timezone', 'bio']
        widgets = {
            'bio': forms.Textarea(attrs={'rows': 3}),
        }

    def clean_timezone(self):
        tz = (self.cleaned_data.get('timezone') or '').strip()
        if tz and not validate_timezone_name(tz):
            raise forms.ValidationError('Please enter a valid IANA timezone name (e.g., Asia/Kolkata or UTC).')
        return tz or 'Asia/Kolkata'

    def clean_avatar(self):
        avatar = self.cleaned_data.get('avatar')
        if avatar and getattr(avatar, 'size', 0) > self.MAX_AVATAR_BYTES:
            raise forms.ValidationError('Avatar image must be 5 MB or smaller.')
        return avatar
