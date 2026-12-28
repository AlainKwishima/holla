'use strict'
var ayaxResponse = false
const ajaxCalls = async function(actionlink,method='GET',postdata=false){
    $.ajax({"url":actionlink,method:method,data:postdata}).done(function(response){
        // console.log("THISIS IT: " + JSON.stringify(response))
        // return {'status':true,'jsonbody':response,'body':response.responseText,'statustext':response.statusText,'statuscode':response.status}
        // return
        Swal.fire({
            icon: 'success',
            title: 'Success',
            text: response.message
        }).then(function(){
            window.location.reload()
        });
        return
    }).fail(function(response){
        console.log("THISIS IT: " + JSON.stringify(response))
        // return {'status':false,'jsonbody':response.responseJSON,'body':response.responseText,'statustext':response.statusText,'statuscode':response.status}
        // return
        Swal.fire({
            icon: 'error',
            title: 'Error',
            text: response.responseJSON.message
        });
        return
    })
}

// const endpointfrm = document.getElementById('frmEndpoint')

// endpointfrm.submit(function(e){
//     alert("SUBMIT")
//     e.preventDefault()

//     var res = ajaxCalls("","POST",$(this).serialize())
//     console.log("CHERU RESPONSE: " + JSON.stringify(res))
// })
$('#frmEndpoint').on('submit',function(e){
    e.preventDefault()
    ajaxCalls("endpoint/","POST",$(this).serialize())
    
})

$('#ivrnew,#campaignnew,#queuenew,#newsound,#frmAnnouncement').submit(function(e){
    e.preventDefault()
    var formData = new FormData(this)
    $.ajax({
        url:$(this).attr("action"),
        type: 'POST',
        data: formData,
        async: false,
        success: function (response){
            Swal.fire({
                icon: 'success',
                title: 'Success',
                html: response.message
            }).then(function(res){
                window.location.reload()
            })
        },
        cache: false,
        contentType: false,
        processData: false,
        fail:function(response){
            Swal.fire({
                icon: 'error',
                title: 'Error',
                html: response.message
            })
        }
    })
    return false
})

$('input[name="currentcampaign"]').on('change',function(){
        var formData = new FormData()
        formData.append('currentcampaign',$(this).val())
        formData.append('csrfmiddlewaretoken',$('input[name="csrfmiddlewaretoken"]').val())
        $.ajax({
                url:"campaign/",
                type: 'POST',
                data: formData,
                async: false,
                success: function (response) {
                        Swal.fire({
                        icon: 'success',
                        html: response.message
                        }).then(function(){
                            window.location.reload()
                        })
                },
                cache: false,
                contentType: false,
                processData: false,
                fail:function(response){
                        Swal.fire({
                        icon: 'error',
                        html: response.message
                        })
                }
                })
        return false
})


function loadivr(id){
    $.ajax({
            url:"ivrs/" + id+"/",
            type: 'GET',
            // data: formData,
            async: false,
            success: function (response) {
                    Swal.fire({
                    icon: 'success',
                    html: response.message
                    })
            },
            cache: false,
            contentType: false,
            processData: false,
            fail:function(response){
                    Swal.fire({
                    icon: 'error',
                    html: response.message
                    })
            }
    })
}

$('.cedit').click(function(){
    var campaign = $(this).data('campaign')
    $('.bs-campaign-modal').modal('show')
    $('#id_campname').val(campaign.name).after('<input type="hidden" name="campaignid" value="' + campaign.id + '" />')

    $('.currentaudio').html('<span class="ml-50">' + campaign.audio + '</span>')
})