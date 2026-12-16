# Trucki (Heavy Truck Transportation) - End User Guide for Odoo 19

This guide explains how to run the daily operations of a heavy truck transportation company with the **Trucki** app in Odoo 19. It is written for dispatchers, fleet and workshop staff, drivers' supervisors, accountants and managers who have never used the app. Everything described here is based on what the app actually does in this version. Where the behaviour is not clear from the application itself, the guide says so.

## 1. Overview and key concepts

Trucki manages the full life of a transport job, from the customer agreement to the profit of each trip. The main chain of records is:

1. **Customer** (a normal Odoo contact) is the company that pays for the transport.
2. **Customer Contract** or **Price List** holds the agreed rates per route (and optionally per trailer type). A contract also holds weighbridge and demurrage rules.
3. **Trip Order** is the customer request: route, cargo, number of trips and agreed rate.
4. **Trip** is one physical journey of one truck head with one trailer and one driver. The trip carries the workflow, the timeline, the weights and the money.
5. **Trip Expenses**, **Fuel Logs**, **Weighbridge Logs**, **Driver Advances** and **Cargo Claims** are attached to the trip.
6. **Revenue, cost and margin** are calculated automatically on the trip from the rate, the payable weight, demurrage, extra charges and the confirmed costs.

Supporting data are the **Fleet** records (truck heads, trailers, drivers, tires, documents, breakdowns) and the **Commercial** records (routes, discharge customers, price lists, contracts).

Key terms used throughout:

- **Truck head** (also called head vehicle or tractor): an Odoo Fleet vehicle that is flagged as **Head Vehicle**. Only truck heads can be selected on trips.
- **Trailer**: a separate record. A trailer is attached to a truck head through a **Head / Trailer Attach** transaction. A trip takes the trailer that is currently attached to its truck head.
- **Payable weight**: the weight on which a per-ton customer is charged.
- **Demurrage** (Arabic: أرضيات): a charge for waiting time beyond the free hours.
- **Margin**: total revenue minus total cost of the trip.

Every document has an automatic reference number, for example TRP-2026-00001 for a trip. Most documents also have a chatter (messages, notes and activities) at the bottom of the form, and the important status changes are tracked there.

The app has the following top menus under **Trucki**: **Dashboard**, **Operations**, **Commercial**, **Fleet** and **Configuration** (managers only).

## 2. Roles and access

Access is controlled by two groups, found under the application privilege **Trucki Transport** on the user form (Settings > Users):

- **Operator**: the daily user. Can see the whole Trucki menu except Configuration. On every Trucki record type can read, edit and create, but cannot delete.
- **Manager**: includes everything an Operator can do, plus deleting records and access to the **Configuration** menu (Load Demo Data, Remove Demo Data). The Odoo administrator is automatically a Manager.

Important points:

- Giving a user the Operator or Manager group also makes them an internal user.
- The **Settings** entry under Configuration is restricted further to Odoo administrators (the Technical "Administration: Settings" right). The Trucki settings block itself is shown to Managers.
- There are no record-level rules: all Operators see all trips, customers and costs of the company. Nothing is hidden per driver or per customer.
- The **Vehicles** menu opens the standard Odoo Fleet vehicles. Whether an Operator may edit vehicles depends also on Odoo Fleet's own access rights. This guide could not verify the exact result for a user who has only the Trucki group, so give such users the Fleet access right too if they cannot open vehicles.
- Only Managers can delete. Operators should cancel records instead of deleting them.

Suggested allocation: dispatchers, workshop staff, supervisors and accountants as Operators; the operations manager and finance manager as Managers.

## 3. Initial setup

### 3.1 Settings

Open **Trucki > Configuration > Settings** (administrator only). The Trucki settings are grouped in blocks:

- **Pricing** block, **Price Contracts By Route Only**: when ticked, a contract rate is matched on route only and the trailer type is ignored. It also forces each route to appear only once per contract (error: With "Price Contracts By Route Only" enabled, each route may appear only once per contract.). When not ticked, the app first looks for a line with the same route and trailer type, then for a line with the same route and an empty trailer type.
- **Pricing** block, **Require POD Before Invoicing**: stored as a setting, but in this version nothing in the app reads it. Invoicing is not part of this version, so it has no effect.
- **Demurrage & Fuel** block, **Demurrage**: **Demurrage Free Hours** (default 4) and **Demurrage Rate / Hour**. These are used when the trip's contract has no value of its own. Note that a free-hours value of 0 is treated as 4.
- **Demurrage & Fuel** block, **Default Fuel Price / Liter**: proposed as the price on a new fuel log when the price is empty.
- **Alerts** block, **Document Expiry Alert (days)** (default 30): used for the driver documentation status (Valid, Expiring Soon, Expired).
- **Alerts** block, **Service Alert Threshold (KM)** (default 500): the distance before the next service at which the daily service alert is raised.

Press **Save** after changes.

### 3.2 Demo data

Under **Trucki > Configuration** a Manager has two actions:

- **Load Demo Data** creates a complete sample company: customers, routes, trucks, trailers, drivers, contracts, about 56 completed historical trips with fuel, weighbridge and expenses, live trips at every stage, claims, documents, tires and breakdowns. It then shows a message and reloads the page. If demo data is already loaded it refuses: Demo data is already loaded. Use "Remove Demo Data" first to reload.
- **Remove Demo Data** deletes every demo record. Records that are referenced by your own data cannot be removed and are counted in the message (n could not be removed (used by your own data).).

Use demo data only for training on a test database. Do not load it on a database where real customers and vehicles are already entered, because it also creates customers, vehicle brands and models, and vehicles.

### 3.3 Numbering sequences

Numbers are generated automatically (the year is part of most prefixes):

- Route RTE-0001, Discharge Customer DC-00001, Contract CTR-year-0001, Trip Order TO-year-0001, Trip TRP-year-00001.
- Trip Expense EXP-year-0001, Fuel Log FUEL-year-0001, Weighbridge Log WB-year-00001, Driver Advance ADV-year-0001, Cargo Claim CCL-year-0001.
- Breakdown Report BDR-year-0001, Document Tracker DOC-year-0001, Head / Trailer Attach HTA-year-0001, Tire Assignment Log TIRE-LOG-year-0001.

Trailers, drivers, tires and price lists have no automatic number; they are identified by plate, name, serial number and price list name. Sequences can be adjusted by an administrator in the technical settings of Odoo; ordinary users never need to.

### 3.4 Accounts and currency

The app depends on the Odoo Accounting app, but this version does not create any accounting entries. All amounts are in the company currency (shown beside amounts). Make sure the company currency is correct before entering rates. The **Driver Advance** record has a **Journal Entry** field that the app never fills. Accounting integration and invoice creation are not available (see section 19).

### 3.5 Recommended order of data entry

1. Settings (section 3.1).
2. Customers as normal Odoo contacts (Contacts app).
3. Routes and discharge customers.
4. Vehicles (truck heads), trailers and drivers.
5. Head / Trailer Attach transactions so that every truck head has a trailer.
6. Contracts and/or price lists.
7. Documents to track (insurance, registration, licences).
8. Tires, if you track them.

## 4. Dashboard

Menu: **Trucki > Dashboard**. It is an overview page; every number is calculated live when you open it or change a filter. Cancelled and draft trips are never counted.

### 4.1 Filters

At the top: **From** and **To** dates (default: first day of the current month until today), **Truck Head**, **Driver** and **Customer** (each defaults to **All**), and the button **Open Trips**, which opens the Trips list for the selected date range (by trip date). Changing any filter reloads the page.

### 4.2 Tiles

The tiles count trips whose **Trip Date** falls in the period, in any state except Draft and Cancelled (so Pending Pricing, Dispatched, In Transit, Completed and so on are included), and respect the Truck Head, Driver and Customer filters.

