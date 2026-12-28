/*FullCalendar Init*/
$(document).ready(function() {
	'use strict';
	
    var drag =  function() {
        $('.calendar-event').each(function() {

            // store data so the calendar knows to render an event upon drop
            $(this).data('event', {
                title: $.trim($(this).text()), // use the element's text as the event title
                stick: true // maintain when user navigates (see docs on the renderEvent method)
            });

            // make the event draggable using jQuery UI
            $(this).draggable({
                zIndex: 1111999,
                revert: true,      // will cause the event to go back to its
                revertDuration: 0  //  original position after the drag
            });
    });
    };
    
    var removeEvent =  function() {
		$(document).on('click','.remove-calendar-event',function(e) {
			$(this).closest('.calendar-event').fadeOut();
        return false;
    });
    };
    
    $(".add-event").keypress(function (e) {
        if ((e.which == 13)&&(!$(this).val().length == 0)) {
            $('<div class="btn btn-success calendar-event">' + $(this).val() + '<a href="javascript:void(0);" class="remove-calendar-event"><i class="ti-close"></i></a></div>').insertBefore(".add-event");
            $(this).val('');
        } else if(e.which == 13) {
            alert('Please enter event name');
        }
        drag();
        removeEvent();
    });
    
    
    drag();
    removeEvent();
    
    var date = new Date();
    var day = date.getDate();
    var month = date.getMonth();
    var year = date.getFullYear();

    var theevents = [
        {
            title: 'Conference',
            start: '2022-02-25'
        },
        {
            title: 'Meetings',
            start: '2022-02-27'
        },
        {
            title: 'Sports',
            start: '2022-02-01'
        },
        {
            title: 'Party',
            start: '2022-02-22'
        },
        {
            title: 'Travel',
            start: '2022-02-10'
        },
        {
            start: '2022-02-06',
            end: '2022-02-08',
            overlap: false,
            rendering: 'background',
            color: 'rgba(234, 108, 65, 0.3)'
        },
        {
            start: '2022-02-19',
            end: '2022-02-19',
            overlap: false,
            rendering: 'background',
            color: 'rgba(234, 108, 65, 0.3)'
        },
        {
            title: 'Conference',
            start: '2022-08-25'
        },
        {
            title: 'Meetings',
            start: '2022-08-27'
        },
        {
            title: 'Sports',
            start: '2022-09-01'
        },
        {
            title: 'Party',
            start: '2022-09-22'
        },
        {
            title: 'Travel',
            start: '2022-09-10'
        },
        {
            start: '2022-08-06',
            end: '2022-09-08',
            overlap: false,
            rendering: 'background',
            color: 'rgba(234, 108, 65, 0.3)'
        },
        {
            start: '2022-09-19',
            end: '2022-09-19',
            overlap: false,
            rendering: 'background',
            color: 'rgba(234, 108, 65, 0.3)'
        },
        {
            title: 'Conference',
            start: '2022-08-25'
        },
        {
            title: 'Meetings',
            start: '2022-08-27'
        },
        {
            title: 'Sports',
            start: '2022-09-01'
        },
        {
            title: 'Party',
            start: '2022-08-22'
        },
        {
            title: 'Travel',
            start: '2022-09-10'
        },
        {
            start: '2022-09-06',
            end: '2022-09-08',
            overlap: false,
            rendering: 'background',
            color: 'rgba(234, 108, 65, 0.3)'
        },
        {
            start: '2022-08-29',
            end: '2022-08-29',
            overlap: false,
            rendering: 'background',
            color: 'rgba(234, 108, 65, 0.3)'
        }
        ,
        {
            title: 'Conference',
            start: '2022-08-25'
        },
        {
            title: 'Meetings',
            start: '2022-08-27'
        },
        {
            title: 'Sports',
            start: '2022-08-01'
        },
        {
            title: 'Party',
            start: '2022-08-22'
        },
        {
            title: 'Travel',
            start: '2022-08-10'
        },
        {
            start: '2022-08-07',
            end: '2022-08-08',
            overlap: false,
            rendering: 'background',
            color: 'rgba(234, 108, 65, 0.3)'
        },
        {
            start: '2022-08-19',
            end: '2022-08-19',
            overlap: false,
            rendering: 'background',
            color: 'rgba(234, 108, 65, 0.3)'
        }
    ]

    var getevents = function(){
        $.get('../api/workforce/events/')
        .done(function(response){
            theevents = response.results
        })
        .fail(function(response){})
    }
    getevents()


    setTimeout(() => {
        $('#calendar').fullCalendar({
       
            header: {
                left: 'prev,next today',
                center: 'title',
                right: 'month,agendaWeek,agendaDay'
            },
            editable: true,
            droppable: true, // this allows things to be dropped onto the calendar
            eventLimit: true, // allow "more" link when too many events
        	
        eventMouseover: function (data, event, view) {
			var tooltip = '<div class="tooltiptopicevent tooltip tooltip-inner" style="width:auto;height:auto;position:absolute;z-index:10001;">' + data.event_starttime + ' - '  + data.endtime + '</div>';
			$("body").append(tooltip);
            $(this).mouseover(function (e) {
                $(this).css('z-index', 10000);
                $('.tooltiptopicevent').fadeIn('500');
                $('.tooltiptopicevent').fadeTo('10', 1.9);
            }).mousemove(function (e) {
                $('.tooltiptopicevent').css('top', e.pageY + 10);
                $('.tooltiptopicevent').css('left', e.pageX + 20);
            });
        },
        eventMouseout: function (data, event, view) {
            $(this).css('z-index', 8);
            $('.tooltiptopicevent').remove();
        },
        dayClick: function () {
            tooltip.hide()
        },
        eventResizeStart: function () {
            tooltip.hide()
        },
        eventDragStart: function () {
            tooltip.hide()
        },
        viewDisplay: function () {
            tooltip.hide()
        },
			events: theevents
		}); 
    }, 500);
    
    
	 $('#calendar_small').fullCalendar({
       
            header: {
                left: 'title',
                right: 'prev,next',
			},
			height: 'auto',
            editable: false,
            droppable: false, // this allows things to be dropped onto the calendar
            eventLimit: true, 
			
        eventMouseover: function (data, event, view) {
			var tooltip = '<div class="tooltiptopicevent tooltip tooltip-inner" style="width:auto;height:auto;position:absolute;z-index:10001;">10:00 AM ' + data.title + '</div>';
			$("body").append(tooltip);
            $(this).mouseover(function (e) {
                $(this).css('z-index', 10000);
                $('.tooltiptopicevent').fadeIn('500');
                $('.tooltiptopicevent').fadeTo('10', 1.9);
            }).mousemove(function (e) {
                $('.tooltiptopicevent').css('top', e.pageY + 10);
                $('.tooltiptopicevent').css('left', e.pageX + 20);
            });
        },
        eventMouseout: function (data, event, view) {
            $(this).css('z-index', 8);
            $('.tooltiptopicevent').remove();
        },
        dayClick: function () {
            tooltip.hide()
        },
        eventResizeStart: function () {
            tooltip.hide()
        },
        eventDragStart: function () {
            tooltip.hide()
        },
        viewDisplay: function () {
            tooltip.hide()
        },
			events: [
                {
                    title: 'Conference',
					start: '2022-02-25'
                },
				{
                    title: 'Meetings',
					start: '2022-02-27'
                },
                {
                    start: '2022-02-06',
					end: '2022-02-08',
					overlap: false,
					rendering: 'background',
					color: 'rgba(234, 108, 65, 0.3)'
                },
				{
                    start: '2022-02-19',
					end: '2022-02-19',
					overlap: false,
					rendering: 'background',
					color: 'rgba(234, 108, 65, 0.3)'
                },
				 {
                    title: 'Conference',
					start: '2022-03-21'
                },
				{
                    title: 'party',
					start: '2022-03-22'
                },
                {
                    start: '2022-03-06',
					end: '2022-03-08',
					overlap: false,
					rendering: 'background',
					color: 'rgba(234, 108, 65, 0.3)'
                },
				{
                    start: '2022-03-19',
					end: '2022-03-19',
					overlap: false,
					rendering: 'background',
					color: 'rgba(234, 108, 65, 0.3)'
                },
				{
                    title: 'Conference',
					start: '2022-04-26'
                },
				{
                    title: 'meeting',
					start: '2022-04-21'
                },
                {
                    start: '2022-04-06',
					end: '2022-04-08',
					overlap: false,
					rendering: 'background',
					color: 'rgba(234, 108, 65, 0.3)'
                },
				{
                    start: '2022-04-29',
					end: '2022-04-29',
					overlap: false,
					rendering: 'background',
					color: 'rgba(234, 108, 65, 0.3)'
                }
				,
				{
                    title: 'Conference',
					start: '2022-05-20'
                },
				{
                    title: 'meeting',
					start: '2022-05-01'
                },
                {
                    start: '2022-05-07',
					end: '2022-05-08',
					overlap: false,
					rendering: 'background',
					color: 'rgba(234, 108, 65, 0.3)'
                },
				{
                    start: '2022-05-19',
					end: '2022-05-19',
					overlap: false,
					rendering: 'background',
					color: 'rgba(234, 108, 65, 0.3)'
                }
            ]
		});
    
});