from operator import is_
from django.shortcuts import render
from users.models import User
from workforce.models import DayShifts,CalendarEvents
from holla import hollachoices as HC
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.views.decorators.http import require_POST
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

    try:
        start_text, end_text = timeframe.split(' - ', 1)
        start_at = datetime.strptime(start_text.strip(), '%d/%m/%Y %I:%M %p')
        end_at = datetime.strptime(end_text.strip(), '%d/%m/%Y %I:%M %p')
    except ValueError:
        return JsonResponse({'message': 'Enter a valid start and end time.'}, status=400)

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

    data['users'] = User.objects.filter(is_active=True,role__role_name='Agent').values('username','firstname','lastname','offdays')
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

def timeconvert(str1):
    str = str1.split(' ')
    ap = str[1]
    h,m = str[0].split(":")

    if ap == "AM" and h == "12":
        return "00:%s" % m
    elif ap == "AM" or  h == "12":
        return "%s:%s" %(h,m) 
    else:
        rr = int(h) + 12
        return "%s:%s" %(rr,m)

@login_required
def DayShift(request):
    data = {"title":"Shifts"}
    data['days'] = HC.weekdays()
    # data['dates'] = HC.weekdates()
    cr = True

    if request.method.upper() == 'POST':
        try:
            if request.POST.get('shift'):
                shift = DayShifts.objects.get(pk=int(request.POST.get('shift')))
                shift.is_active = True if request.POST.get('action').lower() == 'enable' else False
                shift.save()

                message = "Shift %sd Successfully" % request.POST.get('action').lower()
                code = 200
            elif request.POST.get('shiftid'):
                starttime = timeconvert(request.POST.get('starttime'))
                closetime = timeconvert(request.POST.get('closetime'))

                # tim = datetime.strptime(tim,'%H:%M %p')
                # tim = tim.strftime('%H:%M %p')

                shift = DayShifts.objects.get(pk=int(request.POST.get('shiftid')))
                shift.shift_starttime = starttime
                # shift.shift_length = 0 #request.POST.get('duration')
                shift.shift_endtime = closetime #timediff(tim,int(request.POST.get('duration'))*60)
                
                shift.save()

                message = "Shift updated Successfully"
                code = 200
            else:
                message = "Shift created Successfully"
                shift = DayShifts()

                
                starttime = timeconvert(request.POST.get('starttime'))
                closetime = timeconvert(request.POST.get('closetime'))
                
                ch = DayShifts.objects.filter(dayofweek=request.POST.get('weekday'),shift_starttime__lte=starttime,shift_endtime__gte=closetime).count()
                if ch and ch > 0:
                    message = "A shift within the selected time already exists, try again"
                    cr = False 
                    code = 500
                if cr:

                    # tim = request.POST.get('starttime')
                    
                    # tim = datetime.strptime(tim,'%H:%M %p')
                    # tim = tim.strftime('%H:%M %p')

                    shift.dayofweek = request.POST.get('weekday')
                    shift.shift_starttime = starttime #request.POST.get('starttime')
                    # shift.shift_length = request.POST.get('duration')
                    
                    shift.shift_endtime = closetime # timediff(tim,int(request.POST.get('duration'))*60)
                    
                    shift.shift_createdby = request.user
                    shift.save()
                    code = 201
        except Exception as e:
            print("Shift error: %s " % e.args[0])
            message ="Error updating shift: %s" % e.args[0]
            code=500
        
        return JsonResponse({"message":message},status=code)

    data['shifts'] = DayShifts.objects.filter()

    return render(request, 'workforce/shifts.html',data)

@login_required
def OffShift(request):
    data = {"title":"Off Shifts"}
    data['days'] = HC.weekdays()

    data['shifts'] = {}
    offdays = []

    if request.method.upper() == 'POST':
        try:
            shiftusr = User.objects.get(pk=request.POST.get('usr'))
            offdays = shiftusr.offdays
            
            if(not isinstance(offdays,list)):
                offdays = []

            action = request.POST.get('action')
            if action == '0':
                offdays.remove(request.POST.get('day'))
            elif action == '1':
                if not request.POST.get('day') in offdays:
                    offdays.append(str(request.POST.get('day')))
            
            shiftusr.offdays = offdays
            shiftusr.save()
            message = "Shift days updated successfully"
            code = 200
        except Exception as e:
            code = 500
            message = "Could not update shift days, try again %s " % e.args[0]
        
        return JsonResponse({"message":message},status=code)

    data['users'] = User.objects.filter(is_active=True,role__role_name='Agent').values('id','username','firstname','lastname','offdays').order_by('id')

    return render(request, 'workforce/offshifts.html',data)
