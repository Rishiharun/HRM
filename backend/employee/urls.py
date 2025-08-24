from django.urls import path,include
from rest_framework.routers import DefaultRouter
from employee.views import*

router = DefaultRouter()
router.register(r'employees', EmployeeViewSet, basename='employee')
router.register(r'leave-requests', LeaveRecordViewSet, basename='leave')
router.register(r'timesheets', WeeklyTimesheetViewSet, basename='timesheet')
router.register(r'goals', GoalSettingViewSet, basename='goal')

urlpatterns = [
    path("", include(router.urls)),
    path('login/', CustomAuthToken.as_view(), name='employee-login'),
]