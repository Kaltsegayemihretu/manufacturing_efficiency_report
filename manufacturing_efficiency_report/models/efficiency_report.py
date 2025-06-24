from odoo import models, fields, api
from odoo.tools import date_utils
from datetime import datetime, timedelta
import logging

_logger = logging.getLogger(__name__)

class EfficiencyReport(models.AbstractModel):
    _name = 'report.manufacturing_efficiency_report.efficiency_report'
    _description = 'Manufacturing Efficiency Report'
    _inherit = 'report.report_xlsx.abstract'
# efficiency_report.py
    def _get_report_values(self, docids, data=None):
        try:
            report_configs = self.env['work.order.report.config'].browse(docids)
            _logger.info("Report Configs: %s", report_configs.mapped('name'))
            if not report_configs:
                _logger.warning("No valid report configurations found for docids: %s", docids)
                return {
                    'docs': [],
                    'report_type': data.get('report_type', 'daily') if data else 'daily',
                    'date_from': fields.Date.today(),
                    'date_to': fields.Date.today(),
                    'workcenter_ids': False,
                    'error_message': 'No valid report configurations found. Please create or confirm a configuration.',
                    'has_data': False,
                }

            report_type = data.get('report_type', 'daily') if data else 'daily'
            date_from = fields.Date.from_string(data.get('date_from')) if data.get('date_from') else fields.Date.today()
            date_to = fields.Date.from_string(data.get('date_to')) if data.get('date_to') else fields.Date.today()
            workcenter_ids = data.get('workcenter_ids', False)
            _logger.info("Input: report_type=%s, date_from=%s, date_to=%s, workcenter_ids=%s", report_type, date_from, date_to, workcenter_ids)

            if date_to < date_from:
                _logger.error("End date %s is before start date %s", date_to, date_from)
                raise ValueError("End date cannot be before start date.")

            if report_type == 'weekly':
                date_from = date_from - timedelta(days=date_from.weekday())
                date_to = date_from + timedelta(days=6)
            elif report_type == 'monthly':
                date_from = date_from.replace(day=1)
                date_to = date_utils.end_of(date_from, 'month')

            # Check for workorders
            workorder_domain = [
                ('report_config_id', 'in', report_configs.ids),
                ('date_finished', '>=', date_from),  # Changed from date_start
                ('date_finished', '<=', date_to),    # Changed from date_start
                ('state', 'in', ['done', 'progress', 'pending']),
            ]
            if workcenter_ids:
                workorder_domain.append(('workcenter_id', 'in', workcenter_ids))
            workorders = self.env['mrp.workorder'].search(workorder_domain)
            has_data = bool(workorders)

            if not has_data:
                _logger.warning("No workorders found for the given criteria.")
                return {
                    'doc_ids': docids,
                    'doc_model': 'work.order.report.config',
                    'docs': report_configs,
                    'report_type': report_type,
                    'date_from': date_from,
                    'date_to': date_to,
                    'workcenter_ids': workcenter_ids,
                    'error_message': 'No workorders found for the selected period and workcenters.',
                    'has_data': False,
                    'get_workcenter_data': lambda *args, **kwargs: [],
                    'get_downtime_summary': lambda *args, **kwargs: [],
                    'get_component_efficiency': lambda *args, **kwargs: [],
                    'get_byproduct_efficiency': lambda *args, **kwargs: [],
                    'get_trend_data': lambda *args, **kwargs: [],
                    'get_kpi_indicators': lambda *args, **kwargs: [],
                    'get_downtime_heatmap': lambda *args, **kwargs: [],
                    'get_lost_production_trends': lambda *args, **kwargs: [],
                    'get_component_usage': lambda *args, **kwargs: [],
                }

            result = {
                'doc_ids': docids,
                'doc_model': 'work.order.report.config',
                'docs': report_configs,
                'report_type': report_type,
                'date_from': date_from,
                'date_to': date_to,
                'workcenter_ids': workcenter_ids,
                'has_data': True,
                'error_message': False,
                'get_workcenter_data': self._get_workcenter_data,
                'get_downtime_summary': self._get_downtime_summary,
                'get_component_efficiency': self._get_component_efficiency,
                'get_byproduct_efficiency': self._get_byproduct_efficiency,
                'get_trend_data': self._get_trend_data,
                'get_kpi_indicators': self._get_kpi_indicators,
                'get_downtime_heatmap': self._get_downtime_heatmap,
                'get_lost_production_trends': self._get_lost_production_trends,
                'get_component_usage': self._get_component_usage,
            }
            _logger.info("Report Values: docs=%s, workcenter_ids=%s", report_configs.mapped('name'), workcenter_ids)
            return result
        except Exception as e:
            _logger.error("Error preparing report values: %s", str(e))
            return {
                'docs': [],
                'report_type': data.get('report_type', 'daily') if data else 'daily',
                'date_from': fields.Date.today(),
                'date_to': fields.Date.today(),
                'workcenter_ids': False,
                'error_message': f'Error generating report: {str(e)}',
                'has_data': False,
            }

    def _get_workcenter_data(self, config, date_from, date_to, product_type='finished', workcenter_ids=False):
        try:
            workcenters = self.env['mrp.workcenter'].search([('id', 'in', workcenter_ids)] if workcenter_ids else [])
            _logger.info("Workcenters for config %s: %s", config.name, workcenters.mapped('name'))
            result = []
            domain = [
                ('report_config_id', '=', config.id),
                ('workcenter_id', 'in', workcenters.ids if workcenter_ids else self.env['mrp.workcenter'].search([]).ids),
                ('date_finished', '>=', date_from),  # Changed from date_start
                ('date_finished', '<=', date_to),    # Changed from date_start
                ('state', 'in', ['done', 'progress', 'pending']),
            ]
            workorders = self.env['mrp.workorder'].search(domain)
            _logger.info("Workorders for процедур config %s: %d, domain=%s", config.name, len(workorders), domain)

            if not workorders:
                return []

            for wc in workcenters or self.env['mrp.workcenter'].search([]):
                wc_orders = workorders.filtered(lambda wo: wo.workcenter_id == wc)
                if not wc_orders:
                    continue

                if product_type == 'finished':
                    total_planned = sum(line.planned_quantity for wo in wc_orders for line in wo.component_line_ids)
                    total_actual = sum(line.actual_quantity for wo in wc_orders for line in wo.component_line_ids)
                    efficiency = sum(wo.component_efficiency for wo in wc_orders) / len(wc_orders) if wc_orders else 0.0
                    lost_output = sum(dt.lost_output_finished for wo in wc_orders for dt in wo.downtime_ids)
                else:
                    total_planned = sum(line.planned_quantity for wo in wc_orders for line in wo.byproduct_line_ids)
                    total_actual = sum(line.actual_quantity for wo in wc_orders for line in wo.byproduct_line_ids)
                    efficiency = sum(wo.byproduct_efficiency for wo in wc_orders) / len(wc_orders) if wc_orders else 0.0
                    lost_output = sum(dt.lost_output_byproduct for wo in wc_orders for dt in wo.downtime_ids)

                total_downtime = sum(wo.total_downtime for wo in wc_orders)

                data = {
                    'workcenter': wc.name,
                    'planned': round(total_planned, 2),
                    'actual': round(total_actual, 2),
                    'efficiency': round(efficiency * 100, 2),
                    'downtime': round(total_downtime, 2),
                    'lost_output': round(lost_output, 2),
                }
                result.append(data)
                _logger.info("Workcenter %s data: %s", wc.name, data)

            return sorted(result, key=lambda x: x['workcenter'])
        except Exception as e:
            _logger.error("Error in workcenter data for config %s: %s", config.name, str(e))
            return []

    def _get_downtime_summary(self, config, date_from, date_to, workcenter_ids=False):
        try:
            domain = [
                ('report_config_id', '=', config.id),
                ('date_start', '>=', date_from),  # Changed from date_planned_start
                ('date_start', '<=', date_to),    # Changed from date_planned_start
            ]
            if workcenter_ids:
                domain.append(('workcenter_id', 'in', workcenter_ids))
            workorders = self.env['mrp.workorder'].search(domain)
            downtime_data = {}

            for wo in workorders:
                for dt in wo.downtime_ids:
                    for product_type, output_field in [('Finished', 'lost_output_finished'), ('Byproduct', 'lost_output_byproduct')]:
                        key = (dt.reason, product_type)
                        downtime_data.setdefault(key, {
                            'count': 0,
                            'duration': 0.0,
                            'workorders': set(),
                            'lost_output': 0.0,
                        })
                        downtime_data[key]['count'] += 1
                        downtime_data[key]['duration'] += dt.duration
                        downtime_data[key]['workorders'].add(wo.id)
                        downtime_data[key]['lost_output'] += getattr(dt, output_field)

            result = [
                {
                    'reason': dict(wo._fields['reason'].selection).get(reason, reason),
                    'product_type': product_type,
                    'count': data['count'],
                    'duration': round(data['duration'], 2),
                    'workorder_count': len(data['workorders']),
                    'lost_output': round(data['lost_output'], 2),
                    'recurrence': data['count'],
                }
                for (reason, product_type), data in downtime_data.items()
            ]

            return sorted(result, key=lambda x: x['recurrence'], reverse=True)
        except Exception as e:
            _logger.error("Error in downtime summary for config %s: %s", config.name, str(e))
            return []

    def _get_component_efficiency(self, config, date_from, date_to, workcenter_ids=False):
        try:
            result = []
            domain = [
                ('report_config_id', '=', config.id),
                ('date_start', '>=', date_from),  # Changed from date_planned_start
                ('date_start', '<=', date_to),    # Changed from date_planned_start
            ]
            if workcenter_ids:
                domain.append(('workcenter_id', 'in', workcenter_ids))
            workorders = self.env['mrp.workorder'].search(domain)

            for component in config.component_ids:
                total_planned = component.planned_qty
                total_actual = sum(line.actual_quantity for wo in workorders for line in wo.component_line_ids if line.component_id.product_id == component.product_id)
                efficiency = (total_actual / total_planned * 100) if total_planned > 0 else 0.0
                result.append({
                    'product': component.product_id.name,
                    'planned': round(total_planned, 2),
                    'actual': round(total_actual, 2),
                    'efficiency': round(efficiency, 2),
                    'uom': component.product_uom_id.name,
                })

            return sorted(result, key=lambda x: x['product'])
        except Exception as e:
            _logger.error("Error in component efficiency for config %s: %s", config.name, str(e))
            return []

    def _get_byproduct_efficiency(self, config, date_from, date_to, workcenter_ids=False):
        try:
            result = []
            domain = [
                ('report_config_id', '=', config.id),
                ('date_start', '>=', date_from),  # Changed from date_planned_start
                ('date_start', '<=', date_to),    # Changed from date_planned_start
            ]
            if workcenter_ids:
                domain.append(('workcenter_id', 'in', workcenter_ids))
            workorders = self.env['mrp.workorder'].search(domain)

            for byproduct in config.byproduct_ids:
                total_planned = byproduct.planned_qty
                total_actual = sum(line.actual_quantity for wo in workorders for line in wo.byproduct_line_ids if line.byproduct_id.product_id == byproduct.product_id)
                efficiency = (total_actual / total_planned * 100) if total_planned > 0 else 0.0
                result.append({
                    'product': byproduct.product_id.name,
                    'planned': round(total_planned, 2),
                    'actual': round(total_actual, 2),
                    'efficiency': round(efficiency, 2),
                    'uom': byproduct.product_uom_id.name,
                })

            return sorted(result, key=lambda x: x['product'])
        except Exception as e:
            _logger.error("Error in byproduct efficiency for config %s: %s", config.name, str(e))
            return []

    def _get_trend_data(self, config, date_from, date_to, workcenter_ids=False):
        try:
            result = []
            delta = timedelta(days=1 if config.report_type == 'daily' else 7 if config.report_type == 'weekly' else 30)
            current_date = date_from

            while current_date <= date_to:
                end_date = min(current_date + delta - timedelta(days=1), date_to)
                for product_type in ['finished', 'byproduct']:
                    wc_data = self._get_workcenter_data(config, current_date, end_date, product_type, workcenter_ids)
                    for wc in wc_data:
                        result.append({
                            'date': current_date,
                            'workcenter': wc['workcenter'],
                            'product_type': 'Finished Product' if product_type == 'finished' else 'By-Product',
                            'efficiency': wc['efficiency'],
                            'downtime': wc['downtime'],
                        })
                for comp in self._get_component_efficiency(config, current_date, end_date, workcenter_ids):
                    result.append({
                        'date': current_date,
                        'workcenter': 'Component: ' + comp['product'],
                        'product_type': 'Finished Product',
                        'efficiency': comp['efficiency'],
                        'downtime': 0.0,
                    })
                for byp in self._get_byproduct_efficiency(config, current_date, end_date, workcenter_ids):
                    result.append({
                        'date': current_date,
                        'workcenter': 'Byproduct: ' + byp['product'],
                        'product_type': 'By-Product',
                        'efficiency': byp['efficiency'],
                        'downtime': 0.0,
                    })
                current_date += delta

            return sorted(result, key=lambda x: (x['date'], x['workcenter']))
        except Exception as e:
            _logger.error("Error in trend data for config %s: %s", config.name, str(e))
            return []

    def _get_kpi_indicators(self, config_id, date_from, date_to, workcenter_ids=False):
        try:
            config = self.env['work.order.report.config'].browse(config_id)
            workcenters = self.env['mrp.workcenter'].search([('id', 'in', workcenter_ids)] if workcenter_ids else [])
            result = []
            domain = [
                ('report_config_id', '=', config.id),
                ('workcenter_id', 'in', workcenters.ids if workcenters else self.env['mrp.workcenter'].search([]).ids),
                ('date_start', '>=', date_from),  # Changed from date
                ('date_start', '<=', date_to),    3 # Changed from date
            ]
            workorders = self.env['mrp.workorder'].search(domain)

            for wc in workcenters or self.env['mrp.workcenter'].search([]):
                wc_orders = workorders.filtered(lambda w: w.workcenter_id == wc)
                if not wc_orders:
                    continue

                for product_type in ['finished', 'byproduct']:
                    avg_efficiency = sum(
                        w.component_efficiency if product_type == 'finished' else w.byproduct_efficiency
                        for w in wc_orders
                    ) / len(wc_orders) if wc_orders else 0.0
                    total_downtime = sum(w.total_downtime for w in wc_orders)
                    total_lost = sum(
                        dt.lost_output_finished if product_type == 'finished' else dt.lost_output_byproduct
                        for w in wc_orders for dt in w.downtime_ids
                    )

                    result.append({
                        'workcenter': wc.name,
                        'product_type': 'Finished Product' if product_type == 'finished' else 'By-Product',
                        'avg_efficiency': round(avg_efficiency * 100, 2),
                        'total_downtime': round(total_downtime, 2),
                        'total_lost_output': round(total_lost, 2),
                    })

            return sorted(result, key=lambda x: x['workcenter'])
        except Exception as e:
            _logger.error("Error in KPI indicators for config %s: %s", config.name, str(e))
            return []

    def _get_downtime_heatmap(self, config_id, date_from, date_to, workcenter_ids=False):
        try:
            config = self.env['work.order.report.config'].browse(config_id)
            domain = [
                ('report_config_id', '=', config.id),
                ('date_start', '>=', date_from),
                ('date_start', '<=', date_to),
            ]
            if workcenter_ids:
                domain.append(('workcenter_id', 'in', workcenter_ids))
            workorders = self.env['mrp.workorder'].search(domain)
            result = []
            dates = sorted(set(wo.date_start.date() for wo in workorders if wo.date_start))
            workcenters = self.env['mrp.workcenter'].search([('id', 'in', workcenter_ids)] if workcenter_ids else [])

            for date in dates:
                date_data = {'date': date, 'workcenters': []}
                for wc in workcenters or self.env['mrp.workcenter'].search([]):
                    wc_orders = [w for w in workorders if w.workcenter_id == wc and w.date_start and w.date_start.date() == date]
                    downtime = sum(w.total_downtime for w in wc_orders)
                    if downtime > 0:
                        lost_finished = sum(
                            dt.lost_output_finished
                            for w in wc_orders
                            for dt in w.downtime_ids
                        )
                        lost_byproduct = sum(
                            dt.lost_output_byproduct
                            for w in wc_orders
                            for dt in w.downtime_ids
                        )
                        date_data['workcenters'].append({
                            'name': wc.name,
                            'downtime': round(downtime, 2),
                            'count': sum(len(w.downtime_ids) for w in wc_orders),
                            'lost_finished': round(lost_finished, 2),
                            'lost_byproduct': round(lost_byproduct, 2),
                        })
                if date_data['workcenters']:
                    result.append(date_data)
            return result
        except Exception as ex:
            _logger.error("Error in downtime heatmap for config %s: %s", config.name, str(ex))
            return []

    def _get_lost_production_trends(self, config, date_from, date_to, workcenter_ids=False):
        try:
            result = []
            domain = [
                ('report_config_id', '=', config.id),
                ('date_start', '>=', date_from),
                ('date_start', '<=', date_to),
            ]
            if workcenter_ids:
                domain.append(('workcenter_id', 'in', workcenter_ids))
            workorders = self.env['mrp.workorder'].search(domain)

            lost_finished = sum(
                dt.lost_output_finished
                for wo in workorders
                for dt in wo.downtime_ids
            )
            lost_byproduct = sum(
                dt.lost_output_byproduct
                for wo in workorders
                for dt in wo.downtime_ids
            )
            result.append({
                'product_type': 'Finished Product',
                'lost_output': round(lost_finished, 2),
            })
            result.append({
                'product_type': 'By-Product',
                'lost_output': round(lost_byproduct, 2),
            })
            return result
        except Exception as e:
            _logger.error("Error in lost production trends for config %s: %s", config.name, str(e))
            return []

    def _get_component_usage(self, config, date_from, date_to, workcenter_ids=False):
        try:
            result = []
            domain = [
                ('report_config_id', '=', config.id),
                ('date_start', '>=', date_from),
                ('date_start', '<=', date_to),
            ]
            if workcenter_ids:
                domain.append(('workcenter_id', 'in', workcenter_ids))
            workorders = self.env['mrp.workorder'].search(domain)

            # Finished Product Components
            for component in config.component_ids:
                planned_qty = component.planned_qty
                actual_qty = sum(
                    line.actual_quantity
                    for wo in workorders
                    for line in wo.component_line_ids
                    if line.component_id.product_id == component.product_id
                )
                result.append({
                    'product': component.product_id.name,
                    'type': 'component',
                    'planned_qty': round(planned_qty, 2),
                    'actual_qty': round(actual_qty, 2),
                    'uom': component.product_uom_id.name,
                })

            # By-Products
            for byproduct in config.byproduct_ids:
                planned_qty = byproduct.planned_qty
                actual_qty = sum(
                    line.actual_quantity
                    for wo in workorders
                    for line in wo.byproduct_line_ids
                    if line.byproduct_id.product_id == byproduct.product_id
                )
                result.append({
                    'product': byproduct.product_id.name,
                    'type': 'byproduct',
                    'planned_qty': round(planned_qty, 2),
                    'actual_qty': round(actual_qty, 2),
                    'uom': byproduct.product_uom_id.name,
                })

            return sorted(result, key=lambda x: x['product'])
        except Exception as ex:
            _logger.error("Error in component usage for config %s: %s", config.name, str(ex))
            return []
    def generate_xlsx_report(self, workbook, data, report_configs):
        try:
            report_type = data.get('report_type', 'daily')
            date_from = fields.Date.from_string(data.get('date_from'))
            date_to = fields.Date.from_string(data.get('date_to'))
            workcenter_ids = data.get('workcenter_ids', False)
            bold = workbook.add_format({'bold': True})

            if not report_configs:
                return

            for config in report_configs:
                sheet = workbook.add_worksheet(config.name[:31])  # Excel sheet name max length is 31
                row = 0

                # Report Header
                sheet.write(row, 0, f'Efficiency Report ({report_type.capitalize()})', bold)
                row += 1
                sheet.write(row, 0, f'Config: {config.name}')
                row += 1
                sheet.write(row, 0, f'Period: {date_from} to {date_to}')
                row += 1
                if workcenter_ids:
                    workcenters = self.env['mrp.workcenter'].browse(workcenter_ids)
                    sheet.write(row, 0, f'Workcenters: {", ".join(workcenters.mapped("name"))}')
                    row += 1
                row += 1

                # Report Summary
                sheet.write(row, 0, 'Report Summary', bold)
                row += 1
                headers = ['Metric', 'Finished Product', 'By-Product']
                for col, header in enumerate(headers):
                    sheet.write(row, col, header, bold)
                row += 1

                wc_data_finished = self._get_workcenter_data(config, date_from, date_to, 'finished', workcenter_ids)
                wc_data_byproduct = self._get_workcenter_data(config, date_from, date_to, 'byproduct', workcenter_ids)

                sheet.write_row(row, 0, [
                    'Average Efficiency (%)',
                    round(sum(wc['efficiency'] for wc in wc_data_finished) / len(wc_data_finished), 2) if wc_data_finished else 'N/A',
                    round(sum(wc['efficiency'] for wc in wc_data_byproduct) / len(wc_data_byproduct), 2) if wc_data_byproduct else 'N/A'
                ])
                row += 1
                sheet.write_row(row, 0, [
                    'Total Downtime (Hours)',
                    round(sum(wc['downtime'] for wc in wc_data_finished), 2) if wc_data_finished else 'N/A',
                    round(sum(wc['downtime'] for wc in wc_data_byproduct), 2) if wc_data_byproduct else 'N/A'
                ])
                row += 1
                sheet.write_row(row, 0, [
                    'Total Lost Output',
                    round(sum(wc['lost_output'] for wc in wc_data_finished), 2) if wc_data_finished else 'N/A',
                    round(sum(wc['lost_output'] for wc in wc_data_byproduct), 2) if wc_data_byproduct else 'N/A'
                ])
                row += 2

                # Workcenter Data
                for product_type in ['Finished Product', 'By-Product']:
                    sheet.write(row, 0, f'{product_type} Workcenter Data', bold)
                    row += 1
                    headers = ['Workcenter', 'Planned', 'Actual', 'Efficiency (%)', 'Downtime (Hours)', 'Lost Output']
                    for col, header in enumerate(headers):
                        sheet.write(row, col, header, bold)
                    row += 1
                    wc_data = self._get_workcenter_data(
                        config, date_from, date_to,
                        'finished' if product_type == 'Finished Product' else 'byproduct',
                        workcenter_ids
                    )
                    for wc in wc_data:
                        sheet.write_row(row, 0, [
                            wc['workcenter'], wc['planned'], wc['actual'],
                            wc['efficiency'], wc['downtime'], wc['lost_output']
                        ])
                        row += 1
                    row += 1

                # Component and Byproduct Efficiency
                sheet.write(row, 0, 'Component and Byproduct Efficiency', bold)
                row += 1
                headers = ['Product', 'Type', 'Planned', 'Actual', 'Efficiency (%)', 'UoM']
                for col, header in enumerate(headers):
                    sheet.write(row, col, header, bold)
                row += 1
                for comp in self._get_component_efficiency(config, date_from, date_to, workcenter_ids):
                    sheet.write_row(row, 0, [
                        comp['product'], 'Finished Product', comp['planned'],
                        comp['actual'], comp['efficiency'], comp['uom']
                    ])
                    row += 1
                for byp in self._get_byproduct_efficiency(config, date_from, date_to, workcenter_ids):
                    sheet.write_row(row, 0, [
                        byp['product'], 'By-Product', byp['planned'],
                        byp['actual'], byp['efficiency'], byp['uom']
                    ])
                    row += 1
                row += 1

                # Downtime Summary
                sheet.write(row, 0, 'Downtime Summary', bold)
                row += 1
                headers = ['Reason', 'Product Type', 'Count', 'Duration (Hours)', 'Workorders Affected', 'Lost Output', 'Recurrence']
                for col, header in enumerate(headers):
                    sheet.write(row, col, header, bold)
                row += 1
                for dt in self._get_downtime_summary(config, date_from, date_to, workcenter_ids):
                    sheet.write_row(row, 0, [
                        dt['reason'], dt['product_type'], dt['count'],
                        dt['duration'], dt['workorder_count'], dt['lost_output'], dt['recurrence']
                    ])
                    row += 1
                row += 1

                # Lost Production Due to Downtime
                sheet.write(row, 0, 'Lost Production Due to Downtime', bold)
                row += 1
                headers = ['Product Type', 'Lost Output (Units)']
                for col, header in enumerate(headers):
                    sheet.write(row, col, header, bold)
                row += 1
                for trend in self._get_lost_production_trends(config, date_from, date_to, workcenter_ids):
                    sheet.write_row(row, 0, [
                        trend['product_type'], trend['lost_output']
                    ])
                    row += 1
                row += 1

                # Trend Analysis (for weekly/monthly)
                if report_type in ['weekly', 'monthly']:
                    sheet.write(row, 0, 'Trend Analysis', bold)
                    row += 1
                    headers = ['Date', 'Workcenter', 'Product Type', 'Efficiency (%)', 'Downtime (Hours)']
                    for col, header in enumerate(headers):
                        sheet.write(row, col, header, bold)
                    row += 1
                    for trend in self._get_trend_data(config, date_from, date_to, workcenter_ids):
                        sheet.write_row(row, 0, [
                            trend['date'], trend['workcenter'], trend['product_type'],
                            trend['efficiency'], trend['downtime']
                        ])
                        row += 1

        except Exception as e:
            _logger.error("Error generating XLSX report: %s", str(e))
            raise