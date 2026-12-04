from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers

from .models import User

SELF_SERVICE_ROLES = ("lawyer", "student", "researcher")  # admin only via admin API


class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True)
    role = serializers.ChoiceField(choices=SELF_SERVICE_ROLES, default="lawyer")

    class Meta:
        model = User
        fields = ("email", "password", "full_name", "role", "language")

    def validate_email(self, v):
        v = v.lower()
        if User.objects.filter(email=v).exists():
            raise serializers.ValidationError("exists")
        return v

    def validate_password(self, v):
        validate_password(v)
        return v

    def create(self, data):
        return User.objects.create_user(**data)


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ("id", "email", "full_name", "role", "language", "ai_consent", "firm_name")
        read_only_fields = ("id", "email", "role", "ai_consent")
