from django.db import models
from datetime import date
from django.contrib.auth.models import User

# Create your models here.
class Employee(models.Model):
    id = models.AutoField(primary_key=True)
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    firstname = models.CharField(null=False, max_length=500)
    lastname = models.CharField(null=False, max_length=500)
    workemail = models.EmailField(null=True, blank=True)
    personalemail = models.EmailField(null=True, blank=True)
    manageremail = models.EmailField(null=False)
    DOB = models.DateField(null=True, blank=True)
    department = models.CharField(null=True, blank=True, max_length=100)
    designation = models.CharField(null=False)
    dutystation = models.CharField(null=True, blank=True, max_length=100)
    bankaccount = models.CharField(null=True, blank=True, max_length=100)
    salary = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    datejoined = models.DateField(null=True, blank=True)
    role = models.CharField(max_length=100, null=True, blank=True)
    created_at = models.DateField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "employee"

    def __str__(self):
        return f"{self.firstname} + {self.lastname}"

class LeaveBalance(models.Model):
    emp = models.ForeignKey(
        Employee,
        on_delete=models.CASCADE,   # If employee is deleted, delete leave balance too
        related_name="leave_balances"
    )
    casual_leaves_left = models.IntegerField(default=0)
    annual_leaves_left = models.IntegerField(default=0)
    medical_leaves_left = models.IntegerField(default=0)

    class Meta:
        db_table = "leavebalance"

    @property
    def total(self):
        """Sum of all leave balances"""
        return (
            self.casual_leaves_left +
            self.annual_leaves_left +
            self.medical_leaves_left
        )

    def __str__(self):
        return f"Leave balance of {self.emp.firstname} {self.emp.lastname}"

class GoalSetting(models.Model):
    STATUS_CHOICES = [
        ("Pending", "Pending"),
        ("Completed", "Completed"),
        ("Overdue", "Overdue"),
    ]

    goalid = models.AutoField(primary_key=True)
    emp = models.ForeignKey(
        Employee,
        on_delete=models.CASCADE,
        related_name="goals"
    )
    goal = models.TextField(null=False, blank=False)
    created_date = models.DateTimeField(auto_now_add=True)
    expected_completion_date = models.DateField(null=True, blank=True)
    self_rating = models.DecimalField(max_digits=3, decimal_places=1, null=True, blank=True)
    manager_rating = models.DecimalField(max_digits=3, decimal_places=1, null=True, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="Pending")

    class Meta:
        db_table = "goalsetting"

    def save(self, *args, **kwargs):
        """Automatically update status before saving"""
        if self.manager_rating is not None:
            self.status = "Completed"
        elif self.expected_completion_date and self.expected_completion_date < date.today():
            self.status = "Overdue"
        else:
            self.status = "Pending"
        super().save(*args, **kwargs)

    def __str__(self):
        return f"Goal {self.goalid} for {self.emp.firstname} {self.emp.lastname} - {self.status}"

class WeeklyTimesheet(models.Model):
    STATUS_CHOICES = [
        ("Pending", "Pending"),
        ("Submitted", "Submitted"),
        ("Approved", "Approved"),
        ("Rejected", "Rejected"),
    ]

    timesheet_id = models.AutoField(primary_key=True)
    emp = models.ForeignKey(
        Employee,
        on_delete=models.CASCADE,
        related_name="weekly_timesheets"
    )
    year = models.IntegerField()        # e.g., 2025
    week_number = models.IntegerField() # ISO week number (1-53)
    week_start = models.DateField()     # Monday of the week
    week_end = models.DateField()       # Sunday of the week
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="Pending")
    submitted_at = models.DateTimeField(null=True, blank=True)
    approved_at = models.DateTimeField(null=True, blank=True)
    approved_by = models.CharField(max_length=200, null=True, blank=True)

    class Meta:
        db_table = "weekly_timesheet"
        unique_together = ("emp", "year", "week_number")  # Prevent duplicates per week/employee

    def __str__(self):
        return f"Timesheet {self.emp.firstname} {self.emp.lastname} - Week {self.week_number}, {self.year}"

    @classmethod
    def generate_current_week_timesheets(cls):
        """Generate weekly timesheets for all employees for the current ISO week"""
        today = date.today()
        iso_year, iso_week, iso_weekday = today.isocalendar()

        # Calculate Monday and Sunday of the current ISO week
        week_start = date.fromisocalendar(iso_year, iso_week, 1)
        week_end = date.fromisocalendar(iso_year, iso_week, 7)

        from .models import Employee  # Avoid circular import
        employees = Employee.objects.all()
        created_count = 0

        for emp in employees:
            ts, created = cls.objects.get_or_create(
                emp=emp,
                year=iso_year,
                week_number=iso_week,
                defaults={
                    "status": "Pending",
                    "week_start": week_start,
                    "week_end": week_end
                }
            )
            if created:
                created_count += 1

        print(f"Timesheets created for {created_count} employees for ISO week {iso_week}, {iso_year}")


