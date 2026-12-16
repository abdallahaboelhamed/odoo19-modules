# Construction Management (tk_construction_management) - End-User Guide for Odoo 19

This guide explains how to run a real construction project in the Odoo 19 app **Construction** (module tk_construction_management, version 19.0.2.6.1). It is written for office staff, site engineers, project managers and accountants who have never used the app. Everything in it is based on what the module's code does. Where something could not be confirmed, the guide says so.

## 1. Overview and key concepts

The app follows a construction job from the contract down to the daily consumption of materials, and back up to billing. The records are linked in this chain.

1. **Project** (the site or contract). Menu **Construction > Projects**. One site, with address, dates, stakeholders, permits and a Gantt chart.
2. **Sub Project**. Menu **Construction > Sub Projects**. A building, a block or a work package inside the project. It has its own code, warehouse, BOQ, budget, phases and billing. Its stage runs Draft, Planning, Procurement, Construction, Handover.
3. **Budget**. Created from the BOQ of the sub project. One budget line per work type and work sub type, priced through a **Rate Analysis**.
4. **Project Phase (WBS)**, also called the job cost sheet. Menu **Construction > Executions > Project Phases (WBS)**. One phase per **Work Type**. It holds the planned materials, equipment, labour and overheads taken from the rate analyses.
5. **Work Order**. Menu **Construction > Executions > Work Orders**. A piece of work inside a phase. It carries its own required materials, equipment, labour and overheads, and automatically creates a task for timesheets.
6. **Material Request** (material requisition). Menu **Construction > Executions > Material Requests**. Created from a work order. It decides whether each material is bought (purchase order), moved from another warehouse (internal transfer) or partly back-ordered.
7. After the request: purchase orders, receipts, **Internal Transfers**, **Consume Orders** (materials used on site), **Sub-contracts** for equipment, labour and overhead, **Quality Checks**, vendor bills, and finally customer **Progress Billing**.

How the records link: a Project has many Sub Projects; a Sub Project has one Budget, one linked Odoo Project (for tasks), many Phases and many Progress Bills; a Phase has many Work Orders; a Work Order has one Material Request, one Task, many Consume Orders and many Sub-contracts. Every record shows its parents in the **Project**, **Sub Project**, **Phase(WBS)** and **Work Order** fields, and the smart buttons at the top of each form jump to the children.

### Sequence numbers

Numbers are generated automatically and cannot be edited.

- Project Phase (WBS): the sub project **Code** followed by a 5-digit number, for example VA/00001.
- Work Order: the sub project **Code** followed by WO/ and a 5-digit number, for example VA/WO/00001.
- Material Request: MREQI/00001.
- Internal Transfer: IT/2026/00001 (the year is part of the number).
- Scrap Order: CS/SCRAP/00001.
- Equipment sub-contract ES/00001, Labour sub-contract LS/00001, Overhead sub-contract OS/00001.
- Consume Order (material quality check): MCO/000001 (6 digits).

Because phases and work orders use the sub project **Code**, always fill in a short, unique code when creating a sub project.

### Statuses at a glance

- Project: Draft, In Progress, Complete.
- Sub Project stage: Draft, Planning, Procurement, Construction, Handover.
- Budget and Phase: Draft, Waiting Approval, Approved, In Progress, Complete, Cancel, Reject.
- Work Order: Draft, Material Request, Material Arrived, In Progress, Complete, Cancel.
- Material Request: Draft, Waiting Department Approval, In Progress, Ready for Delivery, Reject, Internal Transfer, Material Arrived, Cancel.
- Internal Transfer: Draft, In Progress, Done, Cancel.
- Sub-contract: Draft, In Progress, Done. Each sub-contract bill line has its own quality status: Draft, Department Approval, Approve, Reject.
- Progress Billing: Draft, In Progress, Complete, Cancel.

### Two practical notes before you start

- Several screens open from smart buttons and have the **New** button hidden on purpose. Records are created in the chain described above, not from those lists.
- The Arabic or English interface follows each user's language. This guide uses the English labels.

## 2. Roles and access

The app defines four groups, all in the privilege **Advance Construction**.

- **Construction Manager**. Sees everything. This is the only group that sees the **Dashboard**, **Tasks** and **Configurations** menus, and the only one that can validate timesheets. The Administrator and the system user are members at install time.
- **Construction Department**. Sees all operational menus (Projects, Sub Projects, Budgets, Rate Analysis, Executions, Operations, Contracts, Quality Checks, Tools) but not Dashboard, Tasks or Configurations. Can press approval buttons (approve a budget, approve a phase, approve a material request, quality-check approve).
- **Construction User**. The site engineer level. Sees Projects, Sub Projects, Rate Analysis, Executions and Tools. Does not see Budgets, Operations, Contracts or Quality Checks. Cannot press the approval and completion buttons that are restricted to Manager and Department.
- **Construction QC User**. Quality control. Sees the **Contracts** and **Quality Checks** menus with read-only data, and can approve or reject the quality check of equipment, labour and overhead sub-contract bill lines.

### Record rules (who sees which records)

- Projects (sites) have no record rule: everybody with a role sees all of them.
- For Sub Projects, Project Phases, Work Orders, Material Requests and Internal Transfers:
   - Manager sees all records.
   - Construction User sees only records where **Created By** is the user. A site engineer therefore sees only the sub projects and documents they created themselves.
   - Construction Department sees only records whose department is one of the user's departments. The department fields are not shown on any form and there is no menu to maintain departments or to link users to them, so in practice a Department user may see none of these records. If you need department-level users, give them the Manager role or ask your administrator to set up the departments.
- The QC User role has read access to these models and no restricting rule.

### Important default

The system group **Default access for new users** includes **Construction Manager**. Every new internal user therefore receives the Manager role automatically. After creating a user, open the user and lower the role if you do not want full access.

### How to assign roles

1. Open **Settings > Users & Companies > Users** and open the user.
2. In the **Access Rights** tab, find the line **Advance Construction** (it may appear under the Services section).
3. Choose one of: Construction Manager, Construction Department, Construction User, Construction QC User.
4. Save.

### Who can press which button (summary)

- Anyone with a role: change project status, change sub project stage, create budget, choose warehouse, create phases, request department approval of a phase, request a material request from a work order, create consume orders and sub-contracts, request a quality check.
- Manager and Department only: approve or reject a budget, approve or reject or start or complete a phase, work order In Progress and Complete, approve or reject a material request, Create PO, Ready for Delivery, Create Back Order, Create Internal Transfer, Validate material lines, approve or reject a consume order, Create Bill/PO on sub-contract lines.
- Manager only: validate timesheets, Dashboard, Tasks menu, Configurations menu.
- QC User, Manager and Department: approve or reject sub-contract bill lines.

## 3. Before you start / initial setup

Do these steps once, in this order. The **Configurations** menu is visible to Managers only.

### 3.1 Work Sub Types and Work Types

A **Work Type** is a trade or discipline (for example Civil Works). A **Work Sub Type** is a specific item inside it (for example Foundation Slab). Every BOQ line, budget line, rate analysis and phase line uses the pair.

1. Open **Construction > Configurations > Work Types > Work Sub Types** and add each sub type (**Title**).
2. Open **Construction > Configurations > Work Types > Work Types**. Add a row: **Title** and one or more **Work Sub Type** tags (required).

A work type can only be used with its own sub types. Two BOQ lines with the same work type and sub type pair are not allowed.

### 3.2 Document Types

Open **Construction > Configurations > Types > Document Types** and add types such as Building Permit, Insurance Certificate, Drawing. They are used in the permits list of the project and the documents list of the sub project.

### 3.3 Insurance Risks

Open **Construction > Configurations > Types > Insurance Risks** and add the risks your policies can cover (Fire, Theft, Third-party damage). They are chosen in the **Risk Covered** column of the sub project insurance list.

### 3.4 Employees and Employee Tags

Open **Construction > Configurations > Users > Employees**. This is the standard Odoo employee list. Create the site engineers and workers who will be selected in the **Engineers** tab of a sub project and who will log timesheets. For timesheet billing, set the employee **Hourly Cost** (HR Settings tab of the employee, added by the timesheet app): the timesheet bill uses it. **Employee Tags** (**Configurations > Types > Employee Tags**) is the standard tag list.

