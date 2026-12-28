async function getUserDetails(){
    const url = '/users/user/';
    const data = '{}';
    
    const response = await fetch(url, {
        method: 'GET',
        headers: {
            'Content-Type': 'application/json',
        },
        // body: data,
    })
    var sipuser = await response.json();    
    if(sipuser.exten){
        localStorage.setItem('sipSession',JSON.stringify(sipuser))
        connectPhone(sipuser)
    }else{
        console.log("DO NOT REGISTER")
    }
}

function siplog(msg){
    var frmData = new FormData()
    frmData.append('message',`[SIP LOG] - ${msg}`)
    frmData.append('url',"")
    frmData.append('line',"")
    customlog(frmData)
}

function conferCall(channel,selected=[],external=0){
    var frmData = new FormData()
    frmData.append('csrfmiddlewaretoken',$('input[name="csrfmiddlewaretoken').val())
    // frmData.append('external',external)
    frmData.append('channel',channel)
    frmData.append('selected',selected.join(","))

    $.ajax({"url":'/calls/confer/',method:"POST","data":frmData,processData: false,contentType: false}).done(function(response){
        Swal.fire({
            icon: 'success',
            html: response.message
        }).then(function(){
            // $("#case-form").submit()
            $('#disposition').val(8)
        })
    }).fail(function(response){
        console.log(JSON.stringify(response))
        Swal.fire({
            icon: 'error',
            title: 'Error',
            html: response.responseText
        })
    })
}


function transferCall(userid,caller,external=0){
    var frmData = new FormData()
    frmData.append('csrfmiddlewaretoken',$('input[name="csrfmiddlewaretoken').val())
    frmData.append('external',external)
    frmData.append('caller',caller)
    frmData.append('agent',agent_channel)

    $.ajax({"url":'/calls/transfer/' + userid + '/',method:"POST","data":frmData,processData: false,contentType: false}).done(function(response){
        Swal.fire({
            icon: 'success',
            html: response.message
        }).then(function(){
            // $("#case-form").submit()
            $('#disposition').val(8)
        })
    }).fail(function(response){
        console.log(JSON.stringify(response))
        Swal.fire({
            icon: 'error',
            title: 'Error',
            html: response.responseText
        })
    })
}

let cdrid = false
async function getHistory(cdrid){
    const params = new URLSearchParams({ 'cdrid': cdrid }).toString();
    const url = `/calls/history/?${params}`;
    const response = await fetch(url, {
        method: 'GET',
        headers: {
            'Content-Type': 'application/json',
        }//,
        //body: data,
    });

    var history = await response.json();
    
    if(history.call == undefined){
        var frmData = new FormData()
        frmData.append('message',JSON.stringify(history))
        customlog(frmData)
    }

    if(history.call.lastapp.toLowerCase() == 'hangup'){
        $('#reporter_phone').val("")
        $('#callActions').addClass('hidden')
        $(".bs-case-modal-lg").modal('hide')
        // sessionCall.reject()
        return {lastapp:'hangup'}
    }

    cdrid = history.call.id
    var ivrs = history.call.ivr_choices.split(",")
    
    var languages = {1:"Kinyarwanda",2:"English",3:"French"}
    var language = languages[ivrs[1]]

    $('input[name="case_source"]').val(2)
    .after('<input name="ticket_language" value="' + language + '" type="hidden" />')

    var stl = {'Kinyarwanda':"text-green",'English':'text-red','French':"text-warning"}
    
    // var services = {1:"Police Services",2:"Immigration Services",3:"IPPA Services",4:"Other Services"}
	var services = history.services
    $('#ivrOptions').html('<small>IVR: <span class="' + stl[language] + '">Language: <strong>' + language + '</strong></span>') //<span class="text-info"> Service: <strong>' + services[ivrs[2]] + '</strong></span></small>')
    $('#ivrOptions').removeClass('hidden')

    if(history.reporter){
        $('input[name="reporter_fname"]').val(history.reporter.firstname)
        $('input[name="reporter_othername"]').val(history.reporter.lastname)
        $('input[name="reporter_province"]').val(history.reporter.reporter_province)
        $('input[name="reporter_district"]').val(history.reporter.reporter_district)
        $('input[name="reporter_sector"]').val(history.reporter.reporter_sector)
        // $('input[name="reporter_email"]').val(history.reporter.email)
        // $('input[name="reporter_gender"]').val(history.reporter.gender)
    }
    
    if(Array.isArray(history.cases)){
        case_str = `<table class="table table-stripped table-bordered mt-10"><tr><th>#</th><th>Case Number</th><th>Case Category</th><th>Case Status</th><th>Date</th></tr>`
        history.cases.forEach(function(item,i){
            case_str += `<tr><td>${++i}.</td><td>${item.case_number}</td><td>${item.case_category__category_name}</td><td>${item.case_status__category_name}</td><td>${item.case_createdon.replace('T',' ')}</td></tr>`
        })
        case_str += `</table>`
        $('#historical_cases').html(case_str)
    }

    if(Array.isArray(history.calls)){
        $('#historical_calls').html('Call Times: ' + history.calls.length + " Last Call On: " + history.calls[0].calldate + " Status: " + history.calls[0].disposition)
    }
    return {'lastapp':history.call.hangup}
}