- **Active Trucks**: number of different truck heads used by those trips.
- **Trips**: number of those trips.
- **In Progress Now**: number of trips currently Dispatched, Loading, In Transit or Unloading, regardless of the dates. Only the Truck Head filter applies to this tile.
- **Revenue**: sum of **Total Revenue** of those trips.
- **Cost**: sum of **Total Cost** of those trips.
- **Net Profit**: revenue minus cost.
- **Margin %**: net profit divided by revenue, in percent (0 if there is no revenue).
- **Payable Tons**: sum of **Payable Weight**.
- **Distance (km)**: sum of the actual distance (odometer based) of the trips, or, if no trip has odometer readings, the sum of the route distances.
- **Fuel (L)**: liters of confirmed fuel logs dated in the period (only the Truck Head filter applies).
- **Efficiency (km/L)**: distance divided by fuel liters.
- **Avg Revenue / Trip**: revenue divided by number of trips.

### 4.3 Charts and panels

- **Revenue vs Cost — last 12 months**: bar chart by month ending with the month of the **To** date. Applies Truck Head, Driver and Customer filters, but not the From date. The chart legend words may remain in English.
- **Fleet Utilisation (truck heads)**: doughnut chart with the number of truck heads in each **Availability** status (Available, Dispatched, In Maintenance, Suspended). It is not date filtered.
- **Risk & Compliance** (click a box to open the list): **Expired documents**, **Documents expiring ≤ 30d**, **Contracts ending ≤ 30d** (active contracts), **Drivers with expired papers**, **Completed, not invoiced** (completed trips with billing status Unbilled), **Open cargo claims** (Draft or Under Investigation), **Open breakdowns** (Open or Acknowledged), **Unsettled driver advances** (Paid advances with an outstanding balance). A box turns coloured when its count is above zero. These boxes are not affected by the filters.
- **Truck Head Performance**: a table per truck head with **Trips**, **Tons**, **KM**, **km/L**, **Revenue**, **Cost**, **Profit** and **Margin**, sorted by profit. Trips without a truck (for example subcontracted) appear on a line with a dash instead of a name. If there are none: No trips in this period.
- **Trip Billing (completed trips)**: total revenue of completed trips by billing status: **Unbilled**, **Prepared**, **Invoiced**, **Paid**. Not affected by the filters.
- **Top Customers**: the eight customers with the highest revenue in the period, with the number of trips.

## 5. Fleet

Menu: **Trucki > Fleet**.

### 5.1 Vehicles (truck heads)

Menu: **Fleet > Vehicles**. This is the standard Odoo Fleet vehicle list. Trucki adds a **Trucki** tab to the vehicle form and two buttons (**Trips**, **Fuel Logs**) that appear when the vehicle is a head vehicle.

To create a truck head:

1. Open **Fleet > Vehicles** and click **New**.
2. Fill in the Fleet fields: the **Model** (create it, with its brand, if missing) and the **License Plate**. Optionally set the Fleet **Driver**.
3. Open the **Trucki** tab and tick **Head Vehicle**. Without this tick the vehicle cannot be selected on a trip and does not show on the dashboard.
4. Set **Vehicle Class** (Truck Head, Dyna, Bus, Car or Bike), **Axle Configuration** (for example 6x4), **Max Load Tons**, **Tare Weight**. **GVW (tons)** is calculated as tare plus max load.
5. Set **Next Service (KM)**: the odometer value at which service is due. If it stays 0 no service alert is raised.
6. Save.

Fields of the Trucki tab:

- **Availability**: Available, Dispatched, In Maintenance or Suspended. The app changes it automatically (section 8.7). You can also change it by hand.
- **Current Trailer**: read-only; set by Head / Trailer Attach transactions.

Typical mistakes: forgetting **Head Vehicle**; expecting the truck to be available again after a document expiry suspension (it is not changed back automatically, see 5.8); entering the odometer value in Fleet and the Next Service in a different scale.

### 5.2 Trailers

Menu: **Fleet > Trailers**. List columns: plate, **Trailer Type**, status, **Current Truck Head**, **Max Load Tons**, **Ownership Type**, **Istimara Expiry**, **Insurance End Date**. Filters: **Free**, **Attached**; grouping by **Type** and **Status**.

Form fields:

- **License Plate** (required, must be unique; error: This trailer plate already exists.).
- **Trailer Type**: Bulker, Tanker, Flatbed, Lowbed, Reefer, Container, Flip Bed, Curtain Side or Hopper. The type matters for price lookup.
- **Make**, **Model**, **Year Of Manufacture**, **Tire Count**, image.
- **Ownership Type**: Company Owned, Financial Lease, Operating Lease or Subcontracted (then choose the **Subcontractor**).
- Status bar (clickable): **Free**, **Attached**, **In Maintenance**, **In Inspection**, **Suspended**, **Out of Service**. **Attached** and **Free** are set by the attach transactions; set the others by hand when a trailer goes to the workshop.
- **Capacity** tab: **Max Load Tons**, **Tare Weight**, **GVW (tons)**, **Max Volume Cbm**, **Hazmat Certified**.
- **Documents** tab: **Istimara No**, **Istimara Expiry**, **Fahas Expiry**, **Operating Card No**, **Operating Card Expiry**, and insurance data. These are information only; the expiry alerts come from the **Document Tracker** (section 5.7), so also register the documents there.
- **Statistics** tab: **Current Km**, **Total Trips**, **Total Km**, **Total Revenue** (from completed trips of this trailer), **Next Service Date** (information only).

Only a trailer with status **Free** can be attached. A trailer can be archived.

### 5.3 Head / Trailer Attach

Menu: **Fleet > Head / Trailer Attach**. Each change of trailer must be recorded as a transaction. Dispatching a trip requires the truck head to have a trailer.

Fields: **Action** (**Attach**, **Detach**, **Swap**), **Truck Head**, **Trailer**, **Transaction Datetime**, **Location**, **Truck Head Odometer**, **Remarks**. After confirmation the fields **Previous Trailer** and **Previous Truck Head** show what was there before.

Buttons and states (**Draft**, **Done**, **Cancelled**):

- **Confirm** (Draft): validates and applies the change, then the state becomes Done.
- **Cancel / Reverse** (Done): reverses the operation after a confirmation question (This reverses the attach operation. Continue?). An attach is undone by detaching; a detach is undone by re-attaching; a swap detaches the new trailer and re-attaches the previous one.
- **Set to Draft** (Cancelled).

What each action does and requires:

- **Attach**: the trailer must have status Free, and the truck head must have no trailer. Result: trailer status Attached, truck head shows the trailer as **Current Trailer**.
- **Detach**: the trailer must be Attached to exactly this truck head. Result: trailer Free, head has no trailer.
- **Swap**: the new trailer must be Free and the head must already have a trailer. The old trailer is detached (becomes Free) and the new one is attached.

Errors and meaning:

- **%s is not flagged as a Head Vehicle.** - tick Head Vehicle on the vehicle.
- **Trailer %s is not Free. Detach it first or pick a free trailer.**
- **Truck head %(h)s already has trailer %(t)s attached. Use Swap or detach first.**
- **Trailer %s is not currently attached.**
- **Trailer %(t)s is attached to %(h)s, not to this truck head.**
- **New trailer %s is not Free.**
- **Truck head %s has no trailer to swap. Use Attach instead.**

### 5.4 Drivers

Menu: **Fleet > Drivers**. Filters: **Available**, **On Trip**, **Archived**. The **Trips** button on the form lists the driver's trips.

Fields:

