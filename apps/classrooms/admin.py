from django.contrib import admin
from .models import ClassRooms, Messages,ClassroomAssignments,AssignmentResponses


admin.site.register(ClassRooms)
admin.site.register(Messages)
admin.site.register(ClassroomAssignments)
admin.site.register(AssignmentResponses)