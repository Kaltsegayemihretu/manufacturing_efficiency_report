from odoo import models, fields, api
from odoo.exceptions import ValidationError, UserError
from odoo.tools.translate import _

import logging

_logger = logging.getLogger(__name__)

class WorkOrderComponentLine(models.Model):
    _name = 'work.order.component.line'
    _description = 'Work Order Component Line'

    workorder_id = fields.Many2one('mrp.workorder', string='Work Order', required=True, ondelete='cascade')
    component_id = fields.Many2one('work.order.report.component', string='Component', required=True, ondelete='cascade')
    description = fields.Char(string='Description', compute='_compute_description', store=True)
    planned_quantity = fields.Float(string='Planned Quantity', required=True)
    actual_quantity = fields.Float(string='Actual Quantity', default=0.0)
    uom_id = fields.Many2one('uom.uom', string='Unit of Measure', compute='_compute_uom', store=True)
    efficiency = fields.Float(string='Efficiency (%)', compute='_compute_efficiency', store=True)

    @api.depends('planned_quantity', 'actual_quantity')
    def _compute_efficiency(self):
        for line in self:
            line.efficiency = (line.actual_quantity / line.planned_quantity)  if line.planned_quantity > 0 else 0.0

    @api.depends('component_id')
    def _compute_description(self):
        for line in self:
            line.description = line.component_id.product_id.name if line.component_id else ''

    @api.depends('component_id')
    def _compute_uom(self):
        for line in self:
            line.uom_id = line.component_id.product_uom_id if line.component_id else False

class WorkOrderByproductLine(models.Model):
    _name = 'work.order.byproduct.line'
    _description = 'Work Order Byproduct Line'

    workorder_id = fields.Many2one('mrp.workorder', string='Work Order', required=True, ondelete='cascade')
    byproduct_id = fields.Many2one('work.order.report.byproduct', string='Byproduct', required=True, ondelete='cascade')
    description = fields.Char(string='Description', compute='_compute_description', store=True)
    planned_quantity = fields.Float(string='Planned Quantity', required=True)
    actual_quantity = fields.Float(string='Actual Quantity', default=0.0)
    uom_id = fields.Many2one('uom.uom', string='Unit of Measure', compute='_compute_uom', store=True)
    efficiency = fields.Float(string='Efficiency (%)', compute='_compute_efficiency', store=True)

    @api.depends('planned_quantity', 'actual_quantity')
    def _compute_efficiency(self):
        for line in self:
            line.efficiency = (line.actual_quantity / line.planned_quantity)  if line.planned_quantity > 0 else 0.0

    @api.depends('byproduct_id')
    def _compute_description(self):
        for line in self:
            line.description = line.byproduct_id.product_id.name if line.byproduct_id else ''

    @api.depends('byproduct_id')
    def _compute_uom(self):
        for line in self:
            line.uom_id = line.byproduct_id.product_uom_id if line.byproduct_id else False

class WorkOrderPlanLine(models.Model):
    _name = 'work.order.plan.line'
    _description = 'Work Order Plan Line'

    workorder_id = fields.Many2one('mrp.workorder', string='Work Order', required=True, ondelete='cascade')
    section_type = fields.Selection([
        ('loom', 'Loom'),
        ('cutting', 'Cutting'),
        ('stitching', 'Stitching'),
        ('printing', 'Printing'),
        ('packing', 'Packing'),
    ], string='Section Type', required=True)
    description_id = fields.Many2one(
        'plan.description.config',
        string='Description',
        required=True,
        domain="[('workcenter_type', '=', section_type), ('active', '=', True)]"
    )
    description = fields.Char(string='Description', compute='_compute_description', store=True)
    planned_quantity = fields.Float(string='Planned Quantity', required=True)
    actual_quantity = fields.Float(string='Actual Quantity', default=0.0)
    uom_id = fields.Many2one('uom.uom', string='Unit of Measure', compute='_compute_uom', store=True)
    efficiency = fields.Float(string='Efficiency (%)', compute='_compute_efficiency', store=True)

    @api.depends('planned_quantity', 'actual_quantity')
    def _compute_efficiency(self):
        for line in self:
            line.efficiency = (line.actual_quantity / line.planned_quantity)  if line.planned_quantity > 0 else 0.0

    @api.depends('description_id')
    def _compute_description(self):
        for line in self:
            line.description = line.description_id.description if line.description_id else ''

    @api.depends('description_id')
    def _compute_uom(self):
        for line in self:
            line.uom_id = line.description_id.uom_id if line.description_id.uom_id else False

