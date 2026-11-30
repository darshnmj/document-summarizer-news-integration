from django.contrib import admin
from .models import *
# Register your models here.
admin.site.register(UploadedFiles)
admin.site.register(UploadedPDF)
admin.site.register(DocumentHistory)