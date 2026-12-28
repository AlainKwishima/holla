/*Dashboard Init*/
 
"use strict"; 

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
				labels: ls,
				barColors:['#0f4fa8', '#b10058', '#f2b701'],
				hideHover: 'auto',
				gridLineColor: '#878787',
				resize: true,
				gridTextColor:'#878787',
				gridTextFamily:"Roboto"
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
		
		var colors = ["#09a275","#b10058","#0f4fa8","#dc0030","#FF6B8B","#4ECDC4","#FFE66D","#1A535C","#FF9F1C","#7209B7","#38B000","#FF0054","#4361EE","#F72585"]
		var pieData =  Array()
		Object.keys(d).filter((da,i) => {
			pieData.push({label:da.toUpperCase() +": " + d[da],data:d[da],color:colors[i]}) 
		})

		var pie_data = pieData;
		var pie_op = {
			series: {
				pie: {
					innerRadius: 0.5,
					show: true,
					stroke: {
						width: 0,
					}
				}
			},
			legend : {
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
		
		var colors = ["#09a275","#b10058","#0f4fa8","#dc0030","#FF6B8B","#4ECDC4","#FFE66D","#1A535C","#FF9F1C","#7209B7","#38B000","#FF0054","#4361EE","#F72585"]
		var pieData =  Array()
		var labels =  Array()
		var labels_total = 0
		Object.keys(dc).filter((da,i) => {
			pieData.push({label:da.toUpperCase() +": " + dc[da],data:dc[da],color:colors[i]}) 
			labels.push({label:da,data:dc[da],color:colors[i]})
			labels_total += dc[da]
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
			labels.sort((a, b) => b.data - a.data).forEach(function(entry,index) {
				$('#product_type_legend').append(
				`<span class="pull-left inline-block capitalize-font txt-dark">
						${entry.label}
				</span>
				<span class="label pull-right" style="background-color:${entry.color}">${(entry.data/labels_total*100).toFixed(2)} %</span>
				<div class="clearfix"></div>
				<hr class="light-grey-hr row mt-10 mb-10"/>
				`)
			})
		}
	}
	// END customer type

	$(".dashcalls").click(function(){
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