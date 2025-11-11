# student_app/views.py
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, authenticate, logout
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Q
from .models import Student
from .forms import StudentForm, CustomAuthenticationForm
from django.http import JsonResponse
import json

def login_view(request):
    if request.method == 'POST':
        form = CustomAuthenticationForm(request, data=request.POST)
        if form.is_valid():
            username = form.cleaned_data.get('username')
            password = form.cleaned_data.get('password')
            user = authenticate(username=username, password=password)
            if user is not None:
                login(request, user)
                
                # Set session data
                request.session['user_role'] = 'admin'
                request.session['login_count'] = request.session.get('login_count', 0) + 1
                
                # Set cookie for last login
                response = redirect('student_list')
                response.set_cookie('last_login', 'just_now', max_age=86400)  # 24 hours
                
                messages.success(request, f'Welcome back, {username}!')
                return response
        messages.error(request, 'Invalid username or password.')
    else:
        form = CustomAuthenticationForm()
    
    return render(request, 'student_app/login.html', {'form': form})

@login_required
def logout_view(request):
    logout(request)
    response = redirect('login')
    response.delete_cookie('last_login')
    messages.info(request, 'You have been logged out.')
    return response

@login_required
def student_list(request):
    # Get filter parameters from URL
    department_filter = request.GET.get('department', '')
    year_filter = request.GET.get('year', '')
    search_query = request.GET.get('search', '')
    sort_by = request.GET.get('sort', 'student_id')
    
    # Start with all students
    students = Student.objects.all()
    
    # Apply filters
    if department_filter:
        students = students.filter(department=department_filter)
    
    if year_filter:
        students = students.filter(year=int(year_filter))
    
    if search_query:
        students = students.filter(
            Q(first_name__icontains=search_query) |
            Q(last_name__icontains=search_query) |
            Q(student_id__icontains=search_query) |
            Q(email__icontains=search_query)
        )
    
    # Apply sorting
    students = students.order_by(sort_by)
    
    # Store last filter in session
    request.session['last_filter'] = {
        'department': department_filter,
        'year': year_filter,
        'search': search_query,
        'sort': sort_by
    }
    
    # Get session data for template
    login_count = request.session.get('login_count', 0)
    user_role = request.session.get('user_role', 'guest')
    
    # Get cookie data
    last_login_cookie = request.COOKIES.get('last_login', 'Never')
    
    context = {
        'students': students,
        'departments': Student.DEPARTMENT_CHOICES,
        'years': Student.YEAR_CHOICES,
        'current_filters': {
            'department': department_filter,
            'year': year_filter,
            'search': search_query,
            'sort': sort_by,
        },
        'login_count': login_count,
        'user_role': user_role,
        'last_login_cookie': last_login_cookie,
    }
    
    return render(request, 'student_app/student_list.html', context)

@login_required
def student_create(request):
    if request.method == 'POST':
        form = StudentForm(request.POST)
        if form.is_valid():
            student = form.save()
            messages.success(request, f'Student {student.get_full_name()} created successfully!')
            return redirect('student_list')
    else:
        form = StudentForm()
    
    return render(request, 'student_app/student_form.html', {'form': form, 'title': 'Add Student'})

@login_required
def student_update(request, pk):
    student = get_object_or_404(Student, pk=pk)
    
    if request.method == 'POST':
        form = StudentForm(request.POST, instance=student)
        if form.is_valid():
            student = form.save()
            messages.success(request, f'Student {student.get_full_name()} updated successfully!')
            return redirect('student_list')
    else:
        form = StudentForm(instance=student)
    
    return render(request, 'student_app/student_form.html', {'form': form, 'title': 'Edit Student'})

@login_required
def student_delete(request, pk):
    student = get_object_or_404(Student, pk=pk)
    
    if request.method == 'POST':
        student_name = student.get_full_name()
        student.delete()
        messages.success(request, f'Student {student_name} deleted successfully!')
        return redirect('student_list')
    
    return render(request, 'student_app/student_confirm_delete.html', {'student': student})

@login_required
def student_detail(request, pk):
    student = get_object_or_404(Student, pk=pk)
    return render(request, 'student_app/student_detail.html', {'student': student})

# API view for AJAX operations
@login_required
def api_student_list(request):
    students = Student.objects.all().values('id', 'student_id', 'first_name', 'last_name', 'email', 'department', 'year', 'gpa')
    return JsonResponse(list(students), safe=False)