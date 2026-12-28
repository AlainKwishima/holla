from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.views.generic import ListView, DetailView, CreateView, UpdateView, DeleteView
from django.urls import reverse_lazy
from django.utils import timezone
from django.db.models import Q, Count, Case, When, IntegerField
from django.http import HttpResponse, JsonResponse
from django.core.paginator import Paginator
from django.template.loader import render_to_string
from django.views import View
from django.contrib import messages
from django.views.decorators.http import require_POST
from users.models import User
from .models import Ticket, TicketComment, TicketAttachment, EmailMessage, SLA
from .forms import TicketForm, TicketUpdateForm, TicketCommentForm, TicketAssignmentForm, EmailTicketForm
import logging
from datetime import datetime
from ticket.utils.email_utils import send_ticket_email

logger = logging.getLogger(__name__)

def is_support_staff(user):
    role_name = getattr(getattr(user, 'role', None), 'role_name', '')
    return bool(getattr(user, 'is_staff', False) or role_name.casefold() == 'support')


class TicketPDFView(LoginRequiredMixin, View):
    """Render one authorized ticket as a downloadable PDF."""

    def get(self, request, pk):
        ticket = get_object_or_404(
            Ticket.objects.select_related('customer', 'assigned_to'),
            pk=pk,
        )
        html = render_to_string(
            'ticket/ticket_pdf.html',
            {'ticket': ticket, 'title': 'Ticket PDF Export'},
            request=request,
        )
        try:
            from weasyprint import HTML
            pdf = HTML(string=html, base_url=request.build_absolute_uri('/')).write_pdf()
        except (ImportError, OSError) as exc:
            logger.exception('Ticket PDF rendering is unavailable: %s', exc)
            return HttpResponse('PDF export is unavailable because its rendering dependencies are missing.', status=503)
        response = HttpResponse(pdf, content_type='application/pdf')
        response['Content-Disposition'] = f'attachment; filename="ticket-{ticket.ticket_number}.pdf"'
        return response

class TicketDashView(LoginRequiredMixin, ListView):
    model = Ticket
    # template_name = 'tickets/ticket_list.html'
    template_name = 'ticket/dashboard.html'
    context_object_name = 'tickets'
    paginate_by = 25

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update({
            'title': 'Ticket dashboard',
            'total_tickets': Ticket.objects.count(),
            'open_tickets': Ticket.objects.filter(ticket_status__in=['open', 'new']).count(),
            'in_progress_tickets': Ticket.objects.filter(ticket_status='in_progress').count(),
            'resolved_this_week': Ticket.objects.filter(
                ticket_status='resolved',
                resolved_at__gte=timezone.now() - timezone.timedelta(days=7),
            ).count(),
            'recent_tickets': Ticket.objects.select_related('customer', 'assigned_to')[:8],
        })
        return context

