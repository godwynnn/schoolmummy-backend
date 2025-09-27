from django.contrib import admin
from .models import Classroom, Messages,Assignment,AssignmentSubmission


admin.site.register(Classroom)
admin.site.register(Messages)
admin.site.register(Assignment)
admin.site.register(AssignmentSubmission)