- **Full Name** (required), **Contact** (an Odoo contact; used to match the driver set on the Fleet vehicle), **Mobile**.
- **Availability Status**: **Available**, **On Trip**, **On Leave**, **Suspended**. The app sets On Trip when a trip is dispatched and Available when it completes or is cancelled. On Leave and Suspended are set by hand and are overwritten when a trip of that driver ends, so check the status afterwards.
- **Primary Vehicle**, **Logistic Driver** (information).
- **License Number**, **License Expiry**, **Iqama / ID Number**, **Iqama Expiry**.
- **Documentation Status**: calculated from the earliest of the licence and iqama expiry dates: **Valid**, **Expiring Soon** (within the alert days from settings) or **Expired** (due date reached). It is recalculated only when the dates on the driver are saved, not every night. The dashboard box **Drivers with expired papers** uses this field.

### 5.5 Tires and Tire Assignment Log

Menu: **Fleet > Tires** and **Fleet > Tire Assignment Log**.

A **Tire** record holds: **Serial Number** (required, unique; error: Tire serial number must be unique.), **Brand**, **Model**, **Size**, **Tire Type** (**New** or **Retread**), **Retread Count**, **Purchase Date**, **Purchase Cost**, **Expected Life Km**. Calculated or read-only: **Total Km** (kilometres accumulated on the tire), **Cost Per Km** (purchase cost divided by total km), **Current Vehicle**, **Current Position**, **Km At Installation**. Status: **In Stock**, **Installed**, **Sent for Retread**, **Scrapped**. The **History** tab lists every log.

You never move a tire on the tire form. Instead create lines in **Tire Assignment Log** (an editable list; fill in the line and save). The line is applied immediately when it is saved:

- **Install**: needs **Vehicle** and **Position** (for example Steer-L, Drive-R1, Trailer-L2, Spare). The tire becomes Installed and **Km At Installation** takes the **Odometer At Action**.
- **Rotate**: needs Vehicle and Position; moves the tire to the new position.
- **Remove**, **Send to Retread**, **Scrap**: take the tire off the vehicle. The tire becomes In Stock, Sent for Retread (and Retread Count increases by one and the type becomes Retread) or Scrapped. If the tire was installed and both odometer values are known, the kilometres run (**Km On Tire**) are added to the tire's **Total Km**.

Other log fields: **Action Date**, **Reason** (New Install, Rotation, Wear, Damage, Blowout, Retread Return, Scheduled Replacement), **Remarks**. **Applied** shows that the line was processed.

Errors:

- **Vehicle and position are required to install or rotate a tire.**
- **Tire %s is already installed. Remove it first.**
- **Position %(pos)s on %(veh)s is occupied by tire %(t)s.**

Typical mistakes: entering the removal line without the **Odometer At Action** (then no kilometres are counted); trying to correct a saved log (a saved line is not re-applied; add a new correcting line instead).

### 5.6 Breakdown Reports

Menu: **Fleet > Breakdown Reports**. Use it to record a breakdown reported by a driver.

Fields: **Asset Type** (**Vehicle** or **Trailer**) and the matching **Vehicle** or **Trailer**, **Trip**, **Reported by Driver**, **Odometer Reading**, **Breakdown Datetime**, **Location**, **Severity** (**Minor**, **Major**, **Critical**), **Towing Required**, **Contact Phone**, description and **Photos**.

States and buttons: **Open**, **Acknowledged**, **Converted**, **Resolved**, **Cancelled**.

- **Acknowledge** (Open): the workshop confirms it has seen the report.
- **Create Fleet Service Log** (Open or Acknowledged, vehicles only): creates a service log in Odoo Fleet for the vehicle (using the first service type found in Fleet), sets the report to **Converted** and sets the vehicle availability to **In Maintenance** unless it is Suspended. For a trailer breakdown the button is not shown; change the trailer status by hand. If the report has no vehicle you get: Only vehicle breakdowns can be converted to a Fleet service log.
- **Resolve** (Acknowledged or Converted): closes the report. It does not change the vehicle availability back; set the vehicle to **Available** yourself.
- **Cancel** (any state except Resolved and Cancelled).

The dashboard box **Open breakdowns** counts reports that are Open or Acknowledged.

### 5.7 Document Tracker

Menu: **Fleet > Document Tracker**. A register of legal documents with expiry dates.

Fields: **Document Type** (Istimara (Registration), Insurance, Fahas (Inspection), Operating Card (TGA), Driver License, Iqama, Medical Fitness, Hazmat Certificate, Other), **Reference Type** (**Vehicle**, **Trailer**, **Driver**) and the matching record, **Document Number**, **Issue Date**, **Expiry Date** (required), **Alert Days Before** (default 30), **Attachments** (scan of the document), **Renewal Notes**.

Calculated: **Days To Expiry** and **Status**: **Valid**, **Expiring Soon** (days to expiry from 1 up to Alert Days Before) or **Expired** (0 days or less). The list is coloured amber for Expiring Soon and red for Expired. Filters: **Expired**, **Expiring Soon**; grouping by **Document Type** and **Status**.

When you renew a document, change the **Expiry Date** (or create a new line) and the status is recalculated.

### 5.8 Alerts and scheduled jobs of the fleet

Two daily scheduled jobs run (see section 15 for details):

- Expired documents: when a document turns to Expired, a message is posted on it and a to-do activity **Renew expired document** is assigned to the vehicle's fleet manager (or the administrator if none). If the document belongs to a vehicle, that vehicle is set to **Suspended**. The vehicle is not reactivated automatically after renewal; set **Availability** back to **Available** on the **Trucki** tab.
- Service due: see section 15.

## 6. Commercial

Menu: **Trucki > Commercial**.

### 6.1 Routes

Menu: **Commercial > Routes**. Fields:

- **Route Name** (required, for example Riyadh → Dammam); the reference number RTE-nnnn is shown under it.
- **Origin**, **Destination** (required), **Origin Region** and **Destination Region** (Central, Western, Eastern, Southern, Northern), **Origin Address**, **Origin Map URL**.
- **Distance (KM)** (required, not negative; error: Distance cannot be negative.), **Estimated Hours**, **Return Distance (KM)**, **Return Estimated Hours**.
- **Road Type** (Highway, Mixed, Urban, Desert Track), **Toll Charges** (copied to the trip as the default toll cost), **Hazmat Restricted**, **Weight Limit Tons**, **Seasonal Restriction**, notes.

The route distance is used for revenue of per-KM rates when no odometer data exists. Hazmat and weight limit fields are information only; the app does not block trips because of them. Routes can be archived.

### 6.2 Discharge Customers

Menu: **Commercial > Discharge Customers**. These are delivery points (receiver sites). Fields: **Discharge Customer Name** (required), **Route** (choosing it copies the route distance), **Distance (KM)**, **Contact Name**, **Contact Number**, **Map URL**, **Latitude**, **Longitude**, **Address**. A trip can name its discharge customer; the choice has no effect on the price.

### 6.3 Price Lists

Menu: **Commercial > Price Lists** (title **Transport Price Lists**). A price list is a simple rate card for a customer who has no contract.

Header: **Price List Name**, **Customer** (optional), **Effective From**, **Effective To**, **Currency**. Lines (editable list): **Route**, **Trailer Type** (leave empty to mean any type), **Rate Basis** (**Per Trip**, **Per Ton**, **Per KM**, **Per CBM**), **Rate**, **Minimum Charge**, **Minimum Tons**.

The effective dates and the customer on the price list are for your information: when a trip uses the price list, the app does not check the dates or that the customer matches. **Minimum Charge** and **Minimum Tons** are stored but not applied by the revenue calculation in this version; apply minimums manually through **Additional Charges** if needed.

### 6.4 Customer Contracts

Menu: **Commercial > Customer Contracts**. Statuses: **Draft**, **Active**, **Expired**, **Terminated**.