class TicketListView(LoginRequiredMixin, ListView):
    model = Ticket
    # template_name = 'tickets/ticket_list.html'
    template_name = 'ticket/tickets.html'
    context_object_name = 'tickets'
    paginate_by = 25
    
    def get_queryset(self):
        queryset = super().get_queryset()
        
        # Filter based on user role
        # if not (self.request.user.is_staff or is_support_staff(self.request.user)):
        # queryset = queryset.filter(customer=self.request.user)
        # elif not self.request.user.is_staff:
        #     # Support staff can see tickets assigned to them or unassigned tickets
        #     queryset = queryset.filter(
        #         Q(assigned_to=self.request.user) | Q(assigned_to__isnull=True)
        #     )
        
        # Filter by status if provided
        status = self.request.GET.get('status')
        if status:
            queryset = queryset.filter(ticket_status=status)

        sla_status = self.request.GET.get('sla_status')
        if sla_status:
            queryset = queryset.filter(sla_status=sla_status)
            
        # Filter by date range if provided
        daterange = self.request.GET.get('daterange')
        if daterange:
            try:
                start_value, end_value = daterange.split(' - ', 1)
                start_date = datetime.strptime(start_value, '%d/%m/%Y %H:%M')
                end_date = datetime.strptime(end_value, '%d/%m/%Y %H:%M')
                if start_date <= end_date:
                    queryset = queryset.filter(ticket_create_date__range=[start_date, end_date])
            except (ValueError, TypeError):
                # Ignore malformed optional filters instead of returning a 500.
                pass

        # Filter by user if provided
        user = self.request.GET.get('user')
        if user:
            queryset = queryset.filter(assigned_to=user)

        # Filter by ticket id if provided
        ticket_id = self.request.GET.get('ticket_id')
        if ticket_id:
            ticket_filter = Q(ticket_number__iexact=ticket_id)
            if ticket_id.isdigit():
                ticket_filter |= Q(pk=ticket_id)
            queryset = queryset.filter(ticket_filter)

        # Filter by priority if provided
        priority = self.request.GET.get('priority')
        if priority:
            queryset = queryset.filter(Q(ticket_priority=priority) | Q(priority=priority))
        
        # Search functionality
        search = self.request.GET.get('search')
        if search:
            queryset = queryset.filter(
                Q(ticket_subject__icontains=search) | 
                Q(ticket_description__icontains=search) |
                Q(customer__username__icontains=search) |
                Q(customer__email__icontains=search)
            )
        
        return queryset.select_related('customer', 'assigned_to')
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        
        # Add filter options to context
        context['status_filter'] = self.request.GET.get('status', '')
        context['priority_filter'] = self.request.GET.get('priority', '')
        context['sla_filter'] = self.request.GET.get('sla_status', '')
        context['search_query'] = self.request.GET.get('search', '')
        context['status_choices'] = Ticket.STATUS_CHOICES
        context['priority_choices'] = Ticket.PRIORITY_CHOICES
        context['sla_choices'] = Ticket.SLA_CHOICES
        
        # Add counts for sidebar
        # if self.request.user.is_staff or is_support_staff(self.request.user):
        context['open_tickets_count'] = Ticket.objects.filter(ticket_status='open').count()
        context['assigned_tickets_count'] = Ticket.objects.filter(
            assigned_to=self.request.user, 
            ticket_status__in=['open', 'in_progress']
        ).count()
        context['title'] = "Ticket List"
        context['filter_query'] = self.request.GET.copy()
        context['filter_query'].pop('page', None)
        # else:
        #     context['user_tickets_count'] = Ticket.objects.filter(
        #         customer=self.request.user
        #     ).count()
        
        return context


class TicketDetailView(LoginRequiredMixin, UserPassesTestMixin, DetailView):
    model = Ticket
    # template_name = 'ticket/ticket_detail.html'
    template_name = 'ticket/view_ticket.html'
    context_object_name = 'ticket'
    
    def test_func(self):
        ticket = self.get_object()
        # if self.request.user.is_staff or is_support_staff(self.request.user):
        return True
        # return ticket.customer == self.request.user
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.setdefault('comment_form', TicketCommentForm())
        context['assignment_form'] = TicketAssignmentForm(instance=self.object)
        context['attachments'] = self.object.ticket_files.all()
        return context
    
    def post(self, request, *args, **kwargs):
        self.object = self.get_object()
        
        # Handle comment submission
        if 'add_comment' in request.POST:
            comment_form = TicketCommentForm(request.POST)
            if not (request.user.is_staff or is_support_staff(request.user)):
                comment_form.data = request.POST.copy()
                comment_form.data['is_internal'] = ''
            if comment_form.is_valid():
                comment = comment_form.save(commit=False)
                comment.ticket = self.object
                comment.author = request.user
                comment.save()
                messages.success(request, 'Comment added successfully.')
                return redirect(self.object.get_absolute_url())
        
        # Handle assignment changes
        elif 'assign_ticket' in request.POST and (request.user.is_staff or is_support_staff(request.user)):
            assignment_form = TicketAssignmentForm(request.POST, instance=self.object)
            if assignment_form.is_valid():
                assignment_form.save()
                messages.success(request, 'Ticket assignment updated.')
                return redirect(self.object.get_absolute_url())
        
        context = self.get_context_data(comment_form=comment_form if 'add_comment' in request.POST else None)
        return self.render_to_response(context)


