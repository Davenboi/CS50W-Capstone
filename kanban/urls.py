# kanban/urls.py
from django.urls import path
from . import views

urlpatterns = [
    path('', views.index, name='index'),
    path('import', views.import_view, name='import_view'),
    path('api/board/<int:board_id>/delete', views.api_delete_board, name='api_delete_board'),
    path('api/board/<int:board_id>/import', views.api_import_cards, name='api_import_cards'),
    path('login', views.login_view, name='login'),
    path('logout', views.logout_view, name='logout'),
    path('register', views.register, name='register'),
    path('create_board', views.create_board, name='create_board'), #Path to make a new board
    path('board/<int:board_id>', views.board_view, name='board'),
    path('api/board/<int:board_id>', views.api_board, name='api_board'),
    path('api/board/<int:board_id>/card', views.api_create_card, name='api_create_card'),
    path('api/board/<int:board_id>/row', views.api_create_row, name='api_create_row'),
    path('api/card/<int:card_id>', views.api_card_detail, name='api_card_detail'),
    path('api/card/<int:card_id>/move', views.api_move_card, name='api_move_card'),
    path('api/board/row/<int:row_id>', views.api_edit_row, name='edit_row'),
    path('board/<int:board_id>/dashboard/', views.dashboard_view, name='dashboard'),
    path("import/sample", views.download_sample_csv, name="download_sample"),
    path("api/announcement", views.add_announcement, name="add_announcement"),
]