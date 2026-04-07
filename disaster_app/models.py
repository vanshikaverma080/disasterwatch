import uuid
from django.db import models
from django.contrib.auth.models import User


class Alert(models.Model):
    DISASTER_TYPES = [
        ('earthquake', 'Earthquake'),
        ('flood', 'Flood'),
        ('wildfire', 'Wildfire'),
        ('cyclone', 'Cyclone'),
    ]
    RISK_LEVELS = [
        ('Low', 'Low'),
        ('Medium', 'Medium'),
        ('High', 'High'),
        ('Critical', 'Critical'),
    ]
    STATUS_CHOICES = [
        ('active', 'Active'),
        ('monitoring', 'Monitoring'),
        ('resolved', 'Resolved'),
    ]

    disaster_type = models.CharField(max_length=20, choices=DISASTER_TYPES)
    title = models.CharField(max_length=200)
    description = models.TextField()
    location = models.CharField(max_length=255)
    latitude = models.FloatField(null=True, blank=True)
    longitude = models.FloatField(null=True, blank=True)
    risk_level = models.CharField(max_length=10, choices=RISK_LEVELS, default='Medium')
    status = models.CharField(max_length=15, choices=STATUS_CHOICES, default='active')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    is_public = models.BooleanField(default=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"[{self.risk_level}] {self.title}"

    def get_icon(self):
        icons = {
            'earthquake': '🌍',
            'flood': '🌊',
            'wildfire': '🔥',
            'cyclone': '🌀',
        }
        return icons.get(self.disaster_type, '⚠️')

    def get_color(self):
        colors = {
            'Low': '#28a745',
            'Medium': '#ffc107',
            'High': '#fd7e14',
            'Critical': '#dc3545',
        }
        return colors.get(self.risk_level, '#6c757d')


class SubscriptionAlert(models.Model):
    """User subscribes to alert types"""
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='subscriptions')
    disaster_type = models.CharField(max_length=20, choices=Alert.DISASTER_TYPES)
    min_risk_level = models.CharField(max_length=10, choices=Alert.RISK_LEVELS, default='High')
    location_keyword = models.CharField(max_length=120, blank=True)
    email_notify = models.BooleanField(default=True)
    notify_on_resolution = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('user', 'disaster_type')

    def __str__(self):
        return f"{self.user.username} - {self.disaster_type}"


class UserProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    bio = models.TextField(blank=True)
    location = models.CharField(max_length=100, blank=True)
    avatar = models.ImageField(upload_to='avatars/', blank=True, null=True)
    phone = models.CharField(max_length=20, blank=True)
    organization = models.CharField(max_length=120, blank=True)
    department = models.CharField(max_length=120, blank=True)
    receive_weekly_digest = models.BooleanField(default=True)
    role = models.CharField(max_length=50, default='Citizen', choices=[
        ('Citizen', 'Citizen'),
        ('Responder', 'Emergency Responder'),
        ('Analyst', 'Data Analyst'),
        ('Admin', 'Administrator'),
    ])

    def __str__(self):
        return f"{self.user.username}'s profile"


class Notification(models.Model):
    """In-app notifications for users based on their subscriptions."""
    NOTIF_TYPES = [
        ('alert_created', 'New Alert'),
        ('alert_updated', 'Alert Updated'),
        ('report_verified', 'Report Verified'),
        ('system', 'System Message'),
    ]
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='notifications')
    title = models.CharField(max_length=200)
    message = models.TextField()
    notif_type = models.CharField(max_length=20, choices=NOTIF_TYPES, default='alert_created')
    disaster_type = models.CharField(max_length=20, choices=Alert.DISASTER_TYPES, blank=True)
    alert = models.ForeignKey('Alert', on_delete=models.SET_NULL, null=True, blank=True, related_name='notifications')
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"[{'Read' if self.is_read else 'Unread'}] {self.user.username}: {self.title}"

    def get_icon(self):
        icons = {
            'earthquake': '🌍', 'flood': '🌊',
            'wildfire': '🔥', 'cyclone': '🌀',
        }
        return icons.get(self.disaster_type, '🔔')


