/** @odoo-module **/

import { useService } from "@web/core/utils/hooks";
import { _t } from "@web/core/l10n/translation";
// import { ensureJQuery } from "@web/core/ensure_jquery";
import { registry } from "@web/core/registry";
import { Component, onMounted, useRef } from "@odoo/owl";

export class DashBoard extends Component {
  static template = "RealEstateDashboard"
  setup() {
    this.dashboard_data = {};
    this.charts = {};
    this.orm = useService("orm");
    this.action = useService("action");
    this.container = useRef("main-container");
    onMounted(async () => {
      await this.update_project();
    });
  }

  async update_project() {
    var self = this;
    const res = await this.orm.call("res.users", "get_real_estate_dashboard_data", []);
    self.update_dashboard_data(res);

    const res1 = await this.orm.call(
      "res.users",
      "get_real_estate_dashboard_chart_data",
      []
    );
    self.dashboard_charts(res1);
  }

  update_dashboard_data(data) {
    // Set welcome message
    this.container.el.querySelector('#welcome_msg').innerHTML = data.company_name;

    // Build project selection checkboxes
    let project_names = [];
    let project_selection = "<div class='check-box'>";
    data.projects.forEach(function (project) {
      const checked = project.is_enabled ? "checked='true'" : "";
      project_selection += `
      <div class='row'>
        <div class='col-2'>
          <input id="project_check_${project.id}" class='check_project' type='checkbox' data-id='${project.id}' data-name='${project.name}' ${checked}/>
        </div>
        <div class='col-10'>
          <label for="project_check_${project.id}" class='check_project_label' data-id='${project.id}' data-name='${project.name}'>${project.name}</label>
        </div>
      </div>
    `;
      if (project.is_enabled) {
        project_names.push(project.name);
      }
    });
    project_selection += "</div>";

    // Update DOM
    this.container.el.querySelector("#project_names").innerHTML = project_names.join(", ");
    this.container.el.querySelector("#project_selection").innerHTML = project_selection;

    // Add event listener to all checkboxes
    this.container.el.querySelectorAll("input.check_project").forEach((el) => {
      el.addEventListener("click", this.checkProject.bind(this));
    });

    // Cards
    let cards = "";
    data.cards.forEach(function (card) {
      cards += `
      <div class='col mb-4 stretch-card transparent' data-id='${card.id}'>
        <div class='card card-reb ${card.class}'>
          <div class='card-body card-body-reb'>
            <p class='mb-5'>${card.name}</p>
            <p class='mb-2'>${card.value}</p>
          </div>
        </div>
      </div>
    `;
    });
    this.container.el.querySelector("#cards").innerHTML = cards;

    // SFT Chart Data
    let sft_chart_data = "";
    data.sft_chart_data.forEach(function (item) {
      sft_chart_data += `
      <div class='col text-center mt-3'>
        <p class='text-muted-reb'>${item.name}</p>
        <h3 class='text-primary-reb fs-30-reb font-weight-medium-reb'>${item.value}</h3>
      </div>
    `;
    });
    this.container.el.querySelector("#sft_chart_data").innerHTML = sft_chart_data;

    // Renting Revenue Data
    let renting_revenue_data = "";
    data.renting_revenue_data.forEach(function (item) {
      renting_revenue_data += `
      <div class='col text-center mt-3'>
        <p class='text-muted-reb'>${item.name}</p>
        <h3 class='text-primary-reb fs-30-reb font-weight-medium-reb'>${item.value}</h3>
      </div>
    `;
    });
    this.container.el.querySelector("#renting-revenue-data").innerHTML = renting_revenue_data;

    // Brochures
    let brochures = "";
    data.brochures.forEach(function (brochure) {
      brochures += `
      <a href='/web/content/attachment.line/${brochure.id}/file' target='_blank'>${brochure.name}</a><hr/>
    `;
    });
    this.container.el.querySelector("#brochure-list").innerHTML = brochures;
  }


