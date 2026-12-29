$(function () {
    var palette = ["#4165b7", "#1b9b6c", "#d79212", "#c64b57", "#66758c", "#7955b5", "#1595a3"];
    var statusColors = {
        AVAILABLE: "#1b9b6c",
        ONCALL: "#1b9b6c",
        DIALLING: "#4165b7",
        QUEUE: "#4165b7",
        OOO: "#d79212",
        OFFLINE: "#c64b57",
        UNAVAILABLE: "#c64b57"
    };
    var callChart = null;
    var agentChart = null;
    var lastMessageAt = 0;

    function setText(selector, value) {
        document.querySelectorAll(selector).forEach(function (element) {
            element.textContent = value;
        });
    }

    function formatNumber(value) {
        var number = Number(value);
        return Number.isFinite(number) ? new Intl.NumberFormat().format(number) : "0";
    }

    function formatDuration(value) {
        if (value === null || value === undefined || value === "") return "00:00";
        if (typeof value === "string" && value.indexOf(":") >= 0) {
            var parts = value.split(":").map(Number);
            if (parts.some(function (part) { return !Number.isFinite(part); })) return "00:00";
            if (parts.length === 3) return String(parts[0]).padStart(2, "0") + ":" + String(parts[1]).padStart(2, "0") + ":" + String(parts[2]).padStart(2, "0");
            return String(parts[0]).padStart(2, "0") + ":" + String(parts[1]).padStart(2, "0");
        }
        var seconds = Math.max(0, Math.floor(Number(value) || 0));
        var hours = Math.floor(seconds / 3600);
        var minutes = Math.floor((seconds % 3600) / 60);
        var remainder = seconds % 60;
        return hours ? String(hours).padStart(2, "0") + ":" + String(minutes).padStart(2, "0") + ":" + String(remainder).padStart(2, "0") : String(minutes).padStart(2, "0") + ":" + String(remainder).padStart(2, "0");
    }

    function makeRow(cells, empty) {
        var row = document.createElement("tr");
        cells.forEach(function (cell) {
            var td = document.createElement("td");
            if (cell && cell.status) {
                var pill = document.createElement("span");
                pill.className = "holla-wallboard__pill";
                pill.dataset.status = cell.status.toUpperCase();
                pill.textContent = cell.status;
                td.appendChild(pill);
            } else {
                td.textContent = cell && cell.text ? cell.text : "—";
            }
            row.appendChild(td);
        });
        if (empty) {
            row.innerHTML = "";
            var cell = document.createElement("td");
            cell.className = "holla-wallboard__empty";
            cell.colSpan = empty.colSpan;
            cell.textContent = empty.text;
            row.appendChild(cell);
        }
        return row;
    }

    function renderLegend(list, entries, emptyText) {
        list.replaceChildren();
        if (!entries.length) {
            var empty = document.createElement("li");
            empty.className = "holla-wallboard__legend-empty";
            empty.textContent = emptyText;
            list.appendChild(empty);
            return;
        }
        entries.forEach(function (entry, index) {
            var item = document.createElement("li");
            var label = document.createElement("span");
            label.className = "holla-wallboard__legend-label";
            var swatch = document.createElement("span");
            swatch.className = "holla-wallboard__swatch";
            swatch.style.setProperty("--swatch", entry.color || palette[index % palette.length]);
            var text = document.createElement("span");
            text.textContent = entry.label;
            var count = document.createElement("strong");
            count.textContent = formatNumber(entry.value);
            label.append(swatch, text);
            item.append(label, count);
            list.appendChild(item);
        });
    }

    function updateDonut(existing, canvas, labels, values, colors) {
        if (!window.Chart || !canvas) return existing;
        var hasValues = values.length && values.some(function (value) { return Number(value) > 0; });
        var chartLabels = hasValues ? labels : ["No data"];
        var chartValues = hasValues ? values : [1];
        var chartColors = hasValues ? colors : ["#cbd5e1"];
        if (existing) {
            existing.data.labels = chartLabels;
            existing.data.datasets[0].data = chartValues;
            existing.data.datasets[0].backgroundColor = chartColors;
            existing.update(0);
            return existing;
        }
        return new Chart(canvas.getContext("2d"), {
            type: "doughnut",
            data: { labels: chartLabels, datasets: [{ data: chartValues, backgroundColor: chartColors, borderWidth: 0 }] },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                cutoutPercentage: 68,
                legend: { display: false },
                tooltips: { enabled: labels.length > 0 }
            }
        });
    }

    function renderCases(status) {
        var list = document.getElementById("case_status");
        if (!list) return;
        list.replaceChildren();
        var entries = Object.keys(status || {}).filter(function (key) { return key.toLowerCase() !== "total"; });
        if (!entries.length) {
            var empty = document.createElement("li");
            empty.className = "holla-wallboard__legend-empty";
            empty.textContent = "No case status data reported today.";
            list.appendChild(empty);
            return;
        }
        entries.forEach(function (key) {
            var item = document.createElement("li");
            var label = document.createElement("span");
            label.textContent = key;
            var count = document.createElement("strong");
            count.textContent = formatNumber(status[key]);
            item.append(label, count);
            list.appendChild(item);
        });
    }

    function renderAgents(agents) {
        var body = document.getElementById("users");
        if (!body) return;
        body.replaceChildren();
        if (!agents.length) {
            body.appendChild(makeRow([], { colSpan: 4, text: "No agents are currently reported as logged in." }));
            return;
        }
        agents.forEach(function (agent) {
            var status = agent.endpoint__ep_status || "OFFLINE";
            var time = agent.times ? String(agent.times).split(".")[0] : "—";
            body.appendChild(makeRow([
                { text: agent.username || "Agent" },
                { text: agent.endpoint__id || "—" },
                { status: status },
                { text: time }
            ]));
        });
    }

    function renderCalls(calls) {
        var body = document.getElementById("calls");
        if (!body) return;
        body.replaceChildren();
        if (!calls.length) {
            body.appendChild(makeRow([], { colSpan: 4, text: "No queued or active call activity right now." }));
            return;
        }
        calls.slice(0, 80).forEach(function (call) {
            body.appendChild(makeRow([
                { text: call.src || "Unknown number" },
                { text: call.direction || "—" },
                { status: call.lastapp || "—" },
                { text: call.times ? String(call.times).split(".")[0] : "—" }
            ]));
        });
    }

    function update(data) {
        lastMessageAt = Date.now();
        var calls = data.calls || {};
        var outbound = Number(calls.outbound) || 0;
        var total = Number(calls.total) || 0;
        var inbound = Math.max(0, total - outbound);
        setText(".totalcalls", formatNumber(total));
        setText(".answeredcalls", formatNumber(calls.answered));
        setText(".abandonedcalls", formatNumber(calls.abandoned));
        setText(".outboundcalls", formatNumber(outbound));
        setText(".inboundcalls", formatNumber(inbound));
        setText(".ooocalls", formatNumber(calls.ooo));
        setText(".queuecalls", formatNumber(calls.queue));
        setText(".avgwaitcalls", formatDuration(calls.avgwait));
        setText(".maxwaitcalls", formatDuration(calls.maxwait));
        setText(".avgtalkcalls", formatDuration(calls.avgtalk));
        setText("#call_sla", (Number(data.sla) || 0).toFixed(1) + "%");
        setText("#abandone_rate", (Number(data.abandonerate) || 0).toFixed(1) + "%");

        var statuses = data.agent_status || {};
        var agentEntries = Object.keys(statuses).map(function (label, index) {
            var key = label.toUpperCase();
            return { label: label, value: Number(statuses[label]) || 0, color: statusColors[key] || palette[index % palette.length] };
        });
        renderLegend(document.getElementById("agent_labels"), agentEntries, "No agent status reported yet.");
        agentChart = updateDonut(agentChart, document.getElementById("agent_status"), agentEntries.map(function (item) { return item.label; }), agentEntries.map(function (item) { return item.value; }), agentEntries.map(function (item) { return item.color; }));

        var directionEntries = [
            { label: "Inbound", value: inbound, color: "#4165b7" },
            { label: "Outbound", value: outbound, color: "#1b9b6c" }
        ];
        callChart = updateDonut(callChart, document.getElementById("call_status"), directionEntries.map(function (item) { return item.label; }), directionEntries.map(function (item) { return item.value; }), directionEntries.map(function (item) { return item.color; }));
        renderCases(data.status || {});
        renderAgents(Array.isArray(data.agents) ? data.agents : []);
        renderCalls(Array.isArray(data.list) ? data.list : []);
        setText("#loggedagents", (Array.isArray(data.agents) ? data.agents.length : 0) + " agents");

        var now = new Date();
        var updated = document.getElementById("wallboard-last-updated");
        if (updated) {
            updated.dateTime = now.toISOString();
            updated.textContent = now.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit", second: "2-digit" });
        }
        var connection = document.getElementById("wallboard-connection");
        if (connection) {
            connection.textContent = "Live";
            connection.classList.remove("is-reconnecting");
            connection.classList.add("is-live");
        }
    }

    function updateClock() {
        var clock = document.getElementById("wallboard-clock");
        if (!clock) return;
        var now = new Date();
        clock.dateTime = now.toISOString();
        clock.textContent = now.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
    }
    updateClock();
    window.setInterval(updateClock, 15000);

    var connection = document.getElementById("wallboard-connection");
    if (!window.EventSource) {
        if (connection) {
            connection.textContent = "Live updates unavailable";
            connection.classList.add("is-reconnecting");
        }
        return;
    }

    var source = new EventSource("/wall/data/");
    source.onmessage = function (event) {
        try {
            update(JSON.parse(event.data));
        } catch (error) {
            if (connection) {
                connection.textContent = "Waiting for valid data";
                connection.classList.remove("is-live");
                connection.classList.add("is-reconnecting");
            }
            console.error("Unable to render wallboard update", error);
        }
    };
    source.onerror = function () {
        if (connection && (!lastMessageAt || Date.now() - lastMessageAt > 15000)) {
            connection.textContent = "Reconnecting";
            connection.classList.remove("is-live");
            connection.classList.add("is-reconnecting");
        }
    };
    window.setInterval(function () {
        if (connection && lastMessageAt && Date.now() - lastMessageAt > 15000) {
            connection.textContent = "Reconnecting";
            connection.classList.remove("is-live");
            connection.classList.add("is-reconnecting");
        }
    }, 5000);
    window.addEventListener("beforeunload", function () { source.close(); });
});
