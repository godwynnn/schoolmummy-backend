from django.contrib import admin
from .models import ClassRooms, Messages,Assignment,AssignmentSubmission


admin.site.register(ClassRooms)
admin.site.register(Messages)
admin.site.register(Assignment)
admin.site.register(AssignmentSubmission)