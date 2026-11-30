from django.db import models

# Create your models here.

class UploadedFiles(models.Model):
    user = models.ForeignKey('auth.User', on_delete=models.CASCADE)
    file = models.FileField(upload_to='uploads/')
    uploaded_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"{self.user.first_name} - {self.file.name}"
    



from django.db import models
from django.contrib.auth.models import User
import json

class UploadedPDF(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    file_name = models.CharField(max_length=255)
    # extracted_text = models.TextField(null=True, blank=True)
    # keywords = models.TextField(null=True, blank=True)  
    # related_news = models.TextField(null=True, blank=True)  
    uploaded_at = models.DateTimeField(auto_now_add=True)

    def set_keywords(self, data):
        self.keywords = json.dumps(data)

    def get_keywords(self):
        return json.loads(self.keywords or "[]")

    def set_related_news(self, data):
        self.related_news = json.dumps(data)

    def get_related_news(self):
        return json.loads(self.related_news or "[]")

    def __str__(self):
        return f"{self.file_name} - {self.user.username}"


class DocumentHistory(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)  # 🔥 ADD THIS
    file_name = models.CharField(max_length=255)
    extracted_text = models.TextField(null=True, blank=True)
    language = models.CharField(max_length=50, default="English")
    status = models.CharField(max_length=50, default="Uploaded")
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.file_name