class MrpWorkorder(models.Model):
    _inherit = 'mrp.workorder'

    report_config_id = fields.Many2one(
        'work.order.report.config',
        string='Report Configuration',
        related='production_id.report_config_id',
        store=True
    )
    downtime_ids = fields.One2many('workorder.downtime', 'workorder_id', string='Downtime')
    component_line_ids = fields.One2many('work.order.component.line', 'workorder_id', string='Component Lines')
    byproduct_line_ids = fields.One2many('work.order.byproduct.line', 'workorder_id', string='Byproduct Lines')
    plan_line_ids = fields.One2many('work.order.plan.line', 'workorder_id', string='Plan Lines')
    visible_tab = fields.Char(compute='_compute_visible_tab')
    component_efficiency = fields.Float(
        string='Component Efficiency (%)',
        compute='_compute_component_efficiency',
        store=True
    )
    byproduct_efficiency = fields.Float(
        string='Byproduct Efficiency (%)',
        compute='_compute_byproduct_efficiency',
        store=True
    )
    loom_efficiency = fields.Float(
        string='Loom Efficiency (%)',
        compute='_compute_plan_efficiency',
        store=True
    )
    cutting_efficiency = fields.Float(
        string='Cutting Efficiency (%)',
        compute='_compute_plan_efficiency',
        store=True
    )
    stitching_efficiency = fields.Float(
        string='Stitching Efficiency (%)',
        compute='_compute_plan_efficiency',
        store=True
    )
    printing_efficiency = fields.Float(
        string='Printing Efficiency (%)',
        compute='_compute_plan_efficiency',
        store=True
    )
    packing_efficiency = fields.Float(
        string='Packing Efficiency (%)',
        compute='_compute_plan_efficiency',
        store=True
    )
    downtime_efficiency_impact = fields.Float(
        string='Downtime Efficiency Impact (%)',
        compute='_compute_downtime_efficiency_impact',
        store=True,
        help="Percentage reduction in efficiency due to downtime"
    )
    overall_efficiency = fields.Float(
        string='Overall Efficiency (%)',
        compute='_compute_overall_efficiency',
        store=True,
        help="Overall efficiency as the average of all efficiencies, adjusted by downtime impact"
    )
    downtime_reason = fields.Selection([
        ('mechanical', 'Mechanical'),
        ('electrical', 'Electrical'),
        ('power_interruption', 'Power Interruption'),
        ('input_shortage', 'Input Shortage'),
        ('spare_part_shortage', 'Spare Part Shortage'),
        ('manpower_shortage', 'Manpower Shortage'),
        ('other', 'Other'),
    ], string='Downtime Reason')
    downtime_reason_other = fields.Char(string='Other Reason')
    downtime_duration = fields.Float(string='Downtime Duration (Hours)')
    total_downtime = fields.Float(
        string='Total Downtime (Hours)',
        compute='_compute_downtime_metrics',
        store=True
    )
    total_lost_output = fields.Float(
        string='Total Lost Output (Units)',
        compute='_compute_downtime_metrics',
        store=True,
        help="Total production units lost due to downtime"
    )

    @api.depends('workcenter_id')
    def _compute_visible_tab(self):
        for workorder in self:
            workorder.visible_tab = workorder.workcenter_id.name.lower() if workorder.workcenter_id else ''

    @api.depends('component_line_ids.efficiency')
    def _compute_component_efficiency(self):
        for workorder in self:
            efficiencies = [line.efficiency for line in workorder.component_line_ids if line.efficiency > 0]
            workorder.component_efficiency = sum(efficiencies) / len(efficiencies) if efficiencies else 0.0

    @api.depends('byproduct_line_ids.efficiency')
    def _compute_byproduct_efficiency(self):
        for workorder in self:
            efficiencies = [line.efficiency for line in workorder.byproduct_line_ids if line.efficiency > 0]
            workorder.byproduct_efficiency = sum(efficiencies) / len(efficiencies) if efficiencies else 0.0

    @api.depends('plan_line_ids.efficiency', 'plan_line_ids.section_type')
    def _compute_plan_efficiency(self):
        for workorder in self:
            workcenter_name = workorder.workcenter_id.name.lower() if workorder.workcenter_id else ''
            efficiencies = {
                'loom': [],
                'cutting': [],
                'stitching': [],
                'printing': [],
                'packing': []
            }
            for line in workorder.plan_line_ids:
                if line.efficiency > 0 and line.section_type in efficiencies:
                    efficiencies[line.section_type].append(line.efficiency)
            workorder.loom_efficiency = sum(efficiencies['loom']) / len(efficiencies['loom']) if efficiencies['loom'] else 0.0
            workorder.cutting_efficiency = sum(efficiencies['cutting']) / len(efficiencies['cutting']) if efficiencies['cutting'] else 0.0
            workorder.stitching_efficiency = sum(efficiencies['stitching']) / len(efficiencies['stitching']) if efficiencies['stitching'] else 0.0
            workorder.printing_efficiency = sum(efficiencies['printing']) / len(efficiencies['printing']) if efficiencies['printing'] else 0.0
            workorder.packing_efficiency = sum(efficiencies['packing']) / len(efficiencies['packing']) if efficiencies['packing'] else 0.0

    @api.depends('downtime_ids.duration', 'downtime_ids.lost_output_finished', 'downtime_ids.lost_output_byproduct', 'downtime_ids.lost_output_plan')
    def _compute_downtime_metrics(self):
        for workorder in self:
            workorder.total_downtime = sum(dt.duration for dt in workorder.downtime_ids)
            workorder.total_lost_output = sum(
                (dt.lost_output_finished or 0.0) +
                (dt.lost_output_byproduct or 0.0) +
                (dt.lost_output_plan or 0.0)
                for dt in workorder.downtime_ids
            )

    @api.depends('total_downtime', 'total_lost_output', 'component_line_ids.planned_quantity', 'byproduct_line_ids.planned_quantity', 'plan_line_ids.planned_quantity')
    def _compute_downtime_efficiency_impact(self):
        for workorder in self:
            if not workorder.workcenter_id or not workorder.report_config_id:
                workorder.downtime_efficiency_impact = 0.0
                continue
            total_planned_output = (
                sum(line.planned_quantity for line in workorder.component_line_ids) +
                sum(line.planned_quantity for line in workorder.byproduct_line_ids) +
                sum(line.planned_quantity for line in workorder.plan_line_ids)
            )
            workorder.downtime_efficiency_impact = (workorder.total_lost_output / total_planned_output ) if total_planned_output > 0 else 0.0

    # @api.depends('component_efficiency', 'byproduct_efficiency', 'loom_efficiency', 'cutting_efficiency', 'stitching_efficiency', 'printing_efficiency', 'packing_efficiency', 'downtime_efficiency_impact')
    # def _compute_overall_efficiency(self):
    #     for workorder in self:
    #         if not workorder.workcenter_id or not workorder.report_config_id:
    #             workorder.overall_efficiency = 0.0
    #             continue
            
    #         # Collect all efficiency values that are greater than 0
    #         efficiencies = [
    #             workorder.component_efficiency,
    #             workorder.byproduct_efficiency,
    #             workorder.loom_efficiency,
    #             workorder.cutting_efficiency,
    #             workorder.stitching_efficiency,
    #             workorder.printing_efficiency,
    #             workorder.packing_efficiency
    #         ]
    #         valid_efficiencies = [eff for eff in efficiencies if eff > 0]
            
    #         # Calculate simple average of non-zero efficiencies
    #         overall_eff = sum(valid_efficiencies) / len(valid_efficiencies) if valid_efficiencies else 0.0
            
    #         # Apply downtime efficiency impact as a reduction (e.g., 10% impact reduces efficiency by 10%)
    #         downtime_impact = workorder.downtime_efficiency_impact / 100  # Convert to decimal (e.g., 10% = 0.10)
    #         workorder.overall_efficiency = max(0.0, overall_eff * (1 - downtime_impact))
    
    
    @api.depends('component_efficiency', 'byproduct_efficiency', 'loom_efficiency', 'cutting_efficiency', 'stitching_efficiency', 'printing_efficiency', 'packing_efficiency', 'downtime_efficiency_impact')
    def _compute_overall_efficiency(self):
        for workorder in self:
            if not workorder.workcenter_id or not workorder.report_config_id:
                workorder.overall_efficiency = 0.0
                continue
            
            # Collect all efficiency values that are greater than 0
            efficiencies = [
                workorder.component_efficiency,
                workorder.byproduct_efficiency,
                workorder.loom_efficiency,
                workorder.cutting_efficiency,
                workorder.stitching_efficiency,
                workorder.printing_efficiency,
                workorder.packing_efficiency
            ]
            valid_efficiencies = [eff for eff in efficiencies if eff > 0]
            
            # Calculate average of non-zero efficiencies
            overall_eff = sum(valid_efficiencies) / len(valid_efficiencies) if valid_efficiencies else 0.0
            
            # Subtract downtime efficiency impact
            overall_eff -= workorder.downtime_efficiency_impact
            
            # Ensure result is not negative
            workorder.overall_efficiency = max(0.0, overall_eff)

    def action_log_downtime(self):
        self.ensure_one()
        if not self.downtime_reason or not self.downtime_duration:
            raise UserError(_('Please specify a downtime reason and duration.'))
        if not self.operation_id or self.duration_expected <= 0:
            raise UserError(_('No valid time cycle configured for this workcenter operation.'))
        
        # Calculate production rate (units per hour) based on workcenter and operation
        production_rate = 60.0 / self.duration_expected
        workcenter_name = self.workcenter_id.name.lower() if self.workcenter_id else ''
        
        # Initialize lost output
        lost_output_finished = 0.0
        lost_output_byproduct = 0.0
        lost_output_plan = 0.0
        
        # Calculate total planned quantities
        total_component_qty = sum(line.planned_quantity for line in self.component_line_ids)
        total_byproduct_qty = sum(line.planned_quantity for line in self.byproduct_line_ids)
        total_plan_qty = sum(line.planned_quantity for line in self.plan_line_ids.filtered(lambda pl: pl.section_type == workcenter_name))
        
        # Distribute downtime loss based on planned quantities
        total_planned = total_component_qty + total_byproduct_qty + total_plan_qty
        if total_planned > 0:
            # Apportion production rate based on planned quantities
            if total_component_qty > 0:
                component_rate = production_rate * (total_component_qty / total_planned)
                lost_output_finished = component_rate * self.downtime_duration
            if total_byproduct_qty > 0:
                byproduct_rate = production_rate * (total_byproduct_qty / total_planned)
                lost_output_byproduct = byproduct_rate * self.downtime_duration
            if total_plan_qty > 0:
                plan_rate = production_rate * (total_plan_qty / total_planned)
                lost_output_plan = plan_rate * self.downtime_duration
        
        # Create downtime record
        self.env['workorder.downtime'].create({
            'workorder_id': self.id,
            'reason': self.downtime_reason,
            'duration': self.downtime_duration,
            'lost_output_finished': lost_output_finished,
            'lost_output_byproduct': lost_output_byproduct,
            'lost_output_plan': lost_output_plan,
            'reason_other': self.downtime_reason_other if self.downtime_reason == 'other' else False,
            'start_time': fields.Datetime.now(),
        })
        
        # Reset downtime fields
        self.write({
            'downtime_reason': False,
            'downtime_reason_other': False,
            'downtime_duration': 0.0,
        })
    def _populate_actual_lines(self):
        for workorder in self:
            if not workorder.report_config_id or not workorder.workcenter_id:
                _logger.warning(f"No report config or workcenter for workorder ID {workorder.id}")
                continue

            workcenter_name = workorder.workcenter_id.name.lower()
            component_lines = []
            byproduct_lines = []
            plan_lines = []

            # Pre-fetch BOM and operations
            bom = workorder.report_config_id.bom_id
            operations = bom.operation_ids.filtered(
                lambda op: op.workcenter_id.name.lower() == workcenter_name
            )
            operation_ids = operations.ids

            # Pre-fetch existing lines
            existing_component_ids = workorder.component_line_ids.mapped('component_id').ids
            existing_byproduct_ids = workorder.byproduct_line_ids.mapped('byproduct_id').ids
            existing_plan_descriptions = workorder.plan_line_ids.filtered(
                lambda l: l.section_type == workcenter_name
            ).mapped('description_id').ids

            # Populate component lines - always use planned_qty from report config
            for bom_line in bom.bom_line_ids.filtered(lambda bl: bl.operation_id.id in operation_ids):
                component = workorder.report_config_id.component_ids.filtered(
                    lambda c: c.product_id == bom_line.product_id
                )
                if component and component.id not in existing_component_ids:
                    component_lines.append((0, 0, {
                        'component_id': component.id,
                        'planned_quantity': component.planned_qty,  # Directly use report config quantity
                        'actual_quantity': 0.0,
                        'uom_id': component.product_uom_id.id,
                    }))

            # Populate byproduct lines - always use planned_qty from report config
            for byproduct_line in bom.byproduct_ids.filtered(lambda bp: bp.operation_id.id in operation_ids):
                byproduct = workorder.report_config_id.byproduct_ids.filtered(
                    lambda b: b.product_id == byproduct_line.product_id
                )
                if byproduct and byproduct.id not in existing_byproduct_ids:
                    byproduct_lines.append((0, 0, {
                        'byproduct_id': byproduct.id,
                        'planned_quantity': byproduct.planned_qty,  # Directly use report config quantity
                        'actual_quantity': 0.0,
                        'uom_id': byproduct.product_uom_id.id,
                    }))

            # Populate plan description lines (unchanged)
            if workcenter_name in ['loom', 'cutting', 'stitching', 'printing', 'packing']:
                plan_field = f"{workcenter_name}_plan_ids"
                plans = workorder.report_config_id[plan_field]
                for plan in plans:
                    if plan.description_id.id not in existing_plan_descriptions:
                        plan_lines.append((0, 0, {
                            'section_type': workcenter_name,
                            'description_id': plan.description_id.id,
                            'planned_quantity': plan.planned_quantity,
                            'actual_quantity': 0.0,
                            'uom_id': plan.description_id.uom_id.id if plan.description_id.uom_id else False,
                        }))

            # Assign lines in bulk
            if component_lines:
                workorder.component_line_ids = component_lines
            if byproduct_lines:
                workorder.byproduct_line_ids = byproduct_lines
            if plan_lines:
                workorder.plan_line_ids = plan_lines
            if component_lines or byproduct_lines or plan_lines:
                _logger.info(f"Populated {len(component_lines)} component, {len(byproduct_lines)} byproduct, {len(plan_lines)} plan lines for workorder ID {workorder.id}")
    @api.model_create_multi
    def create(self, vals_list):
        records = super().create(vals_list)
        for record in records:
            record._populate_actual_lines()
        return records

