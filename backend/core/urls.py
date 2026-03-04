from django.urls import path
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

urlpatterns = [
    # Auth endpoints
    path('login/',         TokenObtainPairView.as_view(),  name='token_obtain'),
    path('token/refresh/', TokenRefreshView.as_view(),     name='token_refresh'),
    # TODO: add more endpoints in Week 4+
]
