from django.db.models.signals import post_save
from django.dispatch import receiver
from .models import User, Teacher, Student

@receiver(post_save, sender=User)
def create_user_profile(sender, instance, created, **kwargs):
    """
    যখনই একটি নতুন User অবজেক্ট তৈরি (save) হবে, তখন এই ফাংশনটি কল হবে।
    'created' হলো একটি boolean যা True হয় যখন নতুন অবজেক্ট তৈরি হয়।
    """
    if created:
        if instance.role == 'teacher':
            Teacher.objects.create(user=instance)
        elif instance.role == 'student':
            Student.objects.create(user=instance)

@receiver(post_save, sender=User)
def save_user_profile(sender, instance, **kwargs):
    """
    ইউজার আপডেট হলে প্রোফাইলও আপডেট রাখার জন্য এটি ব্যবহৃত হয়।
    """
    if instance.role == 'teacher' and hasattr(instance, 'teacher_profile'):
        instance.teacher_profile.save()
    elif instance.role == 'student' and hasattr(instance, 'student_profile'):
        instance.student_profile.save()