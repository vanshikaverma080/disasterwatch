from django.apps import AppConfig


class DisasterAppConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'disaster_app'

    def ready(self):
        import disaster_app.signals  # noqa: F401
