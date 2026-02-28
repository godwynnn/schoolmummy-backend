from django.urls import path
from django.conf import settings
from django.conf.urls.static import static
from . import views as bviews


urlpatterns = [
  path("media", bviews.GenericMediaView.as_view()),
  path("closest-schools", bviews.CloseSchools.as_view()),

] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
