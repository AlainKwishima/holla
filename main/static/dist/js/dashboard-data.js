/*Dashboard Init*/
 
"use strict"; 

var d = window.dashboardProvinceData || window.d || {};
var dc = window.dashboardCategoryData || window.dc || {};
var linedata = window.dashboardHourlyData || window.linedata || [];

/*****Ready function start*****/
$(document).ready(function(){
	
	if($('#morris_extra_line_chart').length > 0) {
		var ls = Object.keys(linedata[0]).filter(b=>{return b != 'period'})
		//if(ls.length < 1) ls = Object.keys(dataNew)
		// setTimeout(
			// function(){
				
			if(ls.length > 0)
			var lineChart = Morris.Bar({
				element: 'morris_extra_line_chart',
				data : linedata,
				xkey: 'period',
				ykeys: ls,
				labels: ls.map(function(label) { return label.replace(/_/g, ' ').replace(/\b\w/g, function(letter) { return letter.toUpperCase(); }); }),
				barColors:['#4165b7', '#5eb7c3', '#3ecf8e', '#f5a623', '#f16a6a'],
				hideHover: 'auto',
				gridLineColor: getComputedStyle(document.documentElement).getPropertyValue('--h-border').trim() || '#878787',
				resize: true,
				gridTextColor: getComputedStyle(document.documentElement).getPropertyValue('--h-text-subtle').trim() || '#71717a',
				gridTextFamily:"DM Sans"
			});

				// var lineChart = Morris.Bar({
				// 	element: 'morris_extra_line_chart',
				// 	data: linedata ,
				// 	xkey: 'period',
				// 	ykeys: ls,
				// 	labels: ls,
				// 	pointSize: 2,
				// 	fillOpacity: 0,
				// 	lineWidth:2,
				// 	pointStrokeColors:['#f2b701', '#b10058', '#0f4fa8', '#0f0fa8'],
				// 	behaveLikeLine: true,
				// 	gridLineColor: '#878787',
				// 	hideHover: 'auto',
				// 	lineColors: ['#f2b701', '#b10058', '#0f4fa8', '#0f0fa8'],
				// 	resize: true,
				// 	redraw: true,
				// 	gridTextColor:'#878787',
				// 	gridTextFamily:"Roboto",
				// 	parseTime: false
				// });

				/* Switchery Init*/
				var elems = Array.prototype.slice.call(document.querySelectorAll('.js-switch'));
				$('#morris_switch').each(function() {
					new Switchery($(this)[0], $(this).data());
				});
				var swichMorris = function() {
					if($("#morris_switch").is(":checked")) {
						if(ls.length > 0){
							lineChart.setData(dataNew);
							lineChart.redraw();
						}
					} else {
						if(linedata.length > 0){
							lineChart.setData(linedata);
							lineChart.redraw();
						}
					}
				}
				// swichMorris();	
				$(document).on('change', '#morris_switch', function () {
					swichMorris();
				});
			// }
			// ,500)
		

	}

	
	var pieData = Array()
	
	if( $('#flot_pie_chart').length > 0 ){
		
		var colors = ["#4165b7","#5eb7c3","#3ecf8e","#f5a623","#f16a6a","#a78bfa","#f472b6","#14b8a6","#eab308","#6366f1"]
		var pieData =  Array()
		Object.keys(d).filter((da,i) => {
			pieData.push({label:da.toUpperCase() +": " + d[da],data:d[da],color:colors[i % colors.length]})
		})

		var pie_data = pieData;
		var pie_op = {
			series: {
				pie: {
					label: {
						show: false,
					},
					innerRadius: 0.5,
					show: true,
					stroke: {
						width: 0,
					}
				}
			},
			legend : {
				show: false,
				backgroundColor: 'transparent',
			},
			grid: {
				hoverable: true
			},
			color: null,
			tooltip: true,
			tooltipOpts: {
				content: "%p.0%, %s", // show percentages, rounding to 2 decimal places
				shifts: {
					x: 20,
					y: 0
				},
				defaultTheme: false
			},
		};

		if(pie_data.length > 0)
		$.plot($("#flot_pie_chart"), pie_data, pie_op);
	}

	// customer type
	
	if( $('#flot_pie_chart_c').length > 0 ){
		
		var colors = ["#4165b7","#5eb7c3","#3ecf8e","#f5a623","#f16a6a","#a78bfa","#f472b6","#14b8a6","#eab308","#6366f1"]
		var pieData =  Array()
		Object.keys(dc).filter((da,i) => {
			pieData.push({label:da.toUpperCase() +": " + dc[da],data:dc[da],color:colors[i % colors.length]})
		})

		var pie_data = pieData;
		var pie_op = {
			series: {
				pie: {
					label: {
						show: false,
					},
					innerRadius: 0.5,
					show: true,
					stroke: {
						width: 0,
					}
				}
			},
			legend : {
				show:false,
				backgroundColor: 'transparent',
			},
			grid: {
				hoverable: true
			},
			color: null,
			tooltip: true,
			tooltipOpts: {
				content: "%p.0%, %s", // show percentages, rounding to 2 decimal places
				shifts: {
					x: 20,
					y: 0
				},
				defaultTheme: false
			},
		};

		if(pie_data.length > 0){
			$.plot($("#flot_pie_chart_c"), pie_data, pie_op);
		}
	}
	// END customer type

	$(".dashcalls:not(a):not(button)").click(function(){
		var ln = $(this).data('calls')
		ln = ln == "" ? ln : ln + "/"
		window.location.href = '/calls/' + ln
	})
	
});
/*****Ready function end*****/

