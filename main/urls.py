from django.urls import path,include,re_path
from main import views, wss
# import wss

urlpatterns = [
    path('',views.home,name='home'),
    path(r'locations/', views.locations,name='locations'),
    path(r'log/', views.logs,name='logs'),
    path(r'categories/', views.categories,name='categories'),
    #path(r'queues/', views.queues,name='queues'),
    path(r'categories/<str:action>/', views.categories,name='categoryaction'),
    path(r'categories/<str:action>/<int:catid>/', views.category,name='singlecategory'),
    path(r'categories/<str:action>/<str:lev>/', views.categories,name='categoryactionp'),
    path(r'categories/<str:action>/<str:lev>/<str:leve>/', views.categories,name='categoryactionpp'),
    # path(r'tags/', views.freshtags,name='tags'),
    path(r'cases/dispositions/', views.dispositions,name='dispositions'),
    path(r'cases/comments/', views.comments,name='case_comments'),
    path(r'cases/comments/<int:commentid>/', views.comments,name='case_comment'),
    path(r'cases/<str:action>/', views.cases,name='caseaction'),
    # path(r'cases/escalated/', views.cases,name='escalated'),
    # path(r'cases/web/', views.cases,name='webcases'),
    path(r'cases/', views.cases,name='cases'),
    path(r'wall/data/', views.walldata,name='walldata'),
    path(r'wall/<str:statistics>/', views.wall,name='wallboard'),
    path(r'walltv/', views.walltv,name='walltv'),
    path(r'wall/', views.wallnew,name='wall'),
    path(r'wallnew/', views.wall,name='wallnew'),
    path(r'configurations/', views.configure,name='configure'),
    path(r'cases/<int:caseid>/<str:action>/', views.case,name='casesaction'),
    path(r'settings/', views.configure,name='configure'),
    path(r'settings/<str:item>/', views.configure,name='configureitems'),
    path(r'settings/<str:item>/<int:itemid>/', views.configure,name='configureitem'),
    path(r'contacts/',views.contacts,name='contacts'),
    #path(r'beneficiaries/',views.beneficiaries,name='beneficiaries'),
    path(r'knowledge/', views.knowledge,name='knowledge'),
    path(r'knowledge/<int:knid>/', views.knowledge,name='knowledge'),
    path(r'documentation/', views.documentation,name='documentation'),
    path(r'surveys/', views.surveys,name='surveys'),
    path(r'surveys/<int:surveyid>/', views.surveys,name='survey'),
    path(r'endpoints/', views.endpoints,name='endpoints'),
    path(r'agents/', views.whitelist,name='agents'),

]

websocket_urlpatterns = [
    re_path(r'ws/chat/(?P<room_name>\w+)/$', wss.ChatConsumer.as_asgi()),
    re_path(r'ws/sms/$', wss.SmsConsumer.as_asgi()),
    re_path(r'ws/live/$', wss.LiveCallsConsumer.as_asgi()),
]