### 3.5 Stakeholders

Open **Construction > Configurations > Users > Stakeholders**. Click **New** to add a contact who is automatically flagged **Stockholder**. The flag switch on the contact form is only displayed when it is already on, so always create stakeholders from this menu. Stakeholders are then chosen on the **StackHolder** tab of a project with a percentage.

### 3.6 Products by kind

The module adds checkboxes on the standard product form (next to Can be Purchased): **Is Material**, **Is Equipment** (services only), **Is Labour** (services only), **Is Overhead**, **Is Expense**. Each dropdown in the app only lists products with the right flag.

- Materials: open **Construction > Tools > Materials**. New products are goods that track inventory (**Track Inventory** on). Set **Cost** (used as the default price) and **Sales Price**. The menu only lists products flagged Is Material and tracked in inventory.
- Equipments: **Construction > Tools > Equipments**. Services flagged Is Equipment. The **Cost** becomes the default estimation cost.
- Labours: **Construction > Tools > Labours**. Services flagged Is Labour, priced per hour (the **Cost** is the hourly cost).
- Overheads: **Construction > Tools > Overheads**. Any product flagged Is Overhead (site office, supervision, fuel).
- Expenses: **Construction > Tools > Expenses**. Products flagged Is Expense, used in the sub project Extra Expense list.

Two services are installed with the app: **Insurance** (used on insurance bills) and **Timesheet** (default timesheet billing product).

### 3.7 Settings

Open **Settings** and the **Construction** block. Under **Default Product**, set **Default Timesheet Product** (required). It defaults to the installed Timesheet product and is proposed when you bill timesheets.

### 3.8 Departments

The model **Construction Department** exists (department name, linked HR department, managers and engineers) but the app has no menu for it and no field on the user form to link users to it. It cannot be configured from the normal menus. The Material Request **Department Manager** list simply offers all users who have the **Construction Department** role.

### 3.9 Warehouses and operation types

Each sub project needs a warehouse (you pick or create it in the Planning stage, see section 6). Every warehouse that you use must have the standard operation types **Receipts** (incoming), **Internal** and **Delivery** (outgoing) in the Inventory configuration. If one is missing the app shows **Invalid Warehouse Operation Type !** with the warehouse name when you create a purchase order, internal transfer or consume order.

### 3.10 Vendors, taxes and mail

- Create the vendors and sub-contractors as contacts (they are used on purchase lines, sub-contracts and bills).
- Create the taxes you want to use on rate analysis lines.
- Configure an outgoing mail server if you want the department approval e-mail of the material request to be delivered (section 18).

## 4. Dashboard

**Where:** **Construction > Dashboard** (Manager only).

**Purpose:** a read-only overview of the work in progress, with charts. Every tile and bar is clickable and opens the list behind it.

**Filters at the top (Project Statics):** a selector **All Projects** (choose one project) and **All Sub Projects** (choose one sub project of that project). The numbers and charts refresh.

**Tiles:**

- **Projects**, **Sub Projects**, **Material Requisitions**, **Phases(WBS)**, **Work Orders**, **Budgets**.
- **Sub Projects** by stage: **Planning**, **Procurement**, **Construction**, **Handover**.
- **Material Requisitions** by stage: **Draft**, **Waiting Approvals**, **In Progress**, **Ready for Delivery**, **Material Arrive**, **Internal Transfers**, **Back Order**.
- **Internal Transfers**: **Draft**, **In Progress**, **Done**, **Forward Transfer**.
- **Purchase Orders**: **Equipments**, **Labours**, **Overheads**, **Material Requisitions**.

**Charts:** **Project Timeline**, **Project Status**, the material requisition status chart and the purchase order chart.

Note that the Projects and Budgets tiles count all records regardless of the filter.

## 5. Projects (site)

**Purpose:** the top-level job. **Where:** **Construction > Projects** (list, form and activity views). The list shows Title, Warehouse, Start/End date, City, Country and Status. Use the **Archived** filter to see archived projects. Forms cannot be duplicated.

### Fields

- **Title** (required, the placeholder says Project Name).
- **Warehouse** (required). The main warehouse of the project; you can only choose an existing one.
- **Company**.
- **Address**: Street, Street 2, **City** (required), State, ZIP (Pin Code), Country.
- **Duration**: **Start Date** and **End Date** (both required). The end date must be after the start date.
- **Geographic Location**: **Longitude** (-180 to 180) and **Latitude** (-90 to 90), numbers only. When both are filled the **Map Location** button opens Google Maps.
- **Contact Details**: Phone, Mobile, Email.

### Status bar and buttons

The status runs **Draft**, **In Progress**, **Complete**.

- **In Progress** (visible in Draft): starts the project. Required before sub projects can be created.
- **Create Sub Project** (visible in In Progress): opens a small window (**Title**, **Code**, both required). It creates the sub project with the project's address, dates and coordinates, and opens it. Also section 6.
- **Complete** (visible in In Progress, asks for confirmation): marks the project complete. It only works if the project has at least one sub project and **all** sub projects are in the **Handover** stage. Otherwise a message appears: Please create at least one sub project !. or Some sub project is not handover yet please handover to complete project.

A complete project is read-only (title, warehouse, address, dates, location, stakeholders, images, measures and permits are locked).

### Smart buttons

**Sub Projects** (count), **Map Location**, **Documents**, **Progress Billing** (count of all progress bills of the sub projects), **Project Gantt** (section 16). The **Documents** button lists the site documents; this version has no tab to add such documents, so upload your files in **Permits & Approvals** instead.

### Tabs

- **Sub Projects**: cards of the sub projects with name, warehouse, progress pie and stage. Each card has shortcut buttons: **Budget Analysis**, **Phase(WBS)**, **Work Order**, **Work Order PO**, **MREQ**, **MREQ PO**.
- **StackHolder**: stakeholders with **Percentage**. Rules: no duplicate stakeholder (**Stakeholder already added !**), each percentage must be above zero (**Percentage cannot zero or negative !**) and the total cannot exceed 100 (**Percentage cannot exceed the limit of 100%.**).
- **Images**: pictures with a **Title**.
- **Project Measurement**: rows of **Title**, **Length(m)**, **Width(m)**; the **Area(m²)** is computed and the **Total Area(m²)** is shown below.
- **Permits & Approvals**: **Date**, **Document Type**, the file, **Submitted By**, **Feedback**, and a decision. The **Approve** and **Reject** buttons set the badge and lock the line.

### Typical mistakes

- Creating a sub project before pressing **In Progress** (the button is not shown).
- Trying to delete a project with sub projects: **Sub Projects are created please delete it first.**
- Typing coordinates with letters or out of range: **Longitude values must be float.**, **Longitude must be in range of -180 to 180**, **Latitude must be in range of -90 to 90**.
- Pressing **Map Location** without both coordinates: **! Enter Proper Longitude and Latitude Values**.

## 6. Sub projects

**Purpose:** the working unit of the app. **Where:** **Construction > Sub Projects**, or from the project with **Create Sub Project**. The list has a side panel to filter by stage and a group-by **Project**. Creating a sub project also creates a linked standard Odoo project named "<sub project title>'s Project" (the one used for tasks and timesheets).

### Fields

- **Title**, **Project**, **Code** (required, used in phase and work order numbers; locked at Handover).
- **Warehouse**, linked **Project** (the Odoo project) and **Budget** appear when they exist (read-only).
- **Company**, **Created By** (the responsible user, also used by the record rule for Construction Users).
- **Schedule Start Date** and **Schedule End Date**. Phases must fit inside these dates.
- **Address** and **Longitude/Latitude**, copied from the project.
- A progress percentage pie, taken from the budget utilization.

### Stage bar and buttons

Stages: **Draft**, **Planning**, **Procurement**, **Construction**, **Handover**.

1. **Planning** (Draft): starts planning.
2. In Planning, two buttons appear while missing: **Warehouse Selection** and **Create Budget**.
   - **Warehouse Selection** opens a window with two choices. **Create new warehouse** asks for a **Warehouse name** and a short **Code** (up to 5 characters); it creates a warehouse with a Stock location, one-step receipts and ship-only delivery. **Use existing warehouse** lets you pick one.
   - **Create Budget** asks for a **Title** and a **Responsible** user and builds the budget from the BOQ (section 7). If the BOQ is empty you get: Please add BOQ Line to create Budget.
