from django.contrib.auth.models import AbstractUser
from django.db import models

# Define priority options
PRIORITY_CHOICES = [
    ('LOW', 'Low'),
    ('MEDIUM', 'Medium'),
    ('HIGH', 'High'),
]

class User(AbstractUser):
    # Base user model for authentication
    pass

class Board(models.Model):
    # Board details
    title = models.CharField(max_length=100)
    owner = models.ForeignKey(User, on_delete=models.CASCADE, related_name="owned_boards")
    collaborators = models.ManyToManyField(User, related_name="collaborated_boards", blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.title

class Column(models.Model):
    # Columns inside a board
    board = models.ForeignKey(Board, on_delete=models.CASCADE, related_name="columns")
    title = models.CharField(max_length=50)
    order = models.IntegerField(default=0)

    def __str__(self):
        return f"{self.board.title} - {self.title}"
    
    def serialize(self):
        return {
            "id": self.id,
            "title": self.title,
            "order": self.order,
            # Lekérjük az oszlophoz tartozó kártyákat
            "cards": [card.serialize() for card in self.cards.all().order_by('order')]
        }
    
class Row(models.Model):
    board = models.ForeignKey(Board, on_delete=models.CASCADE, related_name="rows")
    title = models.CharField(max_length=200)
    order = models.IntegerField(default=0)
    capacity = models.IntegerField(default=1000) # Added to track machine limit

    def __str__(self):
        return self.title
    
    def serialize(self):
        return {
            "id": self.id, 
            "title": self.title, 
            "order": self.order,
            "capacity": self.capacity 
        }
class Card(models.Model):
    column = models.ForeignKey(Column, on_delete=models.CASCADE, related_name="cards")
    row = models.ForeignKey(Row, on_delete=models.CASCADE, related_name="cards", null=True, blank=True)
    
    # Left side data (3:4 ratio UI)
    order_number = models.CharField(max_length=100)
    material_number = models.CharField(max_length=100)
    description = models.TextField()

    # Right side data (1:4 ratio UI)
    priority = models.CharField(max_length=10, choices=PRIORITY_CHOICES, default='MEDIUM')
    deadline = models.DateField(null=True, blank=True)
    barcode = models.CharField(max_length=100, blank=True)
    quantity = models.IntegerField(default=1)

    # System data (Position and tracking)
    column = models.ForeignKey(Column, on_delete=models.CASCADE, related_name="cards")
    order = models.IntegerField(default=0)
    created_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name="created_cards")
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Card {self.order_number} ({self.material_number})"
    
    def serialize(self):
        return {
            "id": self.id,
            "order_number": self.order_number,
            "material_number": self.material_number,
            "description": self.description,
            "priority": self.priority,
            "deadline": self.deadline,
            "barcode": self.barcode,
            "quantity": self.quantity,
            "column_id": self.column.id,
            "row_id": self.row.id if self.row else None
        }

class ActivityLog(models.Model):
    # The user who performed the action. 
    # on_delete=models.CASCADE means if the user is deleted, their logs are also removed.
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    
    # The board where the action occurred.
    board = models.ForeignKey(Board, on_delete=models.CASCADE)
    
    # A text description of the activity (e.g., "Moved card 20261000101 to Testing").
    message = models.TextField()
    
    # Automatically records the date and time of the entry.
    timestamp = models.DateTimeField(auto_now_add=True)

    class Meta:
        # Orders logs so the most recent activity appears at the top.
        ordering = ['-timestamp']

    def __str__(self):
        return f"{self.user.username} - {self.message} ({self.timestamp})"
    

class Announcement(models.Model):
    author = models.ForeignKey(User, on_delete=models.CASCADE)
    content = models.TextField()
    timestamp = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.author.username} - {self.timestamp.strftime('%Y-%m-%d %H:%M')}"