class DisasterReport(models.Model):
    """User-submitted disaster reports"""
    DISASTER_TYPES = Alert.DISASTER_TYPES
    RISK_LEVELS = Alert.RISK_LEVELS
    STATUS_CHOICES = [
        ('submitted', 'Submitted'),
        ('triaged', 'Triaged'),
        ('verified', 'Verified'),
        ('escalated', 'Escalated'),
        ('closed', 'Closed'),
    ]

    reporter = models.ForeignKey(User, on_delete=models.CASCADE, related_name='reports')
    report_reference = models.CharField(max_length=36, db_index=True, editable=False, default=uuid.uuid4)
    disaster_type = models.CharField(max_length=20, choices=DISASTER_TYPES)
    title = models.CharField(max_length=200)
    description = models.TextField()
    location = models.CharField(max_length=255)
    latitude = models.FloatField(null=True, blank=True)
    longitude = models.FloatField(null=True, blank=True)
    risk_level = models.CharField(max_length=10, choices=RISK_LEVELS, default='Medium')
    status = models.CharField(max_length=15, choices=STATUS_CHOICES, default='submitted')
    contact_email = models.EmailField(blank=True)
    contact_phone = models.CharField(max_length=30, blank=True)
    people_affected = models.PositiveIntegerField(default=0)
    infrastructure_impact = models.CharField(max_length=255, blank=True)
    urgent_support_needed = models.BooleanField(default=False)
    image = models.ImageField(upload_to='reports/', blank=True, null=True)
    verified = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.disaster_type} - {self.title}"


class OperationalPlan(models.Model):
    PHASE_CHOICES = [
        ('prevention', 'Prevention'),
        ('mitigation', 'Mitigation'),
        ('preparedness', 'Preparedness'),
        ('response', 'Response'),
    ]
    PRIORITY_CHOICES = [
        ('low', 'Low'),
        ('medium', 'Medium'),
        ('high', 'High'),
        ('critical', 'Critical'),
    ]
    STATUS_CHOICES = [
        ('planned', 'Planned'),
        ('in_progress', 'In Progress'),
        ('blocked', 'Blocked'),
        ('completed', 'Completed'),
    ]

    title = models.CharField(max_length=180)
    phase = models.CharField(max_length=20, choices=PHASE_CHOICES)
    priority = models.CharField(max_length=10, choices=PRIORITY_CHOICES, default='medium')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='planned')
    summary = models.TextField()
    location = models.CharField(max_length=180, blank=True)
    owner = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='operational_plans')
    progress = models.PositiveSmallIntegerField(default=0)
    due_date = models.DateField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['phase', '-priority', 'title']

    def __str__(self):
        return f"{self.get_phase_display()}: {self.title}"


class ResourceRequest(models.Model):
    RESOURCE_TYPES = [
        ('medical', 'Medical'),
        ('shelter', 'Shelter'),
        ('food', 'Food'),
        ('water', 'Water'),
        ('logistics', 'Logistics'),
        ('rescue', 'Rescue'),
        ('communications', 'Communications'),
    ]
    STATUS_CHOICES = [
        ('requested', 'Requested'),
        ('approved', 'Approved'),
        ('in_transit', 'In Transit'),
        ('fulfilled', 'Fulfilled'),
    ]

    title = models.CharField(max_length=180)
    resource_type = models.CharField(max_length=20, choices=RESOURCE_TYPES)
    quantity = models.PositiveIntegerField(default=1)
    unit = models.CharField(max_length=30, default='units')
    location = models.CharField(max_length=180)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='requested')
    notes = models.TextField(blank=True)
    requested_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='resource_requests')
    linked_alert = models.ForeignKey(Alert, on_delete=models.SET_NULL, null=True, blank=True, related_name='resource_requests')
    linked_report = models.ForeignKey(DisasterReport, on_delete=models.SET_NULL, null=True, blank=True, related_name='resource_requests')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['status', '-created_at']

    def __str__(self):
        return f"{self.title} ({self.quantity} {self.unit})"


class EmergencyShelter(models.Model):
    name = models.CharField(max_length=180)
    location = models.CharField(max_length=255)
    latitude = models.FloatField(null=True, blank=True)
    longitude = models.FloatField(null=True, blank=True)
    capacity = models.PositiveIntegerField(default=0)
    occupancy = models.PositiveIntegerField(default=0)
    contact_number = models.CharField(max_length=30, blank=True)
    medical_support = models.BooleanField(default=False)
    food_available = models.BooleanField(default=True)
    power_backup = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['location', 'name']

    def __str__(self):
        return self.name


class SosRequest(models.Model):
    STATUS_CHOICES = [
        ('open', 'Open'),
        ('dispatched', 'Dispatched'),
        ('resolved', 'Resolved'),
    ]

    requester = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='sos_requests')
    name = models.CharField(max_length=120)
    phone = models.CharField(max_length=30)
    location = models.CharField(max_length=255)
    message = models.TextField()
    people_at_risk = models.PositiveIntegerField(default=1)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='open')
    shelter = models.ForeignKey(EmergencyShelter, on_delete=models.SET_NULL, null=True, blank=True, related_name='sos_requests')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['status', '-created_at']

    def __str__(self):
        return f"SOS - {self.name} - {self.location}"
