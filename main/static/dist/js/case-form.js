'use strict'
var ayaxResponse = false
const ajaxCall = async function(actionlink,method='GET',postdata=false){
    $.ajax({"url":actionlink,method:method,data:postdata}).done(function(response){
        console.log(response)
        return {'status':true,'jsonbody':response.responseJSON,'body':response.responseText,'statustext':response.statusText,'statuscode':response.status}
        // return
    }).fail(function(response){
        return {'status':false,'jsonbody':response.responseJSON,'body':response.responseText,'statustext':response.statusText,'statuscode':response.status}
        // return
    })
}
var setFields = function(fields){
    var fdls_string = ``
    fields.forEach(function(field){
        fdls_string += `<div class="col-md-10">
                        <div class="form-group">
                            <label class="control-label">${field.field_name}(Max. ${field.field_max})</label>
                        </div>
                    </div>
                    <!--/span-->
                    <div class="col-md-2">
                        <div class="input-group">
                            <input type="number" name="${field.id}" min="0" class="form-control" required max="${field.field_max}" placeholder="Score">
                        </div>
                    </div>
                    <!--/span-->`
    })

    return fdls_string
}
var setSection = function(section){
    return `
            <h3><span class="head-font capitalize-font mt-5 float-left">${section.field_name} <br /> (<span id="fld1">0</span>/${section.field_max} Marks)<br /></span></h3>
            
            <fieldset name="fld1">
                <!-- /Row -->
                <div class="row pt-30">
                    ${setFields(section.fields)}
                </div>
                <!-- /Row -->
                <hr />
            </fieldset>`
}

function getForm(formid){
    $.ajax({"url":"/forms/" + formid + "/json/",method:'GET'}).done(function(response){
        var ind = 0
        response.sections.forEach(element => {
            // $('#frmLoadQA').append(setSection(element))
            $('#qa-advanced-form').append(setSection(element))
        });
        // return {'status':true,'jsonbody':response.responseJSON,'body':response.responseText,'statustext':response.statusText,'statuscode':response.status}
        // return
    }).fail(function(response){
        console.log("ERROR: " + response)
        // return {'status':false,'jsonbody':response.responseJSON,'body':response.responseText,'statustext':response.statusText,'statuscode':response.status}
        // return
    })
}

// $('.qa-form').on('show.bs.modal',function(e){
// $('.bs-qa-modal-lg').on('show.bs.modal',function(e){
//     getForm()
// })

$('#frmFields,#frmField').submit(function(e){
    e.preventDefault()
    $.ajax({"url":'',method:"POST","data":$(this).serialize()}).done(function(response){
        Swal.fire({
            icon: 'success',
            title: 'Success',
            html: response.message
            }).then(function(){window.location.reload()})	
        // $("#password_panel").click()

    }).fail(function(response){
        Swal.fire({
            icon: 'error',
            title: 'Error',
            html: response.responseJSON.message
        })
    })
})

function getCookie(name){
    var cookie = document.cookie.split('; ').find(function(item){ return item.startsWith(name + '=') })
    return cookie ? decodeURIComponent(cookie.split('=').slice(1).join('=')) : ''
}

$(document).on('click','.field_active',function(e){
    e.preventDefault()
    var fieldid = $(this).data('fieldid')
    var action = $(this).data('action')

    $.ajax({"url": "/forms/field/" + fieldid + '/' + action + '/',method:"POST",headers:{'X-CSRFToken':getCookie('csrftoken')}}).done(function(response){
        Swal.fire({
            icon: 'success',
            title: 'Success',
            html: response.message
            }).then(function(){window.location.reload()})	
        // $("#password_panel").click()

    }).fail(function(response){
        Swal.fire({
            icon: 'error',
            title: 'Error',
            html: response.responseJSON ? response.responseJSON.message : 'The field could not be updated.'
        })
    })
})

$('.field_edit').on('show.bs.modal',function(e){
    var r = e.relatedTarget
    var fieldid = $(r).data('fieldid')
    // load edit form
    $('#frmField>.form-body').load('/forms/field/' + fieldid + '/')
})

$('#frmQax').on('submit',function(e){
    e.preventDefault()
    $.ajax({"url":'/forms/results/1/',method:"POST","data":$(this).serialize()}).done(function(response){
        Swal.fire({
            icon: 'success',
            title: 'Success',
            html: response.message
        })
            
    }).fail(function(response){
        Swal.fire({
            icon: 'error',
            title: 'Error',
            html: response.responseJSON.message
        })
    })
})
