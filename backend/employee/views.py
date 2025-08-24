from drf_spectacular.utils import extend_schema
from rest_framework.decorators import api_view
from rest_framework import viewsets
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework import status
from employee.models import Employee,LeaveBalance,LeaveRecord,GoalSetting,Vacancy,WeeklyTimesheet,Applicant
from employee.serializers import *
from django.contrib.auth.hashers import make_password
from rest_framework.authtoken.models import Token
from rest_framework.authtoken.views import ObtainAuthToken
from rest_framework.exceptions import ValidationError

# Create your views here.
class EmployeeViewSet(viewsets.ModelViewSet):
    """
    Employee CRUD ViewSet with:
    - User creation for authentication
    - Token creation
    - Automatic LeaveBalance creation
    """
    queryset = Employee.objects.all()
    lookup_field = "id"

    def get_serializer_class(self):
        if self.action in ['create']:
            return EmployeeCreateSerializer
        elif self.action in ['partial_update', 'update']:
            return EmployeeUpdateSerializer
        return EmployeeOutputSerializer

    @extend_schema(
        summary="Create an Employee",
        description="Create an Employee linked to Django User, create token and leave balance.",
        request=EmployeeCreateSerializer,
        responses={201: EmployeeOutputSerializer},
        tags=["Employees"]
    )
    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        if serializer.is_valid():
            data = serializer.validated_data

            if User.objects.filter(username=data['workemail']).exists():
                raise ValidationError({"workemail": "A user with this email already exists."})
            # Create User
            user = User.objects.create_user(
                username=data['workemail'],
                email=data['personalemail'],
                password=data['password']
            )

            # Create Employee linked to User
            employee = Employee.objects.create(
                user=user,
                firstname=data['firstname'],
                lastname=data['lastname'],
                personalemail=data.get('personalemail', ''),
                workemail=data['workemail'],
                DOB=data.get('DOB'),
                department=data.get('department', ''),
                designation=data['designation'],
                dutystation=data.get('dutystation', ''),
                bankaccount=data.get('bankaccount', ''),
                salary=data.get('salary', 0),
                datejoined=data.get('datejoined')
            )

            # Create LeaveBalance
            LeaveBalance.objects.create(
                emp=employee,
                casual_leaves_left=10,
                annual_leaves_left=10,
                medical_leaves_left=5
            )

            # Create Token
            Token.objects.create(user=user)

            output_serializer = EmployeeOutputSerializer(employee)
            return Response(output_serializer.data, status=status.HTTP_201_CREATED)

        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    @extend_schema(
        summary="Update an Employee",
        description="Update Employee details. Re-hash password if provided.",
        request=EmployeeUpdateSerializer,
        responses={200: EmployeeOutputSerializer},
        tags=["Employees"]
    )
    def partial_update(self, request, *args, **kwargs):
        employee = self.get_object()
        data = request.data.copy()

        # If password is provided, update User's password
        if "password" in data:
            password = data.pop("password")
            employee.user.set_password(password)
            employee.user.save()

        serializer = self.get_serializer(employee, data=data, partial=True)
        if serializer.is_valid():
            employee = serializer.save()
            output_serializer = EmployeeOutputSerializer(employee)
            return Response(output_serializer.data, status=status.HTTP_200_OK)

        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    @extend_schema(
        summary="Retrieve an Employee",
        responses={200: EmployeeOutputSerializer},
        tags=["Employees"]
    )
    def retrieve(self, request, *args, **kwargs):
        employee = self.get_object()
        serializer = EmployeeOutputSerializer(employee)
        return Response(serializer.data)

    @extend_schema(
        summary="List Employees",
        responses={200: EmployeeOutputSerializer(many=True)},
        tags=["Employees"]
    )
    def list(self, request, *args, **kwargs):
        queryset = self.get_queryset()
        serializer = EmployeeOutputSerializer(queryset, many=True)
        return Response(serializer.data)

