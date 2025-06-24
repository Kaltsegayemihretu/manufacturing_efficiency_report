from odoo import models, fields, api
from odoo.exceptions import ValidationError, UserError
from odoo.tools.translate import _
import logging

_logger = logging.getLogger(__name__)

class EfficiencyReportWizard(models.TransientModel):
    _name = 'efficiency.report.wizard'
    _description = 'Efficiency Report Wizard'

    start_date = fields.Date(string='Start Date', required=True, default=fields.Date.today)
    end_date = fields.Date(string='End Date', required=True, default=fields.Date.today)
    report_type = fields.Selection([
        ('daily', 'Daily'),
        ('weekly', 'Weekly'),
        ('monthly', 'Monthly'),
    ], string='Report Type', required=True, default='daily')
    workcenter_ids = fields.Many2many('mrp.workcenter', string='Workcenters', help='Optional: Select workcenters to filter the report. Leave empty to include all.')
    output_format = fields.Selection([
        ('pdf', 'PDF'),
        ('xlsx', 'Excel'),
    ], string='Output Format', required=True, default='pdf')

    @api.constrains('start_date', 'end_date')
    def _check_dates(self):
        for record in self:
            if record.end_date < record.start_date:
                raise ValidationError(_('End date cannot be before start date.'))

    def get_linked_workorders(self, report_configs, start_date, end_date, workcenter_ids=False):
        """
        Fetch work orders linked to the given report configurations.
        
        :param report_configs: Recordset of work.order.report.config
        :param start_date: Date object for the start of the period
        :param end_date: Date object for the end of the period
        :param workcenter_ids: List of mrp.workcenter IDs to filter (optional)
        :return: Recordset of mrp.workorder
        """
        if not report_configs:
            _logger.warning("No report configurations provided.")
            return self.env['mrp.workorder']

        # Define the domain to search for work orders
        workorder_domain = [
            ('report_config_id', 'in', report_configs.ids),
            '|',  # Handle NULL date_finished for progress/pending work orders
            ('date_finished', '=', False),
            '&',  # Date range for work orders with date_finished
            ('date_finished', '>=', start_date),
            ('date_finished', '<=', end_date),
            ('state', 'in', ['done']),
        ]
        
        if workcenter_ids:
            workorder_domain.append(('workcenter_id', 'in', workcenter_ids))

        try:
            workorders = self.env['mrp.workorder'].search(workorder_domain)
            if not workorders:
                _logger.warning(
                    "No work orders found for report configs: %s, date range: %s to %s, workcenters: %s",
                    report_configs.mapped('name'), start_date, end_date, workcenter_ids or 'All'
                )
            else:
                _logger.info(
                    "Found %d work orders for report configs: %s",
                    len(workorders), report_configs.mapped('name')
                )
            return workorders
        except Exception as e:
            _logger.error("Error fetching work orders: %s", str(e))
            raise UserError(_('Failed to fetch work orders: %s') % str(e))

    def action_generate_report(self):
        self.ensure_one()
        # Find report configurations
        report_configs = self.env['work.order.report.config'].search([
            ('start_date', '<=', self.end_date),
            ('end_date', '>=', self.start_date),
            ('state', '=', 'confirmed'),
        ])
        _logger.info("Found report configs: %s", report_configs.mapped('name'))
        if not report_configs:
            raise UserError(_('No confirmed report configurations found for the selected date range. Please create or confirm a configuration.'))

        # Fetch linked work orders
        workorders = self.get_linked_workorders(
            report_configs,
            self.start_date,
            self.end_date,
            self.workcenter_ids.ids if self.workcenter_ids else False
        )
        if not workorders:
            raise UserError(_('No workorders found for the selected period and workcenters. Please ensure workorders exist for the specified criteria.'))

        data = {
            'date_from': self.start_date,
            'date_to': self.end_date,
            'report_type': self.report_type,
            'workcenter_ids': self.workcenter_ids.ids or False,
        }

        if self.output_format == 'pdf':
            return self.env.ref('manufacturing_efficiency_report.action_efficiency_report_pdf').report_action(report_configs, data=data)
        else:
            return self.env.ref('manufacturing_efficiency_report.action_efficiency_report_xlsx').report_action(report_configs, data=data)