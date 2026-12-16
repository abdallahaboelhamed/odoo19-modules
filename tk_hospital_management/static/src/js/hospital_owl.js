/** @odoo-module **/
import { registry } from "@web/core/registry";
import { Layout } from "@web/search/layout";
import { getDefaultConfig } from "@web/views/view";
import { useService } from "@web/core/utils/hooks";
import { rpc } from "@web/core/network/rpc";
import { useDebounced } from "@web/core/utils/timing";
import { session } from "@web/session";
import { Domain } from "@web/core/domain";
import { sprintf } from "@web/core/utils/strings";

import { Component, useSubEnv, useState, onMounted, onWillStart, useRef } from "@odoo/owl";
import { loadJS, loadCSS } from "@web/core/assets"

class HospitalDashboard extends Component {
    setup() {
        this.rpc = rpc;
        this.action = useService("action");
        this.orm = useService("orm");
        this.state = useState({
            hospitalStats: {
                'active_appointment': 0,
                'maintain_count': 0,
                'maintain_today_count': 0,
                'pending_bill_count': 0,
                'active_case_count': 0,
                'pending_appointment_count': 0,
                'doctor': 0,
                'nurse': 0,
                'surgery': 0,
                'therapist': 0,
                'today_appointment': 0,
                'surgery_today_count': 0,
                'doctor_day': 0,
                'nurse_day': 0,
                'therapist_day': 0,
            },
        });
        useSubEnv({
            config: {
                ...getDefaultConfig(),
                ...this.env.config,
            },
        });
        this.patientAge = useRef('patientAge');
        this.patientMaleFemale = useRef('patientMaleFemale');
        this.topMedicine = useRef('topMedicine');
        this.appointmentMonth = useRef('appointmentMonth');
        this.appointmentDay = useRef('appointmentDay');
        onWillStart(async () => {
            let hospitalData = await this.orm.call('hospital.dashboard', 'get_hospital_stats', []);
            if (hospitalData) {
                this.state.hospitalStats = hospitalData;
                this.state.topMedicineRec = {
                    'product': hospitalData['top_medicine'][0],
                    'qty': hospitalData['top_medicine'][1],
                }
                this.state.appointmentMonthRec = {
                    'month': hospitalData['appointment_month'][0],
                    'appointment': hospitalData['appointment_month'][1],
                }
            }
        });
        onMounted(() => {
//            this.renderPatientAge();
            this.renderMaleFemale(this.patientMaleFemale.el, this.state.hospitalStats);
            this.renderTopMedicines(this.topMedicine.el, this.state.topMedicineRec);
            this.renderAppointMonth(this.appointmentMonth.el, this.state.appointmentMonthRec);
            this.renderAppointDay();
        })
    }
    viewStatistic(type) {
        let name = this.getTitleName(type);
        let model = this.getModelName(type);
        let domain = this.getDomain(type)
        this.action.doAction({
            type: 'ir.actions.act_window',
            name: name,
            res_model: model,
            view_mode: 'list',
            views: [[false, 'list'], [false, 'form']],
            target: 'current',
            domain: domain,
            context: { 'create': false },
        });

    }
    viewPendingBill(){
    this.action.doAction({
        type: 'ir.actions.act_window',
        name: 'Pending Bills',
        res_model: 'case.invoice',
        view_mode: 'list',
        views: [[false, 'list']],
        target: 'current',
        domain: ['|',['invoice_id.payment_state', '!=', 'paid'], ['invoice_id', '=', false]],
        context: {'create': false, 'search_default_group_by_case_id':1},
    })
    }
    viewPatientAdmit(){
    this.action.doAction({
        type: 'ir.actions.act_window',
        name: 'Admit Patient',
        res_model: 'room.manage',
        view_mode: 'list',
        views: [[false, 'list']],
        target: 'current',
        domain: [['is_discharge', '=', false]],
        context: {'create': false},
    })
    }

