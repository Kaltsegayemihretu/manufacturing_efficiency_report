# Manufacturing Efficiency Report — Odoo 17

An Odoo manufacturing reporting add-on developed as an ETTA project. It extends manufacturing work orders and provides configurable efficiency reporting.

## Features

- Report configurations and linked manufacturing work orders
- Daily, weekly and monthly reporting options
- Date-range validation and optional work-center filtering
- PDF and XLSX report output
- Access-control definitions and report actions

## Technology and prerequisites

Odoo 17, Python, PostgreSQL and XML. The module manifest requires `mrp`, `web`, `stock` and `report_xlsx`.

## Installation

1. Clone this repository and place the inner `manufacturing_efficiency_report` directory in an Odoo addons path.
2. Install the required dependencies in your Odoo environment.
3. Restart Odoo, update the Apps list and install Efficiency Configuration.
4. Create and confirm report configurations, then use the report wizard to select a period, work centers and output format.

## Structure

- `models/` — configuration, work-order extensions and reporting logic
- `views/` — forms, wizard and report templates
- `reports/` — report actions and templates
- `security/` — access controls
- `data/` — sequence and work-center configuration

Installation and report generation have not been independently tested as part of this documentation update.
