/*FormWizard Init*/
$(function(){
	"use strict";
	
	$('.bs-case-modal-lg').on('show.bs.modal', function (e) {
		runTimer("timer")
		// alert("COMING")
		//     setTimeout(() => {
		// 		Swal.fire({
		// 			title: 'Input in Bootstrap modal',
		// 			input: 'text',
		// 			inputAttributes: {'id':'trx_phone'},
		// 			onOpen: () => {
		// 				setTimeout(() => {
		// 					console.log("OPENED THE MODAL CONT")
		// 					swal.getInput().focus();
		// 					console.log("LETS SEE")
		// 					// swal.getInput().focus();
		// 				}, 10);
		// 			}
		// 		});
		// 	}, 30);
		// set status to walkin
		// get history
		// getHistory(10001)
	})

	$('.bs-case-modal-lg').on('hide.bs.modal', function (e) {
		$('#case-form').trigger("reset")

		var src = $('#case_source').val()

		$("#timer").html("")
		clearInterval(timeInterval)
		$('select[name="disposition"]').val("")
		
		var btn = $(this).find("button[type=submit]")
		btn.attr("disabled",false)
		$('#home_tab_8').click()

		if (src == 2){
			$('#ivrOptions').addClass('hidden')
			$('#callActions').addClass('hidden')
			$('#cdrid').remove()
			$('#callCancel').click()
		}
	})

	if($('#case-form').length >0){
		var form_2 = $("#case-form");
		form_2.validate({
			errorPlacement: function errorPlacement(error, element) { element.before(error); },
			rules: {
				reporter_fname:{
					required:{"message":"This field is required"}
				},
				reporter_othername:{
					required:true
				},
				reporter_phone:{
					required:{"message":"This field is required"}
				},
				reporter_upi:{
					required:true,
					// pattern:/^\d\/(\d{2}\/){3}\d{1,6}$/
				},
				issue_description:{
					required:true
				},
				case_status:{
					required:true
				},
				case_narrative:{
					required:true
				},
				case_resolution:{
					required:{"message":"This field is required"}
				}
			}
		})
		
		function get_field(type,id,options=[1,2,3,4,5]){
			var min_str = '' 
			if(type == 'number')
				min_str = ' value = "0" ' 

			if(type=='textarea'){
				return '<textarea  class="form-control" rows="5" name="question_' + id + '"></textarea>'
			}else{
				if(type=='select'){
					var ret =  '<select  class="form-control" name="question_' + id + '">'
					options.forEach(function(item){
						ret += '<option value="' + item + '">' + item + '</option>'
					})
					ret += '</select>'
					return ret
				}else{
					return '<input  class="form-control" ' + min_str + '  type="' + type + '" name="question_' + id + '"/>'
				}
			}
		}

		$('#case-form').submit(function(e){
			e.preventDefault()
			$('#callCancel').click()
			var formerrors = false
			$(this).find('input,select').each(function(){
				if(($(this).hasClass('error') || $(this).attr('required')) && $(this).val() ==""){
					formerrors = true
					if(!$(this).hasClass('error')) $(this).addClass('error')
					var selid = 'select2-' + $(this).attr('id') + '-container'
					if($('#' + selid).length > 0) $('#' + selid).addClass('error') 
				}
			})

			if(formerrors)	{
				Swal.fire({
					icon: 'info',
					title: 'Invalid Data',
					html: "Not all required fields have been filled"
				})
				return false
			}
			if(!$(this).valid())
				return false
			else{
				var btn = $(this).find("button[type=submit]")
				btn.attr("disabled",true)
			}
			
			var frmData = new FormData(this)
			
				
			$.ajax({"url":"/cases/",method:"POST",data:frmData,processData: false,contentType: false,}).done(function(response){
				Swal.fire({
					icon: 'success',
					title: 'Success',
					html: response.message
				}).then(function(){
					$('.modal').modal('hide')
					window.location.reload()
				})
			}).error(function(response){
				btn.attr("disabled",false)
				Swal.fire({
					icon: 'error',
					title: 'Error',
					html: response.message
				})
			})
		});
	}
	/* Basic Wizard Init*/
	if($('#example-basic').length >0)
		$("#example-basic").steps({
			headerTag: "h3",
			bodyTag: "section",
			transitionEffect: "fade",
			autoFocus: true,
			titleTemplate: '<span class="number">#index#</span> #title#',
		});
	
	
		if($('#example-advanced-form').length >0){
			var form_2 = $("#example-advanced-form");
			form_2.steps({
				headerTag: "h3",
				bodyTag: "fieldset",
				transitionEffect: "fade",
				titleTemplate: '#title#',
				labels: {
					finish: "place order",
					next: "Next",
					previous: "Previous",
				},
				onStepChanging: function (event, currentIndex, newIndex)
				{
					// Allways allow previous action even if the current form is not valid!
					if (currentIndex > newIndex)
					{
						return true;
					}
					// Forbid next action on "Warning" step if the user is to young
					if (newIndex === 3 && Number($("#age-2").val()) < 18)
					{
						return false;
					}
					// Needed in some cases if the user went back (clean up)
					if (currentIndex < newIndex)
					{
						// To remove error styles
						form_2.find(".body:eq(" + newIndex + ") label.error").remove();
						form_2.find(".body:eq(" + newIndex + ") .error").removeClass("error");
					}
					form_2.validate().settings.ignore = ":disabled,:hidden";
					return form_2.valid();
				},
				onFinishing: function (event, currentIndex)
				{
					form_2.validate().settings.ignore = ":disabled";
					return form_2.valid();
				},
				onFinished: function (event, currentIndex)
				{
					alert("Submitted!");
				}
			}).validate({
				errorPlacement: function errorPlacement(error, element) { element.before(error); },
				rules: {
					confirm: {
						equalTo: "#password-2"
					}
				}
			});
		}

		if($('#qa-advanced-form').length >0){
			var form_1 = $("#qa-advanced-form");
			form_1.steps({
				headerTag: "h3",
				bodyTag: "fieldset",
				transitionEffect: "fade",
				titleTemplate: '#title#',
				labels: {
					finish: "Submit",
					next: "Next",
					previous: "Previous",
				},
				onStepChanging: function (event, currentIndex, newIndex)
				{
					// Allways allow previous action even if the current form is not valid!
					if (currentIndex > newIndex)
					{
						return true;
					}
					// Forbid next action on "Warning" step if the user is to young
					if (newIndex === 3 && Number($("#age-2").val()) < 18)
					{
						return false;
					}
					// Needed in some cases if the user went back (clean up)
					if (currentIndex < newIndex)
					{
						// To remove error styles
						form_1.find(".body:eq(" + newIndex + ") label.error").remove();
						form_1.find(".body:eq(" + newIndex + ") .error").removeClass("error");
					}
					form_1.validate().settings.ignore = ":disabled,:hidden";
					return form_1.valid();
				},
				onFinishing: function (event, currentIndex)
				{
					form_1.validate().settings.ignore = ":disabled";
					return form_1.valid();
				},
				onFinished: function (event, currentIndex)
				{
					// $('a[href="#finish"]').parent('li').addClass("disabled").attr('aria-disabled',true)
					$('a[href="#finish"]').addClass('hidden') // /calls/qa/analyze/
					$.ajax({"url":"/forms/results/1/",method:"POST","data":form_1.serialize()}).done(function(response){
						Swal.fire({
							icon: 'success',
							title: 'Success',
							html: response.message
						}).then(function(){window.location.reload()})
		
					}).fail(function(response){
						// $('a[href="#finish"]').parent('li').removeClass("disabled").attr('aria-disabled',false)
						$('a[href="#finish"]').removeClass('hidden')
						Swal.fire({
							icon: 'error',
							title: 'Error',
							html:response.message
						})
					})
				}
			}).validate({
				errorPlacement: function errorPlacement(error, element) { element.before(error); },
				rules: {
					confirm: {
						equalTo: "#password-2"
					}
				}
			});
		}
		
	if($('#qa-advanced-form2').length >0){
		var form_2 = $("#qa-advanced-form2");
		form_2.steps({
			headerTag: "h3",
			bodyTag: "fieldset",
			transitionEffect: "fade",
			titleTemplate: '#title#',
			labels: {
				finish: "Submit",
				next: "Next",
				previous: "Previous",
			},
			onStepChanging: function (event, currentIndex, newIndex)
			{
				// Allways allow previous action even if the current form is not valid!
				if (currentIndex > newIndex)
				{
					return true;
				}
				// Forbid next action on "Warning" step if the user is to young
				if (newIndex === 3 && Number($("#age-2").val()) < 18)
				{
					return false;
				}
				// Needed in some cases if the user went back (clean up)
				if (currentIndex < newIndex)
				{
					// To remove error styles
					form_2.find(".body:eq(" + newIndex + ") label.error").remove();
					form_2.find(".body:eq(" + newIndex + ") .error").removeClass("error");
				}
				form_2.validate().settings.ignore = ":disabled,:hidden";
				return form_2.valid();
			},
			onFinishing: function (event, currentIndex)
			{
				form_2.validate().settings.ignore = ":disabled";
				return form_2.valid();
			},
			onFinished: function (event, currentIndex)
			{
				$.ajax({"url":"/forms/results/2/",method:"POST","data":form_2.serialize()}).done(function(response){
					Swal.fire({
						icon: 'success',
						title: 'Success',
						html: response.message
					  }).then(function(){window.location.reload()})	
				}).fail(function(response){
					Swal.fire({
						icon: 'error',
						title: 'Error',
						html: response.message
					})
				})
			}
		})
		// .validate({
		// 	errorPlacement: function errorPlacement(error, element) { element.before(error); },
		// 	rules: {
		// 		confirm: {
		// 			equalTo: "#password-2"
		// 		}
		// 	}
		// });
	}

	$("#passwd").validate({
		errorPlacement: function errorPlacement(error, element) { element.before(error); },
		rules: {
			confirm: {
				equalTo: "#password-2"
			}
		}
	})
	$("#passwd").submit(function(e){
		e.preventDefault()		
		$.ajax({"url":'/users/1/changepassword/',method:"POST","data":$(this).serialize()}).done(function(response){
			Swal.fire({
				icon: 'success',
				title: 'Success',
				html: response.message
			  })
			$("#password_panel").click()

		}).fail(function(response){
			Swal.fire({
				icon: 'error',
				title: 'Error',
				html: response.message
			})
		})
	})

	$("#frmNewUser").submit(function(e){
		e.preventDefault()
		$.ajax({"url":'/users/',method:"POST","data":$(this).serialize()}).done(function(response){
				Swal.fire({
						icon: 'success',
						title: 'Success',
						html: response.message
				}).then(function(){window.location.reload()})

		}).fail(function(response,resp){
				Swal.fire({
						icon: 'error',
						title: 'Error',
						html: response.responseJSON.message
					})
		})
	})

	$("#edituser").submit(function(e){
		e.preventDefault()		
		$.ajax({"url":'/users/' + $('#edituserid').val() + '/edit/',method:"POST","data":$(this).serialize()}).done(function(response){
			Swal.fire({
				icon: 'success',
				title: 'Success',
				html: response.message
			}).then(function(){window.location.reload()})

		}).fail(function(response,resp){
			Swal.fire({
				icon: 'error',
				title: 'Error',
				html: response.message
			  })
		})
	})

	$('select[name="disposition"]').change(function(e){
		var vala = $(this).val()
		if(vala == "") return false
		$('#callCancel').click()
		/*if(parseInt(vala) == 15){
			//call transfer
			console.log("Initiate Call transfer")
			// get available endpoints and users
			
			$.ajax({"url":"/users/0/transfer/",method:"GET"}).done(function(response){
				if(response.users){
					var inputoptions = {}
					response.users.forEach(function(item){
						inputoptions[item.id] = item.endpoint__id + " - " + item.username
					})
					Swal.fire({
						title: 'Select Agent',
						input: 'select',
						inputOptions: inputoptions,
						inputPlaceholder: 'Select Agent',
						showCancelButton: true,
						inputValidator: function (value) {
						  return new Promise(function (resolve, reject) {
							if (value != '') {
							  resolve()
							} else {
							  reject('You need to select an agent')
							}
						  })
						}
					  }).then(function (result) {
						// Swal.fire({
						//   type: 'success',
						//   html: 'You chose to transfer the call to: ' + inputoptions[result]
						// })
						
						$("#case-form").append('<input type="hidden" name="transfer" value="' + result + '" />')
						$("#case-form").append('<input type="hidden" name="disposition" value="' + vala + '" />')
						transferCall(result)
					  })
				}	
			}).fail(function(response){
				Swal.fire({
					type: 'error',
					title: 'Erros',
					html: response.responseJSON.message
				  })
			})
			
		}else{*/
			$("#case-form").append('<input type="hidden" name="disposition" value="' + vala + '" />')
			submitCase($("#case-form"))
		//}
	})

	
		// $('#survey').modal()
		$('#survey-form').submit(function(e){
			e.preventDefault()
			$.ajax({'method':'POST','url':"/surveys/",'data':$(this).serialize()}).done(function(response){
				Swal.fire({
					icon: 'success',
					title: 'Survey Success',
					html: response.message
				}).then(function(){
					// window.location.reload()
					$('.modal').modal('hide')
				})
			})
			.fail(function(response){
				Swal.fire({
					icon: 'error',
					title: response.statusText,
					html: response.message
				})
			})

		})

	function submitCase(caseform){
		$.ajax({"url":"/cases/",method:"POST","data":caseform.serialize()}).done(function(response){
			Swal.fire({
				icon: 'success',
				title: 'Success',
				html: response.message
			}).then(function(){
				// window.location.reload()
				$('.modal').modal('hide')
			})

		}).fail(function(response){
			Swal.fire({
				icon: 'error',
				title: 'Error',
				html: response.message
			})
		})
	}	
	$('#searchCases').click(function(e){
		var regno = document.getElementById('benGegNo').value
		
		if(!regno) return false

		$.ajax({"url":'/api/cases/',method:"GET",data:{"search":regno},contentType: false}).done(function(response){
			var container = document.getElementById('historical_cases')
			while (container.firstChild) container.removeChild(container.firstChild)
			if (response.results && response.results.length) {
				var table = document.createElement('table')
				table.className = 'table'
				var head = table.createTHead().insertRow()
				;['Case ID', 'Case Category', 'Case Status', 'Case Priority'].forEach(function(title) {
					var cell = document.createElement('th')
					cell.scope = 'col'
					cell.textContent = title
					head.appendChild(cell)
				})
				var body = table.createTBody()
				response.results.forEach(function(thecase) {
					var row = body.insertRow()
					var caseCell = row.insertCell()
					var link = document.createElement('a')
					link.href = '/cases/' + encodeURIComponent(thecase.id) + '/'
					link.textContent = thecase.case_number || 'Open case'
					caseCell.appendChild(link)
					;[
						thecase.case_category && thecase.case_category.category_name,
						thecase.case_status && thecase.case_status.category_name,
						thecase.case_priority && thecase.case_priority.category_name
					].forEach(function(value) { row.insertCell().textContent = value || '—' })
				})
				container.appendChild(table)
			} else {
				var empty = document.createElement('p')
				empty.textContent = 'No matching cases found.'
				container.appendChild(empty)
			}
		}).fail(function(response){
			var error = document.createElement('p')
			error.className = 'alert alert-danger'
			error.setAttribute('role', 'alert')
			error.textContent = (response.responseJSON && response.responseJSON.message) || 'Case history could not be loaded.'
			var container = document.getElementById('historical_cases')
			while (container.firstChild) container.removeChild(container.firstChild)
			container.appendChild(error)
		})
	})
});
