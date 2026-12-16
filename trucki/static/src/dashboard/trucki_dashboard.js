/** @odoo-module **/
import { Component, onMounted, onWillStart, onWillUnmount, useRef, useState } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";
import { loadBundle } from "@web/core/assets";
import { _t } from "@web/core/l10n/translation";

const TILE_DEFS = [
    ["active_trucks", _t("Active Trucks"), "blue"],
    ["trips", _t("Trips"), "indigo"],
    ["in_progress", _t("In Progress Now"), "cyan"],
    ["revenue", _t("Revenue"), "green", true],
    ["cost", _t("Cost"), "orange", true],
    ["net_profit", _t("Net Profit"), "green", true],
    ["margin_pct", _t("Margin %"), "purple", false, "%"],
    ["tons", _t("Payable Tons"), "blue"],
    ["distance_km", _t("Distance (km)"), "indigo"],
    ["fuel_liters", _t("Fuel (L)"), "orange"],
    ["km_per_liter", _t("Efficiency (km/L)"), "cyan"],
    ["avg_rev_per_trip", _t("Avg Revenue / Trip"), "purple", true],
];

export class TruckiDashboard extends Component {
    static template = "trucki.Dashboard";
    static props = ["*"];

    setup() {
        this.orm = useService("orm");
        this.action = useService("action");
        this.trendCanvas = useRef("trend");
        this.utilCanvas = useRef("util");
        this.charts = [];
        const today = new Date();
        const iso = (d) => d.toISOString().slice(0, 10);
        this.state = useState({
            loading: true,
            filters: {
                date_from: iso(new Date(today.getFullYear(), today.getMonth(), 1)),
                date_to: iso(today),
                truck_id: false, driver_id: false, partner_id: false,
            },
            options: { trucks: [], drivers: [], customers: [] },
            data: null,
        });
        onWillStart(async () => {
            await loadBundle("web.chartjs_lib");
            this.state.options = await this.orm.call("trucki.dashboard", "get_filter_options", []);
            await this.load();
        });
        onMounted(() => this.drawCharts());
        onWillUnmount(() => this.destroyCharts());
    }

    get tiles() {
        const k = this.state.data.kpis;
        return TILE_DEFS.map(([key, label, color, money, suffix]) => ({
            key, label, color,
            value: money ? this.money(k[key]) : this.num(k[key]) + (suffix || ""),
        }));
    }

    num(v) { return new Intl.NumberFormat(undefined, { maximumFractionDigits: 2 }).format(v || 0); }
    money(v) { return `${this.num(Math.round(v || 0))} ${this.state.data.currency || ""}`; }

    async load() {
        this.state.loading = true;
        const f = this.state.filters;
        this.state.data = await this.orm.call("trucki.dashboard", "get_data", [], {
            date_from: f.date_from, date_to: f.date_to,
            truck_id: f.truck_id || false, driver_id: f.driver_id || false, partner_id: f.partner_id || false,
        });
        this.state.loading = false;
        // canvases only exist after render
        requestAnimationFrame(() => this.drawCharts());
    }

    onFilter(ev, key) {
        const v = ev.target.value;
        this.state.filters[key] = ["truck_id", "driver_id", "partner_id"].includes(key) ? (parseInt(v) || false) : v;
        this.load();
    }

    destroyCharts() { this.charts.forEach((c) => c.destroy()); this.charts = []; }

    drawCharts() {
        if (!this.state.data || !this.trendCanvas.el || !window.Chart) { return; }
        this.destroyCharts();
        const t = this.state.data.trend;
        this.charts.push(new window.Chart(this.trendCanvas.el, {
            type: "bar",
            data: {
                labels: t.labels,
                datasets: [
                    { label: "Revenue", data: t.revenue, backgroundColor: "#2e9e6b" },
                    { label: "Cost", data: t.cost, backgroundColor: "#e08a2e" },
                ],
            },
            options: { responsive: true, maintainAspectRatio: false, plugins: { legend: { position: "bottom" } } },
        }));
        const u = this.state.data.utilization;
        this.charts.push(new window.Chart(this.utilCanvas.el, {
            type: "doughnut",
            data: { labels: u.map((x) => x.status), datasets: [{ data: u.map((x) => x.count),
                backgroundColor: ["#2e9e6b", "#3b7ddd", "#e08a2e", "#c0392b"] }] },
            options: { responsive: true, maintainAspectRatio: false, plugins: { legend: { position: "bottom" } } },
        }));
    }

    openRisk(item) {
        this.action.doAction({
            type: "ir.actions.act_window", name: item.label, res_model: item.model,
            views: [[false, "list"], [false, "form"]], domain: item.domain,
        });
    }

    openTrips() {
        const f = this.state.filters;
        this.action.doAction({
            type: "ir.actions.act_window", name: _t("Trips"), res_model: "trucki.trip",
            views: [[false, "list"], [false, "form"], [false, "pivot"]],
            domain: [["trip_date", ">=", f.date_from], ["trip_date", "<=", f.date_to]],
        });
    }
}

registry.category("actions").add("trucki_dashboard", TruckiDashboard);