3. **Procurement** (Planning): requires a warehouse and a budget, otherwise a message says Please choose a warehouse to proceed to the next stage of construction process or Please create a budget to proceed to the next stage of construction process.
4. **Start Construction** (Procurement).
5. **Create Project Phase (WBS)** (Construction): section 9.
6. **Handover** (Construction, asks for confirmation): requires every phase of the sub project to be Complete, otherwise: Please complete all the phases related to this project to handover this project.
7. **Print Budget Excel Report** (Construction and Handover): section 17.

### Smart buttons

**Progress Bills**, **Tasks**, **Inspection Tasks**, **Project Phases(WBS)**, **Work Orders**, **Material Requisitions**, **Budget Lines**, **MRQ PO** (purchase orders of material requests), **Work Order PO** (purchase orders of sub-contracts), **Map Location**.

### Tabs

- **Engineers**: employees assigned to the sub project.
- **Documents**: **Document** type and file.
- **Insurance**: one row per policy: **Vendor** (insurer), **Issue Date**, **Insurance** (name), **Insurance No**, **Risk Covered** (tags), the file, **Total Charge**. **Create Bill** creates a draft vendor bill with one line of product **Insurance**, quantity 1, no tax, for the total charge. The bill number, the bill status and the payment status then show in the row.
- **Extra Expense**: **Date**, **Vendor**, **Expense** (product with Is Expense), **Note**, **Qty.**, **Cost** (defaults to the product cost). **Create Bill** creates a draft vendor bill without tax.
- **BOQ** (bill of quantities): see below.

### BOQ tab

Tick **Is use of (LENGTH x WIDTH x HEIGHT ) ?** if quantities must be computed from dimensions.

1. Add a row for every BOQ item: **Work Type**, **Work Sub Type** and **Qty.**.
2. With the dimension option on, also fill **Length**, **Width**, **Height**; **Total Qty.** = Length x Width x Height x Qty.
3. A work type and sub type pair can appear only once: Duplicate work type and sub work type pair found.
4. Do not create the budget until the BOQ is complete. After the budget exists the table is locked.

After the budget is created, and while the stage is Procurement or Construction, use **Create / Update Entries** to change the BOQ:

1. Choose **Action Type**: **Insert BOQ Line**, **Update BOQ Line Qty** or **Remove BOQ Line**. For update and remove choose the **BOQ Line**.
2. Fill the line details and press **Insert Line**, **Update Line** or **Remove Line**.
3. The request is stored in the budget under **Budget Line Confirmation** with status **Requested**, and the budget's responsible user is notified in the chatter. Any earlier pending requests for the same line show under **Pending Confirmation**.
4. Nothing changes until the responsible approves (section 7). Inserting a pair that already exists in the budget gives: A line with work type '%s' and subtype '%s' already exists.

### Typical mistakes

- Forgetting the **Code** or choosing a long one: it is used in every phase and work order number.
- Creating the budget with an incomplete BOQ.
- Deleting a sub project that has a budget (**Budget is created for this sub project, delete it first.**) or phases (**Phases are created for this sub project, please delete it first.**).
- Not setting the warehouse before Procurement.

## 7. Budgets

**Purpose:** the approved cost frame of a sub project and the live comparison with actual spending. **Where:** **Construction > Budgets** (Manager and Department). A budget is created from the sub project; the **New** and **Delete** buttons are hidden here.

### Header and statuses

Statuses: **Draft**, **Waiting Approval**, **Approved**, **In Progress**, **Complete**, **Cancel**, **Reject**.

- **Department Approval** (Draft) sends it to approval.
- **Approve** and **Reject** (Waiting Approval; Manager and Department only).
- **Complete** (Approved).
- **Reset to Draft** (Reject).
- **Cancel** (Reject or Waiting Approval).

A budget in Approved, In Progress or Complete cannot be deleted. The budget status does not block the rest of the workflow; the sub project can progress while it is still Draft.

A red banner **Budget Overspend** shows when the utilization is above 100 percent.

### Form

- **Title**, **Project**, **Sub Project**, **Company**, **Start Date**, **End Date** (from the sub project), **Responsible** (receives the BOQ change requests).
- **Budget Details**: **Total Budget Amount** and **Budget Utilization** (amount spent) and the **Budget Utilization(%)** pie. **Reject Reason** shows in Reject status.
- Smart button **Budget Lines**.
- **Budget Line Confirmation**: the BOQ change requests from the sub project. Open a row: it shows the **Request Details**, the old and updated quantities and the buttons **Approve** (applies the insert, update or remove to the BOQ and to the budget lines), **Reject** (you may type a **Reject Reason** first) and **Reset to Draft** for a rejected request.

### Budget lines

Open **Budget Lines** (or the list of lines). One line per work type and sub type.

- **BOQ Qty** comes from the BOQ. **Add. Qty** (additional quantity) is editable. **Total Qty.** is the sum.
- **Rate Analysis**: required; you choose the analysis that matches the line (same work type, sub type, sub project and project). The button **Create Rate Analysis** in the list header opens a new analysis form.
- **Price / Qty**, **Untaxed Amount**, **Tax Amount** and **Total Budget Amount** come from the rate analysis (section 8). Budget = Total Qty x price per unit for type **Qty per Unit**, or the whole rate analysis total for type **Total Required Qty**.
- **Material Spent**, **Equipment Spent**, **Labour Spent**, **Overhead Spent**: totals of the lines of work orders that are **Complete** for that work type and sub type. The eye icons open the lines.
- **Remaining Budget** = Budget minus the four spent amounts. **Utilization(%)** and **Used Qty** are derived from it. Lines are coloured green when something remains, red when negative.

### Budget Report

Open a budget and use **Print > Budget Report** for the PDF (section 17).

### Typical mistakes

- Leaving a budget line without a **Rate Analysis**: phases cannot be created until every line has one (section 9).
- Expecting spending to appear before work orders are **Complete**: only complete work orders count.

## 8. Rate analysis and templates

**Purpose:** price per work item. A rate analysis lists the materials, equipment, labour and overheads needed to build one unit (or the whole quantity) of a work type and sub type, with cost and sale prices.

**Where:** **Construction > Rate Analysis**. Templates: **Construction > Configurations > Templates > Rate Analysis Templates**.

### Rate analysis form

- **Title**.
- **Project Details**: **Project** (only projects In Progress can be chosen) and **Sub Project**.
- **Work Type** group: **Work Type**, **Work Sub Type**, and optional **Template**. Choosing a template copies its lines and unit; the template list is filtered to the same work type and sub type.
- **BOQ Type**, field **Type**:
   - **Qty per Unit**: the quantities are for one unit of the BOQ. Phase quantities are the analysis quantity multiplied by the BOQ quantity.
   - **Total Required Qty**: the quantities are for the whole BOQ quantity. Price per unit = analysis total divided by the BOQ quantity.
   - The type is locked once the analysis is used in a budget line.
- **Unit** (required) and **Date**.
- **Availability** tick boxes: **Material**, **Equipment**, **Labour**, **Overhead**. At least one must stay on: Please select at least one: Material, Equipment, Labour, or Overhead.
- Tabs **Material**, **Equipment**, **Labour**, **Overhead**. Each line: product, **Description**, **Qty.** (whole number), **Unit of Measure**, **Cost Price** (**Cost**), **Sale Price** (**Price**), **Taxes**, and computed untaxed, tax and total amounts for both cost and sale. A product can appear only once per tab: Material already added !, Equipment already added !, Labour already added !, Overhead already added !.
- Tab **Employee Hours**: free lines (date, employee, phase, work order, hours). I did not find any calculation that uses them; treat them as notes.
- Totals: **Cost Price Total** and **Sale Price Total** (untaxed, tax, total).

Important: the **budget and the phase lines use the Sale Price**, not the cost price. Fill the **Sale Price** with the price you want to budget against; the cost columns are for your own margin analysis.

### Rate analysis templates

A template is a reusable rate analysis. Form: **Title**, **Work Type**, **Work Sub Type**, **Unit** (all required), the four availability boxes and the same four tabs with product, quantity, sale price and tax. If a category is ticked it must contain at least one line: Please add material !, Please add equipment !, Please add labour !, Please add overhead !.

