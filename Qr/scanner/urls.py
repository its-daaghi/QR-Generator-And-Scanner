from django.contrib import admin
from django.urls import path
from scanner.views import generate, scan_qr

urlpatterns = [
    path('admin/', admin.site.urls),
    path('generate_qr/',generate, name= 'generate_qr'),
    path('scan_qr/', scan_qr, name= 'scan_qr')
]