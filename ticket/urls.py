from django.urls import path
from . import views

urlpatterns = [
    path('', views.TicketDashView.as_view(), name='tickets'),
    path('list', views.TicketListView.as_view(), name='ticket_list'),
    path('create/', views.TicketCreateView.as_view(), name='ticket_create'),
    path('<int:pk>/', views.TicketDetailView.as_view(), name='ticket_detail'),
    path('<int:pk>/update/', views.TicketUpdateView.as_view(), name='ticket_update'),
    # path('<int:pk>/comment/', views.add_comment, name='ticket_comment'),
    path('<int:pk>/pdf/', views.TicketPDFView.as_view(), name='ticket_pdf'),
    path('<int:pk>/delete/', views.TicketDeleteView.as_view(), name='ticket_delete'),
    path('<int:pk>/comment/', views.add_comment, name='add_comment'),
    path('<int:pk>/status/', views.update_ticket_status, name='update_ticket_status'),
    path('dashboard/', views.dashboard, name='dashboard'),
    
    # path('api/tickets/', views.ticket_api, name='ticket_api'), 
    # path('api/tickets/<int:pk>/', views.ticket_api, name='ticket_api_detail'),
]
