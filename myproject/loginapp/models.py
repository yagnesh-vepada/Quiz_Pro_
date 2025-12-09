from django.db import models
from django.contrib.auth.models import User
from django.db.models.signals import post_save
from django.dispatch import receiver

class Profile(models.Model):
    THEME_CHOICES = [('light', 'Light'), ('dark', 'Dark')]

    user = models.OneToOneField(User, on_delete=models.CASCADE)
    full_name = models.CharField(max_length=100)
    bio = models.TextField(blank=True, null=True)
    location = models.CharField(max_length=100, blank=True, null=True)
    avatar = models.ImageField(upload_to="avatars/", blank=True, null=True)
    theme = models.CharField(max_length=10, choices=THEME_CHOICES, default='light')
    last_login = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.user.username} Profile"


# Automatically create a Profile when a new User is created
@receiver(post_save, sender=User)
def create_profile(sender, instance, created, **kwargs):
    if created:
        Profile.objects.create(user=instance, full_name=instance.username)

# Safely save the Profile when the User is saved
@receiver(post_save, sender=User)
def save_profile(sender, instance, **kwargs):
    try:
        instance.profile.save()
    except Profile.DoesNotExist:
        # If profile doesn't exist, create it
        Profile.objects.create(user=instance, full_name=instance.username)
from django.db import models
from django.contrib.auth.models import User


from django.db.models.signals import post_save
from django.dispatch import receiver

@receiver(post_save, sender=User)
def create_streak(sender, instance, created, **kwargs):
    from .models import UserStreak  # avoid circular import
    if created:
        UserStreak.objects.create(user=instance)


class Quiz(models.Model):
    title = models.CharField(max_length=255)
    description = models.TextField(blank=True, null=True)
    category = models.CharField(max_length=100, blank=True, null=True)      # NEW
    subcategory = models.CharField(max_length=100, blank=True, null=True)   # NEW
    difficulty = models.CharField(max_length=50, blank=True, null=True)     # NEW
    created_at = models.DateTimeField(auto_now_add=True)
    generated_by_ai = models.BooleanField(default=True)

    def __str__(self):
        return self.title

class Question(models.Model):
    quiz = models.ForeignKey(Quiz, on_delete=models.CASCADE, related_name="questions")
    text = models.TextField()
    option_a = models.CharField(max_length=255)
    option_b = models.CharField(max_length=255)
    option_c = models.CharField(max_length=255)
    option_d = models.CharField(max_length=255)
    correct_answer = models.CharField(
        max_length=1,
        choices=[("A", "Option A"), ("B", "Option B"), ("C", "Option C"), ("D", "Option D")]
    )
    explanation = models.TextField(blank=True, null=True)  # Explanation for answer
    generated_by_ai = models.BooleanField(default=True)

    def __str__(self):
        return f"Q: {self.text[:50]}..."


class UserQuizAttempt(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="quiz_attempts")
    quiz = models.ForeignKey(Quiz, on_delete=models.CASCADE)
    score = models.IntegerField(default=0)
    attempted_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user.username} - {self.quiz.title}"


class UserAnswer(models.Model):
    attempt = models.ForeignKey(UserQuizAttempt, on_delete=models.CASCADE, related_name="answers")
    question = models.ForeignKey(Question, on_delete=models.CASCADE)
    selected_answer = models.CharField(
        max_length=1,
        choices=[("A", "Option A"), ("B", "Option B"), ("C", "Option C"), ("D", "Option D")],
        blank=True,
        null=True
    )
    is_correct = models.BooleanField(default=False)

    def __str__(self):
        return f"{self.attempt.user.username} - {self.question.text[:30]}"


#streak bro
from django.utils import timezone
from datetime import timedelta

from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone
from datetime import timedelta

class UserStreak(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="streak")
    current_streak = models.IntegerField(default=0)
    last_attempt_date = models.DateTimeField(null=True, blank=True)

    def update_streak(self):
        """
        Call this after a successful quiz attempt.
        Logic:
         - If last attempt was today -> do nothing (already counted).
         - If last attempt was yesterday -> increment streak.
         - Otherwise (missed one or more days) -> start new streak (1).
        """
        now = timezone.localtime(timezone.now())

        if self.last_attempt_date:
            last_local = timezone.localtime(self.last_attempt_date)
            last_date = last_local.date()
            today = now.date()

            if last_date == today:
                # already counted today's attempt -> do nothing
                return
            elif last_date == today - timedelta(days=1):
                # consecutive day -> increment
                self.current_streak += 1
            else:
                # missed one or more days -> new streak
                self.current_streak = 1
        else:
            # first ever attempt
            self.current_streak = 1

        self.last_attempt_date = now
        self.save()

    @property
    def display_streak(self):
        """
        Use this in templates to show the streak:
         - If the last attempt was today or yesterday -> show stored streak.
         - If the last attempt was earlier -> show 0 (user already lost streak).
        """
        if not self.last_attempt_date:
            return 0
        last_date = timezone.localtime(self.last_attempt_date).date()
        today = timezone.localtime(timezone.now()).date()
        if last_date in (today, today - timedelta(days=1)):
            return self.current_streak
        return 0

    def __str__(self):
        return f"{self.user.username} - Streak: {self.current_streak}"