    getDomain(type) {
        let domain = []
        const weekday = ["sunday", "monday", "tuesday", "wednesday", "thursday", "friday", "saturday"];
        const d = new Date();
        let day = weekday[d.getDay()];
        let today = new Date();
        let start = new Date(today);
        let end = new Date(today.setDate(today.getDate() + 1));
        let date = (today.getMonth() + 1) + "/" + today.getDate() + "/" + today.getFullYear()
        start.setHours(0, 0, 0, 0);
        end.setHours(0, 0, 0, 0);
        if (type === 'a_appointment' || type === 'surgery') {
            domain = []
        } else if (type === 'maintain') {
            domain = [['stage', '=', 'requested']]
        } else if (type === 't_maintain') {
            domain = [['stage', '=', 'requested'], ['maintenance_date', '=', date]]
        } else if (type === 'doctor') {
            domain = [['staff', '=', 'doctor']]
        } else if (type === 'nurses') {
            domain = [['staff', '=', 'nurse']]
        } else if (type === 'therapists') {
            domain = [['staff', '=', 'therapist']]
        } else if (type === "t_appoint") {
            domain = [['appointment_date', '>=', start], ['appointment_date', '<', end]]
        } else if (type === 't_surgeries') {
            domain = [['schedule_date', '>=', start], ['schedule_date', '<', end]]
        } else if (type === 't_doctor') {
            domain = [['staff', '=', 'doctor'], [day, '=', true]]
        } else if (type === 't_nurses') {
            domain = [['staff', '=', 'nurse'], [day, '=', true]]
        } else if (type === 't_therapist') {
            domain = [['staff', '=', 'therapist'], [day, '=', true]]
        } else if (type === 'pending_appointment') {
            domain = [['state', '=', 'draft']]
        } else if (type === 'pending_bill') {
            domain = ['|',['invoice_id.payment_state', '!=', 'paid'], ['invoice_id', '=', false]]
        } else if (type === 'active_case') {
            domain = [['state', '=', 'in_consultation']]
        } else if (type === 'admit_patient') {
            domain = [['is_discharge', '=', false]]
        }
        return domain
    }

    getModelName(type) {
        let model = ""
        if (type === 'a_appointment' || type === 't_appoint' || type === 'active_case') {
            model = 'patient.case'
        } else if (type === 'doctor' || type === 'nurses' || type === 'therapists' || type === 't_doctor' || type === 't_nurses' || type === 't_therapist') {
            model = 'hospital.staff'
        } else if (type === 'maintain' || type === 't_maintain') {
            model = 'hospital.maintenance'
        } else if (type === 't_surgeries' || type === 'surgery') {
            model = 'hospital.surgery'
        } else if (type === 'pending_appointment') {
            model = 'hospital.appointment'
        } else if (type === 'pending_bill') {
            model = 'case.invoice'
        }else if (type === 'admit_patient') {
            model = 'room.manage'
        }
        return model
    }

    getTitleName(type) {
        let title = ""
        if (type == 'a_appointment') {
            title = "Cases"
        } else if (type === 'maintain') {
            title = "Maintenance Requests"
        } else if (type === 'doctor') {
            title = "Doctors"
        } else if (type === 'nurses') {
            title = "Nurses"
        } else if (type === 'surgery') {
            title = "Surgeries"
        } else if (type === 'therapists') {
            title = "Therapists"
        } else if (type === "t_appoint") {
            title = "Today's Appointments"
        } else if (type === 't_surgeries') {
            title = "Today's Surgeries"
        } else if (type === 't_doctor') {
            title = "Todays's Doctors"
        } else if (type === 't_nurses') {
            title = "Today's Nurses"
        } else if (type === 't_maintain') {
            title = "Today's Maintenance Requests"
        } else if (type === 't_therapist') {
            title = "Today's Therapists"
        } else if (type === 'pending_appointment') {
            title = "Pending Appointments"
        } else if (type === 'pending_bill') {
            title = 'Pending Bills'
        } else if (type === 'active_case') {
            title = 'Active Cases'
        } else if (type === 'active_case') {
            title = 'Admitted Patient'
        }
        return title
    }
    // Graphs
    renderGraph(el, options) {
        const graphData = new ApexCharts(el, options);
        graphData.render();
    }

    // Patient By Gender
    renderMaleFemale(div, sessionData) {
        let root = am5.Root.new(div);
        root.setThemes([
            am5themes_Animated.new(root)
        ]);

        const chart = root.container.children.push(am5percent.PieChart.new(root, {
            layout: root.verticalLayout,
            radius: am5.percent(80),
            innerRadius: am5.percent(70),

        }));

        let series = chart.series.push(am5percent.PieSeries.new(root, {
            valueField: "value",
            categoryField: "category",
            alignLabels: false,

        }));
        series.get("colors").set("colors", [
            am5.color("#93d1f7"),
            am5.color("#edbde9"),
            am5.color("#95c7c7")
        ]);

        series.labels.template.setAll({
            textType: "circular",
            centerX: 0,
            centerY: 0,
        });

        series.slices.template.set("tooltipText", "{category}: {value}");

        series.data.setAll([
            { value: sessionData['male_female'][0], category: "Male" },
            { value: sessionData['male_female'][1], category: "Female" },
            { value: sessionData['male_female'][2], category: "Other" },
        ]);


        const legend = chart.children.push(am5.Legend.new(root, {
            centerX: am5.percent(50),
            x: am5.percent(50),
            marginTop: 15,
            marginBottom: 15,
        }));

        legend.data.setAll(series.dataItems);

        series.appear(1000, 100);

    }



