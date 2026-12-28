const API_BASE_URL = 'https://backend.sanlamallianzlife.rw/api/v1';
const API_KEY = 'bfjMFqDttkrFZMUFzs2-0ZrzsD-b3rMcWmZHFbyQ1WejbmrW9rFc3DYQBIcjSJEx';
const REDIRECT_URI = 'https://calls.sanlamallianzlife.rw/callback';
let token = false
let currentchat = false
let currentchats = false
let currentchatMessages = false

async function initSession() {
    const url = new URL(API_BASE_URL + '/integrations/callcenter/init-json');
    url.searchParams.set('api_key', API_KEY);
    url.searchParams.set('redirect_uri', REDIRECT_URI);

    const resp = await fetch(url, { method: 'GET' });
    if (!resp.ok) throw new Error('init-json failed: ' + resp.status);
    return resp.json(); // { state, login_url }
}

async function requestOtp(state, email) {
    const resp = await fetch(API_BASE_URL + '/integrations/callcenter/request-otp-json', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ state, email }),
    });
    if (!resp.ok) throw new Error('request-otp-json failed: ' + resp.status);
    return resp.json(); // { ok: true }
}

async function verifyOtp(state, email, otp) {
    const resp = await fetch(API_BASE_URL + '/integrations/callcenter/verify-otp-json', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ state, email, otp }),
    });
    if (!resp.ok) throw new Error('verify-otp-json failed: ' + resp.status);
    return resp.json();
}

async function listChats(accessToken) {
    const resp = await fetch(API_BASE_URL + '/integrations/callcenter/chats?page=1&page_size=50', {
        headers: { Authorization: `Bearer ${accessToken}` },
    });
    if (!resp.ok) throw new Error('list chats failed: ' + resp.status);
    return resp.json();
}

async function loadChatMessages(chat_id,username,closed) {
    currentchat = chat_id
    var chatactions = `<span class="text-danger pull-right" style="border:solid thin rgba(33, 33, 33, 0.32); border-radius:15px; padding:5px;font-size:12px;">Chat Closed</span>`
    if(!closed){
        chatactions = `<button data-chatid="${chat_id}" class="btn btn-xs btn-danger btn-outline mr-5 close-chat" style="border-radius:15px;">Close Chat <i class="fa fa-sm fa-times" style="font-size:12px;"></i></button><button class="btn btn-xs btn-primary btn-outline create-ticket" style="border-radius:15px;">Create Ticket <i class="fa fa-sm fa-check" style="font-size:12px;"></i> </button>`
    }

    $('.user-tick').html(`${username} <span class="pull-right">${chatactions}</span>`)
    const messages = await fetch(
    `${API_BASE_URL}/integrations/callcenter/chats/${chat_id}/messages`,
    { headers: { Authorization: `Bearer ${token}` } }
    ).then(r => r.json());
    
    currentchatMessages = messages

    $('#chats-tick').empty()
    messages.forEach(function(chat){
        
        var text = ''
        
        if(chat.direction.toLowerCase() == 'inbound'){
            text = `<li class="friend">
                <div class="friend-msg-wrap">
                    <img class="user-img img-circle block pull-left"  src="{% static 'dist/img/user.png' %}" alt="user"/>
                    <div class="msg pull-left">
                        <p>${chat.content}</p>
                        <div class="msg-per-detail text-right">
                            <span class="msg-time txt-grey">${chat.created_at}</span>
                        </div>
                    </div>
                    <div class="clearfix"></div>
                </div>	
            </li>`
        }else{
            text = `<li class="self mb-10">
                <div class="self-msg-wrap">
                    <div class="msg block pull-right">${chat.content}
                        <div class="msg-per-detail text-right">
                            <span class="msg-time txt-grey">${chat.created_at}</span>
                        </div>
                    </div>
                    <div class="clearfix"></div>
                </div>	
            </li>`
        }
        $('#chats-tick').append(text)
    })
    $('#chats-tick').scrollTop($('#chats-tick')[0].scrollHeight); //scrollIntoView({ behavior: 'smooth', block: 'end' });
    if(closed){
        $('#ticket_input_msg_send_widget').prop('placeholder','Chat is Closed').prop("disabled", true);
    }
}

async function getChat(chat_id,token){
    const chat = await fetch(
    `${API_BASE_URL}/integrations/callcenter/chats/${chat_id}`,
    { headers: { Authorization: `Bearer ${token}` } }
    ).then(r => r.json());
    return chat
}

async function getChatMessages(chatid,token){
    const messages = await fetch(
    `${API_BASE_URL}/integrations/callcenter/chats/${chatid}/messages`,
    { headers: { Authorization: `Bearer ${token}` } }
    ).then(r => r.json());
    return messages
}

$('.user-tick').on('click', '.create-ticket', function() {
    // var chatid = $(this).data('chatid')
    // get chat
    // var chat = getChat(chatid,token)
    // get chat messages
    // var messages = getChatMessages(chatid,token)
    
    currentchatObject = currentchats.filter(chat=>chat.id == currentchat)[0]
    const form = new FormData();
    form.set('chat', JSON.stringify(currentchatObject));
    form.set('messages', JSON.stringify(currentchatMessages));
    form.set('csrfmiddlewaretoken', $('input[name="csrfmiddlewaretoken"]').val());

    const resp = fetch(`/sources/`, {
        method: 'POST',
        headers: {  },
        body: form,
    });
    
    if (!resp.ok){
        Swal.fire({
            icon: 'error',
            title: 'Failed',
            html: "Sending message failed, try again: " + resp.status
        })
        throw new Error('send message failed: ' + resp.status);
    } 
    // return resp.json();
    Swal.fire({
        icon: 'Success',
        title: 'Ticket Created',
        html: "Ticket Created Successfully and chat closed"
    })
    closeChat(token,currentchat)
})

