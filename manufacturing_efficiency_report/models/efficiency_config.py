from odoo import models, fields, api
from odoo.exceptions import ValidationError
from odoo.tools.translate import _

class MrpWorkcenter(models.Model):
    _inherit = 'mrp.workcenter'

    name = fields.Selection([
        ('tape_plant', 'Tape Plant'),
        ('loom', 'Loom'),
        ('cutting', 'Cutting'),
        ('stitching', 'Stitching'),
        ('printing', 'Printing'),
        ('packing', 'Packing'),
    ], string='Workcenter', required=True)

class WorkOrderReportConfig(models.Model):
    _name = 'work.order.report.config'
    _description = 'Work Order Report Configuration'

    name = fields.Char(
        string='Reference',
        required=True,
        copy=False,
        readonly=True,
        default=lambda self: self.env['ir.sequence'].next_by_code('work.order.report.config') or '/'
    )
    start_date = fields.Date(string='Start Date', required=True)
    end_date = fields.Date(string='End Date', required=True)
    state = fields.Selection([
        ('draft', 'Draft'),
        ('confirmed', 'Confirmed'),
        ('done', 'Done'),
        ('cancel', 'Cancelled'),
    ], string='Status', default='draft', required=True)
    bom_id = fields.Many2one(
        'mrp.bom',
        string='Bill of Materials',
        required=True,
        domain="[('type', '=', 'normal'), ('company_id', '=', company_id)]"
    )
    product_qty = fields.Float(
        string='Quantity',
        default=1.0,
        required=True,
        help="This will multiply all component and byproduct quantities from the BOM"
    )
    company_id = fields.Many2one('res.company', string='Company', default=lambda self: self.env.company)
    component_ids = fields.One2many('work.order.report.component', 'report_id', string='Components')
    byproduct_ids = fields.One2many('work.order.report.byproduct', 'report_id', string='Byproducts')
    loom_plan_ids = fields.One2many('loom.plan', 'report_id', string='Loom Plan Lines')
    cutting_plan_ids = fields.One2many('cutting.plan', 'report_id', string='Cutting Plan Lines')
    stitching_plan_ids = fields.One2many('stitching.plan', 'report_id', string='Stitching Plan Lines')
    printing_plan_ids = fields.One2many('printing.plan', 'report_id', string='Printing Plan Lines')
    packing_plan_ids = fields.One2many('packing.plan', 'report_id', string='Packing Plan Lines')

    @api.onchange('bom_id', 'product_qty')
    def _onchange_bom_id(self):
        if self.bom_id:
            # Clear existing components and byproducts
            self.component_ids = [(5, 0, 0)]
            self.byproduct_ids = [(5, 0, 0)]
            # Load components from BOM, multiplied by product_qty
            self.component_ids = [
                (0, 0, {
                    'product_id': line.product_id.id, 
                    'product_uom_id': line.product_id.uom_id.id,
                    'planned_qty': line.product_qty * self.product_qty,
                }) for line in self.bom_id.bom_line_ids
            ]
            # Load byproducts from BOM, multiplied by product_qty
            self.byproduct_ids = [
                (0, 0, {
                    'product_id': byproduct.product_id.id, 
                    'product_uom_id': byproduct.product_id.uom_id.id,
                    'planned_qty': byproduct.product_qty * self.product_qty,
                }) for byproduct in self.bom_id.byproduct_ids
            ]
    # @api.onchange('bom_id')
    # def _onchange_bom_id(self):
    #     if self.bom_id:
    #         # Clear existing components and byproducts
    #         self.component_ids = [(5, 0, 0)]
    #         self.byproduct_ids = [(5, 0, 0)]
    #         # Load components from BOM
    #         self.component_ids = [
    #             (0, 0, {
    #                 'product_id': line.product_id.id, 
    #                 'product_uom_id': line.product_id.uom_id.id,
    #                 'planned_qty': line.product_qty,
    #             }) for line in self.bom_id.bom_line_ids
    #         ]
    #         # Load byproducts from BOM
    #         self.byproduct_ids = [
    #             (0, 0, {
    #                 'product_id': byproduct.product_id.id, 
    #                 'product_uom_id': byproduct.product_id.uom_id.id,
    #                 'planned_qty': byproduct.product_qty,
    #             }) for byproduct in self.bom_id.byproduct_ids
    #         ]

    def action_confirm(self):
        return self.write({'state': 'confirmed'})

    def action_done(self):
        return self.write({'state': 'done'})

    def action_restore(self):
        return self.write({'state': 'draft'})

    def action_cancel(self):
        return self.write({'state': 'cancel'})

    def action_view_workorders(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Work Orders',
            'res_model': 'mrp.workorder',
            'view_mode': 'tree,form',
            'domain': "[('report_config_id', '=', %d)]" % self.id,
            'context': {'default_report_config_id': self.id},
        }

    @api.constrains('start_date', 'end_date')
    def _check_dates(self):
        for record in self:
            if record.end_date < record.start_date:
                raise ValidationError('End date cannot be before start date.')

class WorkOrderReportComponent(models.Model):
    _name = 'work.order.report.component'
    _description = 'Work Order Report Component'

    report_id = fields.Many2one('work.order.report.config', string='Work Order Report', required=True, ondelete='cascade')
    product_id = fields.Many2one('product.product', string='Product', required=True)
    planned_qty = fields.Float('Planned Quantity', required=True) 
    product_uom_id = fields.Many2one('uom.uom', 'Unit of Measure', required=True) 
 
