from django.contrib import admin
from .models import Ticket, TicketComment, TicketAttachment, EmailMessage, SLA

# @admin.register(Ticket)
# class TicketAdmin(admin.ModelAdmin):
#     list_display = ['subject', 'customer', 'priority', 'status', 'assigned_to', 'created_at']
#     list_filter = ['status', 'priority', 'source', 'created_at']
#     search_fields = ['subject', 'description', 'customer__username', 'customer__email']
#     readonly_fields = ['created_at', 'updated_at']
#     fieldsets = [
#         (None, {
#             'fields': ['subject', 'description', 'customer', 'assigned_to']
#         }),
#         ('Metadata', {
#             'fields': ['priority', 'status', 'source', 'due_date']
#         }),
#         ('Timestamps', {
#             'fields': ['created_at', 'updated_at', 'resolved_at'],
#             'classes': ['collapse']
#         }),
#     ]


# @admin.register(TicketComment)
# class TicketCommentAdmin(admin.ModelAdmin):
#     list_display = ['ticket', 'author', 'created_at', 'is_internal']
#     list_filter = ['is_internal', 'created_at']
#     search_fields = ['content', 'ticket__subject', 'author__username']


# @admin.register(TicketAttachment)
# class TicketAttachmentAdmin(admin.ModelAdmin):
#     list_display = ['filename', 'ticket', 'uploaded_by', 'uploaded_at']
#     list_filter = ['uploaded_at']
#     search_fields = ['filename', 'ticket__subject']


# @admin.register(EmailMessage)
# class EmailMessageAdmin(admin.ModelAdmin):
#     list_display = ['subject', 'ticket', 'from_email', 'received_at']
#     list_filter = ['received_at']
#     search_fields = ['subject', 'from_email', 'body']
#     readonly_fields = ['message_id', 'headers', 'received_at']


# @admin.register(SLA)
# class SLAAdmin(admin.ModelAdmin):
#     list_display = ['name', 'priority', 'response_time', 'resolution_time', 'is_active']
#     list_filter = ['is_active', 'priority']