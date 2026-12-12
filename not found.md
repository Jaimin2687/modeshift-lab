# ModeShift Lab data handoff for Neev

The East Coast freight planner calculates observed toll and port totals. It can also import a linked commodity, route and capacity bundle to evaluate a tariff or capacity intervention. The available aggregates leave the shipment baseline and route factors missing.

## Data we found

| Verified source | What we have | Level of detail |
|---|---|---|
| IHMCL October 2026 ETC report | 7,865,632 FASTag transactions across 35 Bhubaneswar regional office plazas and six vehicle classes | Monthly crossings by plaza and vehicle class, including repeat crossings and the combined bus/truck class. [Repository extract](data/ihmcl_bhubaneswar_2026_10.csv) |
| MoPSW Transport Research Wing October 2026 major-port advance estimates | Coastal and overseas tonnes for Paradip and Visakhapatnam, with October 2025 comparators | Cargo handled by port and traffic type across all commodities. [Repository extract](data/mopsw_east_coast_oct2026.json) |

Both publishers are listed under Freight Transport Model in the [signed-in participant catalogue](https://digitwingrandchallenge.nldsl.in/portal/data-sources). Neither extract supplies the origin, destination, commodity and route for the same shipment. We did not find a usable East Coast dataset joining those fields. The catalogue also lists ULIP, DFCCIL, GST statistics, and IWAI CAR-D as leads. We have yet to receive a linked freight export or approved API access for the requested records.

## Still needed

| Priority | Ask for | Likely data owner or access route |
|---|---|---|
| First real run | One common reporting period, one or two commodities, and one comparable Odisha–East Coast origin–destination pair. Request tonnes by observed route or ordered legs, actual modes and link IDs, and a feasible competing path for the same endpoints. Anonymized cohorts with stable IDs are sufficient. | Ask NLDSL about a linked ULIP/FOIS or participant export. For rail, ask for the railway or DFCCIL data owner. For water legs, ask IWAI CAR-D or the port operator. |
| Capacity and pricing | For both paths, request distance in km, available capacity in tonnes for the reporting period, freight rates in ₹/tonne-km, handling in ₹/tonne, and transit time in hours. Include access and egress legs and terminal constraints. | Network or terminal operator, DFCCIL/Indian Railways for rail, IWAI/port operator for water, road carriers or the relevant data owner for road. |
| Truck-km and emissions | Loaded road payload in tonnes, empty truck-km as a fraction of total truck-km, and comparable per-leg emissions factors in g CO₂e/tonne-km. Ask for the factor year, scope and treatment of empty running. | Operator records or an organizer-approved reference dataset. |
| Field validation and investment appraisal | Holdout observations for the same corridor, project capex/opex and timing in INR, and documented tariff or capacity changes. | NLDSL and the intervention’s operating or sponsoring agency. |

CSV with stable join keys, units, reporting dates, and links to source tables is enough for intake. An OD table and separate route/factor tables can be joined without personal or commercial identifiers. The current evaluator calculates transport charges and emissions for supplied paths and a stated intervention. Investment appraisal requires additional cash-flow data. [Input format and units](web/measured-format.txt)

## Email starter

**To** support.digitaltwingc@nldsl.in

**Subject** Beyond_Logic — linked East Coast freight data for ModeShift Lab

> Hello NLDSL Challenge Support,
>
> Our Beyond_Logic ModeShift Lab project tests freight interventions on the Odisha–East Coast corridor. Could you provide an approved anonymized dataset for one comparable origin–destination pair and reporting period, or direct us to the owner? We need commodity, tonnes, observed mode and route or ordered legs. For an eligible alternative route, we also need distances, capacities, tariffs and handling charges, plus truck payload, empty running and documented emissions factors where available.
>
> CSV tables with join keys, field meanings and units are sufficient. Please tell us whether access is available through ULIP, FOIS, CAR-D, DFCCIL or a challenge sandbox, and whether the data represent historical movements or simulated scenarios.
