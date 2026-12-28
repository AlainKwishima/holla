from django.urls import path,include
from calls import views

urlpatterns = [
    # path('',include(router.urls)),
    path(r'', views.cdr,name='calls'),
    path(r'blacklist/', views.blacklist,name='blacklist'), 
    path(r'history/', views.history,name='history'),  
    path(r'qa/review/', views.qareview,name='reviews'),
    # path(r'qa/review/<int:qaid>/', views.qareview,name='review'),
    path(r'qa/<str:action>/', views.qa,name='qa'),
    path(r'qa/<str:action>/<int:qaid>/', views.qa,name='qaaction'),
    path(r'qa/<str:dir>/', views.qadir,name='qadir'),
    path(r'queue/<str:qv>/', views.call_queue,name='queue'),
    path(r'call/status/', views.call_poll,name='poll'),
    path(r'file/<str:cdrid>/', views.callaudio,name='qa_file'),
    path(r'audio/<str:cdrid>/', views.play_audio,name='play_audio'),
    path(r'audio/<str:cdrid>/download/', views.play_audio,{'download': True},name='play_audio'),
    path(r'file/<str:cdrid>/<str:voicemail>/', views.callaudio,name='voicemail_file'),
    path(r'transfer/<str:userid>/', views.calltransfer,name='call_transfer'),
    path(r'confer/', views.callconfer,name='call_confer'),
    path(r'<str:cdrtype>/', views.cdrfilter,name='filteredcalls'),
]
