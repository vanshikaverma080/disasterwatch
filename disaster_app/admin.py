from django.contrib import admin
from .models import (
    Alert,
    UserProfile,
    SubscriptionAlert,
    DisasterReport,
    Notification,
    OperationalPlan,
    ResourceRequest,
    EmergencyShelter,
    SosRequest,
)


@admin.register(Alert)
class AlertAdmin(admin.ModelAdmin):
    list_display = ('title', 'disaster_type', 'risk_level', 'status', 'location', 'created_at')
    list_filter = ('disaster_type', 'risk_level', 'status')
    search_fields = ('title', 'location')


@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'role', 'location')


@admin.register(SubscriptionAlert)
class SubscriptionAlertAdmin(admin.ModelAdmin):
    list_display = ('user', 'disaster_type', 'location_keyword', 'min_risk_level', 'email_notify', 'notify_on_resolution')


@admin.register(DisasterReport)
class DisasterReportAdmin(admin.ModelAdmin):
    list_display = ('title', 'report_reference', 'disaster_type', 'reporter', 'risk_level', 'status', 'verified', 'created_at')
    list_filter = ('disaster_type', 'risk_level', 'status', 'verified')


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ('user', 'title', 'disaster_type', 'notif_type', 'is_read', 'created_at')
    list_filter = ('disaster_type', 'notif_type', 'is_read')
    search_fields = ('user__username', 'title')
    actions = ['mark_as_read', 'mark_as_unread']

    @admin.action(description='Mark selected as read')
    def mark_as_read(self, request, queryset):
        queryset.update(is_read=True)

    @admin.action(description='Mark selected as unread')
    def mark_as_unread(self, request, queryset):
        queryset.update(is_read=False)


@admin.register(OperationalPlan)
class OperationalPlanAdmin(admin.ModelAdmin):
    list_display = ('title', 'phase', 'priority', 'status', 'owner', 'progress', 'due_date')
    list_filter = ('phase', 'priority', 'status')
    search_fields = ('title', 'location', 'summary')


@admin.register(ResourceRequest)
class ResourceRequestAdmin(admin.ModelAdmin):
    list_display = ('title', 'resource_type', 'quantity', 'unit', 'location', 'status', 'requested_by', 'created_at')
    list_filter = ('resource_type', 'status')
    search_fields = ('title', 'location', 'notes')


@admin.register(EmergencyShelter)
class EmergencyShelterAdmin(admin.ModelAdmin):
    list_display = ('name', 'location', 'capacity', 'occupancy', 'medical_support', 'food_available', 'is_active')
    list_filter = ('medical_support', 'food_available', 'power_backup', 'is_active')
    search_fields = ('name', 'location')


@admin.register(SosRequest)
class SosRequestAdmin(admin.ModelAdmin):
    list_display = ('name', 'phone', 'location', 'people_at_risk', 'status', 'shelter', 'created_at')
    list_filter = ('status',)
    search_fields = ('name', 'phone', 'location', 'message')
