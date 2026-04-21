from django.contrib import admin
from users.models import (
    User, Teacher, Student, TuitionPost,
    NewJobPost, Tuition, Notice
)

admin.site.register(User)
admin.site.register(Teacher)
admin.site.register(Student)
admin.site.register(TuitionPost)
admin.site.register(NewJobPost)
admin.site.register(Tuition)
admin.site.register(Notice)
