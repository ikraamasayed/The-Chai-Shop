from django.urls import path, include
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView
from .api import ChaiVarietyViewSet, ChaiReviewViewSet, StoreViewSet, ChaiCertificateViewSet

router = DefaultRouter()
router.register('chais', ChaiVarietyViewSet, basename='chai')
router.register('reviews', ChaiReviewViewSet, basename='review')
router.register('stores', StoreViewSet, basename='store')
router.register('certificates', ChaiCertificateViewSet, basename='certificate')

urlpatterns = [
    # hand out a token pair, and a fresh access token later
    path('token/', TokenObtainPairView.as_view(), name='token_obtain_pair'),
    path('token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
    path('', include(router.urls)),
]