class WorkorderDowntime(models.Model):
    _name = 'workorder.downtime'
    _description = 'Workorder Downtime'

    workorder_id = fields.Many2one('mrp.workorder', string='Work Order', required=True, ondelete='cascade')
    reason = fields.Selection([
        ('mechanical', 'Mechanical'),
        ('electrical', 'Electrical'),
        ('power_interruption', 'Power Interruption'),
        ('input_shortage', 'Input Shortage'),
        ('spare_part_shortage', 'Spare Part Shortage'),
        ('manpower_shortage', 'Manpower Shortage'),
        ('other', 'Other'),
    ], string='Downtime Reason', required=True)
    reason_other = fields.Char(string='Other Reason')
    duration = fields.Float('Duration (Hours)', required=True)
    lost_output_finished = fields.Float('Lost Output Finished (Units)', default=0.0, help="Production units lost for Finished Product due to downtime")
    lost_output_byproduct = fields.Float('Lost Output Byproduct (Units)', default=0.0, help="Production units lost for By-Product due to downtime")
    lost_output_plan = fields.Float('Lost Output Plan (Units)', default=0.0, help="Production units lost for Plan Lines due to downtime")
    start_time = fields.Datetime('Start Time', required=True)
    end_time = fields.Datetime('End Time')
    notes = fields.Text('Notes')