$('.user-tick').on('click', '.close-chat', function() {
    var close = closeChat(token,$(this).data('chatid'))
    if(close){
        Swal.fire({
            icon: 'success',
            title: 'Success',
            html: 'Chat closed successfully'
        }).then(function(){
            // reload chat functions
        })
    }else{
        Swal.fire({
            icon: 'error',
            title: 'Failed',
            html: "Error closing chat, try again"
        })
    }
})

$('#ticket_chats').on('click', '.chat-data-tick', function() {
    var chat = $(this).data('chat')
    loadChatMessages(chat.id,chat.user,chat.closed)
})

$("#ticket_input_msg_send_widget").on("keypress",function (e) {
    var dt = new Date().toLocaleTimeString()
    if ((e.which == 13)&&(!$(this).val().length == 0)) {
        var messo = $(this).val()
        $('<li class="self mb-10"><div class="self-msg-wrap"><div class="msg block pull-right">' + messo + '<div class="msg-per-detail mt-5"><span class="msg-time txt-grey">' + dt + '</span></div></div></div><div class="clearfix"></div></li>').insertAfter("#chats-tick li:last-child");
        $(this).val('');
        
        sendMessage(token,currentchat,messo)
    } else if(e.which == 13) {
        alert('Please type somthing!');
    }
    return;
});

async function sendMessage(accessToken, chatId, message) {
    const form = new FormData();
    form.set('message', message);

    const resp = await fetch(`${API_BASE_URL}/integrations/callcenter/chats/${chatId}/messages`, {
        method: 'POST',
        headers: { Authorization: `Bearer ${accessToken}` },
        body: form,
    });

    if (resp.status === 409) {
        Swal.fire({
            icon: 'error',
            title: 'Failed',
            html: "Chat is closed and cannot accept new messages"
        })

        throw new Error('Chat is closed (409)');
    }

    if (!resp.ok){
        
        Swal.fire({
            icon: 'error',
            title: 'Failed',
            html: "Sending message failed, try again: " + resp.status
        })
        throw new Error('send message failed: ' + resp.status);
    } 
    return resp.json();
}

async function closeChat(accessToken, chatId) {
    const resp = await fetch(`${API_BASE_URL}/integrations/callcenter/chats/${chatId}/close`, {
        method: 'POST',
        headers: { Authorization: `Bearer ${accessToken}` },
    });
    if (!resp.ok) throw new Error('close chat failed: ' + resp.status);
    return resp.json();
}

// Trusted auth - bypasses OTP (for server-to-server integration)
async function authTrusted(email) {
    const resp = await fetch(API_BASE_URL + '/integrations/callcenter/auth-trusted', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ api_key: API_KEY, email }),
    });
    if (!resp.ok) throw new Error('auth-trusted failed: ' + resp.status);
    return resp.json(); // { access_token, token_type, refresh_token }
}

(async () => {
    const email = 'operator@callcenter.com';
    $('#ticket_chats').append(`<li class="chat-list"><h5 class="text-primary pl-20 pt-20">Loading Chats..</h5></li>`)
    // Option A: OTP flow
    // const { state } = await initSession();
    // await requestOtp(state, email);
    // const otp = '123456';
    // const tokens = await verifyOtp(state, email, otp);

    // Option B: Trusted auth (no OTP)
    const tokens = await authTrusted(email);
    token = tokens.access_token

    // Use the token
    const chats = currentchats = await listChats(tokens.access_token);
    // console.log('Chats:', chats);
    $('#ticket_chats').empty()
    if(chats.length == 0){
        $('#ticket_chats').append(`<li class="chat-list"><h5 class="text-primary pl-20 pt-20">Loading Chats..</h5></li>`)
    }

    chats.forEach(function(chat){
        $('#ticket_chats').append(`<li class="chat-list">
                                        <div class="chat-body">
                                            <a  href="javascript:void(0)">
                                                <div class="chat-data chat-data-tick" data-chat='{\"id\":\"${chat.id}\",\"closed\":${chat.is_closed},\"user\":\"${chat.participants[0].user.full_name}\"}'>
                                                    <div class="user-data">
                                                        <span class="name block capitalize-font"><u>${chat.participants[0].user.full_name}</u></span>
                                                        <span class="time block truncate txt-grey">${chat.last_message.content}<br /><em class="text-primary">${chat.last_message.created_at.replace("T"," ").split('.')[0]}</em></span>
                                                    </div>
                                                    <!--div class="status away"></div-->
                                                    <div class="clearfix"></div>
                                                </div>
                                            </a>
                                        </div>
                                    </li>`)
                                })

    // Messages include chat_id and direction (inbound/outbound)
    // if (chats.length > 0) {
    // 	const messages = await fetch(
    // 	`${API_BASE_URL}/integrations/callcenter/chats/${chats[0].id}/messages`,
    // 	{ headers: { Authorization: `Bearer ${tokens.access_token}` } }
    // 	).then(r => r.json());
        
    // 	console.log('Messages:', messages);
    // 	// Each message has: { id, chat_id, content, sender_id, direction, ... }
    // 	// direction: "inbound" (from customer) or "outbound" (from internal user)
    // }

})();
		