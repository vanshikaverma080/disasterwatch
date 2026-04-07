from django.urls import path
from . import views

urlpatterns = [
    # Public
    path('', views.home, name='home'),
    path('alerts/', views.alerts_public, name='alerts_public'),
    path('alerts/<int:pk>/', views.alert_detail_public, name='alert_detail_public'),
    path('prevention/', views.prevention, name='prevention'),
    path('mitigation/', views.mitigation, name='mitigation'),
    path('preparedness/', views.preparedness, name='preparedness'),
    path('response/', views.response, name='response'),
    path('sos/', views.sos_request, name='sos_request'),

    # Disaster data modules
    path('earthquakes/', views.earthquakes, name='earthquakes'),
    path('floods/', views.floods, name='floods'),
    path('wildfires/', views.wildfires, name='wildfires'),
    path('cyclones/', views.cyclones, name='cyclones'),

    # Auth
    path('login/', views.login_view, name='login'),
    path('register/', views.register_view, name='register'),
    path('logout/', views.logout_view, name='logout'),

    # Dashboard (authenticated)
    path('dashboard/', views.dashboard, name='dashboard'),
    path('dashboard/operations/', views.operations_center, name='operations_center'),
    path('dashboard/plans/', views.plan_board, name='plan_board'),
    path('dashboard/resources/', views.resource_center, name='resource_center'),
    path('dashboard/shelters/', views.shelter_center, name='shelter_center'),
    path('dashboard/alerts/', views.alerts_list, name='alerts_list'),
    path('dashboard/alerts/create/', views.create_alert, name='create_alert'),
    path('dashboard/alerts/<int:pk>/', views.alert_detail, name='alert_detail'),
    path('dashboard/alerts/<int:pk>/delete/', views.delete_alert, name='delete_alert'),
    path('dashboard/report/', views.submit_report, name='submit_report'),
    path('dashboard/reports/', views.my_reports_list, name='my_reports_list'),
    path('dashboard/all-reports/', views.all_reports_list, name='all_reports_list'),
    path('dashboard/reports/<int:pk>/verify/', views.verify_report, name='verify_report'),
    path('dashboard/reports/<int:pk>/delete/', views.delete_report, name='delete_report'),
    path('dashboard/profile/', views.profile, name='profile'),
    path('dashboard/subscriptions/', views.manage_subscriptions, name='manage_subscriptions'),

    # Notifications
    path('dashboard/notifications/', views.notifications_list, name='notifications_list'),

    # API
    path('api/alerts/', views.api_alerts, name='api_alerts'),
    path('api/stats/', views.api_stats, name='api_stats'),
    path('api/notifications/', views.api_notifications, name='api_notifications'),
    path('api/notifications/read/', views.api_mark_notifications_read, name='api_mark_notifications_read'),
]
