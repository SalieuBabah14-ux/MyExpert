from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from core.models import Location
from .models import CustomerProfile, ExpertProfile, User


class EmailLoginForm(AuthenticationForm):
    username = forms.EmailField(
        label="Email Address",
        widget=forms.EmailInput(attrs={"class": "form-control", "placeholder": "you@example.com"}),
    )
    password = forms.CharField(
        widget=forms.PasswordInput(attrs={"class": "form-control", "placeholder": "Password"}),
    )


class CustomerRegisterForm(UserCreationForm):
    full_name = forms.CharField(max_length=150, widget=forms.TextInput(attrs={"class": "form-control"}))
    phone = forms.CharField(max_length=30, widget=forms.TextInput(attrs={"class": "form-control", "placeholder": "+232 76 ..."}))
    whatsapp_number = forms.CharField(max_length=30, required=False, widget=forms.TextInput(attrs={"class": "form-control"}))
    location = forms.ModelChoiceField(queryset=Location.objects.filter(is_active=True), required=False, widget=forms.Select(attrs={"class": "form-select"}))
    street_address = forms.CharField(max_length=255, required=False, widget=forms.TextInput(attrs={"class": "form-control"}))

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ("full_name", "email", "phone", "whatsapp_number", "location", "street_address", "password1", "password2")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name, field in self.fields.items():
            if not field.widget.attrs.get("class"):
                field.widget.attrs["class"] = "form-control"

    def save(self, commit=True):
        user = super().save(commit=False)
        user.username = self.cleaned_data["email"]
        user.email = self.cleaned_data["email"]
        user.phone = self.cleaned_data["phone"]
        user.whatsapp_number = self.cleaned_data.get("whatsapp_number", "")
        user.role = User.Role.CUSTOMER
        if commit:
            user.save()
            CustomerProfile.objects.create(
                user=user,
                full_name=self.cleaned_data["full_name"],
                location=self.cleaned_data.get("location"),
                street_address=self.cleaned_data.get("street_address", ""),
            )
        return user


class ExpertRegisterForm(UserCreationForm):
    full_name = forms.CharField(max_length=150, widget=forms.TextInput(attrs={"class": "form-control"}))
    gender = forms.ChoiceField(
        choices=[("", "Prefer not to say"), ("Male", "Male"), ("Female", "Female")],
        required=False,
        widget=forms.Select(attrs={"class": "form-select"}),
    )
    professional_title = forms.CharField(
        max_length=150,
        widget=forms.TextInput(attrs={"class": "form-control", "placeholder": "e.g. Licensed Electrician, Plumber, ICT Technician"}),
    )
    years_experience = forms.IntegerField(min_value=0, initial=2, widget=forms.NumberInput(attrs={"class": "form-control"}))
    phone = forms.CharField(max_length=30, widget=forms.TextInput(attrs={"class": "form-control", "placeholder": "+232 76 ..."}))
    whatsapp_number = forms.CharField(max_length=30, required=False, widget=forms.TextInput(attrs={"class": "form-control"}))
    location = forms.ModelChoiceField(queryset=Location.objects.filter(is_active=True), required=False, widget=forms.Select(attrs={"class": "form-select"}))
    bio = forms.CharField(required=False, widget=forms.Textarea(attrs={"class": "form-control", "rows": 3}))

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ("full_name", "gender", "professional_title", "years_experience", "email", "phone", "whatsapp_number", "location", "bio", "password1", "password2")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name, field in self.fields.items():
            if not field.widget.attrs.get("class"):
                field.widget.attrs["class"] = "form-control"

    def save(self, commit=True):
        user = super().save(commit=False)
        user.username = self.cleaned_data["email"]
        user.email = self.cleaned_data["email"]
        user.phone = self.cleaned_data["phone"]
        user.whatsapp_number = self.cleaned_data.get("whatsapp_number", "")
        user.role = User.Role.EXPERT
        if commit:
            user.save()
            ExpertProfile.objects.create(
                user=user,
                full_name=self.cleaned_data["full_name"],
                gender=self.cleaned_data.get("gender", ""),
                professional_title=self.cleaned_data["professional_title"],
                years_experience=self.cleaned_data["years_experience"],
                location=self.cleaned_data.get("location"),
                bio=self.cleaned_data.get("bio", ""),
            )
        return user