class TicketCreateView(LoginRequiredMixin, CreateView):
    model = Ticket
    form_class = TicketForm
    template_name = 'ticket/ticket_form.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['title'] = 'Create Ticket'
        return context
    
    def form_valid(self, form):
        form.instance.customer = self.request.user
        response = super().form_valid(form)
        messages.success(self.request, 'Ticket created successfully.')
        return response
    
    def get_success_url(self):
        return reverse_lazy('ticket_detail', kwargs={'pk': self.object.pk})


class TicketUpdateView(LoginRequiredMixin, UserPassesTestMixin, UpdateView):
    model = Ticket
    form_class = TicketUpdateForm
    
    template_name = 'ticket/ticket_form.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['title'] = 'Update ticket'
        return context
    
    def test_func(self):
        ticket = self.get_object()
        # if self.request.user.is_staff or is_support_staff(self.request.user):
        return True
        # return ticket.customer == self.request.user
    
    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(self.request, 'Ticket updated successfully.')
        return response
    
    def get_success_url(self):
        return reverse_lazy('ticket_detail', kwargs={'pk': self.object.pk})


class TicketDeleteView(LoginRequiredMixin, UserPassesTestMixin, DeleteView):
    model = Ticket
    template_name = 'ticket/ticket_confirm_delete.html'
    success_url = reverse_lazy('ticket_list')
    
    def test_func(self):
        return self.request.user.is_staff
    
    def delete(self, request, *args, **kwargs):
        messages.success(request, 'Ticket deleted successfully.')
        return super().delete(request, *args, **kwargs)


@login_required
@require_POST
def add_comment(request, pk):
    ticket = get_object_or_404(Ticket, pk=pk)
    comment_data = request.POST
    if not (request.user.is_staff or is_support_staff(request.user)):
        comment_data = request.POST.copy()
        comment_data['is_internal'] = ''
    form = TicketCommentForm(comment_data)
    if not form.is_valid():
        return JsonResponse({'message': 'Invalid comment.', 'errors': form.errors.get_json_data()}, status=400)
    comment = form.save(commit=False)
    comment.ticket = ticket
    comment.author = request.user
    comment.save()
    if ticket.customer and ticket.customer.email:
        send_ticket_email(
            ticket,
            'ticket_updated',
            {'update_type': 'email_reply', 'customer_email': ticket.customer.email},
        )
    messages.success(request, 'Comment added successfully.')
    return JsonResponse({'message': 'Comment added successfully.'}, status=201)


@login_required
@require_POST
def update_ticket_status(request, pk):
    ticket = get_object_or_404(Ticket, pk=pk)
    new_status = request.POST.get('ticket_status')
    new_priority = request.POST.get('ticket_priority')
    new_assigned = request.POST.get('ticket_assign')
    valid_statuses = dict(Ticket.STATUS_CHOICES)
    valid_priorities = dict(Ticket.PRIORITY_CHOICES)
    if new_status and new_status not in valid_statuses:
        return JsonResponse({'message': 'Invalid ticket status.'}, status=400)
    if new_priority and new_priority not in valid_priorities:
        return JsonResponse({'message': 'Invalid ticket priority.'}, status=400)
    if not any((new_status, new_priority, new_assigned)):
        return JsonResponse({'message': 'No ticket update provided.'}, status=400)
    if new_assigned:
        ticket.assigned_to = get_object_or_404(User, pk=new_assigned)
    if new_status:
        ticket.ticket_status = new_status
        if new_status in {'resolved', 'closed'}:
            ticket.resolved_at = timezone.now()
        if ticket.ticket_source.lower() == 'web':
            ticket.ticket_sync = True
    if new_priority:
        ticket.ticket_priority = new_priority
    ticket.save()
    if new_status in {'resolved', 'closed'} and ticket.customer and ticket.customer.email:
        send_ticket_email(
            ticket,
            'ticket_resolved',
            {'update_type': 'email_reply', 'customer_email': ticket.customer.email},
        )
    elif new_status in {'open', 'in_progress'} and ticket.customer and ticket.customer.email:
        send_ticket_email(
            ticket,
            'ticket_updated',
            {'update_type': 'email_reply', 'customer_email': ticket.customer.email},
        )
    return JsonResponse({'message': 'Ticket updated.'})