var statusToggle = function(queuestatus=0,status=false){
    // $('#queue_switch_select').val(queuestatus)
    /*var checks = checked ? 'checked' : ""
    $('.queue_switch').html('<input type="checkbox" id="queue_switch" ' + checks + ' class="js-switch" data-color="#056333" data-secondary-color="#dc0030" data-size="small" />')
    
    // if(status){
    //     $('.queuAvailability').remove()
        // $('.queue_switch').after('<span class="text-warning queuAvailability"> ' + status + ' <i class="zmdi zmdi-time top-redo-icon"></i></span>')
    // }	
    
    // console.log("THE CHECK COMING")
    if(checked){ 
        $('.queuAvailability').remove()
        $('.queue_switch').after('<span class="text-success queuAvailability">AVAILABLE  <i class="zmdi zmdi-check top-redo-icon"></i></span>')
    }
    
    if(status){
        $('.queuAvailability').remove()
        $('.queue_switch').after('<span class="text-warning queuAvailability"> ' + status + ' <i class="zmdi zmdi-time top-redo-icon"></i></span>')
    }

    var qswitch = document.getElementById('queue_switch')
    if(qswitch){
        var sdata = $(qswitch).data()
        new Switchery(qswitch, sdata);
    }*/
}

//localStorage.clear()
let userAgent = false
let callSession = false
let callInProgress = false
let channel = false
let agent_channel = false

const holdBtn = document.getElementById('callHold')
const unholdBtn = document.getElementById('callUnhold')
const conferenceBtn = document.getElementById('callConference')
const listenBtn = document.getElementsByClassName('callListen')
const blacklist = document.getElementById('callBlacklist')
const callCancel = document.getElementById('callCancel')
const callTransfer = document.getElementById('callTransfer')
const caseDispose = document.getElementById('disposition')
// const soundboardplay = document.getElementById('soundboardplay')

const host = window.location.hostname
const port = 8087

if(!localStorage.getItem('sipSession')){
    getUserDetails()
}else{
    var sesval = JSON.parse(localStorage.getItem('sipSession'))
    if(sesval.pax != ""){
        connectPhone(sesval)
    }
    else{
        getUserDetails()
    }
}

Notification.requestPermission().then(function(permission) {
    if (permission === 'granted') {
    }else{
        alert("Permission not granted, ringback will require active page")
    }
});

// const host = userdet.host ? userdet.host  : window.location.hostname
// const exten = userdet.exten
// const port = userdet.port ? userdet.port  : 8087

var elems = Array.prototype.slice.call(document.querySelectorAll('.js-switch'));

