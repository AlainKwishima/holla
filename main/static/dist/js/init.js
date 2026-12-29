/** *************Init JS*********************
	
    TABLE OF CONTENTS
	---------------------------
	1.Ready function
	2.Load function
	3.Full height function
	4.Magilla function
	5.Chat App function
	6.Resize function
 ** ***************************************/
 
 "use strict";
// const { data } = require("jquery");

// Create a Date object
const now = new Date();

// Get the current time components
const hours = now.getHours();
const minutes = now.getMinutes();
const seconds = now.getSeconds();

// Format the time as a string (optional)
const formattedTime = `${hours}:${minutes}:${seconds}`;

var timeInterval = false
function runTimer(id){
	clearInterval(timeInterval)
	var sec = 0;
	function pad ( val ) { return val > 9 ? val : "0" + val; }
	timeInterval = setInterval( function(){
		var seco = pad(++sec%60)
		var min =  pad(parseInt(sec/60,10));
		document.getElementById(id).innerHTML= "Time: " + min + ":" + seco;
	}, 1000);
}
/*****Ready function start*****/
$(document).ready(function(){
	Magilla();
	$('.preloader-it > .la-anim-1').addClass('la-animate');
	
	/* Select2 Init*/
	var sel2 = $('.select2')
	if(sel2){
		$(".select2").select2();
	}

	var contacts = []
	$("#searchContacts").select2({
		ajax: {
		url: '/contacts/',
        beforeSend:     
            function(ev,dt) {   
				var q = dt.url.split("?")[1].split("&")
				var ret = false
				for(let i = 0; i < q.length; i++) {
					let pair = q[i].split('=');
					if(pair[0] == 'term' && pair[1] != "") ret = true
				}
				if(!ret){return false}
				
            },
		processResults: function (data,params) {
		  // Transforms the top-level key of the response object from 'items' to 'results'
		  contacts = data
		  return {
			results: data.map(function (item) {
				var n = item.firstname
				var n2 = item.lastname
				var phone = item.phone == undefined || item.phone == null ? "" : " - " + item.phone
				
				return {
					text: n + " " + n2 + phone,
					id: item.id
				}
			})
		  }
		}
	  }
	}).change(function(e){
		var contact = contacts.filter(d=>{return d.id == $(this).val()})[0]
		console.log(JSON.stringify(contact))
		
		if($('input[name="userid"]')){
			$('input[name="userid"]').remove()
		}
		$('input[name="reporter_fname"').val(contact.firstname) //(reporter.firstname)
		$('input[name="reporter_othername"').val(contact.lastname) //val(reporter.lastname)
		$('input[name="reporter_phone"]').val(contact.phone).attr("readonly",true) //val(reporter.phone + + reporter.person_number).attr("disabled",true)
		$('input[name="reporter_email"]').val(contact.email).after('<input type="hidden" name="userid" value="' + contact.id + '" />')
		//<input type="hidden" value=\'' + JSON.stringify(contact) + '\' name="reporter">
		//$('#case-form').append('<input type="hidden" value="' + JSON.stringify(reporter) + '" name="reporter">')
		
		usercases(contact.id)
	});
	////SERVICE FIELD
	var services = []

	var kk = 0
	var kk1 = 0
	var kk2 = 0
	
	$("#ticket_type").change(function(e){
		kk = $(this).val()
		get_categories('service',kk)
	});

	$("#service").change(function(e){
		kk1 = $(this).val()
		get_categories('category',kk,kk1)
		get_categories('ticket_tag',kk1,false,1)
	});
	
	// $("#service").change(function(e){
	// 	kk1 = $(this).val()
	// 	get_categories('ticket_tag',kk,kk1,1)
	// });

	$("#case_category").change(function(e){
		kk = $(this).val()
		
		if(kk == "")  return

		if(parseInt(kk) == 86){
			$('.suboptions').addClass('hidden')
			$('.' + kk).removeClass('hidden')
		}else{
			$('.suboptions').addClass('hidden')
		}

		get_categories('case_subcategory',kk)
	});

	$('#case_subcategory').change(function(e){
		var val = $(this).val()
		$('.suboptions').addClass('hidden')
		$('.' + val).removeClass('hidden')
		// if($(this).val() == '10'){
		// 	$('.ifcategoryother').removeClass('hidden')
		// }else{
		// 	$('.ifcategoryother').addClass('hidden')
		// }
	})
	
	get_categories()
	// get_categories('case_subcategory')
	// get_categories('case_status')
	// get_categories('case_priority')
	
	function get_categories(sele='case_category',selected=false){
		// if(lev == 'N/A')
		// 	lev = 'N\\A'
		// if(leve == 'N/A')
		// 	leve = 'N\\A'

		selected = selected ? selected : ""
		var dat = {'selected':selected}
		
		$.ajax({"url":'/categories/list/',data:dat,method:"GET"}).done(function(response){
			var sel = document.getElementById(sele)	
			var op = $(sel).find('option:first')
			$(sel).empty()
			$(sel).append(op)	
			var objs = {'case_category':'categories','case_subcategory':'categories','sales_product_type':'categories','service':'categories','issue_description':'categories','case_subsubcategory':'categories','case_status':"case_status","case_priority":"priorities"}
			
			response[objs[sele]].forEach(element => {
				var option = document.createElement("option");
				option.value = element.id;
				option.text = element.category_name;
				sel.appendChild(option);
			});
			if(selected) return false	// case action
			// var sel = document.getElementById('case_action')	
			// response.actions.forEach(element => {
			// 	var option = document.createElement("option");
			// 	option.value = element.id;
			// 	option.text = element.category_name;
			// 	sel.appendChild(option);
			// });

			// case status
			var ele_st = document.getElementById('case_status')

			if(response.case_status && response.case_status.length > 0){
				response.case_status.forEach(element => {
					var option = document.createElement("option");
					option.value = element.id;
					option.text = element.category_name;
					ele_st.appendChild(option);
				});
			}
			// priority
			
			var ele_st = document.getElementById('case_priority')
			if(response.priorities.length > 0){
				response.priorities.forEach(element => {
					var option = document.createElement("option");
					option.value = element.id;
					option.text = element.category_name;
					ele_st.appendChild(option);
				});
			}
			// transaction types
			
			// var ele_st = document.getElementById('transaction_type')
			// if(response.transactions.length > 0){
			// 	response.transactions.forEach(element => {
			// 		var option = document.createElement("option");
			// 		option.value = element.id;
			// 		option.text = element.category_name;
			// 		ele_st.appendChild(option);
			// 	});
			// }

			// customer type
			/*var ele_st = document.getElementById('customer_type')
			if(response.customer_types.length > 0){
				response.customer_types.forEach(element => {
					var option = document.createElement("option");
					option.value = element.id;
					option.text = element.category_name;
					ele_st.appendChild(option);
				});
			}

			// customer type
			var ele_st = document.getElementById('product_type')
			if(response.product_types.length > 0){
				response.product_types.forEach(element => {
					var option = document.createElement("option");
					option.value = element.id;
					option.text = element.category_name;
					ele_st.appendChild(option);
				});
			}

			// case service classification
			var ele_st = document.getElementById('case_service')
			if(response.case_services.length > 0){
				response.case_services.forEach(element => {
					var option = document.createElement("option");
					option.value = element.id;
					option.text = element.category_name;
					ele_st.appendChild(option);
				});
			}*/
			// supervisors
			var ele_st = document.getElementById('escalate_user')
			if(response.users.length > 0 && ele_st){
				response.users.forEach(element => {
					var option = document.createElement("option");
					option.value = element.id;
					option.text = element.firstname + " " + element.lastname;
					ele_st.appendChild(option);
				});
			}
			// supervisors level 2
			var ele_st = document.getElementById('escalate_user_level')
			if(response.users_level.length > 0 && ele_st){
				response.users.forEach(element => {
					var option = document.createElement("option");
					option.value = element.id;
					option.text = element.firstname + " " + element.lastname;
					ele_st.appendChild(option);
				});
			}

			// reporter locations
			if(response.provinces && response.provinces.length > 0){
				var ele_st = document.getElementById('reporter_province')
				response.provinces.forEach(element => {
												var option = document.createElement("option");
												option.value = element.provinces;
												option.text = element.provinces;
												ele_st.appendChild(option);
				});
			}

		}).fail(function(response,resp){
			
			Swal.fire({
				icon:'error',
				title: response.statusText,
				html: response.message,
			});
		})
	}

	$('.location_field').change(function(){
		var dat = {}

		var name = $(this).attr('name')
		var prefix = name.split("_")[0]

		var listed = ['province','district','sector','cell','village']
		var level = name.split("_")[1]
		var ind = parseInt(listed.indexOf(level)) + 1
		dat['level'] = level


		if(level == 'province'){
			dat['provinces'] = $('#' + name).val()
		}

		if(level == 'district'){
			dat['provinces'] = $('#' + prefix + '_province').val()
			dat['districts'] = $('#' + prefix + '_district').val()
		}

		if(level == 'sector'){
			dat['provinces'] = $('#' + prefix + '_province').val()
			dat['districts'] = $('#' + prefix + '_district').val()
			dat['sectors'] = $('#' + prefix + '_sector').val()
		}

		if(level == 'cell'){
			dat['provinces'] = $('#' + prefix + '_province').val()
			dat['districts'] = $('#' + prefix + '_district').val()
			dat['sectors'] = $('#' + prefix + '_sector').val()
			dat['cells'] = $('#' + prefix + '_cell').val()
		}

		if(level == 'village'){
			dat['provinces'] = $('#' + prefix + '_province').val()
			dat['districts'] = $('#' + prefix + '_district').val()
			dat['sectors'] = $('#' + prefix + '_sector').val()
			dat['cells'] = $('#' + prefix + '_cell').val()
			dat['villages'] = $('#' + prefix + '_village').val()
		}
				
		var item = prefix + '_' + listed[ind]

		var ele_st = document.getElementById(item)
		$(ele_st).empty()
		$(ele_st).append('<option> -- Select -- </option>')

		$.ajax({"url":'/locations/',data:dat}).done(function(response){
			if(response.locations.length > 0){
				// var nn = item.split('_')[1]
				response.locations.forEach(element => {
					var option = document.createElement("option");

					// if(level == 'cell')
					// 	option.value = element.id
					// else
					// 	option.value = element[listed[ind] + 's']
					option.value = element[listed[ind] + 's']
					option.text = element[listed[ind] + 's']
					ele_st.appendChild(option);
				});
			}
		}).fail(function(response){
			Swal.fire({
				icon: 'error',
				title: response.statusText,
				html: response.responseJSON.message
			})
		})
	})
	
	$('#select2-searchContacts-container').parent('span').parent('span').parent('span').addClass('sm-select2')


	$(".resetpassword").click(function(e){
		if(!confirm("Are you sure you want to reset password for " + $(this).data('usr') +"")) return false
		var dat = {"csrfmiddlewaretoken":$('input[name="csrfmiddlewaretoken"]').val() }
		$.ajax({"url":'/users/' + $(this).data('usrid') + '/resetpassword/',method:"POST",data:dat}).done(function(response){
			Swal.fire({
				icon: 'success',
				title: 'success',
				html: response.message
			})

		}).fail(function(response){
			Swal.fire({
				icon: 'error',
				title: response.statusText,
				html: response.message
			})
		})
	})

	$(".disableuser,.enableuser").click(function(e){
		var action =  $(this).data('action')
		if(!confirm("Are you sure you want to " + action + " user " + $(this).data('usr') +"")) return false

		var dat = {"csrfmiddlewaretoken":$('input[name="csrfmiddlewaretoken"]').val() }
		$.ajax({"url":'/users/' + $(this).data('usrid') + '/' + action + '/',method:"POST",data:dat}).done(function(response){
			Swal.fire({
				icon: 'success',
				title: response.statusText,
				html: response.message
			}).then(function(){window.location.reload()})
			
			var els = action == 'disable' ? 'enable' : 'disable'

			if(!$("." + action +"user").hasClass('hidden'))
				$("." + action +"user").addClass('hidden')
			if($("." + els +"user").hasClass('hidden'))
				$("." + els +"user").removeClass('hidden')
			// setTimeout(window.location.reload(),300)

		}).fail(function(response,resp){
			Swal.fire({
				icon: 'success',
				title: response.statusText,
				html: response.message,
			})
		})
	})

	// Location autocomplete
	$('.bs-case-modal-lg').on('shown.bs.modal', function (e) {
		var modall = $(this)
		$(this).find('select').each(function(){
				$(this).select2({
						dropdownParent: modall,
						// width: '100%'
				});
		})

		$(".searchLoctions").select2({
			dropdownParent: modall,
			ajax: {
				url: '/locations/',
				beforeSend:     
					function(ev,dt) {   
						var q = dt.url.split("?")[1].split("&")
						var ret = false
						for(let i = 0; i < q.length; i++) {
							let pair = q[i].split('=');
							if(pair[0] == 'term' && pair[1] != "") ret = true
						}
						// if(!ret){return false}
					},
				processResults: function (data,params) {
					// Transforms the top-level key of the response object from 'items' to 'results'
					contacts = data
					if (!data) return
					return {
						results: data.map(function (item) {
							return {
								text: item.provinces + " > " + item.districts, // + " > " + item.cells + " >	 " + item.villages,
								id: item.id
							}
						})
					}
				},
				fail:function(jqXHR, textStatus){
					console.log("Failed fetching locations:" + textStatus)
				}
			}
		}).change(function(e){
		});
		
	});
});
/*****Ready function end*****
$('.bs-qa-modal-lg').on('show.bs.modal', function () {
	/* Bootstrap switch Init*
	$('.bs-switch').bootstrapSwitch('state', true);
	$('#check_box_value').text($("#check_box_switch").bootstrapSwitch('state'));

	$('#check_box_switch').on('switchChange.bootstrapSwitch', function () {
		$("#check_box_value").text($('#check_box_switch').bootstrapSwitch('state'));
	});
})
/*****Load function start*****/
$(window).load(function(){
	$(".preloader-it").delay(500).fadeOut("slow");
	/*Progress Bar Animation*/
	var progressAnim = $('.progress-anim');
	if( progressAnim.length > 0 ){
		for(var i = 0; i < progressAnim.length; i++){
			var $this = $(progressAnim[i]);
			$this.waypoint(function() {
			var progressBar = $(".progress-anim .progress-bar");
			for(var i = 0; i < progressBar.length; i++){
				$this = $(progressBar[i]);
				$this.css("width", $this.attr("aria-valuenow") + "%");
			}
			}, {
			  triggerOnce: true,
			  offset: 'bottom-in-view'
			});
		}
	}
});
/*****Load function* end*****/