Header fields: **Customer** (required), **Contract Type** (Annual, Bi-Annual, Quarterly, Monthly, Project-Based), **Start Date** and **End Date** (required; error: End date must be after start date.), **Invoicing Cycle** (Weekly, Bi-Weekly, Monthly, Per Trip), **Payment Term**, **Auto Renewal**.

Tabs:

- **Routes & Rates**: lines with **Route** (distance shown), **Trailer Type**, **Rate Basis**, **Rate**, **Minimum Charge**, **Minimum Tons**.
- **Weighbridge & Demurrage**: **Weighbridge Required**, **Payable Weight Basis** (**Loading Weight**, **Discharge Weight**, **Minimum of Both**, **Average of Both**), **Weight Tolerance Percent**, **Demurrage Free Hours**, **Demurrage Rate Per Hour**.
- **Fuel & Bonus**: **Fuel Price Per Liter**, **Fuel Efficiency Lp100Km**, **Bonus Rate Per 1000Km**, **Bonus Distance Basis**, **Fuel Surcharge Enabled**, **Fuel Surcharge Base Price**, **Minimum Monthly Trips**, **Minimum Monthly Revenue**. In this version these are stored for reference only and do not change any calculation.
- **Terms**: free text for contract terms.

Buttons: **Activate** (Draft), **Terminate** (Active; asks Terminate this contract?), **Set to Draft** (Expired or Terminated). The **Trips** button lists trips made under the contract.

Only an **Active** contract whose date range covers the trip date is proposed automatically for a customer. The app has a method to mark contracts Expired after their end date, but no scheduled job runs it in this version, so a contract stays Active until you terminate it. The date check still prevents an out-of-date contract from being proposed automatically. The dashboard box **Contracts ending ≤ 30d** helps you notice renewals.

### 6.5 How the price of a trip is chosen

The trip (and the trip order) has a **Pricing Method**:

- **Free**: you type the **Rate Basis** and **Rate** yourself.
- **Contract**: the rate is fetched from the **Contract**.
- **Price List**: the rate is fetched from the **Price List**.

Fetching happens automatically on the form when you change the pricing method, contract, price list, route or the trailer. The search works like this:

1. Only lines with the trip's **Route** are considered.
2. If **Price Contracts By Route Only** is on, the first such line is used.
3. Otherwise, a line whose **Trailer Type** equals the type of the trip's trailer wins; if there is none, a line with an empty trailer type is used.
4. If nothing matches, the warning **No rate found** appears: No rate was found for this route. Enter the rate manually.

On a trip, the trailer type comes from the trailer that is attached to the chosen truck head, so choose the truck head first, then check the rate. When you create a trip, choosing the customer proposes the customer's active contract and sets the pricing method to **Contract** (only if no contract is set yet). Selecting a contract also copies **Weighbridge Required**, **Payable Weight Basis** and the contract's **Demurrage Rate Per Hour**. After the trip is dispatched, changing the contract does not re-fetch anything automatically; the rate stays as saved unless you edit it.

## 7. Trip orders

Menu: **Trucki > Operations > Trip Orders**. A trip order records the customer's request. It is optional: you can create trips directly without an order, but the order helps to plan several trips for one request.

Fields:

- **Customer** (required), **Route** (required, distance shown), **Trailer Type Required**, **Number Of Trips**, **Order Date**, **Required Date**.
- **Cargo** tab: **Estimated Weight Tons**, **Is Hazmat**, **Requires Escort**, **Temperature Required**, **Cargo Description**.
- **Pricing** tab: **Pricing Method**, **Contract**, **Price List**, **Rate Basis**, **Agreed Rate**. Choosing the customer proposes the active contract; changing contract, price list, route, method or required trailer type fetches the rate as in section 6.5.
- **Round Trip** tab: **Is Round Trip**, **Return Customer**, **Return Route**, **Return Pricing Method**, **Return Rate Basis**, **Return Agreed Rate**. These are notes for planning only; the app does not create a return trip automatically.
- **Instructions** tab: **Special Instructions**.

States: **Draft**, **Confirmed**, **Dispatched**, **Completed**, **Cancelled**. Buttons:

- **Confirm** (Draft): moves to Confirmed.
- **Create Trip** (Confirmed or Dispatched): creates one new trip in Draft and opens it. The trip receives the customer, route, company, cargo description, hazmat flag, pricing method, contract, price list, rate basis and agreed rate. Truck, driver and dates are not copied: fill them in on the trip. Click again for each additional trip. The app does not stop you from creating more trips than **Number Of Trips**.
- **Cancel** (any state except Cancelled and Completed): sets the order to Cancelled. It does not cancel its trips.
- **Set to Draft** (Cancelled).
- Smart button **Trips**: lists the trips of the order.

The order state moves to **Dispatched** automatically when one of its trips is dispatched. It becomes **Completed** automatically when all its trips are Completed or Cancelled and the number of completed trips reaches **Number Of Trips**.

Tip: because trips created from an order do not copy the contract's weighbridge rule, open the new trip and check **Weighbridge Required**, **Payable Weight Basis** and **Demurrage Rate Per Hour**. Re-selecting the contract on the trip loads them again.

## 8. Trips

Menu: **Trucki > Operations > Trips**. The trip is the central record. The list shows reference, date, customer, route, truck head, driver, payable weight, revenue, cost, margin, billing status and state, with totals. Views available: list, kanban (grouped by state), form, pivot and graph. Filters: **In Progress**, **Completed**, **Unbilled** (completed and not billed); grouping by customer, truck, driver, route, status and month.

### 8.1 Header and assets

Header fields: **Trip Order**, **Customer** (required), **Route** (required), **Distance (KM)** (from the route), **Discharge Customer**, **Trip Date**.

