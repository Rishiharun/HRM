from rest_framework import serializers
from employee.models import *
from django.utils.timezone import now



class EmployeeCreateSerializer(serializers.ModelSerializer):
    """
    Serializer for creating a new Employee.
    Accepts a password for creating the linked User.
    """
    password = serializers.CharField(write_only=True)

    class Meta:
        model = Employee
        fields = [
            'firstname',
            'lastname',
            'workemail',      # used as username for User
            'personalemail',
            'DOB',
            'department',
            'designation',
            'dutystation',
            'bankaccount',
            'salary',
            'role',
            'datejoined',
            'password',       # write-only, not stored in Employee table
        ]


class EmployeeUpdateSerializer(serializers.ModelSerializer):
    """
    Serializer for updating an Employee.
    Can optionally update User's password.
    """
    password = serializers.CharField(write_only=True, required=False)

    class Meta:
        model = Employee
        fields = [
            'firstname',
            'lastname',
            'workemail',
            'personalemail',
            'DOB',
            'department',
            'designation',
            'dutystation',
            'bankaccount',
            'salary',
            'datejoined',
            'password',   # optional, used to update linked User
        ]


class EmployeeOutputSerializer(serializers.ModelSerializer):
    """
    Serializer for returning Employee details.
    Never exposes password.
    """
    class Meta:
        model = Employee
        fields = [
            'id',
            'firstname',
            'lastname',
            'workemail',
            'personalemail',
            'DOB',
            'department',
            'designation',
            'dutystation',
            'bankaccount',
            'salary',
            'datejoined',
            'role',
        ]
        read_only_fields = fields  # all fields are read-only in output

class LeaveRecordCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = LeaveRecord
        fields = ['employee', 'leave_type', 'start_date', 'end_date', 'reason']


class LeaveRecordOutputSerializer(serializers.ModelSerializer):
    class Meta:
        model = LeaveRecord
        fields = ['id', 'employee', 'leave_type', 'start_date', 'end_date', 'reason', 'status', 'created_at']

class LeaveRecordUpdateSerializer(serializers.ModelSerializer):
    """
    Serializer for manager to approve or reject a leave request
    """
    class Meta:
        model = LeaveRecord
        fields = ["status", "approved_by"]

    def validate_status(self, value):
        """
        Ensure the status is either Approved or Rejected
        """
        if value not in ["Approved", "Rejected"]:
            raise serializers.ValidationError("Status must be Approved or Rejected.")
        return value

    def update(self, instance, validated_data):
        """
        Update the leave record with status, approved_by, and timestamp
        """
        instance.status = validated_data.get("status", instance.status)
        instance.approved_by = validated_data.get("approved_by", instance.approved_by)
        instance.approved_at = now()
        instance.save()
        return instance

# ------------------- Output Serializer ------------------- #
class WeeklyTimesheetOutputSerializer(serializers.ModelSerializer):
    class Meta:
        model = WeeklyTimesheet
        fields = [
            "timesheet_id",
            "emp",
            "year",
            "week_number",
            "week_start",
            "week_end",
            "status",
            "submitted_at",
            "approved_at",
            "approved_by",
        ]
        read_only_fields = ["timesheet_id", "status", "submitted_at", "approved_at", "approved_by"]

# ------------------- Create Serializer ------------------- #
class WeeklyTimesheetCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = WeeklyTimesheet
        fields = ["emp", "year", "week_number", "week_start", "week_end"]

    def create(self, validated_data):
        """
        Automatically sets status to 'Submitted' and submitted_at timestamp
        """
        validated_data['status'] = "Submitted"
        validated_data['submitted_at'] = now()
        return super().create(validated_data)

# ------------------- Update Serializer ------------------- #
class WeeklyTimesheetUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = WeeklyTimesheet
        fields = ["status", "approved_by"]

    def validate_status(self, value):
        if value not in ["Approved", "Rejected"]:
            raise serializers.ValidationError("Status must be Approved or Rejected.")
        return value

    def update(self, instance, validated_data):
        instance.status = validated_data.get("status", instance.status)
        instance.approved_by = validated_data.get("approved_by", instance.approved_by)
        if instance.status in ["Approved", "Rejected"]:
            instance.approved_at = now()
        instance.save()
        return instance

# ------------------- Output Serializer ------------------- #
class GoalSettingOutputSerializer(serializers.ModelSerializer):
    class Meta:
        model = GoalSetting
        fields = [
            "goalid",
            "emp",
            "goal",
            "created_date",
            "expected_completion_date",
            "self_rating",
            "manager_rating",
            "status",
        ]

# ------------------- Create Serializer ------------------- #
class GoalSettingCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = GoalSetting
        fields = ["emp", "goal", "expected_completion_date"]

    def create(self, validated_data):
        validated_data['status'] = "Pending"
        return super().create(validated_data)

# ------------------- Update Serializer ------------------- #
class GoalSettingUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = GoalSetting
        fields = ["status", "manager_rating", "self_rating"]

    def validate_status(self, value):
        allowed = ["Pending", "In Progress", "Completed"]
        if value not in allowed:
            raise serializers.ValidationError(f"Status must be one of {allowed}.")
        return value

    def update(self, instance, validated_data):
        instance.status = validated_data.get("status", instance.status)
        instance.manager_rating = validated_data.get("manager_rating", instance.manager_rating)
        instance.self_rating = validated_data.get("self_rating", instance.self_rating)
        instance.save()
        return instance