### Short procedure

1. Create the products (section 3.6).
2. Optionally create a template for the work type and sub type.
3. Open the sub project budget lines and press **Create Rate Analysis**, or use **Construction > Rate Analysis > New**. Select the project, sub project, work type and sub type, pick the template, adjust quantities and prices.
4. Back on the budget line, select the **Rate Analysis**.

## 9. Project phases / job cost sheets (WBS)

**Purpose:** plan the quantities of one work type and control the work orders that consume them. **Where:** **Construction > Executions > Project Phases (WBS)** (the form has the title "Project Phase(WBS)").

### Creating a phase

1. Open the sub project in the **Construction** stage and press **Create Project Phase (WBS)**.
2. Fill **Title**, **Start Date**, **Work Type** (only work types that exist in the BOQ) and **End Date**. The start must be inside the sub project dates (Invalid start date. Must be within sub project start and end dates.) and the end after the start and not after the sub project end date (Invalid end date. Must be within start date and sub project end date.).
3. If some budget lines still lack a rate analysis the window shows Some budget line rate analyses are pending. Please add the rate analysis. and the **Create Phase (WBS)** button is hidden.
4. Press **Create Phase (WBS)**. The phase opens in Draft with its number (section 1).

### Adding the planned items

In Draft press **Create Phase(WBS) Entries**. The window asks for **Work Type** (fixed), **Work Sub Type** (those of the BOQ not yet added) and **BOQ Qty** (default 1, the quantity of the BOQ that this phase covers). Press **Create Entries**: the lines of the rate analysis are copied to the four tabs, with quantity = analysis quantity x BOQ quantity (for **Total Required Qty** analyses, proportional to the whole BOQ). If the line has no rate analysis you get **Rate Analysis Missing !** (Rate analysis is missin please reconfigure to add entries !). Repeat for each sub type.

### Tabs

**Materials**, **Equipments**, **Labours**, **Overheads**. Columns include **Budget Qty.** (number of BOQ units covered), **Qty.** (you may reduce it), **Forecast Qty.** (what is still unallocated to work orders), **Remain Qty.** (quantity not yet consumed by completed work orders), cost, tax, total and **Per BOQ RA. Qty.**. Labours use hours. Equipment lines have a **Type** (Depreciation Cost, Investment/Interest Cost, Tax, Rent, Other). Quantities of materials, equipment and overheads are whole numbers.

Bottom: **Actual Cost** (from completed work orders) and **Total Cost** by category.

### Statuses and approval flow

**Draft** > **Department Approval** > **Waiting Approval** > **Approve** > **Approved** > **In Progress** > **Complete**.

- **Department Approval** needs at least one line: Please add at least one item from one of these:material, equipment, labour, or overhead.
- **Approve** and **Reject** (Manager and Department).
- **Reject** > **Reset to Draft** to correct and resubmit.
- **In Progress** (Approved).
- **Cancel** from Draft, Reject and In Progress.
- **Complete** (In Progress): all work orders of the phase must be Complete: Please complete all work orders related to this phase. A phase without work orders can be completed.
- **Create Work Order** (In Progress, asks confirmation): opens a Work Order form pre-filled with the phase's remaining forecast quantities. Edit the quantities, then save.

Smart buttons: **Work Orders** and **Material Requisitions**. You cannot delete a phase with work orders (This phase has associated work orders. Please delete the work orders to proceed with deleting this phase.) or a completed phase (You cannot delete completed project phase.).

A cron job can fill an empty **Start Date** of phases with the creation date; it is installed inactive (section 18).

## 10. Work orders

**Purpose:** a concrete job to execute, with its resources and a task for time tracking. **Where:** **Construction > Executions > Work Orders**, created only from a phase with **Create Work Order**.

### Header fields

**Sequence** (number), **Title** (required), **Project**, **Sub Project**, **Company**, **Warehouse** (of the sub project), **Start Date** and **End Date** (required), **Created By**, **Work Type** and **Project Phase(WBS)** (read-only).

### Status bar (Work Order state)

**Draft**, **Material Request**, **Material Arrived**, **In Progress**, **Complete** (and Cancel). The code also holds an approval field on work orders but no screen uses it.

Buttons:

- **Material Request** (Draft, only when at least one material has a quantity): creates the material request (section 11) and moves the work order to **Material Request**. Without materials the button shows a message: Add Material to Create Material Request.
- **In Progress** (Manager and Department): from **Material Arrived**; or from **Material Request** after the partial arrival button **Start Work Order** on the material request; or from **Draft** when the work order has no materials.
- **Complete** (In Progress): see below.
- **Reset to Draft** (Cancel).

### Task Details tab

**Task Title** and **Task Description** (required), **Assignees**. When the work order is saved a task is created in the sub project's Odoo project, with the end date as deadline, and the field **Task** shows it. Timesheet hours appear on the **Timesheet** smart button (section 15).

### Required Materials

Lines (read-only except quantity, in Draft): **Work Sub Type**, **Material**, **Description**, **Qty.**, **Used Qty.**, **Remain Qty.**, **Unit of Measure**, price, **Taxes**, total. After the material request the quantities are locked.

- **Create Consume Order** (In Progress, asks confirmation) creates a consume order for the materials with remaining quantity (section 13). If nothing is left: There is not remain qty !.
- A counter button shows the existing consume orders.
- **View Partial Arrived Material** shows the lines already received when the work order was started with a partial arrival.

### Required Equipments, Labours, Overheads

Each line has a **Vendor** (required, you choose it), cost and tax. Equipment lines also have **Type**.

- **Create Subcontracts** (In Progress): creates one sub-contract per line that has none yet (section 13); labour lines created from timesheet billing are skipped. The sub-contract number and its status appear on the line, and a counter button opens the contracts.
- Labour lines created by **timesheet billing** have an **Internal Bill** and a **Timesheet** button instead of a cost.
- The totals **Equipment Cost**, **Labour Cost**, **Overhead Cost** show under each tab.

### Smart buttons

**Timesheet** (hours), **Purchase Order**, **Bills**, **Delivery Orders** (the consume deliveries).

### Completing a work order

Press **Complete**. The app checks that:

- there is at least one consume order and all consume orders have quality status **Approve**;
- there is at least one equipment, one labour and one overhead sub-contract and all are **Done**.

Otherwise it shows: Please Complete Consume Order / Equipment Subcontract / Labour Subcontract / Overhead Subcontract to complete work order. Note that, as built, a work order needs all four kinds to exist; a work order without any equipment, for example, cannot be completed through the normal buttons, so keep at least one line of each kind or discuss it with your administrator.

Only **Complete** work orders count in the phase actual cost and the budget spent.

### Deleting

You cannot delete a completed work order (You can not delete completed work order.), a work order with a material request (Delete the material requisition to delete this work order.), consume orders or sub-contracts (messages starting Delete all ...).

## 11. Material requests

**Purpose:** get the materials of a work order to the project warehouse by purchase or internal transfer. **Where:** **Construction > Executions > Material Requests**. Created from the work order. Search filter **Back Orders**; the side panel filters by status.

### Stages

**Draft** > **Waiting Department Approval** > **In Progress** > **Ready for Delivery** or direct > **Material Arrived**. Other values: **Reject**, **Internal Transfer**, **Cancel**.

### Step by step

1. In Draft, check the lines (**Material Requisition** tab: **Work Sub Type**, **Material**, **Qty.**) and fill **Department Manager** (users with the Construction Department role). Fill **Description / Justification**.
2. **Department Approval**: it needs managers selected (Please select department managers to send for approval.), sends the e-mail template to them and moves to **Waiting Department Approval**.
3. The approver opens the request and can **Reject** (section below) or prepare the lines before approving:
   - For each line choose **Pickup / Delivery Warehouse** and **Operation Type**: **Purchase Order**, **Internal Transfer** or **Back Order**. The column **Forcast Qty.** shows the forecast stock of the product in that warehouse.
   - Press **Validate** (one line) or **Validate All**. The button only appears for lines whose forecast is lower than the quantity. Without warehouse or operation type: Please Select warehouse or operation Type to validate.
   - Validating a **Purchase Order** line creates a line in the **Material Purchase** tab with the last purchase price or the product cost. An **Internal Transfer** line creates a line in the **Internal Transfer** tab (nothing if the pickup warehouse is already the project warehouse). A **Back Order** line, when the requested quantity is higher than the forecast, creates an **Internal Transfer** line for the available (forecast) quantity and keeps the missing part as **Back Order Qty.**.