  get_bar_options(min, max) {
    return {
      cornerRadius: 5,
      responsive: true,
      maintainAspectRatio: true,
      layout: {
        padding: {
          left: 0,
          right: 0,
          top: 20,
          bottom: 0,
        },
      },
      scales: {
        yAxes: [
          {
            display: true,
            gridLines: {
              display: true,
              drawBorder: false,
              color: "#F2F2F2",
            },
            ticks: {
              display: true,
              min: min,
              max: max,
              callback(value, index, values) {
                return value + "$";
              },
              autoSkip: true,
              maxTicksLimit: 10,
              fontColor: "#6C7383",
            },
          },
        ],
        xAxes: [
          {
            stacked: false,
            ticks: {
              beginAtZero: true,
              fontColor: "#6C7383",
            },
            gridLines: {
              color: "rgba(0, 0, 0, 0)",
              display: false,
            },
          },
        ],
      },
      legend: {
        display: false,
      },
      elements: {
        point: {
          radius: 0,
        },
      },
    };
  }

  dashboard_charts(data) {
    var self = this;

    // $("#sft_chart_bits").html('<canvas id="sft-chart"/>');
    this.container.el.querySelector("#sft_chart_bits").innerHTML = '<canvas id="sft-chart"/>';
    var sft_chart_ctx = document.getElementById("sft-chart").getContext("2d");
    var sft_chart = new Chart(sft_chart_ctx, data.sft_chart);

    // $("#renting_revenue_chart").html(
    //   '<canvas id="renting-revenue-chart-bits"/>'
    // );
    this.container.el.querySelector("#renting_revenue_chart").innerHTML = '<canvas id="renting-revenue-chart-bits"/>';

    var renting_revenue_ctx = document
      .getElementById("renting-revenue-chart-bits")
      .getContext("2d");
    var renting_revenue = new Chart(renting_revenue_ctx, {
      type: "bar",
      data: data.renting_revenue_chart,
      options: self.get_bar_options(
        data.renting_revenue_chart_options.min,
        data.renting_revenue_chart_options.max
      ),
    });

    // $("#property_type_chart").html('<canvas id="chart-property-type"/>');
    this.container.el.querySelector("#property_type_chart").innerHTML = '<canvas id="chart-property-type"/>';
    var property_type_ctx = document
      .getElementById("chart-property-type")
      .getContext("2d");
    var property_type_chart = new Chart(
      property_type_ctx,
      data.property_type_chart
    );
  }

  async checkProject(ev) {
    var self = this;
    const res = await this.orm.call(
      "project.worksite",
      "set_is_enabled",
      [parseInt(ev.target.dataset.id)]
    );
    self.update_project();
    // rpc
    //   .query({
    //     model: "project.worksite",
    //     method: "set_is_enabled",
    //     args: [parseInt(ev.target.dataset.id)],
    //   })
    //   .then(function () {
    //     self.update_project();
    //   });
  }

  btnNewProject() {
    this.action.doAction({
      type: "ir.actions.act_window",
      name: _t("Project"),
      res_model: "project.worksite",
      views: [[false, "form"]],
    });
  }

  btnNewBooking() {
    this.action.doAction({
      type: "ir.actions.act_window",
      name: _t("Property Booking"),
      res_model: "property.reservation",
      views: [[false, "form"]],
    });
  }

  btnNewRentContract() {
    this.action.doAction({
      type: "ir.actions.act_window",
      name: _t("Rental Contract"),
      res_model: "property.contract",
      views: [[false, "form"]],
      domain: [["is_rental", "=", true]],
      context: { default_is_rental: true },
    });
  }

  btnNewOwnershipContract() {
    this.action.doAction({
      type: "ir.actions.act_window",
      name: _t("Ownership Contract"),
      res_model: "property.contract",
      views: [[false, "form"]],
      domain: [["is_ownership", "=", true]],
      context: { default_is_ownership: true },
    });
  }

  btnNewRegisterPayment() {
    this.action.doAction({
      type: "ir.actions.act_window",
      name: _t("Register Payment"),
      res_model: "account.payment",
      views: [[false, "form"]],
    });
  }
}

registry.category("actions").add("real_estate", DashBoard); 