class WorkOrderReportByproduct(models.Model):
    _name = 'work.order.report.byproduct'
    _description = 'Work Order Report Byproduct'

    report_id = fields.Many2one('work.order.report.config', string='Work Order Report', required=True, ondelete='cascade')
    product_id = fields.Many2one('product.product', string='Product', required=True)
    planned_qty = fields.Float('Planned Quantity', required=True) 
    product_uom_id = fields.Many2one('uom.uom', 'Unit of Measure', required=True) 
 
class PlanDescriptionConfig(models.Model):
    _name = 'plan.description.config'
    _description = 'Plan Description Configuration'
    _rec_name = 'description'

    workcenter_type = fields.Selection([
        ('loom', 'Loom'),
        ('cutting', 'Cutting'),
        ('stitching', 'Stitching'),
        ('printing', 'Printing'),
        ('packing', 'Packing'),
    ], string='Workcenter Type', required=True)
    description = fields.Char(string='Description', required=True)
    uom_id = fields.Many2one('uom.uom', default=lambda self: self.env.ref('uom.product_uom_unit').id, string='Unit of Measure', required=True)
    active = fields.Boolean(string='Active', default=True)

    _sql_constraints = [
        ('unique_description_per_workcenter',
         'UNIQUE(workcenter_type, description)',
         'Description must be unique per workcenter type.')
    ]

    @api.constrains('description')
    def _check_description(self):
        for record in self:
            if not record.description.strip():
                raise ValidationError(_('Description cannot be empty.'))

class LoomPlan(models.Model):
    _name = 'loom.plan'
    _description = 'Loom Plan'

    report_id = fields.Many2one('work.order.report.config', string='Report Configuration', required=True, ondelete='cascade')
    description_id = fields.Many2one(
        'plan.description.config',
        string='Description',
        required=True,
        domain="[('workcenter_type', '=', 'loom'), ('active', '=', True)]"
    )
    planned_quantity = fields.Float(string='Planned Quantity', required=True)
    unit_measure = fields.Char(string='Unit of Measure', compute='_compute_unit_measure', store=True)

    @api.depends('description_id')
    def _compute_unit_measure(self):
        for record in self:
            record.unit_measure = record.description_id.uom_id.name if record.description_id and record.description_id.uom_id else 'Unit'

class CuttingPlan(models.Model):
    _name = 'cutting.plan'
    _description = 'Cutting Plan'

    report_id = fields.Many2one('work.order.report.config', string='Report Configuration', required=True, ondelete='cascade')
    description_id = fields.Many2one(
        'plan.description.config',
        string='Description',
        required=True,
        domain="[('workcenter_type', '=', 'cutting'), ('active', '=', True)]"
    )
    planned_quantity = fields.Float(string='Planned Quantity', required=True)
    unit_measure = fields.Char(string='Unit of Measure', compute='_compute_unit_measure', store=True)

    @api.depends('description_id')
    def _compute_unit_measure(self):
        for record in self:
            record.unit_measure = record.description_id.uom_id.name if record.description_id and record.description_id.uom_id else 'Unit'

class StitchingPlan(models.Model):
    _name = 'stitching.plan'
    _description = 'Stitching Plan'

    report_id = fields.Many2one('work.order.report.config', string='Report Configuration', required=True, ondelete='cascade')
    description_id = fields.Many2one(
        'plan.description.config',
        string='Description',
        required=True,
        domain="[('workcenter_type', '=', 'stitching'), ('active', '=', True)]"
    )
    planned_quantity = fields.Float(string='Planned Quantity', required=True)
    unit_measure = fields.Char(string='Unit of Measure', compute='_compute_unit_measure', store=True)

    @api.depends('description_id')
    def _compute_unit_measure(self):
        for record in self:
            record.unit_measure = record.description_id.uom_id.name if record.description_id and record.description_id.uom_id else 'Unit'

class PrintingPlan(models.Model):
    _name = 'printing.plan'
    _description = 'Printing Plan'

    report_id = fields.Many2one('work.order.report.config', string='Report Configuration', required=True, ondelete='cascade')
    description_id = fields.Many2one(
        'plan.description.config',
        string='Description',
        required=True,
        domain="[('workcenter_type', '=', 'printing'), ('active', '=', True)]"
    )
    planned_quantity = fields.Float(string='Planned Quantity', required=True)
    unit_measure = fields.Char(string='Unit of Measure', compute='_compute_unit_measure', store=True)

    @api.depends('description_id')
    def _compute_unit_measure(self):
        for record in self:
            record.unit_measure = record.description_id.uom_id.name if record.description_id and record.description_id.uom_id else 'Unit'

class PackingPlan(models.Model):
    _name = 'packing.plan'
    _description = 'Packing Plan'

    report_id = fields.Many2one('work.order.report.config', string='Report Configuration', required=True, ondelete='cascade')
    description_id = fields.Many2one(
        'plan.description.config',
        string='Description',
        required=True,
        domain="[('workcenter_type', '=', 'packing'), ('active', '=', True)]"
    )
    planned_quantity = fields.Float(string='Planned Quantity', required=True)
    unit_measure = fields.Char(string='Unit of Measure', compute='_compute_unit_measure', store=True)

    @api.depends('description_id')
    def _compute_unit_measure(self):
        for record in self:
            record.unit_measure = record.description_id.uom_id.name if record.description_id and record.description_id.uom_id else 'Unit'
            
             
             
        