4. **Approve**:
   - If every line has a forecast quantity at least equal to the requested quantity, the request goes straight to **Material Arrived** and the work order becomes **Material Arrived**. No stock is moved by this shortcut; make sure the stock really is at the project warehouse.
   - Otherwise all lines must be validated (Please Validate Lines to Approve Order) and the stage becomes **In Progress**.

### Purchase

In **In Progress**, open the **Material Purchase** tab and for each line fill **Delivery Warehouse**, **Vendor** and **Price**. The price is proposed from the vendor price list, then the last purchase price, then the product cost.

- **Create PO**: creates one purchase order (draft) per vendor and delivery warehouse. It checks: Please Select Warehouse or Vendor in Material Purchase, then Price must greater than zero to create Purchase Order. If the warehouse has no incoming operation type: Invalid Warehouse Operation Type !. The product's **Last Purchase Price** is updated.
- Confirm and receive the purchase orders in the standard Purchase and Inventory apps. The column **Status** of each line becomes **Incomplete**, **Partial Complete** or **Complete** from the receipts. The smart buttons **Purchase Order**, **Bills** and **Delivery Orders** open them.
- **Start Work Order** (partial arrival): visible when at least one purchase line is received but not all. It lets the work order go **In Progress** before the full delivery.
- **Add to Internal Transfer**: for purchase lines delivered to a warehouse that is not the project warehouse, adds them to the **Internal Transfer** tab.
- **Ready for Delivery**: when all purchase lines are received (or there are none). If there are internal transfer lines, each one needs a **Delivery Warehouse** (Please Select Warehouse in Internal Transfer) and lines coming from purchase must have been added (Please add purchase order line to internal transfer). With no transfer lines the request goes to **Material Arrived** and the work order too; otherwise the stage becomes **Ready for Delivery**.
- **Create Internal Transfer** (Ready for Delivery): creates the internal transfer document (section 12).
- **Draft** (Ready for Delivery or rejected with resubmit allowed) reopens it.

### Back orders

After validation, **Create Back Order** (visible when at least one line is **Back Order** and the request is not itself a back order): requires all lines to be validated (Please Validate Lines to Create Back Order). It creates a new material request, already **In Progress**, with the missing quantities in its **Material Purchase** tab. The two requests reference each other (**Material Requisition Ref.** and **Back Order**).

### Rejection

**Reject** (Waiting Department Approval) opens **Requisition Reject Reason**: type the **Reject Reason** (required) and optionally switch on **Allow Resubmit**; press **Reject Requisition**. The stage becomes **Reject** and the reason shows in the **Reject Reason** tab. If resubmission was allowed, the **Draft** button reopens the request.

### Deleting

Not allowed when purchase orders exist (Purchase Order are created for this material requisition please delete it first.), when it is **Material Arrived** (You cannot delete completed material requisition.), or **Ready for Delivery** or **Internal Transfer** (You cannot delete ready for delivery and internal transfer material requisition.). A purchase line with a purchase order cannot be deleted (You can not delete material purchase line after creating purchase order).

### Typical mistakes

- Forgetting the **Department Manager**.
- Leaving prices at zero before **Create PO**.
- Creating purchase orders for a warehouse without an incoming operation type.
- Assuming the shortcut to **Material Arrived** moves stock.

## 12. Internal transfers, scrap orders, delivery orders

### 12.1 Internal Transfers

**Where:** **Construction > Operations > Internal Transfers** (Manager and Department). Created from a material request with **Create Internal Transfer**.

Fields: **Title**, project data, **Date**, **Created By**, work order, phase, **Material Requisition**, and the tab **Additional Info** (**Vehicle Details**: Vehicle No, Name, Model; **Driver Details**: Driver Name, Phone). The tab **Internal Transfer** lists each product with **Pickup Warehouse**, **Delivery Warehouse**, quantity, forecast and the delivery order status.

Statuses: **Draft** > **In Progress** > **Done** (or **Cancel**).