class CustomAuthToken(ObtainAuthToken):
    def post(self, request, *args, **kwargs):
        serializer = self.serializer_class(data=request.data,
                                           context={'request': request})
        serializer.is_valid(raise_exception=True)
        user = serializer.validated_data['user']
        token, created = Token.objects.get_or_create(user=user)

        # Fetch related Employee instance
        try:
            employee = user.employee  # Assuming OneToOneField from Employee -> User
        except Employee.DoesNotExist:
            return Response({"error": "Employee record not found."}, status=status.HTTP_404_NOT_FOUND)

        # Serialize full employee details
        employee_data = EmployeeOutputSerializer(employee).data

        # Return token + employee details
        return Response({
            'token': token.key,
            'employee': employee_data
        }, status=status.HTTP_200_OK)

class LeaveRecordViewSet(viewsets.ModelViewSet):
    """
    LeaveRequest CRUD ViewSet
    """
    queryset = LeaveRecord.objects.all()
    lookup_field = "id"

    def get_serializer_class(self):
        if self.action == "create":
            return LeaveRecordCreateSerializer
        elif self.action in ["update", "partial_update"]:
            return LeaveRecordUpdateSerializer
        return LeaveRecordOutputSerializer

    @extend_schema(
        summary="Create Leave Request",
        description="Employee creates a leave request. Deducts leave from balance if enough days available.",
        request=LeaveRecordCreateSerializer,
        responses={201: LeaveRecordOutputSerializer},
        tags=["Leave Management"]
    )
    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        if serializer.is_valid():
            leave_record = serializer.save()
            output_serializer = LeaveRecordOutputSerializer(leave_record)
            return Response(output_serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    @extend_schema(
        summary="Update Leave Request",
        description="Manager approves or rejects a leave request.",
        request=LeaveRecordUpdateSerializer,
        responses={200: LeaveRecordOutputSerializer},
        tags=["Leave Management"]
    )
    def partial_update(self, request, *args, **kwargs):
        instance = self.get_object()
        serializer = self.get_serializer(instance, data=request.data, partial=True)
        if serializer.is_valid():
            leave_record = serializer.save()
            output_serializer = LeaveRecordOutputSerializer(leave_record)
            return Response(output_serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    @extend_schema(
        summary="Retrieve Leave Request",
        responses={200: LeaveRecordOutputSerializer},
        tags=["Leave Management"]
    )
    def retrieve(self, request, *args, **kwargs):
        leave_record = self.get_object()
        serializer = LeaveRecordOutputSerializer(leave_record)
        return Response(serializer.data)

    @extend_schema(
        summary="List Leave Requests",
        description="List all leave requests, optionally filtered by employee or status.",
        responses={200: LeaveRecordOutputSerializer(many=True)},
        tags=["Leave Management"]
    )
    def list(self, request, *args, **kwargs):
        queryset = self.get_queryset()
        emp_id = request.GET.get("employee")
        status_filter = request.GET.get("status")
        if emp_id:
            queryset = queryset.filter(employee_id=emp_id)
        if status_filter:
            queryset = queryset.filter(status=status_filter)
        serializer = LeaveRecordOutputSerializer(queryset, many=True)
        return Response(serializer.data)

class WeeklyTimesheetViewSet(viewsets.ModelViewSet):
    """
    WeeklyTimesheet CRUD ViewSet
    """
    queryset = WeeklyTimesheet.objects.all()
    lookup_field = "timesheet_id"

    def get_serializer_class(self):
        if self.action == "create":
            return WeeklyTimesheetCreateSerializer
        elif self.action in ["update", "partial_update"]:
            return WeeklyTimesheetUpdateSerializer
        return WeeklyTimesheetOutputSerializer

    @extend_schema(
        summary="Create Weekly Timesheet",
        description="Employee submits a weekly timesheet. Status is automatically set to 'Submitted'.",
        request=WeeklyTimesheetCreateSerializer,
        responses={201: WeeklyTimesheetOutputSerializer},
        tags=["Timesheets"]
    )
    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        if serializer.is_valid():
            timesheet = serializer.save(status="Submitted", submitted_at=now())
            output_serializer = WeeklyTimesheetOutputSerializer(timesheet)
            return Response(output_serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    @extend_schema(
        summary="Update Weekly Timesheet",
        description="Manager approves or rejects a weekly timesheet.",
        request=WeeklyTimesheetUpdateSerializer,
        responses={200: WeeklyTimesheetOutputSerializer},
        tags=["Timesheets"]
    )
    def partial_update(self, request, *args, **kwargs):
        instance = self.get_object()
        serializer = self.get_serializer(instance, data=request.data, partial=True)
        if serializer.is_valid():
            timesheet = serializer.save()
            output_serializer = WeeklyTimesheetOutputSerializer(timesheet)
            return Response(output_serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    @extend_schema(
        summary="Retrieve Weekly Timesheet",
        responses={200: WeeklyTimesheetOutputSerializer},
        tags=["Timesheets"]
    )
    def retrieve(self, request, *args, **kwargs):
        timesheet = self.get_object()
        serializer = WeeklyTimesheetOutputSerializer(timesheet)
        return Response(serializer.data)

    @extend_schema(
        summary="List Weekly Timesheets",
        description="List all weekly timesheets, optionally filtered by employee, status, year, or week_number.",
        responses={200: WeeklyTimesheetOutputSerializer(many=True)},
        tags=["Timesheets"]
    )
    def list(self, request, *args, **kwargs):
        queryset = self.get_queryset()
        emp_id = request.GET.get("emp")
        status_filter = request.GET.get("status")
        year_filter = request.GET.get("year")
        week_filter = request.GET.get("week_number")

        if emp_id:
            queryset = queryset.filter(emp_id=emp_id)
        if status_filter:
            queryset = queryset.filter(status=status_filter)
        if year_filter:
            queryset = queryset.filter(year=year_filter)
        if week_filter:
            queryset = queryset.filter(week_number=week_filter)

        serializer = WeeklyTimesheetOutputSerializer(queryset, many=True)
        return Response(serializer.data)

class GoalSettingViewSet(viewsets.ModelViewSet):
    """
    Goal Setting CRUD ViewSet
    """
    queryset = GoalSetting.objects.all()
    lookup_field = "goalid"

    def get_serializer_class(self):
        if self.action == "create":
            return GoalSettingCreateSerializer
        elif self.action in ["update", "partial_update"]:
            return GoalSettingUpdateSerializer
        return GoalSettingOutputSerializer

    @extend_schema(
        summary="Create Goal",
        description="Employee creates a new goal. Status is set to 'Pending'.",
        request=GoalSettingCreateSerializer,
        responses={201: GoalSettingOutputSerializer},
        tags=["Goals"]
    )
    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        if serializer.is_valid():
            goal = serializer.save()
            output_serializer = GoalSettingOutputSerializer(goal)
            return Response(output_serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    @extend_schema(
        summary="Update Goal",
        description="Manager or employee updates the goal status or rating.",
        request=GoalSettingUpdateSerializer,
        responses={200: GoalSettingOutputSerializer},
        tags=["Goals"]
    )
    def partial_update(self, request, *args, **kwargs):
        instance = self.get_object()
        serializer = self.get_serializer(instance, data=request.data, partial=True)
        if serializer.is_valid():
            goal = serializer.save()
            output_serializer = GoalSettingOutputSerializer(goal)
            return Response(output_serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    @extend_schema(
        summary="Retrieve Goal",
        responses={200: GoalSettingOutputSerializer},
        tags=["Goals"]
    )
    def retrieve(self, request, *args, **kwargs):
        goal = self.get_object()
        serializer = GoalSettingOutputSerializer(goal)
        return Response(serializer.data)

    @extend_schema(
        summary="List Goals",
        description="List all goals, optionally filtered by employee or status.",
        responses={200: GoalSettingOutputSerializer(many=True)},
        tags=["Goals"]
    )
    def list(self, request, *args, **kwargs):
        queryset = self.get_queryset()
        emp_id = request.GET.get("emp")
        status_filter = request.GET.get("status")

        if emp_id:
            queryset = queryset.filter(emp_id=emp_id)
        if status_filter:
            queryset = queryset.filter(status=status_filter)

        serializer = GoalSettingOutputSerializer(queryset, many=True)
        return Response(serializer.data)