from rest_framework import serializers
from users.models import( 
    User, Teacher, Student,
    TuitionPost, NewJobPost, Tuition, Notice
)

class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['id', 'email', 'role', 'active', 'blocked']

class TeacherSerializer(serializers.ModelSerializer):
    email = serializers.EmailField(source='user.email', read_only=True)
    
    class Meta:
        model = Teacher
        fields = '__all__'

class StudentSerializer(serializers.ModelSerializer):
    email = serializers.EmailField(source='user.email', read_only=True)

    class Meta:
        model = Student
        fields = '__all__'

# রেজিস্ট্রেশনের জন্য স্পেশাল সিরিয়ালাইজার
class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True)
    confirm_password = serializers.CharField(write_only=True)

    class Meta:
        model = User
        fields = ['email', 'password', 'confirm_password', 'role']

    def validate(self, data):
        if data['password'] != data['confirm_password']:
            raise serializers.ValidationError("Passwords do not match.")
        return data

    def create(self, validated_data):
        validated_data.pop('confirm_password')
        user = User.objects.create_user(**validated_data)
        return user
    

#------------Tuition post serializer--------------

class TuitionPostSerializer(serializers.ModelSerializer):
    student_name = serializers.ReadOnlyField(source='student.first_name')

    class Meta:
        model = TuitionPost
        fields = '__all__'
        read_only_fields = ['status', 'candidates','student'] # এগুলো ইউজার নিজে চেঞ্জ করতে পারবে না


#----------------------New Job Post Serializers--------------------

class NewJobPostSerializer(serializers.ModelSerializer):
    # ডাটা দেখার সময় টিচারদের ডিটেইলস দেখাবে, কিন্তু সেভ করার সময় শুধু আইডি নিবে
    candidate_details = TeacherSerializer(source='candidates', many=True, read_only=True)

    class Meta:
        model = NewJobPost
        fields = [
            'id', 'admin', 'description', 'candidates', 
            'candidate_details', 'is_active', 'created_at'
        ]
        read_only_fields = ['admin', 'candidates']


#----------------------Tuition Model serializers ----------------------

class TuitionSerializer(serializers.ModelSerializer):
    teacher_name = serializers.ReadOnlyField(source='teacher.first_name')
    student_name = serializers.ReadOnlyField(source='student.first_name')

    class Meta:
        model = Tuition
        fields = [
            'id', 'teacher', 'teacher_name', 'student', 'student_name', 
            'class_status', 'commission', 'report', 'feedback', 'rating', 'created_at'
        ]


#-----------------------Admin Create tuition record-------------------------
class TuitionSerializer(serializers.ModelSerializer):
    teacher_name = serializers.ReadOnlyField(source='teacher.first_name')
    student_name = serializers.ReadOnlyField(source='student.first_name')

    class Meta:
        model = Tuition
        fields = '__all__'

#------------------Notice Serializers----------------------------


class NoticeSerializer(serializers.ModelSerializer):
    admin_name = serializers.ReadOnlyField(source='created_by.first_name')

    class Meta:
        model = Notice
        fields = ['id', 'title', 'content', 'created_at', 'admin_name', 'is_active']

#--------------------Teacher short list serializer----------------------------


class TeacherShortlistSerializer(serializers.ModelSerializer):
    class Meta:
        model = Teacher
        fields = ['is_shorted']


#--------------------Online teacher serializers-----------------------------------

class OnlineTeacherSerializer(serializers.ModelSerializer):
    class Meta:
        model = Teacher
        # যে সব ফিল্ড আপনি রেসপন্সে পাঠাতে চান
        fields = '__all__'


#---------------- Online Students Serializers-----------------------


class StudentListSerializer(serializers.ModelSerializer):
    class Meta:
        model = Student
        # আপনার মডেলের ফিল্ড অনুযায়ী এগুলো পরিবর্তন হতে পারে
        fields = '__all__' 