Assets: **Truck Head**, **Trailer** (read-only, filled from the truck head's current trailer), **Trailer Type**, **Driver**, **Mobile** (of the driver), **Is Subcontracted**, **Subcontractor**, **Subcontractor Rate**.

- Choosing a **Truck Head** fills the trailer. If the Fleet driver of that vehicle is also registered as a Trucki driver with the same contact, that driver is filled in when the driver field is empty.
- Choosing a **Route** copies its **Toll Charges** into **Toll Cost** (on the Costs & Margin page).
- **Customer**, **Route** and **Truck Head** can be edited only while the trip is **Draft** or **Pending Pricing**.
- For a subcontracted trip, tick **Is Subcontracted**, choose the **Subcontractor** (required; error: Select a subcontractor for a subcontracted trip.) and enter the **Subcontractor Rate**, which becomes a cost. A subcontracted trip does not need a truck head or trailer to be dispatched.
- Smart buttons at the top: **Fuel**, **Expenses**, **Weighbridge** (counts, open the lists) and **Claims** (appears when there are claims).

### 8.2 Tabs

- **Cargo & Weights**: **Cargo Description**, **Is Hazmat**, **Volume (CBM)**, **Weighbridge Required**, **Payable Weight Basis** (shown when the weighbridge is required), **Origin Weight (tons)** and **Destination Weight (tons)** (shown when the weighbridge is not required), and the calculated **Loading Net Weight**, **Discharge Net Weight**, **Weight Difference** and **Payable Weight**, plus the list of weighbridge logs.
- **Timeline**: **Dispatch Time**, **Arrival At Origin**, **Loading Start**, **Loading End**, **Loading Number**, **Loading Wait Hours**; **Arrival At Destination**, **Unloading Start**, **Unloading End**, **Unloading Number**, **Unloading Wait Hours**, **Completion Time**; **Total Transit Hours**, **Total Trip Hours**.
- **Pricing & Revenue**: **Pricing Method**, **Contract**, **Price List**, **Rate Basis**, **Rate**, **Quantity**, **Base Amount**; **Demurrage Hours**, **Demurrage Rate Per Hour**, **Demurrage Amount**, **Additional Charges**, **Additional Charges Description**, **Total Revenue**.
- **Costs & Margin**: **Fuel Cost**, **Toll Cost**, **Driver Allowance**, **Other Expenses**, **Subcontractor Cost**, **Total Cost**; **Total Revenue**, **Trip Margin**, **Margin Percent**.
- **Distance**: **Odometer Start**, **Odometer End**, **Actual Distance Km**, **Empty Return Km**, **Loaded Return**.
- **Delivery & Billing**: **POD Received**, **Pod Date**, **Receiver Name**, **POD Attachments**, **Delivery Notes**, **Billing Status** and **Invoice**. In this version **Billing Status** (**Unbilled**, **Prepared**, **Invoiced**, **Paid**) and **Invoice** are filled by hand; nothing updates them automatically.
- **Fuel & Expenses**: read-only lists of the trip's fuel logs and expenses (create them from their own menus or the smart buttons).

### 8.3 The workflow

Trip states: **Draft**, **Pending Pricing**, **Dispatched**, **Loading**, **In Transit**, **Unloading**, **Delivered**, **Completed**, **Cancelled**. The status bar shows the main path. Buttons are shown only when valid:

- **Dispatch** (Draft or Pending Pricing): checks the trip and releases it to operations (see 8.4). Sets **Dispatch Time**, the truck head Availability to **Dispatched**, the driver to **On Trip**, and the trip order (if any) to Dispatched.
- **Pending Pricing** (Draft): parks the trip when the price is not agreed yet. From there you can still **Dispatch** or **Cancel**.
- **Start Loading** (Dispatched): to **Loading**; fills **Loading Start** with the current time if empty.
- **In Transit** (Loading): to **In Transit**; fills **Loading End** if empty (with the loading start time when known, otherwise now).
- **Start Unloading** (In Transit): to **Unloading**; fills **Unloading Start** if empty.
- **Delivered** (In Transit or Unloading): to **Delivered**; fills **Unloading End** if empty. You may skip Unloading and go directly from In Transit to Delivered.
- **Complete** (Delivered): validates (see 8.5), sets **Completion Time** if empty, frees the truck and driver, updates the truck odometer (if **Odometer End** is higher than the vehicle's reading) and may close the trip order.
- **Cancel** (Draft, Pending Pricing, Dispatched): after the question Cancel this trip? the trip becomes Cancelled and the truck and driver are released. A trip that has started loading cannot be cancelled with the button.
- **Set to Draft** (Cancelled): returns the trip to Draft.

Allowed moves are fixed: Dispatched to Loading; Loading to In Transit; In Transit to Unloading or Delivered; Unloading to Delivered; Delivered to Completed. There is no step back. Any other move gives: Cannot move trip %(name)s from %(old)s to %(new)s.

Time fields filled automatically can be corrected by hand at any time; do so when the real events happened earlier (this matters for demurrage). Only the stamps listed above are automatic: **Arrival At Origin** and **Arrival At Destination** are never filled by the app and must be entered by the dispatcher.

### 8.4 Dispatch checks

On **Dispatch**, for a trip that is not subcontracted the app checks:

- A truck head is selected (error: Select a truck head before dispatching.).
- The truck head has a trailer attached (error: Truck head %s has no trailer attached. Create a Head/Trailer Attach transaction first.). The trailer on the trip is then refreshed from the truck head.
- A rate exists unless the pricing method is **Free** (error: No rate set. Fetch a rate from the contract/price list or switch to Free pricing.). With **Free** pricing, a zero rate is allowed.
- The truck head is not already on another active trip (states Dispatched, Loading, In Transit, Unloading) (error: Truck %(truck)s is already on trip %(trip)s.).

The driver is not checked for double booking; avoid assigning one driver to two active trips.

### 8.5 Completion checks

On **Complete** the app checks the cargo data according to the pricing:

- If **Weighbridge Required**: one confirmed **Loading** log and one confirmed **Discharge** log must exist (error: Cannot complete trip: weighbridge is required. Missing %s log(s).).
- Else, if the **Rate Basis** is **Per CBM**: **Volume (CBM)** must be entered (error: Cannot complete trip: enter the volume (CBM).).
- Else (including Per Trip and Per KM): **Origin Weight (tons)** or a payable weight must be entered (error: Cannot complete trip: enter the origin weight (tons).).

So even a per-trip job needs an origin weight (or a weighbridge) before it can be completed.

### 8.6 Weighbridge and payable weight

Weighbridge logs (section 9) feed the trip. For each type (Loading, Discharge) the most recent **Confirmed** log is used. **Loading Net Weight** and **Discharge Net Weight** are their net weights.

**Weight Difference** is origin weight minus destination weight if both are entered; otherwise loading net minus discharge net (0 if one is missing).

**Payable Weight** is:

- If **Weighbridge Required** is on, by **Payable Weight Basis**: **Loading Weight** (the default if left empty), **Discharge Weight**, **Minimum of Both**, or **Average of Both**. If only one of the two weights exists, minimum and average use that one.
- If the weighbridge is not required: the **Origin Weight (tons)** typed on the trip.

### 8.7 Truck head and driver status

The app maintains the **Availability** of the truck head and driver: on Dispatch, truck = Dispatched and driver = On Trip. On Complete or Cancel, both return to **Available**. This overwrites any other status (for example In Maintenance or On Leave) that was set by hand, so check them after a trip ends.

### 8.8 Demurrage

Demurrage is the charge for waiting beyond the free time.

- **Loading Wait Hours** = **Loading Start** minus **Arrival At Origin**.
- **Unloading Wait Hours** = **Unloading Start** minus **Arrival At Destination**.
- **Demurrage Hours** = (loading wait + unloading wait) minus free hours, never below zero. Free hours come from the contract's **Demurrage Free Hours**; if the contract has none (or there is no contract), from the setting **Demurrage Free Hours** (4 by default). The free time applies once per trip to the sum of both waits.
- **Demurrage Amount** = **Demurrage Hours** × **Demurrage Rate Per Hour** of the trip. If the trip's rate is empty, the setting **Demurrage Rate / Hour** is used (which may be 0).

If the arrival times are not entered, the waits are 0 and no demurrage is charged. The demurrage amount is part of **Total Revenue**.

### 8.9 Revenue, cost and margin

Revenue:

- **Quantity** depends on **Rate Basis**: **Per Trip** = 1; **Per Ton** = the payable weight (or the origin weight if the payable weight is 0); **Per KM** = actual distance from the odometer, or the route distance if no odometer readings; **Per CBM** = **Volume (CBM)**. If no basis is set, quantity is 1.
- **Base Amount** = **Rate** × **Quantity**.
- **Total Revenue** = **Base Amount** + **Demurrage Amount** + **Additional Charges**.

Cost:

- **Fuel Cost** = total of the trip's fuel logs that are **Confirmed**.
- **Other Expenses** = total of the trip's expenses that are **Confirmed**.
- **Toll Cost** and **Driver Allowance** are typed on the trip (Toll Cost is proposed from the route).
- **Subcontractor Cost** = **Subcontractor Rate** when **Is Subcontracted** is ticked.
- **Total Cost** = Fuel Cost + Toll Cost + Driver Allowance + Other Expenses + Subcontractor Cost.

Margin:

- **Trip Margin** = Total Revenue minus Total Cost.
- **Margin Percent** = Trip Margin divided by Total Revenue × 100 (0 if there is no revenue).

Numeric example (per-ton contract trip with weighbridge):

1. Contract rate: 82.00 per ton. Basis: **Minimum of Both**. Free hours 4, demurrage rate 60 per hour.
2. Weighbridge: loading net 31.000 t, discharge net 30.800 t. Payable weight = minimum = 30.800 t.
3. Base Amount = 82.00 × 30.800 = 2,525.60.
4. Loading wait 3.0 h, unloading wait 2.0 h = 5.0 h. Demurrage hours = 5.0 - 4 = 1.0. Demurrage Amount = 1.0 × 60 = 60.00.
5. Additional Charges (for example tarpaulin) = 40.00. Total Revenue = 2,525.60 + 60.00 + 40.00 = 2,625.60.
6. Costs: confirmed fuel 280 L × 2.18 = 610.40; toll 60.00; driver allowance 150.00; confirmed expenses 35.00 meal + 60.00 parking = 95.00. Total Cost = 610.40 + 60.00 + 150.00 + 95.00 = 915.40.
7. Trip Margin = 2,625.60 - 915.40 = 1,710.20. Margin Percent = 1,710.20 / 2,625.60 = 65.1 %.

Cautions:

- Draft or Cancelled fuel logs and expenses are not counted: confirm them.
- Do not enter the same toll twice: once as **Toll Cost** on the trip and once as an expense of type **Toll**. Both would be added.
- Cargo claim amounts and driver advances are not part of the trip cost.
- Trips are not locked after completion; editing the rate, weights or confirmed costs later recalculates revenue and margin.
- The **Minimum Charge** and **Minimum Tons** of rate lines are not applied automatically.

### 8.10 Cancel and reset

Use **Cancel** for a trip that will not run. Cancelled trips are excluded from the dashboard. **Set to Draft** reopens a cancelled trip; it keeps the old dispatch time, and you must dispatch it again (which checks everything again). A trip that has started loading or later cannot be cancelled by the buttons (a manager with technical access would have to correct it); finish it or contact your administrator.

### 8.11 Typical mistakes on trips

- Truck head without a trailer: do the attach transaction first.
- Forgetting **Weighbridge Required** on a trip created from an order.
- Not entering arrival times, so demurrage is silently zero.
- Leaving fuel logs and expenses in Draft, so the margin looks too high.
- Choosing the truck head after the rate: the trailer type may change and the rate must be fetched again (change the pricing method or contract to refresh).

## 9. Weighbridge logs

Menu: **Trucki > Operations > Weighbridge Logs** (or the **Weighbridge** smart button on a trip). One log is one weighing ticket.

Fields: **Log Type** (**Loading** or **Discharge**, required), **Trip** (required), **Customer** (from the trip), **Weighbridge Datetime**, **Weighbridge Name**, **Ticket Number**, **Gross Weight**, **Tare Weight**, **Net Weight** (calculated = gross minus tare), **Ticket** (attach the scan), **Remarks**. Weights are in tons with three decimals.

States: **Draft**, **Confirmed**, **Cancelled**. Buttons: **Confirm** (Draft), **Cancel** (Confirmed), **Set to Draft** (Cancelled).

**Confirm** checks:

- Gross and tare must be positive (error: Gross and tare weights must be greater than zero.).
- Gross must be greater than tare (error: Gross weight must be greater than tare weight.).
- Only one confirmed log per trip and type (error: A %(type)s weighbridge log already exists for trip %(trip)s: %(log)s). To replace a ticket, cancel the old log first.

Only **Confirmed** logs count on the trip. A confirmed log immediately updates the trip's net weights, payable weight and revenue.

## 10. Trip expenses

Menu: **Trucki > Operations > Trip Expenses**. Records costs paid on the road.

Fields: **Trip** (required), **Expense Type** (**Toll**, **Meal**, **Fuel**, **Repair**, **Permit**, **Parking**, **Fine**, **Cleaning**, **Other**), **Expense Date**, **Amount** (required), **Paid By** (**Driver Cash Advance**, **Company Card**, **Driver Personal**), **Receipts**, **Remarks**.

States: **Draft**, **Confirmed**, **Cancelled**. Buttons: **Confirm** (Draft), **Cancel** (Confirmed), **Set to Draft** (Cancelled).

Only **Confirmed** expenses are added to the trip's **Other Expenses**. The **Paid By** field is information; the app does not link expenses to driver advances or reimburse drivers. Do not record trip fuel as an expense of type **Fuel** if you also enter it in **Fuel Logs**, otherwise the cost is counted twice.

## 11. Fuel logs

Menu: **Trucki > Operations > Fuel Logs** (also from the vehicle's **Fuel Logs** button). One line per refuelling.

Fields: **Vehicle** (required), **Driver**, **Trip**, **Fueling Date**, **Fuel Type** (Diesel, Petrol, Natural Gas), **Station Name**, **Liters** (required), **Price Per Liter** (required), **Total Cost** (calculated), **Odometer Reading**, **Payment Method** (**Fuel Card**, **Cash**, **Company Account**), **Fuel Card Number**, **Receipts**, **Remarks**. Calculated: **Km Since Last Fill** and **Efficiency (km/L)**.

- Choosing a **Trip** fills the vehicle and driver from the trip.
- Choosing a vehicle proposes the price from the setting **Default Fuel Price / Liter** if the price is empty.
- **Km Since Last Fill** compares the odometer with the previous confirmed fuel log of the same vehicle that has a lower odometer reading and a date not later than this one. **Efficiency (km/L)** = km since last fill divided by liters. Both are 0 without an odometer reading or a previous log.

States: **Draft**, **Confirmed**, **Cancelled**; buttons **Confirm**, **Cancel** (Confirmed), **Set to Draft** (Cancelled). Confirming also raises the vehicle's odometer to the log's reading if that reading is higher. Only confirmed logs count in the trip's **Fuel Cost** and in the dashboard fuel tiles. A fuel log without a trip is valid (general fleet fuel) but is not part of any trip margin.

## 12. Driver advances

Menu: **Trucki > Operations > Driver Advances**. Records cash given to a driver before a trip.

Fields: **Driver** (required), **Trip**, **Advance Date**, **Purpose**, **Advance Amount** (must be positive; error: Advance amount must be positive.), **Settled Amount**, **Returned Amount**, **Settlement Date**. Calculated: **Outstanding** = advance minus settled minus returned, and **Settlement Status**: **Unsettled**, **Partially Settled**, **Settled** (outstanding is zero or less).

States: **Draft**, **Paid**, **Cancelled**. Buttons: **Mark Paid** (Draft), **Cancel** (any state except Cancelled), **Set to Draft** (Cancelled).

Settlement is manual: when the driver returns with receipts, edit **Settled Amount** (what was spent) and **Returned Amount** (cash given back). Their sum may not exceed the advance (error: Settled + returned amounts cannot exceed the advance.). The app creates no accounting entry, and the advance is not part of the trip cost. The dashboard box **Unsettled driver advances** counts Paid advances that still have an outstanding balance.

## 13. Cargo claims

Menu: **Trucki > Operations > Cargo Claims** (or the **Claims** smart button on a trip). Use it when a customer claims a shortage, damage or loss.

Fields: **Trip** (required), **Claim Date**, **Claim Type** (**Shortage**, **Damage**, **Contamination**, **Spillage**, **Theft**, **Other**), **Customer Claim Reference**, **Cargo Description**; the customer, discharge customer, truck, driver and route come from the trip.

Loss Calculation group:

- **Loading Net Weight**, **Discharge Net Weight**, **Weight Difference** (loading minus discharge). Choosing the trip fills these from the trip's weighbridge weights.
- **Loss Quantity Tons**: the loss claimed (proposed as loading minus discharge, never below 0). Must be greater than zero and not above the loading net weight.
- **Tolerance Percent**: proposed from the contract's **Weight Tolerance Percent**. **Allowed Tolerance Tons** = loading net weight × tolerance % / 100.
- **Chargeable Loss Tons** = loss quantity minus allowed tolerance, never below 0.
- **Penalty Rate Per Ton**: your rate per ton (not negative).
- **Total Loss Amount** = chargeable loss × penalty rate.

Responsibility group: **Driver Responsibility** (**None**, **Partial**, **Full**), **Driver Deduction Amount** (shown if not None), **Root Cause**, notes.

Example: loading 31.000 t, discharge 30.800 t, loss 0.200 t, tolerance 0.5 %: allowed 0.155 t, chargeable 0.045 t; with 650 per ton, the claim is 29.25.

States and buttons: **Draft**, **Under Investigation**, **Settled**, **Cancelled**; **Investigate** (Draft), **Settle** (Under Investigation), **Cancel** (Draft or Under Investigation), **Set to Draft** (Cancelled). Errors: Loss quantity must be greater than zero. / Loss quantity cannot exceed the loading net weight. / Penalty rate cannot be negative.

The claim amount does not change the trip margin and no deduction is made from the driver automatically; the **Total Claim Amount** is only shown for information. Cancelled claims are not counted in the trip's **Claims** button. The dashboard box **Open cargo claims** counts Draft and Under Investigation claims.

## 14. Roles and permissions - quick reference

- Operator: create and edit everything in Operations, Commercial and Fleet; confirm, cancel and complete documents; use the dashboard. Cannot delete; cannot see Configuration.
- Manager: all of the above plus delete and the Configuration menu (Load Demo Data, Remove Demo Data), and the Trucki settings block.
- Settings screen: administrators only.
- No approval workflow exists: any Operator can confirm, cancel and complete. Apply your own internal controls (for example only accountants confirm expenses) by procedure.

## 15. Notifications and scheduled jobs

Two scheduled actions run once a day (Settings > Technical > Scheduled Actions, for administrators):

- **Trucki: update document expiry status**: recalculates **Days To Expiry** and **Status** of documents that are not yet Expired. For each document that has just become Expired it posts the message EXPIRED: type for reference in the document's chatter, creates a to-do activity **Renew expired document** for the vehicle's fleet manager (or the administrator when there is none), and, when the document belongs to a vehicle, sets that vehicle to **Suspended**. There is no notification when a document becomes Expiring Soon; use the dashboard box **Documents expiring ≤ 30d**, the filter **Expiring Soon** in the Document Tracker, and the colours of the list.
- **Trucki: service-due KM alerts**: for every truck head with **Next Service (KM)** above 0 that is not In Maintenance, compares **Next Service (KM)** with the vehicle odometer. If the remaining kilometres are at or below the **Service Alert Threshold (KM)** (default 500), it creates a to-do activity **Service due** for the vehicle's fleet manager (or the administrator) with the text "vehicle is due for service in n KM", or "OVERDUE: vehicle is n KM past service due!" when the limit is passed. It does not create a second activity while one with the same title is still open on the vehicle. After servicing, raise **Next Service (KM)** on the vehicle.

Other automatic messages: the chatter of trips, orders, contracts, drivers, trailers, claims and others records changes of tracked fields (state, customer, truck, driver, expiry date and so on). Open to-do activities appear in the Odoo activity menu in the top bar.

The vehicle odometer is read by the service alert. It is updated when a trip completes (from **Odometer End**) and when a fuel log is confirmed, or by Odoo Fleet odometer logs.

## 16. A complete worked example

Scenario: Yamama Cement needs cement hauled from Riyadh to Dammam by bulker. All amounts are in the company currency.

1. Go to **Trucki > Configuration > Settings**. Set **Demurrage Free Hours** 4, **Demurrage Rate / Hour** 60, **Default Fuel Price / Liter** 2.18, keep alerts at 30 days and 500 km. Save.
2. Create the customer **Yamama Cement** in Contacts.
3. **Commercial > Routes** > **New**: **Route Name** Riyadh → Dammam, **Origin** Riyadh, **Destination** Dammam, **Distance (KM)** 400, **Estimated Hours** 5, **Toll Charges** 60. Save.
4. **Fleet > Vehicles** > **New**: choose a model, **License Plate** ABC 1234; on the **Trucki** tab tick **Head Vehicle**, **Vehicle Class** Truck Head, **Axle Configuration** 6x4, **Max Load Tons** 32, **Tare Weight** 9, **Next Service (KM)** 120000. Save.
5. **Fleet > Trailers** > **New**: **License Plate** TRL 7000, **Trailer Type** Bulker, **Max Load Tons** 32. Save (status Free).
6. **Fleet > Head / Trailer Attach** > **New**: **Action** Attach, **Truck Head** ABC 1234, **Trailer** TRL 7000. Click **Confirm**. The trailer is now Attached and the truck head shows it as **Current Trailer**.
7. **Fleet > Drivers** > **New**: **Full Name** Ahmed Al-Qahtani, **Mobile**, **License Expiry**, **Iqama Expiry**. Save.
8. **Fleet > Document Tracker** > **New**: **Document Type** Insurance, **Reference Type** Vehicle, **Vehicle** ABC 1234, **Expiry Date** one year ahead. Save. Repeat for registration and the driver licence.
9. **Commercial > Customer Contracts** > **New**: **Customer** Yamama Cement, **Contract Type** Annual, start and end dates covering today. On **Routes & Rates** add: **Route** Riyadh → Dammam, **Trailer Type** Bulker, **Rate Basis** Per Ton, **Rate** 82. On **Weighbridge & Demurrage**: tick **Weighbridge Required**, **Payable Weight Basis** Minimum of Both, **Weight Tolerance Percent** 0.5, **Demurrage Free Hours** 4, **Demurrage Rate Per Hour** 60. Click **Activate**.
10. **Operations > Trip Orders** > **New**: **Customer** Yamama Cement (the contract is proposed automatically and the rate 82 per ton appears after choosing the route and **Trailer Type Required** Bulker), **Route** Riyadh → Dammam, **Number Of Trips** 1. Click **Confirm**, then **Create Trip**.
11. The trip opens in Draft. Choose **Truck Head** ABC 1234 (the trailer fills in) and **Driver** Ahmed Al-Qahtani. Check on **Pricing & Revenue** that the contract is set and **Rate** is 82 per ton, and on **Cargo & Weights** tick **Weighbridge Required** and set **Payable Weight Basis** Minimum of Both (re-select the contract if you prefer). **Toll Cost** shows 60 on **Costs & Margin**. Set **Driver Allowance** 150.
12. **Operations > Driver Advances** > **New**: **Driver** Ahmed, **Trip** the new trip, **Advance Amount** 800, **Purpose** Trip expenses; **Mark Paid**.
13. On the trip click **Dispatch**. The state is Dispatched, the truck is Dispatched, the driver is On Trip.
14. The truck arrives at the factory: enter **Arrival At Origin** on the **Timeline** tab, for example 06:00. Click **Start Loading**; the app stamps **Loading Start** (adjust it to 09:00 if the loading really began then, giving a wait of 3 hours).
15. **Operations > Weighbridge Logs** > **New**: **Log Type** Loading, **Trip**, **Gross Weight** 48.500, **Tare Weight** 17.500, **Ticket Number**; **Confirm**. Net 31.000 t.
16. On the trip click **In Transit**. Enter **Odometer Start** 100000 on the **Distance** tab.
17. **Operations > Fuel Logs** > **New**: **Trip** (vehicle and driver fill in), **Liters** 280, **Price Per Liter** 2.18, **Odometer Reading**; **Confirm** (cost 610.40).
18. **Operations > Trip Expenses**: add Meal 35 and Parking 60, **Paid By** Driver Cash Advance; **Confirm** both.
19. At Dammam enter **Arrival At Destination** (for example 14:00). Click **Start Unloading** and correct **Unloading Start** to 16:00 (wait 2 hours). Click **Delivered**.
20. Weighbridge Logs > **New**: **Log Type** Discharge, **Gross Weight** 48.300, **Tare Weight** 17.500; **Confirm**. Net 30.800 t. Payable weight is now the minimum, 30.800 t.
21. On the trip: **Odometer End** 100800; **Additional Charges** 40 with the description; tick **POD Received**, set **Pod Date**, **Receiver Name** and attach the POD.
22. Click **Complete**. The app checks that both weighbridge logs are confirmed. The state is Completed; truck and driver are Available; the odometer of the truck is updated.
23. Read the result on **Pricing & Revenue** and **Costs & Margin**: Base Amount 2,525.60 (82 × 30.800); demurrage 1 hour = 60.00; additional charges 40.00; **Total Revenue** 2,625.60; costs fuel 610.40 + toll 60.00 + allowance 150.00 + expenses 95.00 = **Total Cost** 915.40; **Trip Margin** 1,710.20 = 65.1 %.
24. The trip order moves to Completed automatically (one trip completed of one ordered).
25. Settle the advance: open the advance and enter **Settled Amount** 95 and **Returned Amount** 705; **Settlement Status** becomes Settled.
26. If the customer claims the 0.200 t shortage, create a **Cargo Claim**: choose the trip, set **Penalty Rate Per Ton** 650; the claim shows chargeable 0.045 t and **Total Loss Amount** 29.25. **Investigate**, later **Settle**.
27. Set **Billing Status** on the trip by hand as you invoice the customer outside this app (Prepared, Invoiced, Paid). Look at the **Dashboard** to see the trip in the tiles and charts.

## 17. Common errors and what to do

- **Select a truck head before dispatching.** Choose a **Truck Head** on the trip, or tick **Is Subcontracted**.
- **Truck head %s has no trailer attached. Create a Head/Trailer Attach transaction first.** Create and confirm an Attach transaction.
- **No rate set. Fetch a rate from the contract/price list or switch to Free pricing.** Choose a contract or price list containing the route, or set the pricing method to Free and type the rate.
- **Truck %(truck)s is already on trip %(trip)s.** Complete or cancel the other trip first, or use another truck head.
- **Cannot move trip %(name)s from %(old)s to %(new)s.** The step is not allowed; follow the order of the buttons.
- **Cannot complete trip: weighbridge is required. Missing %s log(s).** Confirm the missing Loading and/or Discharge weighbridge log, or untick **Weighbridge Required** if it does not apply.
- **Cannot complete trip: enter the volume (CBM).** Fill **Volume (CBM)** on the **Cargo & Weights** tab.
- **Cannot complete trip: enter the origin weight (tons).** Fill **Origin Weight (tons)** (or use the weighbridge).
- **Select a subcontractor for a subcontracted trip.** Fill the **Subcontractor** field.
- **No rate found** (warning). No line for this route and trailer type; check the contract lines or enter the rate by hand.
- **Gross and tare weights must be greater than zero.** / **Gross weight must be greater than tare weight.** Correct the weights.
- **A %(type)s weighbridge log already exists for trip %(trip)s: %(log)s** Cancel the existing log first if it is wrong.
- **Advance amount must be positive.** / **Settled + returned amounts cannot exceed the advance.**
- **Loss quantity must be greater than zero.** / **Loss quantity cannot exceed the loading net weight.** / **Penalty rate cannot be negative.**
- **End date must be after start date.** (contract) / **Distance cannot be negative.** (route)
- **With "Price Contracts By Route Only" enabled, each route may appear only once per contract.** Remove duplicate route lines or switch the setting off.
- **This trailer plate already exists.** / **Tire serial number must be unique.**
- Attach errors: see section 5.3. Tire errors: see section 5.5.
- **Only vehicle breakdowns can be converted to a Fleet service log.** Select a vehicle on the report.
- **Demo data is already loaded. Use "Remove Demo Data" first to reload.**

## 18. Tips and best practices

- Always confirm fuel logs, expenses and weighbridge logs; draft documents are ignored in the margin.
- Register every legal document in the **Document Tracker** with a scan attached. Set **Alert Days Before** large enough to give the office time to renew (for example 45 days for insurance).
- Record attach and swap transactions at the time they happen so the trailer on the trip is always right.
- Enter **Arrival At Origin** and **Arrival At Destination** for every trip, otherwise demurrage cannot be charged to customers.
- Keep **Next Service (KM)** updated after every service, otherwise the alert fires every day.
- Keep one active contract per customer and period; use price lists for occasional customers.
- Use **Pending Pricing** for trips that are planned but whose price is still being negotiated; the dashboard counts them as trips.
- After a breakdown is resolved or a document is renewed, set the vehicle **Availability** back to **Available**.
- Use the search filters **In Progress**, **Unbilled** and the grouping by month/customer in the trip list, or the pivot view, for management reports.
- Train a fixed set of users per task, since any Operator can confirm and cancel any record.
- Back up before using **Remove Demo Data**.

## 19. Features not yet available in this version

Only the first phase of the original Trucki application (built on ERPNext) has been brought to Odoo 19. The following original features do not exist here, so do not look for them:

- Driver compensation plans, trip bonuses, clearance and payroll integration (driver pay is limited to the **Driver Allowance** amount you type on the trip).
- Invoice preparation and creation of customer invoices from trips, synchronization with Odoo invoices, and automatic **Billing Status** (the field exists but is manual; **Require POD Before Invoicing** has no effect).
- Maintenance requests, maintenance orders, preventive maintenance schedules and oil-change tracking (only the daily service-due alert and the **Create Fleet Service Log** button exist; use Odoo Fleet for service logs).
- Trip extensions and multi-leg journeys (one trip is one leg; a return trip must be a separate trip).
- Transport documents and the Bayan gate (electronic waybill) integration.
- GPS and vehicle tracking integrations.
- Operator web forms for drivers and mobile data capture.
- Extra dashboards and pages, reports and print formats (there is the single Dashboard, list/pivot/graph views, and the standard Odoo print/export features only).
- Watchtower and other automatic notification systems beyond the two daily scheduled jobs.
- Automatic accounting entries for advances, fuel or expenses.
- Application of minimum charge or minimum tons, fuel surcharge, minimum monthly trips or revenue, and bonus settings of contracts (stored but unused).
- Automatic expiry of contracts (no scheduled job).
- Approval workflows and per-record access rules.

## 20. Glossary

- **Truck head**: the tractor unit that pulls a trailer; an Odoo Fleet vehicle with Head Vehicle ticked.
- **Trailer**: the load-carrying unit; types include Bulker, Tanker, Flatbed, Lowbed, Reefer, Container, Flip Bed, Curtain Side, Hopper.
- **Attach / Detach / Swap**: connect, disconnect or exchange a trailer on a truck head.
- **Trip order**: the customer's transport request.
- **Trip**: one journey, with its own workflow and profitability.
- **Discharge customer**: the receiver or delivery point.
- **Rate basis**: how a rate is multiplied: per trip, per ton, per KM or per CBM.
- **Pricing method**: Free (typed), Contract, or Price List.
- **Weighbridge**: a truck scale; the ticket gives gross weight, tare weight and net weight.
- **Gross, tare, net weight**: loaded vehicle weight, empty vehicle weight, and the difference (the cargo).
- **Payable weight**: the weight used to charge the customer, according to the contract basis.
- **Demurrage (أرضيات)**: waiting-time charge beyond the free hours.
- **POD**: proof of delivery, the signed receipt.
- **Istimara**: the vehicle registration card. **Fahas**: periodic technical inspection. **Iqama**: residence/ID card. **Operating Card (TGA)**: transport operating licence.
- **Hazmat**: hazardous materials.
- **Retread**: a worn tire re-covered with new tread.
- **Margin**: revenue minus cost of the trip.
- **Cargo claim**: customer's claim for lost or damaged cargo.
- **Driver advance**: cash given to a driver for trip expenses, settled afterwards.
- **GVW**: gross vehicle weight, tare plus maximum load.
- **Tolerance**: the percentage of cargo weight that may be lost without penalty.