@login_required
def dashboard(request):
    # if not (request.user.is_staff or is_support_staff(request.user)):
    #     return redirect('ticket_list')
    
    # Basic statistics
    total_tickets = Ticket.objects.count()
    open_tickets = Ticket.objects.filter(ticket_status='open').count()
    resolved_this_week = Ticket.objects.filter(
        ticket_status='resolved',
        resolved_at__gte=timezone.now() - timezone.timedelta(days=7)
    ).count()
    
    # Tickets by status
    tickets_by_status = Ticket.objects.values('ticket_status').annotate(
        count=Count('id')
    ).order_by('ticket_status')
    
    # Tickets by priority
    tickets_by_priority = Ticket.objects.values('ticket_priority').annotate(
        count=Count('id')
    ).order_by('ticket_priority')
    
    # Recent tickets
    recent_tickets = Ticket.objects.select_related('customer', 'assigned_to').order_by('-ticket_create_date')[:10]
    
    context = {
        'total_tickets': total_tickets,
        'open_tickets': open_tickets,
        'resolved_this_week': resolved_this_week,
        'tickets_by_status': tickets_by_status,
        'tickets_by_priority': tickets_by_priority,
        'recent_tickets': recent_tickets,
    }
    
    return render(request, 'ticket/dashboard.html', context)


def ticket_api(request, pk=None):
    if not request.user.is_authenticated:
        return JsonResponse({'error': 'Authentication required'}, status=401)
    
    if pk:
        # Single ticket detail
        ticket = get_object_or_404(Ticket, pk=pk)
        
        # Check permissions
        # if not (request.user.is_staff or is_support_staff(request.user) or ticket.customer == request.user):
        #     return JsonResponse({'error': 'Permission denied'}, status=403)
        
        data = {
            'id': ticket.id,
            'subject': ticket.ticket_subject,
            'description': ticket.description,
            'status': ticket.ticket_status,
            'priority': ticket.ticket_priority,
            'customer': ticket.customer.username,
            'assigned_to': ticket.assigned_to.username if ticket.assigned_to else None,
            'ticket_create_date': ticket.ticket_create_date.isoformat(),
            'updated_at': ticket.updated_at.isoformat(),
        }
        return JsonResponse(data)
    
    else:
        # List of tickets with filtering
        # if request.user.is_staff or is_support_staff(request.user):
        tickets = Ticket.objects.all()
        # else:
        #     tickets = Ticket.objects.filter(customer=request.user)
        
        # Apply filters
        status = request.GET.get('status')
        if status:
            tickets = tickets.filter(ticket_status=status)
        
        priority = request.GET.get('priority')
        if priority:
            tickets = tickets.filter(ticket_priority=priority)
        
        # Pagination
        page = request.GET.get('page', 1)
        per_page = request.GET.get('per_page', 25)
        paginator = Paginator(tickets, per_page)
        
        try:
            page_obj = paginator.page(page)
        except:
            return JsonResponse({'error': 'Invalid page'}, status=400)
        
        data = {
            'count': paginator.count,
            'num_pages': paginator.num_pages,
            'current_page': page_obj.number,
            'results': [
                {
                    'id': ticket.id,
                    'subject': ticket.ticket_subject,
                    'description': ticket.description,
                    'status': ticket.ticket_status,
                    'priority': ticket.ticket_priority,
                    'customer': ticket.customer.username,
                    'assigned_to': ticket.assigned_to.username if ticket.assigned_to else None,
                    'ticket_create_date': ticket.ticket_create_date.isoformat(),
                    'updated_at': ticket.updated_at.isoformat(),
                }
                for ticket in page_obj
            ]
        }
        
        return JsonResponse(data)