    // Top Medicine
    renderTopMedicines(div, sessionData) {
        let root = am5.Root.new(div);
        let chartData = [];

        root.setThemes([
            am5themes_Animated.new(root)
        ]);

        let chart = root.container.children.push(am5percent.PieChart.new(root, {
            layout: root.verticalLayout,
            radius: am5.percent(80),
        }));

        let series = chart.series.push(am5percent.PieSeries.new(root, {
            alignLabels: false,
            calculateAggregates: true,
            valueField: "value",
            categoryField: "category"
        }));


        series.slices.template.setAll({
            strokeWidth: 2,
            stroke: am5.color(0xffffff),
            tooltipText: "{category}: {value}",
        });

        series.labels.template.setAll({
            textType: "circular",
            centerX: 0,
            centerY: 0,
        });

        series.get("colors").set("colors", [
            am5.color("#ADD8E6"),
            am5.color("#acf2ac"),
            am5.color("#c2b9fc"),
            am5.color("#FFB6C1"),
            am5.color("#ffe970")
        ]);

        for (let i = 0; i < sessionData['product'].length; i++) {
            chartData.push({
                value: sessionData['qty'][i],
                category: sessionData['product'][i],
            })
        }
        series.data.setAll(chartData);

        let legend = chart.children.push(am5.Legend.new(root, {
            centerX: am5.p50,
            x: am5.p50,
            marginTop: 15,
            marginBottom: 15
        }));

        legend.data.setAll(series.dataItems);
        series.appear(1000, 100);
        //            colors: ['#f29e4c', '#f1c453', '#efea5a', '#b9e769', '#83e377', '#16db93', '#0db39e', '#048ba8', '#2c699a', '#54478c'],
    }

    //Appoint Month
    renderAppointMonth(div, sessionData) {
        let root = am5.Root.new(div);
        let chartData = [];

        root.setThemes([
            am5themes_Animated.new(root)
        ]);

        let chart = root.container.children.push(am5xy.XYChart.new(root, {
            panX: true,
            panY: true,
            wheelX: "panX",
            wheelY: "zoomX",
            pinchZoomX: true,
            paddingLeft: 0,
            paddingRight: 1
        }));

        let cursor = chart.set("cursor", am5xy.XYCursor.new(root, {}));
        cursor.lineY.set("visible", false);

        let xRenderer = am5xy.AxisRendererX.new(root, {
            minGridDistance: 30,
            minorGridEnabled: true
        });

        xRenderer.labels.template.setAll({
            rotation: -90,
            centerY: am5.p50,
            centerX: am5.p100,
            paddingRight: 15
        });

        xRenderer.grid.template.setAll({
            location: 1
        })

        let xAxis = chart.xAxes.push(am5xy.CategoryAxis.new(root, {
            maxDeviation: 0.3,
            categoryField: "country",
            renderer: xRenderer,
            tooltip: am5.Tooltip.new(root, {})
        }));

        let yRenderer = am5xy.AxisRendererY.new(root, {
            strokeOpacity: 0.1
        })

        let yAxis = chart.yAxes.push(am5xy.ValueAxis.new(root, {
            maxDeviation: 0.3,
            renderer: yRenderer
        }));

        let series = chart.series.push(am5xy.ColumnSeries.new(root, {
            name: "Series 1",
            xAxis: xAxis,
            yAxis: yAxis,
            valueYField: "value",
            sequencedInterpolation: true,
            categoryXField: "country",
            tooltip: am5.Tooltip.new(root, {
                labelText: "{valueY}"
            })
        }));

        series.columns.template.setAll({ cornerRadiusTL: 5, cornerRadiusTR: 5, strokeOpacity: 0 });
        series.columns.template.adapters.add("fill", function (fill, target) {
            return chart.get("colors").getIndex(series.columns.indexOf(target));
        });

        series.columns.template.adapters.add("stroke", function (stroke, target) {
            return chart.get("colors").getIndex(series.columns.indexOf(target));
        });

        for (let i = 0; i < sessionData['month'].length; i++) {
            chartData.push({
                value: sessionData['appointment'][i],
                country: sessionData['month'][i]
            })
        }

        xAxis.data.setAll(chartData);
        series.data.setAll(chartData);

        series.appear(1000);
    }

    //Appoint Day
    renderAppointDay() {
        let data = this.state.hospitalStats['appointment_day']
        const options = {
            series: [{
                name: "Appointments",
                data: data[1]
            }],
            chart: {
                height: 350,
                type: 'line',
                zoom: {
                    enabled: false
                }
            },
            dataLabels: {
                enabled: false
            },
            stroke: {
                curve: 'straight'
            },
            title: {
                align: 'left'
            },
            grid: {
                row: {

                    opacity: 0.5
                },
            },
            xaxis: {
                categories: data[0],
            },
            fill: {
                type: 'gradient',
                gradient: {
                    shade: 'dark',
                    gradientToColors: ['#FDD835'],
                    shadeIntensity: 1,
                    type: 'horizontal',
                    opacityFrom: 1,
                    opacityTo: 1,
                    stops: [0, 100, 100, 100]
                },
            }
        };
                this.renderGraph(this.appointmentDay.el, options);
    }



}
HospitalDashboard.template = "tk_hospital_management.hospital_dashboard";
registry.category("actions").add("hospital_dash", HospitalDashboard);