1. **Ready for Transfer** (Draft, needs lines): status **In Progress**; the material request becomes **Internal Transfer**.
2. **Create Internal Transfer** (In Progress, inside the **Internal Transfer** tab): creates and confirms one standard internal transfer (delivery order) per pickup and delivery warehouse pair. If the pickup warehouse has no internal operation type: Invalid Warehouse Operation Type !.
3. Process the transfers: use the smart button **Delivery Orders** and press **Validate** on each (reserve stock first if needed).
4. **Done** appears when all delivery orders are done: the request becomes **Material Arrived**, the work order becomes **Material Arrived** and the work order opens.
5. **Cancel** (In Progress, before delivery orders are created, asks confirmation): cancels the transfer and the request.
6. **Create Forward Transfer** (Done, if some lines were delivered to a warehouse other than the request's warehouse): creates a second transfer, already In Progress, moving those goods from the intermediate warehouse to the project warehouse. Dashboard tile **Forward Transfer** counts them.

You cannot delete a transfer that has delivery orders (Delivery Orders are created for this internal transfer please delete it first.) or is In Progress or Done (You cannot delete 'in progress' or 'completed' internal transfer.).

### 12.2 Scrap Orders

**Where:** **Construction > Operations > Scrap Orders**. Used to sell or value leftover material, equipment or overhead of a work order.

1. **New**: choose **Vendor** (the buyer), **Work Order**, **Date** and a **Note**. The lines are pre-filled with the materials, equipment and overheads of the work order, quantity 1.
2. On each line set **Scrap of** (Material, Equipment, Overhead), the product, **Qty.** and the **Value** per unit; **Total Value** is computed. Delete the lines you do not need.
3. **Create Invoice**: creates and posts a customer invoice to the partner for the lines (no tax). The invoice number appears in the **Invoice** field.

The scrap order does not move stock; it only creates the invoice.

### 12.3 Delivery Orders

**Where:** **Construction > Operations > Delivery Orders**. This is the standard list of all stock transfers of Odoo (receipts, internal and deliveries), not only the construction ones. Construction records add a reference to the internal transfer, the consume order or the material consume order. Validating a transfer that belongs to an internal transfer returns you to the internal transfer form.
## 13. Sub-contracts (equipment, labour, overhead) and quality checks

### 13.1 Sub-contracts

**Purpose:** pay the vendor of equipment, labour or overhead in instalments (running bills), each one quality-checked. **Where:** **Construction > Contracts > Equipments**, **Labours**, **Overheads** (Manager, Department and QC User). Records are created from the work order with **Create Subcontracts** (section 10), so the **New** button is not the normal way.

Header: **Sequence** (ES/, LS/ or OS/ number), a radio **Type** with **Bill** or **Purchase Order** (how each instalment will be paid; only editable in Draft), and a **Complete Billing** progress bar.

Main fields (read-only, copied from the work order line): **Title**, **Vendor** (**Contractor** for labour), **Equipment** or product, **Work Type**, **Work Sub Type**, cost per unit (**Estimation Cost** or **Cost / Hour**), the **Type** of cost for equipment, **Tax**, project data. **Calculation**: **Qty.** (**Hours** for labour), **Total Cost**, **Remaining Qty** (**Remaining Hours**), **Remaining Amount**.

Stages: **Draft** > **In Progress** > **Done**.

- **In Progress** (Draft): required before you can add bill lines (the list is read-only in Draft).
- **Done** (In Progress): only available when **Complete Billing** is 100 percent, that is when the whole amount has been billed.

### 13.3 Instalment lines (tab Subcontract Bills/PO)

Each line is a running-account (RA) bill.

1. Add a line: **Date**, **Qty.** (or **Hours**), optional **Retention(%)**. The app computes the **Amount** = (unit cost + tax) x quantity, the **Percentage** of the contract, the **Retention Amount** = amount x retention percent, and the **Total Amount** = amount minus retention.
2. Press **QC Request** (Manager and Department). The quality status moves from **Draft** to **Department Approval**.
3. A reviewer (Manager, Department or QC User) presses **Approve** or **Reject**. Approve reduces the remaining quantity of the contract and records the **QC Responsible**. If the quantity left is not enough: Please check remain qty before creating bill / purchase order !. Reject shows a reason field (**Remark** or **Reject Reason**); **Reset to Draft** lets you correct and resend.
4. **Create Bill/PO** (Manager and Department, status **Approve**): creates a **draft vendor bill** (type Bill) or a **draft purchase order** (type Purchase Order) to the vendor with one line of quantity 1 at the **Total Amount** (no tax added, because tax is already included), and reduces the **Remaining Amount** by the line amount. The bill or purchase order number and, for bills, the payment status appear in the line.
5. Post and pay the bill in Accounting, or confirm the purchase order in Purchase.
6. When all quantity has been billed, press **Done** on the contract.

Retention is deducted from each bill; the module has no separate step to release the retained amount later, so handle it manually in Accounting.

Rules and messages:

- The sum of the non-rejected line quantities cannot exceed the contract quantity: Quantity should be less than total qty. (Hours should be less than total hours for labour).
- Quantity or hours must be above zero: Quantity should be greater than 0 ! / Hours should be greater than 0 !.
- Retention cannot be negative: Retention Percentage cannot be negative.
- A line can only be deleted while the quality status is Draft: You can't delete until Quality Check status is in Draft.
- A contract with bills or purchase orders cannot be deleted: Bills are created for this sub contract please delete it first. / Purchase order are created for this sub contract please delete it first.

Printing: a **Work Completion Certificate** can be printed from the contract (section 17), only when the contract is **Done**.

### 13.2 Quality Checks menu

**Where:** **Construction > Quality Checks > Equipments**, **Labours**, **Overheads**, **Materials**.

- **Equipments**, **Labours**, **Overheads** list the instalment lines of all contracts, with filters by status and group-by **Contract**, **QC Responsible** and **Date**. They are for the QC reviewer: open a line and use **Approve** or **Reject** (the same buttons as above). The **New** button is hidden.
- **Materials** lists the **Consume Orders** (menu visible to Manager, Department and User, but its parent menu is hidden from the User role, so Construction Users reach consume orders from the work order instead).

### 13.4 Consume orders (material quality check)

A consume order records the materials actually used on site from the project warehouse.

1. On a work order that is **In Progress**, in **Required Materials**, press **Create Consume Order**. A form opens with a line per material that still has remaining quantity (**Qty.** proposed = **Remain Qty.**). Lower the quantities to what was really used. A quantity above the remaining one gives: Qty should be less than remain Qty.
2. **QC Request** (Draft). The status becomes **Department Approval**. Optionally write a **Remark** while in Draft.
3. **Approve** (Manager and Department): the **Used Qty.** and **Remain Qty.** of the work order lines are updated, and the **QC Responsible** is recorded. If the remaining quantity is not enough: Check material remain qty before processing !. **Reject** (with a **Reject Reason**), **Reset to Draft** (after reject or cancel) and **Cancel** are also available.
4. **Create Consume Order** (Manager and Department, after approve): creates a standard delivery order from the warehouse stock to a **Consume Location** (created automatically as "Consume Location/<warehouse name>" the first time). It opens the delivery; validate it to take the stock out. The status of the transfer shows on the consume order. If the warehouse has no delivery operation type: Invalid Warehouse Operation Type !.
5. The work order can be completed only when its consume orders are **Approve**.

A consume order cannot be saved without lines (Please add material consume line !) and cannot be deleted unless it is Draft (You can't delete until Consume order is in Draft).

### Typical mistakes

- Trying to add bill lines while the sub-contract is still **Draft**.
- Forgetting that labour and overhead bills are tagged with a Source Ref. in the purchase and bills lists; for labour the module marks the source as **Equipment**, so use the contract number to trace them.
- Approving a consume order before checking the real quantity used.

## 14. Progress / RA billing and invoicing

The module has three ways to produce an invoice or bill. They are different documents.

1. **Progress Billing** (customer): an invoice to the customer for the work, built from phases and work orders.
2. **Sub-contract bills** (vendor): instalments, section 13.
3. **Timesheet bills** (vendor): section 15. Also the **Insurance** and **Extra Expense** bills of the sub project and the **Scrap Order** invoice.

### Progress Billing

**Where:** the **Progress Bills** smart button of a sub project, or the **Progress Billing** smart button of a project (list, grouped by sub project).

Important limitation: in this version there is no Progress Billing menu and both smart buttons open the list with the **New** button hidden. I found no other button that creates a progress bill. Existing records can be opened and processed as described below; if you need to create new ones, ask your administrator to enable creation. Until then, customer invoices can still be created manually in Accounting.

Form fields:

- **Title**, **Construction Project** (the sub project), **Date**.
- **Customer** (required).
- **Invoice Type**: **Type Wise Invoice** (one invoice per category) or **Single Invoice** (one invoice with sections).
- **Phases & Work Orders**: choose the **Phases** (of the sub project) and then the **Work Orders** (of those phases).
- **Include Work Order Lines ?**: tick **Material Lines**, **Equipment Lines**, **Labour Lines**, **Overhead Lines**. The tabs **Materials**, **Equipments**, **Labours**, **Overheads** fill with a section per work order and lines (product, description, quantity, **Unit Price**, taxes, phase and work order references). The unit price comes from the work order cost; edit it to your selling price. Changing the work orders or the ticks recreates the lines.
- Tab **Others**: add any extra product, section or note line.
- Totals per category and **Total Amount**.

Statuses: **Draft** > **In Progress** > **Complete**, with **Cancel**.

- **In Progress** (Draft): freezes the header.
- **Create Invoice** (In Progress, asks confirmation): creates the draft customer invoice(s) from the lines (**Type Wise Invoice** makes one invoice for each non-empty category, named by the category in the field Bill Ref.; **Single Invoice** makes one invoice with a section per category). Section and note lines are not invoiced. The status becomes **Complete**.
- **Cancel** (In Progress) and **Reset to Draft** (Cancel or In Progress).
- Smart button **Invoices** opens the generated invoices. A complete progress bill with invoices cannot be deleted.

After creating, open the invoices from the smart button, review them, confirm and send them in Accounting as usual.

## 15. Tasks and timesheets

### Tasks

Every work order creates a task in the Odoo project linked to the sub project (named "<sub project>'s Project"), with the task title, description, assignees and the work order end date as deadline. The task also keeps the **Work Order** and **Construction Project** fields.

- **Where to find them:** **Construction > Tasks** (Manager only; kanban, list, form, calendar, pivot, graph), or the **Tasks** smart button of the sub project, or the standard Project app.
- The **Inspection Tasks** smart button of the sub project lists tasks flagged as inspection tasks. The task form shows an **Is Inspection Task** field when it is set; I found no button that creates such tasks, so they appear only if flagged elsewhere.

### Timesheets

1. The assignee or any user with timesheet access logs hours on the task (the **Timesheets** tab of the task, or the Timesheets app, or the work order smart button **Timesheet**).
2. In the timesheet list the app adds **Construction Project**, **Job Order**, **Hourly Cost** and **Total Amount** (Total Amount visible to Managers only). Lines are orange while not validated and green when validated. Filters: **Pending Validation**, **Validated**; group by **Construction Project** and **Job Order**.
3. **Validate** (Manager only): the green check button on each line, or select several lines and use **Actions > Validate Timesheets**.

### Billing the timesheets (internal labour paid through a vendor bill)

1. In the timesheet list select the validated lines of **one** work order and use **Actions > Timesheet Bill**.
2. The window **Timesheet Bill** shows the lines with **Hourly Cost**, **Qty** and **Total Amount**. Fill **Vendor** (required, for example the employee as a supplier) and check the **Timesheet Product** (defaults to the Settings value) and the **Date**. **Sub Category** is optional and offers the sub types of the work order labour lines.
3. Press **Create Bill**. A draft vendor bill is created with one line per timesheet (description "Employee : ... Task : ..."), quantity = hours and price = the employee **Hourly Cost**, with no tax. The timesheet lines get the bill reference. A labour line marked as internal is added to the work order (**Required Labours**, **Internal Bill** and **Timesheet** button).

Messages: **Please select timesheets with one Work Order** when you mixed work orders, and **All timesheets bill are created or you timesheets are not validated.** when nothing is billable (not validated, already billed or no work order). The hours are billed at the employee hourly cost, so the employee must have an **Hourly Cost**.

## 16. Gantt view

**Where:** open a project and press the smart button **Project Gantt**.

What it shows: a read-only tree **Project > Sub Projects > Phases > Work Orders**, with columns **Orders**, **Start date**, **End date**, **Duration**, and coloured bars on a timeline. Only items that overlap the displayed period appear.

Controls:

- **Today** returns to the current period; the arrows move to the previous or next period.
- The scale selector offers **Day**, **Week**, **Month**, **Year** (default Year) and the current range is displayed next to it.
- Click the name of a sub project, phase or the project to open it. Click a work order to open a small window with **View Work Order** and **View Task** (if it has a task).

The chart cannot be edited by dragging. The shaded part of each bar is a fixed display value in the code and does not represent real progress; use the progress pie of the sub project and the budget for that.

## 17. Reports and printouts

- **Budget Report** (PDF): on a budget, **Print > Budget Report**. Shows project details (project, sub project, dates, company, responsible), budget details (**Total Budget**, **Utilization(%)** and amount) and for every budget line the work type, sub type, quantities, price per quantity, untaxed amount, tax, total budget, remaining budget, used quantity, utilization percentage and the four spent amounts.
- **Print Budget Excel Report** (Excel .xls): button on the sub project in the Construction and Handover stages. The file "Budget Report.xls" downloads. The first sheet **Budget Details** has the project data and one row per budget line (BOQ and additional quantities, rate analysis, price, untaxed, tax, total budget, material/equipment/labour/overhead spent, remaining and utilization). It then adds one sheet per budget line named "Work Type(Work Sub Type)", listing the completed work order lines for materials, equipment, labour and overheads with vendors, quantities and totals. Excel limits sheet names to 31 characters; keep work type and sub type names short, otherwise the export may fail (I could not test this).
- **Work Completion Certificate** (PDF): on an equipment, labour or overhead sub-contract, **Print > Work Completion Certificate**. Only for contracts in **Done**; otherwise the page shows: Please Complete Subcontract to print work completion certificate. The certificate states the project and sub project, the task title, the work order number and the completion date, with a customer comment line and signature lines.

Other documents (purchase orders, bills, invoices, delivery orders) use the standard Odoo printouts.

## 18. Notifications and automation

- **Material request approval e-mail**: pressing **Department Approval** on a material request sends the template "Approval Needed for New Material Requisition <number>" immediately to the e-mail addresses of the selected **Department Manager** users. It lists the reference, title, description, project and sub project. The sender is the company e-mail. Configure an outgoing mail server; users without an e-mail address on their contact receive nothing.
- **Chatter notes**: a BOQ change request posts a note to the budget responsible; approving a material request posts a note to the approver; most records are tracked (status, project, dates).
- **Scheduled action** "Construction Management : Phase Start Date Adjustment": runs daily and sets the **Start Date** of phases that have none to their creation date. It is installed **inactive**; a Manager can activate it in **Settings > Technical > Scheduled Actions** (developer mode).
- **Activities**: the project, sub project, budget, phase, work order and material request forms have the standard activity (to-do) panel.
- **On-screen messages**: many buttons answer with a short notification (for example "Please add BOQ Line to create Budget.") instead of an error. These are warnings, not failures: read and correct.

## 19. A complete worked example

Scenario: build **Villa A** of the project **Al Noor Compound**. One BOQ item: 100 m3 of foundation concrete. All amounts are in your company currency, without tax to keep it simple.

### Setup (one time)

1. **Work Sub Types**: add **Foundation Slab**. **Work Types**: add **Civil Works** with sub type Foundation Slab.
2. Products: Material **Concrete C30** (cost 80), Material **Rebar Bundle** (cost 20), Equipment **Concrete Pump** (service, cost 5), Labour **Mason Hour** (service, cost 6 per hour), Overhead **Site Supervision** (cost 3).
3. Employees: add engineer **Omar** and set his **Hourly Cost** to 6 if you will bill timesheets. Vendors: **ReadyMix Co** (materials, pump, supervision) and **Builders Ltd** (labour).
4. Users: give the engineer the **Construction User** role and the approver the **Construction Manager** role.

### Project and sub project

1. **Construction > Projects > New**. **Title** Al Noor Compound, **Warehouse** Main Warehouse, **City** Riyadh, **Start Date** 2026-01-01, **End Date** 2026-12-31. Save, press **In Progress**.
2. Press **Create Sub Project**: **Title** Villa A, **Code** VA. The sub project opens (Draft).
3. In the sub project: on the **BOQ** tab add a row **Work Type** Civil Works, **Work Sub Type** Foundation Slab, **Qty.** 100. Press **Planning**.
4. Press **Warehouse Selection**, choose **Create new warehouse**, name Villa A Store, code VAS, and press **Create**. (Or use the existing warehouse.)
5. Press **Create Budget**: **Title** Villa A Budget, **Responsible** the project manager. A budget is created with one line, 100 BOQ Qty.

### Rate analysis and budget approval

1. **Construction > Budgets**, open Villa A Budget, press **Budget Lines**. In the list press **Create Rate Analysis**.
2. **Title** Foundation concrete RA, **Project** Al Noor Compound, **Sub Project** Villa A, **Work Type** Civil Works, **Work Sub Type** Foundation Slab, **Unit** m3, **Type** Qty per Unit. Material tab: Concrete C30 qty 1 sale price 80; Rebar Bundle qty 1 sale price 20. Equipment tab: Concrete Pump qty 1 price 5. Labour tab: Mason Hour qty 2 price 6. Overhead tab: Site Supervision qty 1 price 3. Total per m3 = 120. Save.
3. In the budget line choose **Rate Analysis** Foundation concrete RA. **Total Budget Amount** = 100 x 120 = 12,000.
4. On the budget press **Department Approval**; then, as a Manager, **Approve**.

### Procurement and construction

1. On the sub project press **Procurement** (a warehouse and a budget exist), then **Start Construction**.
2. Press **Create Project Phase (WBS)**: **Title** Foundations, **Start Date** 2026-02-01, **Work Type** Civil Works, **End Date** 2026-04-30. The phase opens as VA/00001.
3. Press **Create Phase(WBS) Entries**: **Work Sub Type** Foundation Slab, **BOQ Qty** 100, **Create Entries**. The tabs show concrete 100, rebar 100, pump 100, labour 200 hours, supervision 100; total cost 12,000.
4. **Department Approval**, then as Manager **Approve**, then **In Progress**.
5. Press **Create Work Order** (confirm). In the form set the first quantities to 40 m3 of work: concrete 40, rebar 40, pump 40, labour 80 hours, supervision 40. Fill **Title** Slab pour 1, dates, **Task Title** Pour slab, **Task Description** and **Assignees** Omar. For each equipment, labour and overhead line choose the **Vendor**. Save: VA/WO/00001 with its task.

### Materials

1. On the work order press **Material Request**. MREQI/00001 opens.
2. In **Department Manager** select the approver, press **Department Approval** (the e-mail is sent).
3. The approver opens it: for each line set **Pickup / Delivery Warehouse** Villa A Store and **Operation Type** Purchase Order (stock is 0, so the forecast is lower than the quantity); press **Validate All**, then **Approve**. Stage **In Progress**.
4. On the **Material Purchase** tab set **Vendor** ReadyMix Co and check the prices (80 and 20). Press **Create PO**.
5. In Purchase, confirm the PO and receive the goods in Inventory (Villa A Store). The line status becomes **Complete**.
6. Back on the request press **Ready for Delivery**. Because the delivery warehouse is the project warehouse there is no transfer, so the request becomes **Material Arrived** and the work order too.

### Execution

1. On the work order press **In Progress**.
2. Equipment, labour and overhead tabs: press **Create Subcontracts** on each.
3. In **Required Materials** press **Create Consume Order** (confirm), keep 40 and 40, **QC Request**, then as Manager **Approve**, then **Create Consume Order**; validate the delivery.
4. Open **Construction > Contracts > Equipments** and the pump contract ES/00001. Press **In Progress**. Add a line: **Qty.** 40, **Retention(%)** 0. **QC Request**, **Approve**, **Create Bill/PO** (type Bill). A draft vendor bill of 200 is created; confirm and pay it in Accounting. Complete Billing is 100 percent: press **Done**. Repeat for labour (80 hours, 480) and overhead (40, 120).
5. Timesheets: Omar logs 80 hours on the task. The Manager validates them and, in **Actions > Timesheet Bill**, creates the vendor bill (optional).
6. On the work order press **Complete** (all consume orders approved and all sub-contracts done).
7. Check the budget: **Material Spent** 4,000 (concrete 3,200 + rebar 800), **Equipment Spent** 200, **Labour Spent** 480, **Overhead Spent** 120; remaining 7,200; utilization 40 percent.

### Close and bill

1. Repeat work orders until the phase is finished, then on the phase press **Complete** (all work orders complete).
2. On the sub project press **Handover**, then on the project press **Complete** (all sub projects handed over).
3. Billing: open the progress bill of Villa A (if one exists, see the limitation in section 14): customer, **Type Wise Invoice**, choose the phase and work orders, tick the four line categories, adjust **Unit Price** to your selling price, **In Progress**, **Create Invoice**, then open the invoices from the **Invoices** button. If no progress bill is available, create the customer invoice manually in Accounting.
4. Print the **Work Completion Certificate** from each sub-contract and the **Budget Report** from the budget.

## 20. Common errors and what to do

The messages are shown exactly as in the app.

- **Please create at least one sub project !.** : the project has no sub project; create one first.
- **Some sub project is not handover yet please handover to complete project.** : press **Handover** on every sub project first.
- **Please choose a warehouse to proceed to the next stage of construction process** : use **Warehouse Selection** before **Procurement**.
- **Please create a budget to proceed to the next stage of construction process** : use **Create Budget**.
- **Please add BOQ Line to create Budget.** : fill the BOQ tab first.
- **Duplicate work type and sub work type pair found.** : the BOQ has the same pair twice; merge the lines.
- **A line with work type '%s' and subtype '%s' already exists.** : the BOQ change request inserts a pair that exists; use **Update BOQ Line Qty**.
- **Please complete all the phases related to this project to handover this project.** : complete or cancel the open phases.
- **Budget is created for this sub project, delete it first.** and **Phases are created for this sub project, please delete it first.** : you cannot delete the sub project.
- **You cannot delete budget while in 'Approved', 'In Progress' and 'Complete' stage** : reset to draft or cancel instead.
- **Some budget line rate analyses are pending. Please add the rate analysis.** : every budget line needs a **Rate Analysis** before a phase can be created.
- **Invalid start date. Must be within sub project start and end dates.** and **Invalid end date. Must be within start date and sub project end date.** : correct the phase dates.
- **Rate Analysis Missing !** (Rate analysis is missin please reconfigure to add entries !) : the budget line of the chosen work type and sub type has no rate analysis.
- **Please add at least one item from one of these:material, equipment, labour, or overhead.** : create phase entries before **Department Approval**.
- **Please complete all work orders related to this phase.** : finish the work orders first.
- **This phase has associated work orders. Please delete the work orders to proceed with deleting this phase.** and **You cannot delete completed project phase.**
- **Material already added !** / **Equipment already added !** / **Labour already added !** / **Overhead already added !** : the same product twice in a rate analysis or template.
- **Please select at least one: Material, Equipment, Labour, or Overhead.** : a rate analysis needs one availability box on.
- **Please add material !** / **Please add equipment !** / **Please add labour !** / **Please add overhead !** : a ticked template category is empty.
- **Add Material to Create Material Request** : the work order has no material lines.
- **Please select department managers to send for approval.** : fill **Department Manager** on the material request.
- **Please Select warehouse or operation Type to validate.** : fill **Pickup / Delivery Warehouse** and **Operation Type**.
- **Please Validate Lines to Approve Order** and **Please Validate Lines to Create Back Order** : press **Validate All**.
- **Please Select Warehouse or Vendor in Material Purchase** and **Price must greater than zero to create Purchase Order.** : complete the purchase lines.
- **Invalid Warehouse Operation Type !** : the warehouse lacks the incoming, internal or delivery operation type; add it in Inventory.
- **Please Select Warehouse in Internal Transfer** and **Please add purchase order line to internal transfer** : complete the transfer tab before **Ready for Delivery**.
- **There is not remain qty !** : all materials are already consumed.
- **Qty should be less than remain Qty.** / **Check material remain qty before processing !** / **Please add material consume line !** : check the consume order quantities.
- **Please Complete Consume Order / Equipment Subcontract / Labour Subcontract / Overhead Subcontract to complete work order** : see section 10.
- **Quantity should be less than total qty.** / **Hours should be less than total hours** / **Quantity should be greater than 0 !** / **Hours should be greater than 0 !** : sub-contract line quantities.
- **Please check remain qty before creating bill / purchase order !** : the approved quantity exceeds what is left.
- **Retention Percentage cannot be negative**.
- **You can't delete until Quality Check status is in Draft** and **You can't delete until Consume order is in Draft**.
- **Please Complete Subcontract to print work completion certificate.** : the contract is not Done.
- **Stakeholder already added !**, **Percentage cannot zero or negative !**, **Percentage cannot exceed the limit of 100%.**
- **Longitude values must be float.**, **Latitude values must be float.**, **Longitude must be in range of -180 to 180**, **Latitude must be in range of -90 to 90**, **End date should be greater than start date.**, **! Enter Proper Longitude and Latitude Values**.
- **Please select timesheets with one Work Order** and **All timesheets bill are created or you timesheets are not validated.**

## 21. Tips and best practices

- Prepare the master data first (section 3) and give every sub project a short unique **Code**.
- Complete the BOQ before **Create Budget**; later changes need a change request that the budget responsible must approve.
- Make sure every budget line has a **Rate Analysis** with realistic **Sale Price** values before creating phases, since the budget and the phase lines are built from them.
- Prefer the **Type Qty per Unit** for repeat items; use **Total Required Qty** for lump sums.
- Keep quantities of materials, equipment and overheads as whole numbers; they are integers in the app.
- Create work orders in several slices; the phase **Forecast Qty.** shows what is still unallocated.
- Remember that budget spending, phase actual cost and the Excel report only count work orders in **Complete**.
- Use the **Department Manager** list of material requests wisely; the e-mail goes to them only.
- Always validate timesheets before billing and put the **Hourly Cost** on the employee.
- Lower the default Manager role of new users (section 2).
- Features present in the code but not reachable from normal menus in this version: Construction Departments, Material Templates, the two "Import Material" windows, creating Progress Billings, creating site Documents and creating Inspection tasks.
- Each Odoo project created for a sub project is linked to the construction record; do not delete it.
- Back up before bulk changes; deletion rules are strict and records in progress cannot be removed.

## 22. Glossary

- **BOQ (Bill of Quantities)**: the list of work items and quantities of a sub project.
- **Budget**: the amount allowed for a sub project, one line per work type and sub type.
- **Rate Analysis (RA)**: the breakdown of material, equipment, labour and overhead cost and price per unit of a work item.
- **RA bill (running account bill)**: an instalment of a sub-contract, checked by quality control.
- **Phase / WBS (Work Breakdown Structure)**: the plan of one work type with its estimated resources; also called job cost sheet.
- **Work Order**: a unit of execution inside a phase, with its own task and resources.
- **Material Request / Requisition (MREQ)**: the request to supply the materials of a work order.
- **MRQ PO / Work Order PO**: purchase orders created from material requests or from sub-contracts.
- **Back Order**: the part of a request that cannot be served now and is requested again in a new request.
- **Internal Transfer**: stock movement between two warehouses. **Forward Transfer**: second movement to the project warehouse.
- **Consume Order**: record of materials used on site; creates a delivery to the consume location.
- **Scrap Order**: a sale or valuation of leftover items with a customer invoice.
- **Sub-contract**: an agreement with a vendor for equipment, labour or overhead.
- **Retention**: percentage held back from a sub-contract instalment.
- **Quality Check (QC)**: approval of an instalment or a consume order before it is billed or processed.
- **Progress Billing**: the customer invoice of the work done.
- **Stakeholder**: a partner with a percentage on the project.
- **Handover**: last stage of a sub project, when all phases are complete.
- **Gantt**: the timeline chart of the project.
