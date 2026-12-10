#Importaciones
from django.contrib import admin
from django.contrib.auth import views as auth_views
from django.conf import settings
from django.conf.urls.static import static
from django.urls import include, path
from django.views.generic import TemplateView
from DelegadoApp import views as delegado_views
from . import delegations, password_reset, views
#Django RESTFramework
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.views import (TokenObtainPairView,TokenRefreshView)
from drf_spectacular.views import (SpectacularAPIView,SpectacularSwaggerView)
from .api_views import CompromisoViewSet, DelegacionViewSet, VecinoViewSet

from rest_framework.permissions import AllowAny

api_router = DefaultRouter()
api_router.register(r'delegaciones', DelegacionViewSet, basename='api-delegacion')
api_router.register(r'vecinos', VecinoViewSet, basename='api-vecino')
api_router.register(r'compromisos', CompromisoViewSet, basename='api-compromiso')

urlpatterns = [
    #Django Admin
    path('admin/', admin.site.urls),
    path('',password_reset.AccesoView.as_view(),name='login',),
    #Django RestFramework
    path('api/', include(api_router.urls)),
    path('api-auth/', include('rest_framework.urls', namespace='rest_framework')),
    path('api/token/', TokenObtainPairView.as_view(), name='token_obtain_pair'),
    path('api/token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
    path('api/schema/', SpectacularAPIView.as_view(permission_classes=[AllowAny]), name='schema'),
    path('api/docs/', SpectacularSwaggerView.as_view(url_name='schema', permission_classes=[AllowAny]), name='swagger-ui'),
    #Restauración de Contraseña
    path('accounts/password-reset/',password_reset.solicitar_recuperacion,name='password_reset',),
    path('accounts/password-reset/code/',password_reset.verificar_codigo,name='password_reset_code',),
    path('accounts/password-reset/new/',password_reset.nueva_contrasena,name='password_reset_new',),
    path('accounts/password-reset/done/',TemplateView.as_view(template_name='auth/password_reset_done.html',),name='password_reset_done',),
    path('accounts/reset/<uidb64>/<token>/',password_reset.confirmar_enlace_recuperacion,name='password_reset_confirm',),
    path('accounts/reset/done/',auth_views.PasswordResetCompleteView.as_view(template_name='auth/password_reset_complete.html',),name='password_reset_complete',),
    #Páginas Principales
    path('inicio/', views.home_redirect, name='home'),
    path('manual/', views.manual, name='manual'),
    path('manual/<slug:role>/', views.manual, name='manual_role'),
    path('seguimiento/<str:token>/', delegado_views.seguimiento_publico, name='seguimiento_publico'),
    path('delegacion/activa/',delegations.select_active_delegation,name='select_active_delegation',),
    path('accounts/logout/',auth_views.LogoutView.as_view(next_page='/'),name='logout'),
    path('funcionario/', include('FuncionarioApp.urls')),
    path('supervisor/', include('SupervisorApp.urls')),
    path('delegado/', include('DelegadoApp.urls')),
    path('coordinador/', include('CoordinadorApp.urls')),
    path('admin-app/', include('AdminApp.urls')),
    path('consulta/', include('VistaFApp.urls')),
    path('accounts/activar/<uidb64>/<token>/', password_reset.activar_cuenta, name='activar_cuenta'),
    path('accounts/primer-ingreso/', password_reset.primer_ingreso, name='primer_ingreso'),

]

handler403 = 'config.views.permission_denied'

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)