class MrpProduction(models.Model):
    _inherit = 'mrp.production'

    report_config_id = fields.Many2one(
        'work.order.report.config',
        string='Report Configuration',
        compute='_compute_report_config_id',
        store=True
    )
    # def action_confirm(self):
    #     res = super(MrpProduction, self).action_confirm()
    #     for production in self:
    #         if production.report_config_id:
    #             for component in production.report_config_id.component_ids:
    #                 stock_move = self.env['stock.move'].search([
    #                     ('product_id', '=', component.product_id.id),
    #                     ('raw_material_production_id', '=', production.id),
    #                 ], limit=1)
    #                 if stock_move:
    #                     # Update the move quantity with actual quantity from work order
    #                     workorder = production.workorder_ids[:1]
    #                     component_line = workorder.component_line_ids.filtered(
    #                         lambda line: line.component_id.product_id == component.product_id
    #                     )[:1]
    #                     if component_line:
    #                         stock_move.write({
    #                             'product_uom_qty': component_line.actual_quantity,
    #                             'quantity': component_line.actual_quantity,
    #                         })
    #     return res

    @api.depends('date_finished')
    def _compute_report_config_id(self):
        for production in self:
            if not production.date_finished:
                production.report_config_id = False
                continue
            config = self.env['work.order.report.config'].search([
                ('start_date', '<=', production.date_finished),
                ('end_date', '>=', production.date_finished),
                ('state', '=', 'confirmed')
            ], limit=1)
            production.report_config_id = config

    def action_confirm(self):
        res = super(MrpProduction, self).action_confirm()
        for production in self:
            if production.report_config_id:
                for component in production.report_config_id.component_ids:
                    stock_move = self.env['stock.move'].search([
                        ('product_id', '=', component.product_id.id),
                        ('raw_material_production_id', '=', production.id),
                    ], limit=1)
                    if stock_move:
                        component.write({
                            'planned_qty': stock_move.product_uom_qty,
                        })
                for byproduct in production.report_config_id.byproduct_ids:
                    stock_move = self.env['stock.move'].search([
                        ('product_id', '=', byproduct.product_id.id),
                        ('production_id', '=', production.id),
                    ], limit=1)
                    if stock_move:
                        byproduct.write({
                            'planned_qty': stock_move.product_uom_qty,
                        })
        return res


