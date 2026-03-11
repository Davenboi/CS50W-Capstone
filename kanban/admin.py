from django.contrib import admin
from .models import User, Board, Column, Card

# Register your models here so they show up in the Django Admin
admin.site.register(User)
admin.site.register(Board)
admin.site.register(Column)
admin.site.register(Card)