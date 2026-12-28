$(document).ready(function(){
    function setSLA(percent=70){
        if( $('#call_sla').length > 0 ){
            $('#call_sla').attr('data-percent', percent);
            $('#call_sla').easyPieChart({
                barColor : '#09a275',
                lineWidth: 20,
                animate: 3000,
                size:	165,
                lineCap: 'square',
                trackColor: 'rgba(33,33,33,0.1)',
                scaleColor: false,
                onStep: function(from, to, percent) {
                    $(this.el).find('.percent').text(Math.round(percent));
                }
            });
        }
    }

    function setAbandoneRate(percent=23){
        if( $('#abandone_rate').length > 0 ){
            $('#abandone_rate').attr('data-percent', percent);
            $('#abandone_rate').easyPieChart({
                barColor : '#e9c421',
                lineWidth: 20,
                animate: 3000,
                size:	165,
                lineCap: 'square',
                trackColor: 'rgba(33,33,33,0.1)',
                scaleColor: false,
                onStep: function(from, to, percent) {
                    $(this.el).find('.percent').text(Math.round(percent));
                }
            });
        }
    }
    
    function updateAgentStatus(data={}){
        if( $('#agent_status').length > 0 ){
            $('#_agent_status').children().remove()
            $('#_agent_status').append('<canvas id="agent_status" height="164"></canvas>')
            var colors = ["rgba(9,162,117,1)","rgba(242,183,1,1)","rgba(220,0,48,1)","rgba(177,0,88,1)","rgba(15,79,168,1)","#1A535C","#FF9F1C","#7209B7","#38B000","#FF0054","#4361EE","#F72585"]
            var ctx7 = document.getElementById("agent_status").getContext("2d");
            var data7 = {
                labels: Object.keys(data),
            datasets: [
                {
                    data: Object.values(data),
                    backgroundColor: colors,
                    hoverBackgroundColor: colors
                }]
            };
            
            var doughnutChart = new Chart(ctx7, {
                type: 'doughnut',
                data: data7,
                options: {
                    animation: {
                        duration:	3000
                    },
                    elements: {
                        arc: {
                            borderWidth: 0
                        }
                    },
                    responsive: true,
                    maintainAspectRatio:false,
                    percentageInnerCutout: 50,
                    legend: {
                        display:false
                    },
                    tooltips: {
                        backgroundColor:'rgba(33,33,33,1)',
                        cornerRadius:0,
                        footerFontFamily:"'Roboto'"
                    },
                    cutoutPercentage: 70,
                    segmentShowStroke: false
                }
            });

            // labels
            $('#agent_labels').empty()
            Object.keys(data).forEach(function(label,i){
                var lbl_html = `<div class="mb-5">
                                    <span class="clabels inline-block mr-5" style="background-color:${colors[i]}"></span>
                                    <span class="clabels-text font-12 inline-block txt-dark capitalize-font">${label}: ${data[label]}</span>
                                </div>`
                $('#agent_labels').append(lbl_html)
            })
            $('#agent_status').addClass('loaded')
        }
	}	

    // call_status
    function updateCallStatus(inbound=30,outbound=70){
        if( $('#call_status').length > 0 ){
            $('#_call_status').children().remove()
            $('#_call_status').append('<canvas id="call_status" height="164"></canvas>')
            var ctx7 = document.getElementById("call_status").getContext("2d");
            var data7 = {
                labels: [
                "Inbound",
                "Outbound",
                // "lab 3",
                // "lab 4",
                // "lab 5"
            ],
            datasets: [
                {
                    data: [inbound,outbound], //,300, 50, 100],
                    backgroundColor: [
                        "rgba(242,183,1,1)",
                        "rgba(9,162,117,1)",
                        // "rgba(220,0,48,1)",
                        // "rgba(177,0,88,1)",
                        // "rgba(15,79,168,1)",
                    ],
                    hoverBackgroundColor: [
                        "rgba(242,183,1,1)",
                        "rgba(9,162,117,1)",
                        // "rgba(177,0,88,1)",
                        // "rgba(15,79,168,1)",
                        // "rgba(220,0,48,1)",
                    ]
                }]
            };
		
            var doughnutChart = new Chart(ctx7, {
                type: 'doughnut',
                data: data7,
                options: {
                    animation: {
                        duration:	3000
                    },
                    elements: {
                        arc: {
                            borderWidth: 0
                        }
                    },
                    responsive: true,
                    maintainAspectRatio:false,
                    percentageInnerCutout: 50,
                    legend: {
                        display:false
                    },
                    tooltips: {
                        backgroundColor:'rgba(33,33,33,1)',
                        cornerRadius:0,
                        footerFontFamily:"'Roboto'"
                    },
                    cutoutPercentage: 70,
                    segmentShowStroke: false
                }
            });
        }
	}	
    /*
    async function getWallData(){
        const url = '/wall/data/';
        const query_data = '{}';
        
        const response = await fetch(url, {
            method: 'GET',
            headers: {
                'Content-Type': 'application/json',
            },
            // body: query_data,
        })
        var data = await response.json();   
        // data = JSON.parse(data)
        Object.keys(data.calls).forEach(function(k){
            i++
            var classname = k.toLocaleLowerCase() + 'calls'
            var el = document.getElementsByClassName(classname)
            if(el.length > 0){
                el[0].innerHTML = data.calls[k]
            }
        })
            
        setSLA(data.sla);
        setAbandoneRate(data.abandonerate);
        updateCallStatus(data.calls.total,data.calls.outbound);
        updateAgentStatus(data.agent_status);
        // CASES PER STATUS LIST
        var i = 0
        $('#case_status').empty()
        Object.keys(data.status).forEach(function(k){
            $('#case_status').append(`<span class="pull-left inline-block capitalize-font txt-dark">
                ${k}
            </span>
            <span class="label label-primary pull-right">${data.status[k]}</span>
            <div class="clearfix"></div>
            <hr class="light-grey-hr row mt-10 mb-10"/>`)
        })

        // CDR LIST
        var i = 0
        var callelement = document.getElementById('calls')
        callelement.innerHTML = ""
        data.list.forEach(function(call){
            i++
            var num_t = 0
            
            if(call.times)
                num_t = call.times.split('.')[0]

            callelement.insertAdjacentHTML('beforeEnd','<tr>\
                    <td>' + call.src + '</td>\
                    <td>\
                        <span class="label label-success">' + call.lastapp + '</span>\
                    </td>\
                    <td>' + num_t + '</td>\
                </tr>')
        })

        // agents
        var i = 0
        var callelement = document.getElementById('users')
        callelement.innerHTML = ""
        data.agents.forEach(function(usr){
            i++
            var num_tt = 0
            
            if(usr.times)
                num_tt = usr.times.split('.')[0]
            //(' + usr.endpoint__id + ')
            callelement.insertAdjacentHTML('beforeEnd','<tr>\
                    <td>' + usr.username + '<small></small></td>\
                    <td>\
                        <span class="label label-success">' + usr.endpoint__ep_status + '</span>\
                    </td>\
                    <td>' + num_tt + '</td>\
                    <td>' + num_tt + '</td>\
                </tr>')
        })
    };*/
    
    function loadPageData(data){
        
        // CALL PER STATUS LIST
        // var abandoned = ['missed','no_answer','busy']
        Object.keys(data.calls).forEach(function(k){
            i++
            var classname = k.toLocaleLowerCase() + 'calls'
            var el = document.getElementsByClassName(classname)
            if(el.length > 0){
                el[0].innerHTML = data.calls[k]
            }
        })
            
        setSLA(data.sla);
        setAbandoneRate(data.abandonerate);
        updateCallStatus(data.calls.total,data.calls.outbound);
        updateAgentStatus(data.agent_status);

        // CASES PER STATUS LIST
        var i = 0
        $('#case_status').empty()
        Object.keys(data.status).forEach(function(k){
            // i++
            // var classname = k.toLocaleLowerCase() + 'cases'
            // var el = document.getElementsByClassName(classname)
            // if(el.length > 0){
            //     el[0].innerHTML = data.status[k]
            // }
            $('#case_status').append(`<span class="pull-left inline-block capitalize-font txt-dark">
                                            ${k}
                                        </span>
                                        <span class="label label-primary pull-right">${data.status[k]}</span>
                                        <div class="clearfix"></div>
                                        <hr class="light-grey-hr row mt-10 mb-10"/>`)
        })

        // CDR LIST
        var i = 0
        var callelement = document.getElementById('calls')
        callelement.innerHTML = ""
        data.list.forEach(function(call){
            i++
            var num_t = 0
            
            if(call.times)
                num_t = call.times.split('.')[0]

            callelement.insertAdjacentHTML('beforeEnd','<tr>\
                                    <td>' + call.src + '</td>\
                                    <td>\
                                        <span class="label label-success">' + call.lastapp + '</span>\
                                    </td>\
                                    <td>' + num_t + '</td>\
                                </tr>')
        })

        // agents
        var i = 0
        var callelement = document.getElementById('users')
        callelement.innerHTML = ""
        
        data.agents.forEach(function(usr){
            i++
            var num_tt = 0
            
            if(usr.times)
                num_tt = usr.times.split('.')[0]
            agts = data.agenttimes[usr.id] ? data.agenttimes[usr.id] : {'dialtime':0,'talktime':0}
            //(' + usr.endpoint__id + ')
            callelement.insertAdjacentHTML('beforeEnd','<tr>\
                                                <td>' + usr.username + '<small></small></td>\
                                                <td>\
                                                    <span class="label label-success">' + usr.endpoint__ep_status + '</span>\
                                                </td>\
                                                <td>' + num_tt + '</td>\
                                                <td>' + num_tt + '</td>\
                                            </tr>')
        })
    }
    
    /*getWallData()
    var walldata = setInterval(function(){
        getWallData()
    },6000)
    */

    let evtSource = null;

    function connectSSE() {
        if (evtSource) {
            evtSource.close(); // Close previous connection
        }
        // EVENT DRIVEN
        evtSource = new EventSource('/wall/data/');
        evtSource.onmessage = (event) => {
            var data = JSON.parse(event.data);
            loadPageData(data)
        };
        evtSource.onerror = (e) => {
            evtSource.close();
            // Implement reconnection with backoff
            setTimeout(connectSSE, 5000);
            console.log("An error occurred while attempting to connect." + e);
        };
        evtSource.onclose = (event) => {
            console.log("THE CLOSE")
        };
    }

    connectSSE()
    
    window.addEventListener('beforeunload', () => {
        if (evtSource) {
            evtSource.close();
        }
    });
})