# class StockMove(models.Model):
#     _inherit = 'stock.move'

#     efficiency_stock = fields.Float(compute="_compute_efficiency", store=True, string="Efficiency (%)")
#     planned_qty_from_config = fields.Float("Planned Quantity", compute="_compute_planned_qty_from_config", store=True)
#     quantity = fields.Float("Quantity", compute="_compute_quantity", store=True, readonly=False)

#     @api.depends('raw_material_production_id.workorder_ids.component_line_ids.actual_quantity',
#                  'production_id.workorder_ids.byproduct_line_ids.actual_quantity',
#                  'product_id', 'raw_material_production_id.report_config_id', 'production_id.report_config_id')
#     def _compute_quantity(self):
#         for move in self:
#             report_config = move.raw_material_production_id.report_config_id or move.production_id.report_config_id
#             if not report_config:
#                 move.quantity = 0.0
#                 continue
#             if move.raw_material_production_id:
#                 # Find the component line for the product
#                 workorders = move.raw_material_production_id.workorder_ids
#                 component_line = workorders.mapped('component_line_ids').filtered(
#                     lambda line: line.component_id.product_id == move.product_id
#                 )[:1]  # Take the first matching line
#                 move.quantity = component_line.actual_quantity if component_line else 0.0
#             elif move.production_id:
#                 # Find the byproduct line for the product
#                 workorders = move.production_id.workorder_ids
#                 byproduct_line = workorders.mapped('byproduct_line_ids').filtered(
#                     lambda line: line.byproduct_id.product_id == move.product_id
#                 )[:1]  # Take the first matching line
#                 move.quantity = byproduct_line.actual_quantity if byproduct_line else 0.0
#             else:
#                 move.quantity = 0.0