class LeaveRecord(models.Model):
    LEAVE_TYPE_CHOICES = [
        ("Casual", "Casual"),
        ("Annual", "Annual"),
        ("Medical", "Medical"),
    ]

    STATUS_CHOICES = [
        ("Pending", "Pending"),  # New leave request awaiting approval
        ("Approved", "Approved"),
        ("Rejected", "Rejected"),
    ]

    leave_id = models.AutoField(primary_key=True)
    emp = models.ForeignKey(
        Employee,
        on_delete=models.CASCADE,
        related_name="leave_records"
    )
    leave_type = models.CharField(max_length=20, choices=LEAVE_TYPE_CHOICES)
    start_date = models.DateField()
    end_date = models.DateField()
    reason = models.TextField(blank=True, null=True)
    total_days = models.DecimalField(max_digits=5, decimal_places=2, blank=True, null=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="Pending")
    approved_by = models.CharField(max_length=200, null=True, blank=True)
    approved_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "leave_records"

    def save(self, *args, **kwargs):
        """Calculate total_days and update leave balance automatically"""
        # Calculate total_days
        if self.start_date and self.end_date:
            self.total_days = (self.end_date - self.start_date).days + 1

        super().save(*args, **kwargs)

        # Update LeaveBalance only if status is Approved
        if self.status == "Approved":
            from .models import LeaveBalance  # Avoid circular import
            leave_balance, created = LeaveBalance.objects.get_or_create(emp=self.emp)

            if self.leave_type == "Casual":
                leave_balance.casual_leaves_left = max(0, leave_balance.casual_leaves_left - self.total_days)
            elif self.leave_type == "Annual":
                leave_balance.annual_leaves_left = max(0, leave_balance.annual_leaves_left - self.total_days)
            elif self.leave_type == "Medical":
                leave_balance.medical_leaves_left = max(0, leave_balance.medical_leaves_left - self.total_days)

            leave_balance.save()

    def __str__(self):
        return f"{self.emp.firstname} {self.emp.lastname} - {self.leave_type} ({self.start_date} to {self.end_date}) - {self.status}"

class Vacancy(models.Model):
    EMPLOYMENT_TYPE_CHOICES = [
        ('FT', 'Full-time'),
        ('PT', 'Part-time'),
        ('CT', 'Contract'),
        ('IN', 'Internship'),
    ]

    STATUS_CHOICES = [
        ('Open', 'Open'),
        ('Closed', 'Closed'),
        ('On Hold', 'On Hold'),
    ]

    vacancy_id = models.AutoField(primary_key=True)
    title = models.CharField(max_length=255)
    department = models.CharField(max_length=100)
    job_description = models.TextField()
    requirements = models.TextField()
    employment_type = models.CharField(max_length=2, choices=EMPLOYMENT_TYPE_CHOICES)
    location = models.CharField(max_length=255)
    posted_date = models.DateField(auto_now_add=True)
    closing_date = models.DateField(null=True, blank=True)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='Open')

    class Meta:
        ordering = ['-posted_date']
        verbose_name = 'Vacancy'
        verbose_name_plural = 'Vacancies'
        db_table = 'Vacancy'

    def __str__(self):
        return f"{self.title} - {self.department} ({self.status})"

    def is_open(self):
        from django.utils import timezone
        today = timezone.now().date()
        return self.status == 'Open' and (self.closing_date is None or today <= self.closing_date)

class Applicant(models.Model):
    APPLICATION_STATUS_CHOICES = [
        ('Applied', 'Applied'),
        ('Shortlisted', 'Shortlisted'),
        ('Interview', 'Interview'),
        ('Hired', 'Hired'),
        ('Rejected', 'Rejected'),
    ]

    applicant_id = models.AutoField(primary_key=True)
    application_date = models.DateField(auto_now_add=True)
    resume = models.FileField(upload_to='resumes/')  # Store resumes in media/resumes/
    status = models.CharField(max_length=20, choices=APPLICATION_STATUS_CHOICES, default='Applied')
    notes = models.TextField(blank=True, null=True)  # HR/recruiter feedback

    class Meta:
        ordering = ['-application_date']
        verbose_name = 'Applicant'
        verbose_name_plural = 'Applicants'
        db_table = 'Applications'

    def __str__(self):

        return f"{self.user.get_full_name()} - {self.vacancy.title} ({self.status})"
