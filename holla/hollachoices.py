import datetime
import locale,random,string
from django.contrib.sessions.models import Session
from django.utils import timezone

QUEUE_STATUS = {"1":"AVAILABLE","2":"ON BREAK","3":"PERSONAL BREAK","4":"COACHING AND TRAINING","5":"UNAVAILABLE","6":"OUTBOUND","7":"WALKIN"}
CHAT_SOURCES = [("WENI","WENI"),("HELPLINE","HELPLINE")]
HANGUP_REASONS = {
    "0":"",
    "1":"Unallocated (unassigned) number",
    "2":"No route to specified transmit network",
    "3":"No route to destination",
    "5":"Misdialled trunk prefix (national use)",
    "6":"Channel unacceptable",
    "7":"Call awarded and being delivered in an established channel",
    "8":"Preemption",
    "10":"Normal Temporary Failure",
    "14":"QoR: ported number",
    "16":"Normal Clearing",
    "17":"User busy",
    "18":"No user responding",
    "19":"No answer from user ",
    "20":"Subscriber absent",
    "21":"Call Rejected",
    "22":"Number changed",
    "23":"Redirected to new destination",
    "26":"Non-selected user clearing(ASTERISK-15057)",
    "27":"Destination out of order",
    "28":"Invalid number format",
    "29":"Facility rejected",
    "30":"Response to STATUS ENQUIRY",
    "31":"Normal, unspecified",
    "34":"No circuit/channel available(Note that we've called this \"Circuit/channel congestion\" for a while which can cause confusion with code 42)",
    "38":"Network out of order",
    "41":"Temporary failure",
    "42":"Switching equipment congestion",
    "43":"Access information discarded",
    "44":"Requested circuit/channel not available",
    "50":"Requested facility not subscribed",
    "52":"Outgoing call barred",
    "54":"Incoming call barred",
    "57":"Bearer capability not authorized",
    "58":"Bearer capability not presently available",
    "65":"Bearer capability not implemented",
    "66":"Channel type not implemented",
    "69":"Requested facility not implemented",
    "81":"Invalid call reference value",
    "88":"Incompatible destination",
    "95":"Invalid message unspecified",
    "96":"Mandatory information element is missing",
    "97":"Message type non-existent or not implemented",
    "98":"Message not compatible with call state or message type non-existent or not implemented",
    "99":"Information element nonexistent or not implemented",
    "100":"Invalid information element contents",
    "101":"Message not compatible with call state",
    "102":"Recover on timer expiry",
    "111":"Protocol error, unspecified",
    "127":"Interworking, unspecified"
}
TYPE_CHOICES = [("userpass","Password")]

                
RELATIONSHIP_CHOICES = [
                    ("Father","Father"),
                    ("Mother","Mother"),
                    ("Sister","Sister"),
                    ("Brother","Brother"),
                    ("Grandfather","Grandfather"),
                    ("Grandmother","Grandmother"),
                    ("Uncle","Uncle"),
                    ("Aunt","Aunt"),
                    ("Cousin","Cousin"),
                    ("Other family member","Other family member"),
                    ("Foster Father","Foster Father"),
                    ("Foster Mother","Foster Mother"),
                    ("Stepfather","Stepfather"),
                    ("Stepmother","Stepmother"),
                    ("Step brother","Step brother"),
                    ("Step sister","Step sister"),
                    ("Teacher","Teacher"),
                    ("Worker in care facility","Worker in care facility"),
                    ("Friend of the child","Friend of the child"),
                    ("Peer/ Not a friend","Peer/ Not a friend"),
                    ("Other not related adult","Other not related adult"),
                    ("Nanny/House help","Nanny/House help"),
                    ("Neighbor","Neighbor"),
                    ("Unknown","Unknown")
                ]
DISPOSITIONS = {
    # "1":"Blank",
    # "2":"Prank",
    "3":"Abusive Caller",
    "4":"Appreciation",
    # "5":"Complaint",
    "6":"Completed",
    "7":"Dropped",
    "8":"Feedback",
    # "9":"Greeting",
    # "10":"Inquiry",
    "11":"Insufficient Information",
    "12":"Mistake",
    "13":"Testing Line",
    "14":"Silent",
    #"15":"Transfer"
}


FB_CHATS = [{
    "quiz_id":"",
    "quiz":{},
    "options":[],
    "parent":""
   },{
    "quiz_id":"",
    "quiz":{},
    "options":[],
    "parent":""
   }]

def weekdays(weekday='Monday'):
    current_locale = locale.getlocale()
    if current_locale not in weekdays._days_cache:
        # Add day names from a reference date, Monday 2001-Jan-1 to cache.
        weekdays._days_cache[current_locale] = [
            datetime.date(2001, 1, i).strftime('%A') for i in range(1, 8)]
    days = weekdays._days_cache[current_locale]
    index = days.index(weekday)
    return days[index:] + days[:index]

weekdays._days_cache = {}  # initialize cache

def defaultdict():
    return {'accept_list': [], 'reject_list': []}
    
def weekdates():
    week_day=datetime.datetime.now().isocalendar()[2]
    
    start_date=datetime.datetime.now() - datetime.timedelta(days=week_day-1)
    
    dates=[str((start_date + datetime.timedelta(days=i)).date()) for i in range(7)]
    return dates

def get_all_logged_in_users():
    from users.models import User
    # Query all non-expired sessions
    # use timezone.now() instead of datetime.now() in latest versions of Django
    sessions = Session.objects.filter(expire_date__gte=timezone.now())
    uid_list = []

    # Build a list of user ids from that query
    for session in sessions:
        data = session.get_decoded()
        user_id = data.get('_auth_user_id')
        if user_id:
            try:
                user = User.objects.get(id=user_id,role_id=2)
                uid_list.append(user.id)
            except User.DoesNotExist:
                continue

    return uid_list

def getRandomString(N=10):
    return ''.join(random.choices(string.ascii_uppercase +
                            string.digits, k = N))