#     @api.depends('planned_qty_from_config', 'quantity')
#     def _compute_efficiency(self):
#         for move in self:
#             if move.planned_qty_from_config > 0:
#                 move.efficiency_stock = (move.quantity / move.planned_qty_from_config) * 100
#             else:
#                 move.efficiency_stock = 0.0

#     @api.depends('raw_material_production_id.report_config_id', 'production_id.report_config_id', 'product_id')
#     def _compute_planned_qty_from_config(self):
#         for move in self:
#             report_config = move.raw_material_production_id.report_config_id or move.production_id.report_config_id
#             if not report_config:
#                 move.planned_qty_from_config = 0.0
#                 continue
#             if move.raw_material_production_id:
#                 component = report_config.component_ids.filtered(lambda c: c.product_id == move.product_id)
#                 move.planned_qty_from_config = component.planned_qty if component else 0.0
#             elif move.production_id:
#                 byproduct = report_config.byproduct_ids.filtered(lambda b: b.product_id == move.product_id)
#                 move.planned_qty_from_config = byproduct.planned_qty if byproduct else 0.0
#             else:
#                 move.planned_qty_from_config = 0.0

#     def _action_assign(self, force_qty=False):
#             """ Override to update the move quantity with actual quantity before assignment """
#             for move in self.filtered(lambda m: m.raw_material_production_id):
#                 # Update move quantity with actual quantity from work order
#                 workorders = move.raw_material_production_id.workorder_ids
#                 component_line = workorders.mapped('component_line_ids').filtered(
#                     lambda line: line.component_id.product_id == move.product_id
#                 )[:1]
#                 if component_line:
#                     move.product_uom_qty = component_line.actual_quantity
#             return super(StockMove, self)._action_assign(force_qty=force_qty)


