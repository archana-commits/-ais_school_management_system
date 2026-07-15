/** @odoo-module **/

import { Component, onWillStart, onMounted, useState, useRef } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";
import { loadBundle } from "@web/core/assets";

class SchoolDashboard extends Component {
    static template = "ais_school_management_system.SchoolDashboard";

    setup() {
        this.orm = useService("orm");
        this.action = useService("action");

        this.studentStatusRef = useRef("studentStatusChart");
        this.feeCollectionRef = useRef("feeCollectionChart");

        this.charts = {};
        this.chartReady = false;

        this.state = useState({
            students: 0,
            teachers: 0,
            admissions: 0,
            paid_fees: 0,

            books: 0,
            issued_books: 0,
            low_stock: 0,
            hostel: 0,

            student_stage_data: [],
            fee_labels: [],
            fee_data: [],
        });

        onWillStart(async () => {
            await this.loadDashboard();
        });

        onMounted(async () => {
            await loadBundle("web.chartjs_lib");
            this.chartReady = true;
            this.renderCharts();
        });
    }

    async loadDashboard() {
        this.state.students = await this.orm.searchCount("school.student", []);
        this.state.teachers = await this.orm.searchCount("school.teacher", []);
        this.state.admissions = await this.orm.searchCount("school.admission", []);
        this.state.books = await this.orm.searchCount("school.library.book", []);

        this.state.issued_books = await this.orm.searchCount("school.library.issue", [
            ["state", "=", "issued"],
        ]);

        this.state.low_stock = await this.orm.searchCount("school.inventory.item", [
            ["state", "in", ["low_stock", "out_of_stock"]],
        ]);

        this.state.hostel = await this.orm.searchCount("school.hostel.allocation", [
            ["state", "=", "active"],
        ]);

        const paidFees = await this.orm.searchRead(
            "school.fee",
            [["state", "=", "paid"]],
            ["paid_amount", "fee_date"]
        );

        let totalFees = 0;
        paidFees.forEach((fee) => {
            totalFees += fee.paid_amount || 0;
        });
        this.state.paid_fees = totalFees.toFixed(2);

        const draft = await this.orm.searchCount("school.student", [["state", "=", "draft"]]);
        const admitted = await this.orm.searchCount("school.student", [["state", "=", "admitted"]]);
        const active = await this.orm.searchCount("school.student", [["state", "=", "active"]]);
        const graduated = await this.orm.searchCount("school.student", [["state", "=", "graduated"]]);

        this.state.student_stage_data = [draft, admitted, active, graduated];

        const monthlyFees = {
            Jan: 0, Feb: 0, Mar: 0, Apr: 0, May: 0, Jun: 0,
            Jul: 0, Aug: 0, Sep: 0, Oct: 0, Nov: 0, Dec: 0,
        };

        paidFees.forEach((fee) => {
            if (fee.fee_date) {
                const month = new Date(fee.fee_date).toLocaleString("default", {
                    month: "short",
                });
                if (monthlyFees[month] !== undefined) {
                    monthlyFees[month] += fee.paid_amount || 0;
                }
            }
        });

        this.state.fee_labels = Object.keys(monthlyFees);
        this.state.fee_data = Object.values(monthlyFees);
    }

    destroyChart(key) {
        if (this.charts[key]) {
            this.charts[key].destroy();
            delete this.charts[key];
        }
    }

    renderCharts() {
        if (!this.chartReady || !window.Chart) {
            return;
        }

        this.renderStudentStatusPie();
        this.renderFeeCollectionBar();
    }

    renderStudentStatusPie() {
        const container = this.studentStatusRef.el;
        if (!container) return;

        this.destroyChart("studentStatus");
        container.innerHTML = "";

        const canvas = document.createElement("canvas");
        container.appendChild(canvas);

        this.charts.studentStatus = new window.Chart(canvas.getContext("2d"), {
            type: "pie",
            data: {
                labels: ["Draft", "Admitted", "Active", "Graduated"],
                datasets: [{
                    data: this.state.student_stage_data,
                    backgroundColor: ["#667eea", "#00b894", "#ffb703", "#ff4757"],
                }],
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
            },
        });
    }

    renderFeeCollectionBar() {
        const container = this.feeCollectionRef.el;
        if (!container) return;

        this.destroyChart("feeCollection");
        container.innerHTML = "";

        const canvas = document.createElement("canvas");
        container.appendChild(canvas);

        this.charts.feeCollection = new window.Chart(canvas.getContext("2d"), {
            type: "bar",
            data: {
                labels: this.state.fee_labels,
                datasets: [{
                    label: "Fee Collection",
                    data: this.state.fee_data,
                    backgroundColor: "#667eea",
                }],
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                scales: {
                    y: {
                        beginAtZero: true,
                    },
                },
            },
        });
    }

    openModel(model) {
        this.action.doAction({
            type: "ir.actions.act_window",
            name: "Records",
            res_model: model,
            view_mode: "list,form",
            views: [[false, "list"], [false, "form"]],
            target: "current",
        });
    }
}

registry.category("actions").add("school_dashboard_action", SchoolDashboard);