/***** Full height function start *****/
var setHeightWidth = function () {
	var height = $(window).height();
	var width = $(window).width();
	$('.full-height').css('height', (height));
	$('.page-wrapper').css('min-height', (height));
	
	
	/*Vertical Tab Height Cal Start*/
	var verticalTab = $(".vertical-tab");
	if( verticalTab.length > 0 ){ 
		for(var i = 0; i < verticalTab.length; i++){
			var $this =$(verticalTab[i]);
			$this.find('ul.nav').css(
			  'min-height', ''
			);
			$this.find('.tab-content').css(
			  'min-height', ''
			);
			height = $this.find('ul.ver-nav-tab').height();
			$this.find('ul.nav').css(
			  'min-height', height + 40
			);
			$this.find('.tab-content').css(
			  'min-height', height + 40
			);
		}
	}
	/*Vertical Tab Height Cal End*/
};
/***** Full height function end *****/

/***** Magilla function start *****/
var $wrapper = $(".wrapper");
function syncSettingPanelAccessibility() {
	var isOpen = $wrapper.hasClass('open-setting-panel');
	$('.setting-panel').each(function () {
		this.inert = !isOpen;
		$(this).attr('aria-hidden', isOpen ? 'false' : 'true');
	});
}
syncSettingPanelAccessibility();
var Magilla = function(){
	
	/*Tooltip*/
	if( $('[data-toggle="tooltip"]').length > 0 )
		$('[data-toggle="tooltip"]').tooltip();
	
	/*Popover*/
	if( $('[data-toggle="popover"]').length > 0 )
		$('[data-toggle="popover"]').popover()
	
	
	/*Sidebar Collapse Animation*/
	var sidebarNavCollapse = $('.fixed-sidebar-left .side-nav  li .collapse');
	var sidebarNavAnchor = '.fixed-sidebar-left .side-nav  li a';
	$(document).on("click",sidebarNavAnchor,function (e) {
		if ($(this).attr('aria-expanded') === "false")
				$(this).blur();
		$(sidebarNavCollapse).not($(this).parent().parent()).collapse('hide');
	});
	
	
	/*Sidebar Navigation*/
	$(document).on('click', '#toggle_nav_btn,#open_right_sidebar,#password_panel', function (e) {
		$(".dropdown.open > .dropdown-toggle").dropdown("toggle");
		return false;
	});
	$(document).on('click', '#toggle_nav_btn', function (e) {
		$wrapper.removeClass('open-right-sidebar open-setting-panel').toggleClass('slide-nav-toggle');
		syncSettingPanelAccessibility();
		return false;
	});
	
	$(document).on('click', '#open_right_sidebar', function (e) {
		$wrapper.toggleClass('open-right-sidebar').removeClass('open-setting-panel');
		syncSettingPanelAccessibility();
		return false;
	
	});
	
	$(document).on('click','.product-carousel .owl-nav',function(e){
		return false;
	});
	
	$(document).on('click', 'body', function (e) {
		if($(e.target).closest('.fixed-sidebar-right,.setting-panel').length > 0) {
			return;
		}
		$('body > .wrapper').removeClass('open-right-sidebar open-setting-panel');
		syncSettingPanelAccessibility();
		return;
	});
	
	$(document).on('show.bs.dropdown', '.nav.navbar-right.top-nav .dropdown', function (e) {
		$wrapper.removeClass('open-right-sidebar open-setting-panel');
		syncSettingPanelAccessibility();
		return;
	});
	
	$(document).on('click', '#password_panel', function (e) {
		$wrapper.toggleClass('open-setting-panel').removeClass('open-right-sidebar');
		syncSettingPanelAccessibility();
		return false;
	});
	$(document).on('click', '#toggle_mobile_nav', function (e) {
		$wrapper.toggleClass('mobile-nav-open').removeClass('open-right-sidebar');
		var isOpen = $wrapper.hasClass('mobile-nav-open');
		$(this).attr('aria-expanded', isOpen ? 'true' : 'false');
		$(this).attr('aria-label', isOpen ? 'Close account actions' : 'Open account actions');
		return;
	});
	
	$(document).on('click', '#setting_panel_btn', function (e) {
		$wrapper.toggleClass('open-setting-panel').removeClass('open-right-sidebar');
		syncSettingPanelAccessibility();
		return false;
	});
	
	$(document).on('click', '#phone_panel_btn', function (e) {
		$wrapper.toggleClass('open-setting-panel').removeClass('open-right-sidebar');
		syncSettingPanelAccessibility();
		return false;
	});
	$(document).on("mouseenter mouseleave",".wrapper > .fixed-sidebar-left", function(e) {
		if (e.type == "mouseenter") {
			$wrapper.addClass("sidebar-hover"); 
		}
		else { 
			$wrapper.removeClass("sidebar-hover");  
		}
		return false;
	});
	
	$(document).on("mouseenter mouseleave",".wrapper > .setting-panel", function(e) {
		if (e.type == "mouseenter") {
			$wrapper.addClass("no-transition"); 
		}
		else { 
			$wrapper.removeClass("no-transition");  
		}
		return false;
	});
	        /*Chat*/
        // SMS
        $(document).on("keypress","#input_msg_send_chatapp",function (e) {
			if ((e.which == 13)&&(!$(this).val().length == 0)&&!($('#receipient').val() == "")) {
					var message = $(this).val()
					var strl = '<li class="self mb-10"><div class="self-msg-wrap"><div class="msg block pull-right">' + message + '<div class="msg-per-detail mt-5"><span class="msg-time txt-grey">' + formattedTime + '</span></div></div></div><div class="clearfix"></div></li>'                        
					if($(".chat-for-widgets-1 .chat-content ul li").length > 0)
							$(strl).insertAfter(".chat-for-widgets-1 .chat-content  ul li:last-child");
					else
					$(".chat-for-widgets-1 .chat-content ul").append(strl)

					$(this).val('');

					var frmData = new FormData()
					frmData.append("csrfmiddlewaretoken",$('input[name="csrfmiddlewaretoken"]').val())
					frmData.append("message",message)
					frmData.append("receiver",$('#receipient').val())
					$.ajax({"url":"/sources/sms/",method:"POST",data:frmData,processData: false,contentType: false}).done(function(response){

					}).fail(function(response){
							btn.attr("disabled",false)
							Swal.fire({
									icon: 'error',
									title:'Error',
									text: response.message,
							});
					})
			} else if(e.which == 13) {
					alert('Please Select contact and enter message');
			}
			return;
	});

	
	// whatsapp

	$(document).on("keypress","#input_wa_send_chatapp",function (e) {
		if ((e.which == 13)&&(!$(this).val().length == 0)&&!($('#receipient').val() == "")) {
				var message = $(this).val()
				var strl = '<li class="self mb-10"><div class="self-msg-wrap"><div class="msg block pull-right">' + message + '<div class="msg-per-detail mt-5"><span class="msg-time txt-grey">' + formattedTime + '</span></div></div></div><div class="clearfix"></div></li>'                        
				if($(".chat-for-widgets-1 .chat-content ul li").length > 0)
						$(strl).insertAfter(".chat-for-widgets-1 .chat-content  ul li:last-child");
				else
				$(".chat-for-widgets-1 .chat-content ul").append(strl)

				$(this).val('');

				var frmData = new FormData()
				frmData.append("csrfmiddlewaretoken",$('input[name="csrfmiddlewaretoken"]').val())
				frmData.append("message",message)
				frmData.append("receiver",$('#receipient').val())
				$.ajax({"url":"/sources/whatsapp/",method:"POST",data:frmData,processData: false,contentType: false}).done(function(response){

				}).fail(function(response){
						btn.attr("disabled",false)
						Swal.fire({
							icon: 'error',
							title:'Error',
							text: response.message,
						});
				})
		} else if(e.which == 13) {
				alert('Please Select contact and enter message');
		}
		return;
	});

	// escalation notification
	setTimeout(function(e){
		$.ajax({
			type: "GET",
			url: '/cases/comments/',
			success: function(response){
				$('#case_comments .streamline').empty()
				response.comments.forEach(function(notif){
					var str = `<div class="sl-item">
									<a href="/cases/?notification=${notif.id}">
										<div class="icon bg-green">
											<i class="zmdi zmdi-flag"></i>
										</div>
										<div class="sl-content sl-notif" data-id="${notif.id}">
											<span class="inline-block capitalize-font  pull-left truncate head-notifications">
											Case Update</span>
											<span class="inline-block font-11  pull-right notifications-time">${notif.comment_date.split('T')[1].split('.')[0]}</span>
											<div class="clearfix"></div>
											<p class="truncate">${notif.comment_comment}</p>
										</div>
									</a>	
								</div>
								<hr class="light-grey-hr ma-0">`
					$('#case_comments .streamline').append(str)
				})
			},
			error: function(response){
				if(response.status == 401){
					window.location.replace("/login/")
				}
			}
		})

	},20)
	$(document).on("click",".fixed-sidebar-right .chat-cmplt-wrap .chat-data",function (e) {
			$(".fixed-sidebar-right .chat-cmplt-wrap").addClass('chat-box-slide');
			return false;
	});
	
	$(document).on("click",".fixed-sidebar-right #goto_back",function (e) {
		$(".fixed-sidebar-right .chat-cmplt-wrap").removeClass('chat-box-slide');
		return false;
	});

	/*Chat for Widgets*/
	$(document).on("click",".chat-for-widgets.chat-cmplt-wrap .chat-data",function (e) {
			$(".chat-for-widgets.chat-cmplt-wrap").addClass('chat-box-slide');
			return false;
	});
	$(document).on("click","#goto_back_widget",function (e) {
			$(".chat-for-widgets.chat-cmplt-wrap").removeClass('chat-box-slide');
			return false;
	});
	/*Slimscroll*/
	$('.nicescroll-bar').slimscroll({height:'100%',color: '#878787', disableFadeOut : true,borderRadius:0,size:'4px',alwaysVisible:false});
	$('.message-nicescroll-bar').slimscroll({height:'229px',size: '4px',color: '#878787',disableFadeOut : true,borderRadius:0});
	$('.message-box-nicescroll-bar').slimscroll({height:'350px',size: '4px',color: '#878787',disableFadeOut : true,borderRadius:0});
	$('.product-nicescroll-bar').slimscroll({height:'346px',size: '4px',color: '#878787',disableFadeOut : true,borderRadius:0});
	$('.app-nicescroll-bar').slimscroll({height:'162px',size: '4px',color: '#878787',disableFadeOut : true,borderRadius:0});
	$('.todo-box-nicescroll-bar').slimscroll({height:'310px',size: '4px',color: '#878787',disableFadeOut : true,borderRadius:0});
	$('.users-nicescroll-bar').slimscroll({height:'500px',size: '4px',color: '#878787',disableFadeOut : true,borderRadius:0});
	$('.users-chat-nicescroll-bar').slimscroll({height:'257px',size: '4px',color: '#878787',disableFadeOut : true,borderRadius:0});
	$('.chatapp-nicescroll-bar').slimscroll({height:'543px',size: '4px',color: '#878787',disableFadeOut : true,borderRadius:0});
	$('.chatapp-chat-nicescroll-bar').slimscroll({height:'483px',size: '4px',color: '#878787',disableFadeOut : true,borderRadius:0});

	
	/*Refresh Init Js*/
	var refreshMe = '.refresh';
	$(document).on("click",refreshMe,function (e) {
		var panelToRefresh = $(this).closest('.panel').find('.refresh-container');
		var dataToRefresh = $(this).closest('.panel').find('.panel-wrapper');
		var loadingAnim = panelToRefresh.find('.la-anim-1');
		panelToRefresh.show();
		setTimeout(function(){
			loadingAnim.addClass('la-animate');
		},100);
		function started(){} //function before timeout
		setTimeout(function(){
			function completed(){} //function after timeout
			panelToRefresh.fadeOut(800);
			setTimeout(function(){
				loadingAnim.removeClass('la-animate');
			},800);
		},1500);
		  return false;
	});
	
	
	/*Nav Tab Responsive Js*/
	$(document).on('show.bs.tab', '.nav-tabs-responsive [data-toggle="tab"]', function(e) {
		var $target = $(e.target);
		var $tabs = $target.closest('.nav-tabs-responsive');
		var $current = $target.closest('li');
		var $parent = $current.closest('li.dropdown');
			$current = $parent.length > 0 ? $parent : $current;
		var $next = $current.next();
		var $prev = $current.prev();
		$tabs.find('>li').removeClass('next prev');
		$prev.addClass('prev');
		$next.addClass('next');
		return;
	});
};
/***** Magilla function end *****/


