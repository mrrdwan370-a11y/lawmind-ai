from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import User

@admin.register(User)
class U(UserAdmin):
    ordering = ("email",)
    list_display = ("email", "role", "is_staff")
    fieldsets = ((None, {"fields": ("email", "password")}), ("Profile", {"fields": ("full_name", "role", "language", "ai_consent", "firm_name")}),
                 ("Permissions", {"fields": ("is_active", "is_staff", "is_superuser")}))
    add_fieldsets = ((None, {"classes": ("wide",), "fields": ("email", "password1", "password2", "role")}),)
    search_fields = ("email",)
