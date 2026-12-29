let screen = $('#pd')
let exempt = '*#+'
const keytone = document.getElementById('neAudio');
$("#simu .pad li").on("click",function(e){
    var current = screen.val()
    keytone.src = '/media/beep.wav'
    keytone.play()

    var n = $(this).html()
    if(isNaN(n) && !exempt.includes(n))
        return false
    screen.val(current + $(this).html())
})

$('#pigaSimu').submit(function(e){
    e.preventDefault()
    var exten = String(this.phoneNumber.value || '').trim()
    if(!exten) {
        this.phoneNumber.focus()
        return
    }
    this.phoneNumber.value = exten
    screen.val(exten + "\nCalling..")
    makeCall(exten)
})

$('#kata').on('click',function(e){
    screen.val("")
})

$('.calllisten').click(function(e){
    console.log("CALL LISTEN")
    var exten = '*224' + $(this).data('exten')
    console.log("CALL LISTEN" + exten)
    makeCall(exten)
    // makeCall()
})

$('.clickDial').on('click',function(){
    var screenx = $('#pd')
    var exten = $(this).data('phone')
    if(!exten){ alert("Invalid phone"); return false}
    screenx.val(exten + "\nCalling..")
    makeCall(exten)
});

/*
$("#queue_switch").on('change',function(){
    delete queueOptions[1]
    if($("#queue_switch").is(":checked")){
        // check phone status

    }else{
        //
        // Request offline reason
        Swal.fire({
            title: 'Select Agent',
            input: 'select',
            inputOptions: queueOptions,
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
})*/
function updateQueueStatus(queuestatus=1,str='Available'){
    
    var frmData = new FormData()
    frmData.append("queuestatus",queuestatus)
    frmData.append("csrfmiddlewaretoken",$('input[name="csrfmiddlewaretoken"]').val())

    $.ajax({"url":"/calls/queue/" + queuestatus + "/",method:"POST","data":frmData,processData: false,contentType: false})
    .done(function(response){
        if(!str == 'Available')
            var strs = response.message
        else
            var strs = 'Status changed to <em style="color: red;">' + str + '</em> successfully'
                
        Swal.fire({
            icon: 'success',
            title: 'Success',
            html: strs
        })//.then(function(){window.location.reload()})
        var st = queuestatus == 1 ? true : false
        localStorage.setItem('prevqueue',queuestatus)
        $('#queue_switch_select').addClass(str.toLowerCase())
        console.log("QUEUE STATUS IS " + queuestatus)
        if(queuestatus == 7){
            console.log("SHOW WALKIN")
            $('#walkin').removeClass('hidden')
        }else{
            console.log("HIDE WALKIN")
            $('#walkin').addClass('hidden')
        }
    })
    .fail(function(response){
        Swal.fire({
            icon: 'error',
            title: 'Queue Status Error',
            html: response.message,
        })
        var st = queuestatus == 1 ? false : true
        $('#queue_switch_select').val(localStorage.getItem('prevqueue',0))
        // statusToggle()
    })
}
async function joinQueue(){
    var pstatus = false
    if(!phoneStatus()){
        pstatus = await startPhone()
        if(pstatus === true){
            updateQueueStatus()
        }else{
            Swal.fire({
                icon:"error",
                title:"Error",
                html:"Could not joined queue, check phone"
            }).then(function(){
                statusToggle()	
            })
        }
    }else{
        updateQueueStatus()
    }
}


$('#queue_switch_select').on('change',function(){
    // alert("CHANGED WOWSX" + )
    var queueVal = $(this).val()
    var valText = $("#queue_switch_select option:selected").text()
    
    if(queueVal == 1){
        joinQueue()
    }else{
        // Update offline reason
        updateQueueStatus(queueVal,valText)
        localStorage.setItem('inqueue',false)
    }
})
/*
$(document).on('change',"#queue_switch",function(){
    delete queueOptions[0]
    delete queueOptions[1]
    if($(this).is(":checked")){
        // check phone status
        joinQueue()
    }else{
        //
        // Request offline reason
        Swal.fire({
            title: 'Select Queue Option',
            input: 'select',
            inputOptions: queueOptions,
            inputPlaceholder: 'Select Agent',
            showCancelButton: true,
            inputValidator: function (value) {
                return new Promise(function (resolve, reject) {
                    if (value != '') {
                        resolve()
                    } else {
                        reject('You need to select an option')
                    }
                })
            }
        }).then((result) => {
            if(result != ''){
                // Swal.fire({
                //     type: 'success',
                //     title: 'Status Success',
                //     html: 'Status changed to <em style="color: red;">' + queueOptions[result] + '</em> successfully'
                // })
                updateQueueStatus(result,queueOptions[result])
                localStorage.setItem('inqueue',false)
            }else{
                Swal.fire({
                    type: 'error',
                    title: 'Status Error',
                    html: 'Could not update queue status'
                })
            }
        }).catch(function(c){
            Swal.fire({
                type: 'warning',
                title: 'Sorry',
                html: 'Could not proceed with the status change, sorry'
            })
            statusToggle(true)	
        });
    }
})*/