var boxLayout = function() {
	if((!$wrapper.hasClass("rtl-layout"))&&($wrapper.hasClass("box-layout")))
		$(".box-layout .fixed-sidebar-right").css({right: $wrapper.offset().left + 300});
		else if($wrapper.hasClass("box-layout rtl-layout"))
			$(".box-layout .fixed-sidebar-right").css({left: $wrapper.offset().left});
}
boxLayout();	

/**Only For Setting Panel Start**/
var fixedHeader = function() {
	if($(".setting-panel #switch_3").is(":checked")) {
		$wrapper.addClass("scrollable-nav");
	} else {
		$wrapper.removeClass("scrollable-nav");
	}
};
fixedHeader();	
$(document).on('change', '.setting-panel #switch_3', function () {
	fixedHeader();
	return false;
});

/*Primary Color Init*/
var primaryColor = 'input:radio[name="radio-primary-color"]';
if( $('input:radio[name="radio-primary-color"]').length > 0 ){
	$(primaryColor)[0].checked = true;
	$(document).on('click',primaryColor, function (e) {
		$wrapper.removeClass (function (index, className) {
			return (className.match (/(^|\s)pimary-color-\S+/g) || []).join(' ');
		}).addClass($(this).attr('id'));
		return;
	});
}

/*Reset Init*/
$(document).on('click', '#reset_setting', function (e) {
	$('.theme-option-wrap > li').removeClass('active-theme').first().addClass('active-theme');
	$wrapper.removeClass (function (index, className) {
		return (className.match (/(^|\s)theme-\S+/g) || []).join(' ');
	}).addClass('theme-1-active');
	// if($(".setting-panel #switch_3").is(":checked"))
	// 	$('.setting-panel .layout-switcher .switchery').trigger('click');
	// 	$('#pimary-color-red').trigger('click');
	return false;	
});

/*Only For Setting Panel end*/

/***** Resize function start *****/
$(window).on("resize", function () {
	setHeightWidth();
	boxLayout();
}).resize();
/***** Resize function end *****/