class StockMove(models.Model):
    _inherit = 'stock.move'

    efficiency_stock = fields.Float(compute="_compute_efficiency", store=True, string="Efficiency (%)")
    planned_qty_from_config = fields.Float("Planned Quantity", compute="_compute_planned_qty_from_config", store=True)
    quantity = fields.Float("Quantity", compute="_compute_quantity", store=True, readonly=False)

    @api.depends('raw_material_production_id.workorder_ids.component_line_ids.actual_quantity',
                 'production_id.workorder_ids.byproduct_line_ids.actual_quantity',
                 'product_id', 'raw_material_production_id.report_config_id', 'production_id.report_config_id')
    def _compute_quantity(self):
        for move in self:
            report_config = move.raw_material_production_id.report_config_id or move.production_id.report_config_id
            if not report_config:
                move.quantity = 0.0
                continue
            if move.raw_material_production_id:
                # Find the component line for the product
                workorders = move.raw_material_production_id.workorder_ids
                component_line = workorders.mapped('component_line_ids').filtered(
                    lambda line: line.component_id.product_id == move.product_id
                )[:1]  # Take the first matching line
                move.quantity = component_line.actual_quantity if component_line else 0.0
            elif move.production_id:
                # Find the byproduct line for the product
                workorders = move.production_id.workorder_ids
                byproduct_line = workorders.mapped('byproduct_line_ids').filtered(
                    lambda line: line.byproduct_id.product_id == move.product_id
                )[:1]  # Take the first matching line
                move.quantity = byproduct_line.actual_quantity if byproduct_line else 0.0
            else:
                move.quantity = 0.0

    @api.depends('planned_qty_from_config', 'quantity')
    def _compute_efficiency(self):
        for move in self:
            if move.planned_qty_from_config > 0:
                move.efficiency_stock = (move.quantity / move.planned_qty_from_config) * 100
            else:
                move.efficiency_stock = 0.0

    @api.depends('raw_material_production_id.report_config_id', 'production_id.report_config_id', 'product_id')
    def _compute_planned_qty_from_config(self):
        for move in self:
            report_config = move.raw_material_production_id.report_config_id or move.production_id.report_config_id
            if not report_config:
                move.planned_qty_from_config = 0.0
                continue
            if move.raw_material_production_id:
                component = report_config.component_ids.filtered(lambda c: c.product_id == move.product_id)
                move.planned_qty_from_config = component.planned_qty if component else 0.0
            elif move.production_id:
                byproduct = report_config.byproduct_ids.filtered(lambda b: b.product_id == move.product_id)
                move.planned_qty_from_config = byproduct.planned_qty if byproduct else 0.0
            else:
                move.planned_qty_from_config = 0.0