function connectPhone(userdet){
    uri = SIP.UserAgent.makeURI('sip:' + userdet.exten + '@' + host);
    if (!uri) {
        throw new Error("Failed to create URI");
    }

    var transportOptions = {
        server: "wss://" + host + ':' + port + '/ws',
        forceNew: true,
        transports: ["polling"]
    };

    const UAoptions = {
        authorizationPassword: userdet.pax,
        authorizationUsername: userdet.exten,
        transportOptions: transportOptions,
        uri: uri,
        aor:uri
    }

    userAgent = new SIP.UserAgent(UAoptions);
    startPhone()

    if(localStorage.getItem('inqueue') == 1 && ep_status == 'AVAILABLE'){
        statusToggle(true)
    }else{
        statusToggle(false,ep_status)
    }

    /*
    * Setup handling for incoming INVITE requests
    */
    userAgent.delegate = {
        onInvite: function (invitation) {
            //check if current session is active
            if ((callSession && callSession.state !== "terminated") || $('#cdrid').val() != undefined) {
                // Reject incoming call if another is active
                invitation.reject({
                    statusCode: 486, // Busy Here
                    reasonPhrase: "User Busy"
                });
                siplog("Rejected: Another session is active." + invitation.request.getHeader('X-CDRID')) 
                return;
            }
            // An Invitation is a Session
            callSession = invitation;
            
            mediaElement.src = '/media/incoming.mp3';
            mediaElement.play();
            cdrid = callSession.request.getHeader('X-CDRID');
            language = callSession.request.getHeader('X-LANGUAGE','KINY');
            channel = callSession.request.getHeader('X-CALLER_CHANNEL')
            agent_channel = callSession.request.getHeader('X-AGENT_CHANNEL')

            Swal.fire({   
                title: "<small class=\"text-success\">Language: " + language + "</small> <br />Incoming Call..",   
                html: "Caller Phone: " + callSession.request.from.uri.normal.user,   
                icon: "warning",   
                showCancelButton: true,   
                confirmButtonColor: "#f2b701",   
                confirmButtonText: "Receive",   
                cancelButtonText: "Cancel",
                imageUrl: '/static/dist/img/phone-ringing.gif',   
                // closeOnConfirm: false,   
                // closeOnCancel: false ,
                allowOutsideClick:false,
                preConfirm: async () => {
                    try {
                    // Call your async function
                    const result = await getHistory(cdrid);
                    return result; // this becomes result.value
                    } catch (err) {
                        console.log("ERROR FETCHING HISTORY: " + err.message)
                        // Swal.showValidationMessage(`Request failed: ${err.message}`);
                    }
                }
            }).then(function(answered){
                var history = answered.value
                
                if (history && history.lastapp == 'hangup') {
                    callSession.reject()
                    return 
                }

                if (answered.isConfirmed) {   
                    $('#case_source').after('<input name="cdr" id="cdrid" value="' + cdrid + '" type="hidden" />')
                                    
                    // form popup
                    // Setup incoming session delegate
                    var constrainsDefault = {
                        audio: true,
                        video: false
                    };
                    var options = {
                        sessionDescriptionHandlerOptions: {
                            iceGatheringTimeout: 1000,
                            constraints: constrainsDefault
                        }
                    };
                    callSession.accept(options)
                    mediaElement.pause();
                    callInProgress = true

                    // for client call
                    //pop form
                    $(".bs-case-modal-lg").modal('show')

                    $('#reporter_phone').val(callSession.request.from.uri.normal.user)
                    $('#callActions').removeClass('hidden')
                } else if (answered.isDismissed && answered.dismiss === Swal.DismissReason.cancel) {
                    // ❌ Cancel button or outside click
                    console.log('User cancelled the dialog')
                    callSession.reject()
                    callInProgress = false
                    Swal.fire("Cancelled", "Your call has been cancelled successully", "error");
                }
            });

            //end for client call
            invitation.delegate = {
                // Handle incoming REFER request.
                onRefer: function (referral) {
                    // ...
                },
            };
            
            // Handle incoming session state changes.
            callSession.stateChange.addListener(function (newState) {
                switch (newState) {
                    case SIP.SessionState.Establishing:
                        updateStatus('Ringing..')
                        break;
                    case SIP.SessionState.Established:
                        // Session has been established.
                        updateStatus('On Call')
                        setupRemoteMedia(invitation);
                        // set user on call
                        break;
                    case SIP.SessionState.Terminated:
                        // Session has terminated.
                        updateStatus('Connected')
                        callInProgress = false
                        Swal.close()
                        cleanupMedia(callSession)
                        callSession = null
                        invitation = null
                        break;
                    default:
                        updateStatus('Ringing..')
                        break;
                }
            });
            var callheld = false
            holdBtn.addEventListener('click', () => {
                holdunhold(true)
            });

            unholdBtn.addEventListener('click', () => {
                holdunhold(false)
            });

            function holdunhold(action){
                ret = false
                if(callInProgress){
                    const sessionDescriptionHandlerOptions = { //:SIP.Web.SessionDescriptionHandlerOptions
                        hold: action // set to false to "unhold" session
                    }
                    callSession.sessionDescriptionHandlerOptionsReInvite = sessionDescriptionHandlerOptions;
                      
                    const options = { //: SessionInviteOptions
                        requestDelegate: {
                            onAccept: () => {
                                // session is on un/hold
                                if(action){
                                    holdBtn.classList.add("hidden");
                                    unholdBtn.classList.remove("hidden");
                                }else{
                                    unholdBtn.classList.add("hidden");
                                    holdBtn.classList.remove("hidden");
                                }
                                callheld = action
                                console.log("Action Failed")
                            },
                            onReject: () => {
                                ret = true
                                // re-invite request was rejected, call not on hold
                                console.log("Action Failed")
                            }
                        }
                    };
                    callSession
                    .invite(options)
                    .catch((error) => {
                        if (error instanceof SIP.RequestPendingError) {
                            // a hold request is already in progress
                            console.log("Request already sent")
                            ret = false
                        }
                    });
                    return ret
                }else{
                    return false
                }
            }
            
            callCancel.addEventListener('click', () => {
                if (callSession) {
                    callSession.bye()
                }
            });

            callTransfer.addEventListener('click', () => {
                $(this).attr('disabled',true)
                if (!callSession) {
                    Swal.fire({icon:"info",text:"No Active Call",title:"Invalid!"})
                    return
                }

                // get users
                
                $.ajax({"url":"/users/0/transfer/",method:"GET"}).done(function(response){
                    if(response.users){
                        var inputoptions = {}
                        response.users.forEach(function(item){
                            inputoptions[item.id] = item.endpoint__id + " - " + item.username
                        })
                        var title = 'Select Agent'
                        var external = confirm("Do you want to transfer to an external number?")

                        caller = callSession.request.from.uri.normal.user
                        console.log("CALLER: " + JSON.stringify(callSession.request.from))
                        if(external){
                            external = 1
                            var number = prompt('Enter Phone Number')
                            if(!number || number.length < 9 || number.length > 12){alert('Invalid number, try again'); return false}
                            // type = 'text'
                            // title = 'Enter Number'
                            transferCall(number,channel,1)
                        }else{
                            type = 'select' 
                            external = 0
                        //}
                            Swal.fire({
                                title: title,
                                input: type,
                                inputOptions: inputoptions,
                                // inputPlaceholder: title,
                                showCancelButton: true,
                                onOpen: () => {
                                    setTimeout(Swal.getInput().focus(),5);
                                },
                                // preConfirm: () => {
                                //     const inputValue = Swal.getInput().value;
                                //     if (!inputValue) {
                                //         swal.showValidationMessage('This field is required');
                                //         return false;
                                //     }
                                //     return inputValue;
                                // },
                                inputValidator: function (value) {
                                    return new Promise(function (resolve, reject) {
                                        if (value != '') {
                                            resolve()
                                        } else {
                                            reject('This field is required')
                                        }
                                    })
                                }
                            }).then(function (result) {
                                // caller = callSession.request.from.uri.normal.user
                                transferCall(result,caller,external)
                                // call transfer
                                /*var transferTarget = SIP.UserAgent.makeURI("sip:" + result + "@" + host);
                                if (!transferTarget) {
                                    throw new Error("Failed to create transfer target URI.");
                                }
                                callSession.refer(transferTarget, {
                                    // Example of extra headers in REFER request
                                    requestOptions: {
                                        extraHeaders: [
                                            'X-Referred-By-Someone: User'
                                        ]
                                    },
                                    requestDelegate: {
                                        onAccept: function () {
                                            // set disposition and current user status
                                        }
                                    }
                                });*/
                            })
                        }
                    }	
                }).fail(function(response){
                    Swal.fire({
                        icon: 'error',
                        title: 'Errors',
                        html: response.responseJSON.message
                    })
                    return
                })
            });

            blacklist.addEventListener('click', () => {
                var formData = new FormData()
                formData.append('cdrid',$('#cdrid').val())
                formData.append('csrfmiddlewaretoken',$('input[name="csrfmiddlewaretoken"]').val())
                $.ajax({
                    url:"calls/blacklist/",
                    type: 'POST',
                    data: formData,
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
            });

            
            conferenceBtn.addEventListener('click', () => {
                if (!callSession) {
                    Swal.fire({icon:"info",text:"No Active Call",title:"Invalid!"})
                    return
                }
                
                var telephones = prompt("Enter number to add to conference, comma separated")
                if(!telephones) return false
                var conftels = telephones.split(",")
                var tels = []
                conftels.forEach(function(phone){
                    if(phone.length >= 9 && phone.length <= 12){
                        tels.push(phone)
                    }
                })

                if(tels.length < 1){
                    alert("No valid number to add to conference, try again")
                    return false
                }

                caller = callSession.request.from.uri.normal.user
                conferCall(channel,tels)
                
                /*var inputoptions = `<div id='transUsers' class="col-md-7" style="border-right:thin #cacaca solid;">
                                <label class="control-label mb-10 pull-left">Phone Number (s)</label>
                                <input type="number" min="100000" max="999999" placeholder="000 000 0000" class="form-control">
                            </div>
                            <div class="form-group col-md-5 mt-20">
                            <button class="btn btn-sm btn-primary" id="addTransUser"><i class="fa fa-plus"></i> Add</button></div>`
                Swal.fire({
                    title: 'Add Participants',
                    html: `<div id="coptions" class="row">${inputoptions}</div>`,
                    showCancelButton: true,
                    confirmButtonText: 'Submit',
                    didOpen: () => {
						setTimeout(swal.getInput().focus(),5);
                    },
                    // preConfirm: () => {
                    //     const inputValue = Swal.getInput().value;
                    //     if (!inputValue) {
                    //         swal.showValidationMessage('This field is required');
                    //         return false;
                    //     }
                    //     return inputValue;
                    // },
                    inputValidator: function (value) {
                    return new Promise(function (resolve, reject) {
                        if (value != '') {
                        resolve()
                        } else {
                        reject('Select at least one agent')
                        }
                    })
                }
                }).then((result,reject) => {
                    var selected = [];
                    $('#coptions input').each(function() {
                        var val = $(this).val()
                        if(parseInt(val) >= 100000000){
                            selected.push(val);
                        }
                    });

                    if(selected.length < 1){
                        alert("No number input for conference")
                        return false
                    }
                    caller = callSession.request.from.uri.normal.user
                    conferCall(caller,selected)
                });*/
            });
        },
        onConnect:function(){
            registerPhone()
            $('#phoneNumber').val(userAgent.transport.state).addClass('text-success').removeClass('text-danger')
        },
        onDisconnect:function(error){
            console.log("PHONE DISCONNECTED EVENT")
            $('#phoneNumber').val(userAgent.transport.state).removeClass('text-success').addClass('text-danger')
            var recon = setInterval(function(){
                userAgent.reconnect()
                .then(function(){
                    clearInterval(recon)
                })
                .catch((e) => {
                    console.log('Connection: ' + userAgent.transport.state)
                });
            },3000)
        },
        onRegistered: function () {
            // Handle registration
            console.log('Registered PHONE');
            updateStatus()
        },
        onUnregistered: function () {
            // Handle unregistration
            console.log('Unregistered');
            updateStatus()
        },
        onRegistrationFailed: function () {
            // Handle registration failure
            console.log('Registration failed');
            updateStatus()
        }
    };
}
// $('#soundboardplay').click(function(){
/*soundboardplay.addEventListener('click', () => {
    var selaudio = "INtroduction"// $('#soundboard').val()
    if(selaudio == "" || typeof(selaudio) == undefined){
        alert('No Audio selected')
        return false
    }

    var cdrid = 234342 // $('#cdr').val()
    if(cdrid == undefined || cdrid == ""){
        alert("Invalid Call Options")
        return false
    }

    headers = ['X-BAudio: ' + selaudio]
    makeCall('*2*' + cdrid + "*" + selaudio)
})

// action buttons
// listenBtn.addEventListener('click', () => {
$('.callListen').on('click',function(){
    makeCall('*2222')
});*/
// sip phone status
function updateStatus(status=false) {
    if(!status){
        const signalingState = userAgent.transport.state;
        const mediaState = userAgent.mediaHandler ? userAgent.mediaHandler.peerConnection.connectionState : null;

        // Update signaling status
        signalingStatus.textContent = 'Signaling: ' + signalingState;

        // Update media status
        if (mediaState) {
            mediaStatus.textContent = 'Media: ' + mediaState;
        } else {
            mediaStatus.textContent = 'Media: Disconnected';
        }
        status = signalingState + ' ~ ' + mediaState
    }
    $('#phoneNumber').val(status)
}
// Create WebRTC peer connection
const peerConnection = new RTCPeerConnection({
iceServers: [{ urls: 'stun:stun.l.google.com:19302' }]
});

// register agent

/*
 * Create a Registerer to register user agent
 */


// media
const mediaElement = document.getElementById('neAudio');

const remoteStream = new MediaStream();
function setupRemoteMedia(session) {
  session.sessionDescriptionHandler.peerConnection.getReceivers().forEach((receiver) => {
    if (receiver.track) {
      remoteStream.addTrack(receiver.track);
    }
  });
  mediaElement.srcObject = remoteStream;
  mediaElement.play();
}

// Assumes you have a media element on the DOM
// var mediaElement = document.getElementById('mediaElement');

function cleanupMedia() {
  mediaElement.srcObject = null;
  mediaElement.pause();
}

function endaction(action){
    var agent = $(this).data('agent')

    $('.listen-' + agent).attr('disabled',false)
    $('.whisper-' + agent).attr('disabled',false)
    $('.barge-' + agent).attr('disabled',false)

    $(this).addClass('hidden')

}
function callSupport(agent,action){
    // $('.listen,.whisper,.barge').on('click',function(e){
    // var agent = $(this).data('agent')
    // var action = $(this).data('action')

    $('.listen-' + agent).attr('disabled','disabled')
    $('.whisper-' + agent).attr('disabled','disabled')
    $('.barge-' + agent).attr('disabled','disabled')

    $('.endaction-' + action).removeClass('hidden')

    var extensions = {'listen':'*222','whisper':'*223','barge':'*224'}
    var exten = extensions[action] + agent
    makeCall(exten)
}
function makeCall(exten=1001,headers=false){
        var target = SIP.UserAgent.makeURI("sip:" + exten + "@" + host);
        if (!target) {
            throw new Error("Failed to create target URI." + host);
        }
        // Create a new Inviter
        var inviterOptions ={earlyMedia:true};
        callInProgress = false

        if(headers){
            inviterOptions['extraHeaders'] = headers
        }
        var inviter = new SIP.Inviter(userAgent, target, inviterOptions);
        Swal.fire({   
            title: "Outbound Call..",   
            html: `<span id="dialStatus">Dialling...</span>\n <h4 class="text-info">${exten}</h4><button class="btn btn-primary btn-xs btn-outline hidden" id="outHold"><i class="fa fa-pause"></i> Hold</button>\
                    <button class="btn btn-success btn-xs btn-outline hidden" id="outUnhold"><i class="fa fa-play"></i> Resume</button><hr /><span id="outBoundTime"></span>`,   
            icon: "info",   
            showCancelButton: false,   
            confirmButtonColor: "red", 
            confirmButtonText: '<i class="fa fa-phone"></i> Cancel',
            allowOutsideClick:false
        }).then(function(answered){
            if (answered) {    
                // end call
                endCall(inviter,true)
            } 
        });
        //An Inviter is a Session
        
        callCancel.addEventListener('click', () => {
            endCall(inviter,true)
        });

        var outgoingSession = inviter;
        // Setup outgoing session delegate
        outgoingSession.delegate = {
            // Handle incoming REFER request.
            onRefer: function (referral) {
                // ...
            }
        };

        const outHoldBtn = document.getElementById('outHold')
        const outUnholdBtn = document.getElementById('outUnhold')
          
        // Handle outgoing session state changes.
        outgoingSession.stateChange.addListener(function (newState) {
            switch (newState) {
                case SIP.SessionState.Establishing:
                    setupRemoteMedia(inviter);
                    // Session is establishing.
                    $('#dialStatus').text('Ringing..')
                    break;
                case SIP.SessionState.Established:
                    // var hold_string = `<button class="btn btn-primary btn-xs btn-outline" id="callHold"><i class="fa fa-pause"></i> Hold</button>\
                    // <button class="btn btn-success btn-xs btn-outline hidden" id="callUnhold"><i class="fa fa-play"></i> Unhold</button>`
                    // $('#outHold').removeClass('hidden')
                    outHoldBtn.classList.remove("hidden");
                    //set time count
                    runTimer('outBoundTime')   
                    $('#dialStatus').html('Connected..')
                    callInProgress = true
                    // Session has been established.
                    setupRemoteMedia(inviter)
                    break;
                case SIP.SessionState.Terminated:
                    // Session has terminated.
                    clearInterval(timeInterval)
                    $('#outBoundTime').html('')
                    swal.close()
                    cleanupMedia(outgoingSession)
                    break;
                default:
                    break;
            }
        });
        
        // Send the INVITE request
        inviter.invite()
            .then(function () {
            // INVITE sent
        })["catch"](function (error) {
            // INVITE did not send
        });
        // call hold & unhold
        
        var callheld = false

        outHoldBtn.addEventListener('click', () => {
            oholdunhold(true)
        });

        outUnholdBtn.addEventListener('click', () => {
            oholdunhold(false)
        });

        function oholdunhold(action){
            console.log("HOLDING...")
            ret = false
            if(callInProgress){
                const sessionDescriptionHandlerOptions = { //:SIP.Web.SessionDescriptionHandlerOptions
                    hold: action // set to false to "unhold" session
                }
                outgoingSession.sessionDescriptionHandlerOptionsReInvite = sessionDescriptionHandlerOptions;
                  
                const options = { //: SessionInviteOptions
                    requestDelegate: {
                        onAccept: () => {
                            // session is on un/hold
                            if(action){
                                outHoldBtn.classList.add("hidden");
                                outUnholdBtn.classList.remove("hidden");
                            }else{
                                outUnholdBtn.classList.add("hidden");
                                outHoldBtn.classList.remove("hidden");
                            }
                            callheld = action
                            console.log("Action Failed")
                        },
                        onReject: () => {
                            ret = true
                            // re-invite request was rejected, call not on hold
                            console.log("Action Failed")
                        }
                    }
                };

                outgoingSession
                .invite(options)
                .catch((error) => {
                    if (error instanceof SIP.RequestPendingError) {
                        // a hold request is already in progress
                        console.log("Request already sent")
                        ret = false
                    }
                });
                return ret
            }else{
                return false
            }
        }
        
        // unholdBtn.addEventListener('click', () => {
        //     if (callSession && callheld) {
        //         callSession.sessionDescriptionHandler.unhold()
        //         callheld = false
        //     }
        // });
        //end hold section

        function callTransfer(){ // Send an outgoing REFER request
            var transferTarget = SIP.UserAgent.makeURI("sip:1001@127.0.0.1");
            if (!transferTarget) {
                throw new Error("Failed to create transfer target URI.");
            }
            outgoingSession.refer(transferTarget, {
                // Example of extra headers in REFER request
                requestOptions: {
                    extraHeaders: [
                        'X-Referred-By-Someone: Username'
                    ]
                },
                requestDelegate: {
                    onAccept: function () {
                        // ...
                    }
                }
            });
        }
    // });
}

function endCall(session,out=false) {
    switch(session.state) {
      case SIP.SessionState.Initial:
      case SIP.SessionState.Establishing:
        if (out) {
          // An unestablished outgoing session
          session.cancel();
        } else {
          // An unestablished incoming session
          session.reject();
        }
        break;
      case SIP.SessionState.Established:
        // An established session
        session.bye();
        break;
      case SIP.SessionState.Terminating:
      case SIP.SessionState.Terminated:
        // Cannot terminate a session that is already terminated
        break;
    }
}

window.addEventListener('beforeunload', (event) => {
    if (callInProgress) {
        $('#callCancel').click()
        //event.preventDefault();
        // event.returnValue = ''; // Display a confirmation dialog for the user
    }
});

function dtmf(key){
    console.log("Coming: " + key)
    const options = {
        requestOptions: {
          body: {
            contentDisposition: "render",
            contentType: "application/dtmf-relay",
            content: "Signal="+ key +"\r\nDuration=1000"
          }
        }
    };

    var session = new SIP.Session(userAgent, { media: { remote: remoteStream } });
    console.log(Object.keys(session))
    // session.connect();
    session.sendDTMF('1') // ..dtmf(options) // #.info(options);
    // peerConnection.dtmf(key)
}

var phoneStatus = function(){
    // var userAgent = localStorage.getItem('sipSession')
    var signalingState = userAgent.transport.state;
    if(signalingState == 'Connected')
        return true
    else
        return false
}

async function startPhone(){
    // var userAgent = localStorage.getItem('sipSession')
    var st = await userAgent.start().then((res) => {
        $('#phoneNumber').val('Connected..').addClass('text-success')
        var s = phoneStatus()
        if(s){
            localStorage.setItem('inqueue',1)
        }
        return s
    }).catch((error) => {
        $('#phoneNumber').val('Connection Failed.. ').addClass('text-danger')
        console.log("THE ERROR: " + error)
        // INVITE did not send
        return false
    });
    
    return st
}

var registerPhone = function(){
        try {
        var registererOptions = { /* ... */};
        var registerer = new SIP.Registerer(userAgent, registererOptions);
        registerer.register();
        console.log("Registration successful");
    } catch (e) {
        console.error("Registration failed", JSON.stringify(e));
    }

    registerer.stateChange.addListener((state) => {
        console.log("Register state:", state);

        if (state === 'Unregistered' && !localStorage.getItem('reloaded',false)) {
            console.log("Registration failed or unregistered");
            localStorage.clear()
            localStorage.setItem('reloaded',true)
            window.location.reload()
        }
    });
}

var stopPhone = function(){
    var registererOptions = { /* ... */};
    var registerer = new SIP.Registerer(userAgent, registererOptions);
    localStorage.setItem('inqueue',false)
    userAgent.start().then(() => {
        registerer.register();
    });
}

function callFunctions(){
    return '<span>' + getCallFunction('Transfer') + ' </span> | <span>' + getCallFunction('Conference') + ' </span> | <span>'
     + getCallFunction('Hold') + ' </span> | <span>' + getCallFunction('Unhold') + ' </span> | <span>' + getCallFunction('Blacklist') + ' </span> | <span>' + getCallFunction('Cancel') + ' </span>'
}

function getCallFunction(txt='Transfer'){
    if(txt=='Conference')
    return '<button type="button" class="btn btn-xs btn-primary"><i class="fa fa-refresh"></i> ' + txt + '</button>'
    else if(txt=='Hold')
    return '<button type="button" id="callHold" class="btn btn-xs btn-warning"><i class="fa fa-pause"></i> ' + txt + '</button>'
    else if(txt=='Unhold')
    return '<button type="button" class="btn btn-xs btn-success"><i class="fa fa-play"></i> ' + txt + '</button>'
    else if(txt=='Blacklist')
    return '<button type="button" id="call' + txt + '" class="btn btn-xs bg-dark"><i class="fa fa-ban"></i> ' + txt + '</button>'
    else if(txt=='Cancel')
    return '<button type="button" id="call' + txt + '" class="btn btn-xs bg-danger"><i class="fa fa-times"></i> ' + txt + '</button>'
    else
    return '<button type="button" id="call' + txt + '" class="btn btn-xs btn-info"><i class="fa fa-forward"></i> ' + txt + '</button>'
}
