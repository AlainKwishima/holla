from operator import is_
from django.shortcuts import get_object_or_404, render
from users.models import User
from workforce.models import DayShifts,CalendarEvents
from holla import hollachoices as HC
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.views.decorators.http import require_http_methods, require_POST
from datetime import datetime

# Create your views here.

@login_required
def workforce(request):
    data = {"title":"Calendar"}
    return render(request, 'workforce/index.html',data)

@login_required
@require_POST
def calendarevents(request):
    event_name = request.POST.get('event_name', '').strip()
    timeframe = request.POST.get('timeframe', '').strip()
    if not event_name or not timeframe:
        return JsonResponse({'message': 'Event name and timeframe are required.'}, status=400)
    if len(event_name) > 100:
        return JsonResponse({'message': 'Event name must be 100 characters or fewer.'}, status=400)

    try:
        start_text, end_text = timeframe.split(' - ', 1)
        start_at = datetime.strptime(start_text.strip(), '%d/%m/%Y %I:%M %p')
        end_at = datetime.strptime(end_text.strip(), '%d/%m/%Y %I:%M %p')
    except ValueError:
        return JsonResponse({'message': 'Enter a valid start and end time.'}, status=400)
    if end_at < start_at:
        return JsonResponse({'message': 'The end time must be after the start time.'}, status=400)

    event = CalendarEvents.objects.create(
        event_name=event_name,
        event_startdate=start_at.date(),
        event_starttime=start_at.time(),
        event_enddate=end_at.date(),
        event_endtime=end_at.time(),
        event_createdby=request.user,
    )
    return JsonResponse({'message': 'Saved successfully', 'id': event.id}, status=201)
        


@login_required
def schedule(request):
    data = {"title":"Schedules"}
    data['days'] = HC.weekdays()
    data['dates'] = HC.weekdates()

    data['shifts'] = {}
    shifts_ = DayShifts.objects.filter(is_active=True)
    for shift in shifts_:
        dat = "%s - %s" %(shift.shift_starttime,shift.shift_endtime)
        if data['shifts'].get(shift.dayofweek,False):
            data['shifts'][shift.dayofweek].append(dat)
            # data['shifts'][shift.dayofweek] += ",%s" % dat
        else:
            data['shifts'].update({shift.dayofweek:[dat]})

    data['users'] = list(User.objects.filter(is_active=True, role__role_name='Agent').values('username', 'firstname', 'lastname', 'offdays'))
    for agent in data['users']:
        if not isinstance(agent['offdays'], list):
            agent['offdays'] = []
    return render(request, 'workforce/schedule.html',data)

def timediff(s, n):
    h, m = map(int, s[:-1].split(':'))
    h %= 12
    if s[-2:].lower() == 'pm':
        h += 12
    t = int(h) * 60 + int(m) + int(n)
    h, m = divmod(t, 60)
    h %= 24
    suffix = 'a' if h < 12 else 'p'
    # h %= 12
    if h == 0:
        h = 12
    return "{:02d}:{:02d}{}m".format(h, m, suffix)

def timeconvert(value):
    return datetime.strptime(value.strip().upper().replace('.', ''), '%I:%M %p').time()

@login_required
@require_http_methods(["GET", "POST"])
def DayShift(request):
    data = {"title": "Shifts", "days": HC.weekdays()}
    if request.method == 'POST':
        action = request.POST.get('action', '').lower()
        shift_id = request.POST.get('shift') or request.POST.get('shiftid')
        shift = None
        if shift_id:
            try:
                shift = DayShifts.objects.get(pk=shift_id)
            except (DayShifts.DoesNotExist, ValueError):
                return JsonResponse({'message': 'Shift not found.'}, status=404)

        if action == 'delete':
            if not shift:
                return JsonResponse({'message': 'Select a shift first.'}, status=400)
            shift.delete()
            return JsonResponse({'message': 'Shift deleted.'})
        if action in {'enable', 'disable'}:
            if not shift:
                return JsonResponse({'message': 'Select a shift first.'}, status=400)
            if action == 'enable' and DayShifts.objects.filter(
                dayofweek=shift.dayofweek, is_active=True,
                shift_starttime__lt=shift.shift_endtime, shift_endtime__gt=shift.shift_starttime,
            ).exclude(pk=shift.pk).exists():
                return JsonResponse({'message': 'This time overlaps another active shift on that day.'}, status=400)
            shift.is_active = action == 'enable'
            shift.save(update_fields=['is_active'])
            return JsonResponse({'message': f'Shift {action}d successfully.'})
        if action not in {'', 'create', 'edit'}:
            return JsonResponse({'message': 'Choose a valid shift action.'}, status=400)

        try:
            starttime = timeconvert(request.POST.get('starttime', ''))
            closetime = timeconvert(request.POST.get('closetime', ''))
        except (ValueError, TypeError):
            return JsonResponse({'message': 'Enter valid start and end times.'}, status=400)
        if closetime <= starttime:
            return JsonResponse({'message': 'The end time must be after the start time.'}, status=400)

        day = request.POST.get('weekday') or (shift.dayofweek if shift else '')
        if day not in HC.weekdays():
            return JsonResponse({'message': 'Choose a valid day of the week.'}, status=400)
        conflicts = DayShifts.objects.filter(
            dayofweek=day, is_active=True,
            shift_starttime__lt=closetime, shift_endtime__gt=starttime,
        )
        if shift:
            conflicts = conflicts.exclude(pk=shift.pk)
        if conflicts.exists():
            return JsonResponse({'message': 'This time overlaps an active shift on that day.'}, status=400)

        is_update = bool(shift)
        shift = shift or DayShifts(shift_createdby=request.user)
        shift.dayofweek = day
        shift.shift_starttime = starttime
        shift.shift_endtime = closetime
        shift.save()
        return JsonResponse({'message': 'Shift updated successfully.' if is_update else 'Shift created successfully.'}, status=200 if is_update else 201)

    data['shifts'] = DayShifts.objects.all()
    return render(request, 'workforce/shifts.html', data)

@login_required
@require_http_methods(["GET", "POST"])
def OffShift(request):
    data = {"title":"Off Shifts"}
    data['days'] = HC.weekdays()

    data['shifts'] = {}
    offdays = []

    if request.method.upper() == 'POST':
        day = request.POST.get('day', '')
        action = request.POST.get('action', '')
        if day not in HC.weekdays() or action not in {'0', '1'}:
            return JsonResponse({'message': 'Choose a valid weekday and update action.'}, status=400)
        shiftusr = get_object_or_404(User, pk=request.POST.get('usr'), role__role_name='Agent')
        offdays = list(shiftusr.offdays) if isinstance(shiftusr.offdays, list) else []
        if action == '0' and day in offdays:
            offdays.remove(day)
        elif action == '1' and day not in offdays:
            offdays.append(day)
        shiftusr.offdays = offdays
        shiftusr.save(update_fields=['offdays'])
        return JsonResponse({'message': 'Shift days updated successfully.'})

    data['users'] = list(User.objects.filter(is_active=True, role__role_name='Agent').values('id', 'username', 'firstname', 'lastname', 'offdays').order_by('id'))
    for agent in data['users']:
        if not isinstance(agent['offdays'], list):
            agent['offdays'] = []

    return render(request, 'workforce/offshifts.html',data)