/*****Load function start*****
$(window).load(function(){
	window.setTimeout(function(){
		$.toast({
			heading: 'Welcome to Magilla',
			text: 'Use the predefined ones, or specify a custom position object.',
			position: 'top-right',
			loaderBg:'#f2b701',
			icon: 'success',
			hideAfter: 3500, 
			stack: 6
		});
	}, 3000);
});
/*****Load function* end*****/

var sparklineLogin = function() { 
	if( $('#sparkline_1').length > 0 ){
		$("#sparkline_1").sparkline([2,4,4,6,8,5,6,4,8,6,6,2 ], {
			type: 'line',
			width: '100%',
			height: '35',
			lineColor: '#0f4fa8',
			fillColor: 'rgba(15,79,168,.2)',
			maxSpotColor: '#0f4fa8',
			highlightLineColor: 'rgba(0, 0, 0, 0.2)',
			highlightSpotColor: '#0f4fa8'
		});
	}	
	if( $('#sparkline_2').length > 0 ){
		$("#sparkline_2").sparkline([0,2,8,6,8], {
			type: 'line',
			width: '100%',
			height: '35',
			lineColor: '#0f4fa8',
			fillColor: 'rgba(15,79,168,.2)',
			maxSpotColor: '#0f4fa8',
			highlightLineColor: 'rgba(0, 0, 0, 0.2)',
			highlightSpotColor: '#0f4fa8'
		});
	}	
	if( $('#sparkline_3').length > 0 ){
		$("#sparkline_3").sparkline([0, 23, 43, 35, 44, 45, 56, 37, 40, 45, 56, 7, 10], {
			type: 'line',
			width: '100%',
			height: '35',
			lineColor: '#0f4fa8',
			fillColor: 'rgba(15,79,168,.2)',
			maxSpotColor: '#0f4fa8',
			highlightLineColor: 'rgba(0, 0, 0, 0.2)',
			highlightSpotColor: '#0f4fa8'
		});
	}
	if( $('#sparkline_4').length > 0 ){
		$("#sparkline_4").sparkline([0,2,8,6,8,5,6,4,8,6,6,2 ], {
			type: 'bar',
			width: '100%',
			height: '50',
			barWidth: '5',
			resize: true,
			barSpacing: '5',
			barColor: '#f2b701',
			highlightSpotColor: '#f2b701'
		});
	}	
}
var sparkResize;
	$(window).resize(function(e) {
		clearTimeout(sparkResize);
		sparkResize = setTimeout(sparklineLogin, 200);
	});
sparklineLogin();
