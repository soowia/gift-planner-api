from django.urls import include, path
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView
from rest_framework.routers import DefaultRouter

from gifts.views import GiftViewSet, health, summary

router = DefaultRouter()
router.register("gifts", GiftViewSet, basename="gift")

urlpatterns = [
    path("health/ready/", health, name="health"),
    path("api/v1/summary/", summary, name="summary"),
    path("api/v1/", include(router.urls)),
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    path("docs/", SpectacularSwaggerView.as_view(url_name="schema"), name="swagger"),
]
